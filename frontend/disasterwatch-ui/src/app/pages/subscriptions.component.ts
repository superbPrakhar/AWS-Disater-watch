import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { Observable } from 'rxjs';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../core/api.service';
import { AuthService } from '../core/auth.service';
import { levelMeta } from '../core/format';
import { Location, Subscription } from '../core/models';
import { DisclaimerComponent } from '../shared/ui.components';

@Component({
  selector: 'dw-subscriptions',
  imports: [FormsModule, DisclaimerComponent],
  template: `
    <h1>Your subscriptions</h1>
    <dw-disclaimer />
    <p class="muted">Signed in as {{ auth.user()?.email }}. Emails go to this verified address and always state that they are not official warnings.</p>

    @if (message()) { <p class="state" role="status">{{ message() }}</p> }
    @if (error()) { <p class="state error" role="alert">{{ error() }}</p> }

    <section aria-labelledby="new-h">
      <h2 id="new-h">Add a subscription</h2>
      <form (ngSubmit)="create()" class="form">
        <label>Location
          <select name="loc" [(ngModel)]="locationId" required>
            <option value="" disabled>Choose a location</option>
            @for (l of locations(); track l.locationId) { <option [value]="l.locationId">{{ l.name }}</option> }
          </select>
        </label>
        <label>Notify me when the indicator reaches
          <select name="thr" [(ngModel)]="threshold">
            <option value="watch_indicator">Watch indicator or higher</option>
            <option value="elevated_indicator">Elevated indicator or higher</option>
            <option value="high_indicator">High indicator</option>
          </select>
        </label>
        <button type="submit" [disabled]="!locationId || busy()">Subscribe</button>
      </form>
      <p class="muted">At most one alert per location, level and day. Insufficient or stale data never triggers an alert.</p>
    </section>

    <section aria-labelledby="list-h">
      <h2 id="list-h">Current subscriptions</h2>
      @if (loading()) { <p role="status">Loading…</p> }
      @else if (!subs().length) { <p class="state">No subscriptions yet.</p> }
      @else {
        <table>
          <caption class="sr">Your notification subscriptions</caption>
          <thead><tr><th scope="col">Location</th><th scope="col">Threshold</th><th scope="col">Status</th><th scope="col">Actions</th></tr></thead>
          <tbody>
            @for (s of subs(); track s.subscriptionId) {
              <tr>
                <th scope="row">{{ nameOf(s.locationId) }}</th>
                <td>{{ label(s.threshold) }}</td>
                <td>{{ s.enabled ? 'Active' : 'Paused' }}</td>
                <td>
                  <button type="button" (click)="toggle(s)">{{ s.enabled ? 'Pause' : 'Resume' }}</button>
                  <button type="button" class="danger" (click)="remove(s)">Delete</button>
                </td>
              </tr>
            }
          </tbody>
        </table>
      }
    </section>
  `,
})
export class SubscriptionsComponent implements OnInit {
  private api = inject(ApiService);
  auth = inject(AuthService);

  locations = signal<Location[]>([]);
  subs = signal<Subscription[]>([]);
  loading = signal(true);
  busy = signal(false);
  error = signal('');
  message = signal('');
  locationId = '';
  threshold = 'watch_indicator';
  private names = computed(() => new Map(this.locations().map((l) => [l.locationId, l.name])));

  nameOf = (id: string) => this.names().get(id) ?? id;
  label = (t: string) => levelMeta(t).label;

  ngOnInit(): void {
    this.api.summary().subscribe((s) => this.locations.set(s.items.map((i) => i.location)));
    this.refresh();
  }

  private refresh(): void {
    this.api.subscriptions().subscribe({
      next: (s) => { this.subs.set(s); this.loading.set(false); },
      error: () => { this.loading.set(false); this.error.set('Subscriptions could not be loaded.'); },
    });
  }

  private run(obs: Observable<unknown>, ok: string): void {
    this.busy.set(true); this.error.set(''); this.message.set('');
    obs.subscribe({
      next: () => { this.busy.set(false); this.message.set(ok); this.refresh(); },
      error: (e) => { this.busy.set(false); this.error.set(e?.error?.error?.message ?? 'That did not work. Please try again.'); },
    });
  }

  create(): void {
    this.run(this.api.createSubscription({ locationId: this.locationId, threshold: this.threshold }), 'Subscription added.');
    this.locationId = '';
  }
  toggle(s: Subscription): void {
    this.run(this.api.updateSubscription(s.subscriptionId, { enabled: !s.enabled }), s.enabled ? 'Subscription paused.' : 'Subscription resumed.');
  }
  remove(s: Subscription): void {
    if (!confirm(`Delete the subscription for ${this.nameOf(s.locationId)}?`)) return;
    this.run(this.api.deleteSubscription(s.subscriptionId), 'Subscription deleted.');
  }
}
