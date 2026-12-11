import { Component, OnInit, inject, signal } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { AuthService } from '../core/auth.service';

@Component({
  selector: 'dw-callback',
  imports: [RouterLink],
  template: `
    @if (error()) {
      <p class="state error" role="alert">{{ error() }} <a routerLink="/">Back to start</a></p>
    } @else { <p role="status">Signing you in…</p> }
  `,
})
export class CallbackComponent implements OnInit {
  private route = inject(ActivatedRoute);
  private auth = inject(AuthService);
  private router = inject(Router);
  error = signal('');

  async ngOnInit(): Promise<void> {
    const q = this.route.snapshot.queryParamMap;
    try {
      const target = await this.auth.handleCallback(q.get('code'), q.get('state'));
      await this.router.navigateByUrl(target, { replaceUrl: true });
    } catch (e) {
      this.error.set(e instanceof Error ? e.message : 'Sign-in failed.');
    }
  }
}
