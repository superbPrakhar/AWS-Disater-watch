import { Component, OnInit, inject, signal } from '@angular/core';
import { ApiService } from '../core/api.service';
import { ConfigService } from '../core/config.service';
import { fmtUtc } from '../core/format';
import { AdminHealth } from '../core/models';

@Component({
  selector: 'dw-admin',
  template: `
    <h1>Source and pipeline health</h1>
    @if (sample) {
      <p class="state warn">The admin view reads the deployed API (sample mode has no pipeline to inspect).</p>
    } @else if (error()) {
      <p class="state error" role="alert">{{ error() }}</p>
    } @else if (!h()) {
      <p role="status">Loading…</p>
    } @else {
      @if (h(); as d) {
      <dl class="facts">
        <dt>Provider</dt><dd>{{ d.provider }}</dd>
        <dt>Last successful run</dt><dd>{{ fmt(d.lastSuccessfulRunAt) }}</dd>
        <dt>Ruleset</dt><dd>{{ d.ruleset.version }} ({{ d.ruleset.status }})</dd>
        <dt>Generated</dt><dd>{{ fmt(d.generatedAt) }}</dd>
      </dl>

      <h2>Queues</h2>
      <table>
        <caption class="sr">Queue depth</caption>
        <thead><tr><th scope="col">Queue</th><th scope="col">Visible</th><th scope="col">In flight</th></tr></thead>
        <tbody>
          @for (q of queueRows(d); track q.name) {
            <tr><th scope="row">{{ q.name }}</th><td>{{ q.visible }}</td><td>{{ q.inflight }}</td></tr>
          }
        </tbody>
      </table>

      <h2>Freshness by location</h2>
      <table>
        <caption class="sr">Indicator freshness per location</caption>
        <thead><tr><th scope="col">Location</th><th scope="col">Calculated</th><th scope="col">Age (min)</th><th scope="col">Status</th><th scope="col">Invalid records</th></tr></thead>
        <tbody>
          @for (l of d.locations; track l.locationId) {
            <tr><th scope="row">{{ l.name }}</th><td>{{ fmt(l.calculatedAt) }}</td><td>{{ l.ageMinutes ?? 'n/a' }}</td>
              <td>{{ l.stale ? 'STALE' : l.status }}</td><td>{{ l.invalidCount }}</td></tr>
          }
        </tbody>
      </table>

      <h2>Recent ingestion runs</h2>
      <table>
        <caption class="sr">Recent ingestion runs</caption>
        <thead><tr><th scope="col">Started</th><th scope="col">Status</th><th scope="col">Succeeded / attempted</th><th scope="col">Failures</th></tr></thead>
        <tbody>
          @for (r of d.recentRuns; track r.startedAt) {
            <tr><td>{{ fmt(r.startedAt) }}</td><td>{{ r.status }}</td><td>{{ r.succeeded }} / {{ r.attempted }}</td><td>{{ r.failed.length }}</td></tr>
          }
        </tbody>
      </table>
      }
    }
  `,
})
export class AdminComponent implements OnInit {
  private api = inject(ApiService);
  sample = inject(ConfigService).sampleMode;
  h = signal<AdminHealth | null>(null);
  error = signal('');
  fmt = fmtUtc;

  queueRows(d: AdminHealth) {
    return Object.entries(d.queues).map(([name, v]) => ({
      name, visible: v['ApproximateNumberOfMessages'] ?? 0, inflight: v['ApproximateNumberOfMessagesNotVisible'] ?? 0,
    }));
  }

  ngOnInit(): void {
    if (this.sample) return;
    this.api.adminHealth().subscribe({
      next: (d) => this.h.set(d),
      error: (e) => this.error.set(e?.status === 403 ? 'You do not have access to this page.' : 'Health data could not be loaded.'),
    });
  }
}
