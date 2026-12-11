import { Component, inject } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { AuthService } from './core/auth.service';
import { ConfigService } from './core/config.service';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  template: `
    <a class="skip" href="#main">Skip to main content</a>
    @if (sample) {
      <div class="sample-banner" role="alert">
        SAMPLE DATA — synthetic values generated for demonstration. These are NOT live observations.
      </div>
    }
    <header class="site-header">
      <a routerLink="/" class="brand">DisasterWatch</a>
      <nav aria-label="Main">
        <a routerLink="/dashboard" routerLinkActive="active">Dashboard</a>
        @if (auth.isSignedIn()) {
          <a routerLink="/subscriptions" routerLinkActive="active">Subscriptions</a>
          <a routerLink="/notifications" routerLinkActive="active">Notifications</a>
        }
        @if (auth.canViewAdmin()) { <a routerLink="/admin" routerLinkActive="active">Admin</a> }
      </nav>
      <div class="account">
        @if (auth.user(); as u) {
          <span class="muted">{{ u.email }}</span>
          <button type="button" (click)="auth.signOut()">Sign out</button>
        } @else {
          <button type="button" (click)="auth.signIn()">{{ sample ? 'Sign in (sample)' : 'Sign in' }}</button>
        }
      </div>
    </header>
    <main id="main" tabindex="-1"><router-outlet /></main>
    <footer class="site-footer">
      <p>DisasterWatch is an educational prototype and <strong>not an official warning service</strong>.
        Estimates can be wrong or out of date. Follow your local authorities for official alerts.</p>
      <p class="muted">Weather data by <a href="https://open-meteo.com/" target="_blank" rel="noopener noreferrer">Open-Meteo.com</a> (CC BY 4.0).
        Map © OpenStreetMap contributors.</p>
    </footer>
  `,
})
export class AppComponent {
  auth = inject(AuthService);
  sample = inject(ConfigService).sampleMode;
}
