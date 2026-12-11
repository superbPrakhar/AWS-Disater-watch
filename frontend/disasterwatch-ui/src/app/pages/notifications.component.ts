import { Component, OnInit, inject, signal } from '@angular/core';
import { ApiService } from '../core/api.service';
import { fmtUtc, levelMeta } from '../core/format';
import { NotificationRecord } from '../core/models';
import { BadgeComponent } from '../shared/ui.components';

@Component({
  selector: 'dw-notifications',
  imports: [BadgeComponent],
  template: `
    <h1>Notification history</h1>
    @if (error()) { <p class="state error" role="alert">{{ error() }}</p> }
    @if (!loading() && !items().length && !error()) { <p class="state">No notifications yet.</p> }
    @if (items().length) {
      <table>
        <caption class="sr">Notifications sent to you</caption>
        <thead><tr><th scope="col">Created</th><th scope="col">Location</th><th scope="col">Indicator</th><th scope="col">Status</th></tr></thead>
        <tbody>
          @for (n of items(); track n.notificationId) {
            <tr>
              <td>{{ fmt(n.createdAt) }}</td>
              <td>{{ n.locationId }}</td>
              <td><dw-badge [level]="n.riskLevel" [score]="n.riskScore" /></td>
              <td>{{ n.status }}</td>
            </tr>
          }
        </tbody>
      </table>
    }
    @if (next()) { <button type="button" (click)="load(next()!)">Load more</button> }
  `,
})
export class NotificationsComponent implements OnInit {
  private api = inject(ApiService);
  items = signal<NotificationRecord[]>([]);
  next = signal<string | null>(null);
  loading = signal(true);
  error = signal('');
  fmt = fmtUtc;
  label = (l: string) => levelMeta(l).label;

  ngOnInit(): void { this.load(); }

  load(token?: string): void {
    this.api.notifications(token).subscribe({
      next: (r) => { this.items.update((x) => [...x, ...r.items]); this.next.set(r.nextToken); this.loading.set(false); },
      error: () => { this.loading.set(false); this.error.set('Notifications could not be loaded.'); },
    });
  }
}
