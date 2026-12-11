import { Injectable, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { ConfigService } from './config.service';

export interface AuthUser {
  sub: string;
  email: string;
  groups: string[];
}

interface Tokens {
  idToken: string;
  refreshToken?: string;
  expiresAt: number; // epoch ms
}

const TOKENS_KEY = 'dw.tokens';
const PKCE_KEY = 'dw.pkce';
const SAMPLE_USER_KEY = 'dw.sampleUser';

function b64url(bytes: ArrayBuffer | Uint8Array): string {
  const arr = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
  let s = '';
  arr.forEach((b) => (s += String.fromCharCode(b)));
  return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

function randomString(bytes = 32): string {
  return b64url(crypto.getRandomValues(new Uint8Array(bytes)));
}

function decodeJwt(token: string): Record<string, unknown> {
  const payload = token.split('.')[1] ?? '';
  const json = atob(payload.replace(/-/g, '+').replace(/_/g, '/').padEnd(Math.ceil(payload.length / 4) * 4, '='));
  return JSON.parse(decodeURIComponent(escape(json)));
}

/**
 * Cognito hosted UI, authorization-code flow with PKCE (no client secret in the browser).
 * Tokens live in sessionStorage (cleared when the tab closes). The claims decoded here
 * are for display only: the API authorises solely from the signature-verified JWT.
 */
@Injectable({ providedIn: 'root' })
export class AuthService {
  private cfg = inject(ConfigService);
  private router = inject(Router);
  private tokens: Tokens | null = null;

  readonly user = signal<AuthUser | null>(null);
  readonly isSignedIn = computed(() => this.user() !== null);
  readonly canViewAdmin = computed(() => {
    const g = this.user()?.groups ?? [];
    return g.includes('admin') || g.includes('analyst');
  });

  restore(): void {
    if (this.cfg.sampleMode) {
      const raw = sessionStorage.getItem(SAMPLE_USER_KEY);
      if (raw) this.user.set(JSON.parse(raw));
      return;
    }
    const raw = sessionStorage.getItem(TOKENS_KEY);
    if (!raw) return;
    try {
      this.setTokens(JSON.parse(raw));
    } catch {
      sessionStorage.removeItem(TOKENS_KEY);
    }
  }

  private setTokens(t: Tokens): void {
    this.tokens = t;
    const c = decodeJwt(t.idToken);
    const groups = c['cognito:groups'];
    this.user.set({
      sub: String(c['sub']),
      email: String(c['email'] ?? ''),
      groups: Array.isArray(groups) ? (groups as string[]) : [],
    });
    sessionStorage.setItem(TOKENS_KEY, JSON.stringify(t));
  }

  /** A valid ID token for the API, refreshing it when it is about to expire. */
  async getIdToken(): Promise<string | null> {
    if (!this.tokens) return null;
    if (Date.now() > this.tokens.expiresAt - 60_000) {
      if (!this.tokens.refreshToken || !(await this.refresh())) {
        this.clear();
        return null;
      }
    }
    return this.tokens?.idToken ?? null;
  }

  async signIn(returnUrl = '/dashboard'): Promise<void> {
    if (this.cfg.sampleMode) {
      const u: AuthUser = { sub: 'sample-user', email: 'demo@example.com', groups: [] };
      sessionStorage.setItem(SAMPLE_USER_KEY, JSON.stringify(u));
      this.user.set(u);
      await this.router.navigateByUrl(returnUrl);
      return;
    }
    const verifier = randomString(48);
    const state = randomString(16);
    const challenge = b64url(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier)));
    sessionStorage.setItem(PKCE_KEY, JSON.stringify({ verifier, state, returnUrl }));
    const q = new URLSearchParams({
      response_type: 'code',
      client_id: this.cfg.cfg.clientId,
      redirect_uri: this.redirectUri(),
      scope: 'openid email profile',
      state,
      code_challenge: challenge,
      code_challenge_method: 'S256',
    });
    window.location.assign(`${this.cfg.cfg.cognitoDomain}/oauth2/authorize?${q}`);
  }

  async handleCallback(code: string | null, state: string | null): Promise<string> {
    const saved = JSON.parse(sessionStorage.getItem(PKCE_KEY) ?? 'null');
    sessionStorage.removeItem(PKCE_KEY);
    if (!code || !saved || saved.state !== state) throw new Error('Sign-in could not be verified. Please try again.');
    const body = new URLSearchParams({
      grant_type: 'authorization_code',
      client_id: this.cfg.cfg.clientId,
      code,
      redirect_uri: this.redirectUri(),
      code_verifier: saved.verifier,
    });
    const res = await fetch(`${this.cfg.cfg.cognitoDomain}/oauth2/token`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body,
    });
    if (!res.ok) throw new Error('Sign-in failed. Please try again.');
    const j = await res.json();
    this.setTokens({ idToken: j.id_token, refreshToken: j.refresh_token, expiresAt: Date.now() + j.expires_in * 1000 });
    return saved.returnUrl || '/dashboard';
  }

  private async refresh(): Promise<boolean> {
    try {
      const res = await fetch(`${this.cfg.cfg.cognitoDomain}/oauth2/token`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams({
          grant_type: 'refresh_token',
          client_id: this.cfg.cfg.clientId,
          refresh_token: this.tokens!.refreshToken!,
        }),
      });
      if (!res.ok) return false;
      const j = await res.json();
      this.setTokens({ idToken: j.id_token, refreshToken: this.tokens!.refreshToken, expiresAt: Date.now() + j.expires_in * 1000 });
      return true;
    } catch {
      return false;
    }
  }

  signOut(): void {
    const sample = this.cfg.sampleMode;
    this.clear();
    if (sample) {
      void this.router.navigateByUrl('/');
      return;
    }
    const q = new URLSearchParams({ client_id: this.cfg.cfg.clientId, logout_uri: `${window.location.origin}/` });
    window.location.assign(`${this.cfg.cfg.cognitoDomain}/logout?${q}`);
  }

  private clear(): void {
    this.tokens = null;
    this.user.set(null);
    sessionStorage.removeItem(TOKENS_KEY);
    sessionStorage.removeItem(SAMPLE_USER_KEY);
  }

  private redirectUri(): string {
    return `${window.location.origin}/auth/callback`;
  }
}
