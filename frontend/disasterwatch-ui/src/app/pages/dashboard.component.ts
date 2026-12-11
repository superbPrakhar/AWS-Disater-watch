import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { ApiService } from '../core/api.service';
import { fmtMm, fmtUtc, humanizeInput, STATUS_TEXT } from '../core/format';
import { HistoryPoint, RiskDetail, Summary } from '../core/models';
import { MapComponent } from '../map/map.component';
import { RainChartComponent } from '../shared/rain-chart.component';
import { BadgeComponent, DisclaimerComponent } from '../shared/ui.components';

@Component({
  selector: 'dw-dashboard',
  imports: [MapComponent, BadgeComponent, RainChartComponent, DisclaimerComponent, RouterLink],
  template: `
    <h1>Dashboard</h1>
    <dw-disclaimer />

    @if (error()) {
      <p class="state error" role="alert">{{ error() }}</p>
    } @else if (!summary()) {
      <p class="state" role="status">Loading locations…</p>
    } @else {
      <p class="muted">
        Latest calculation: <strong>{{ fmt(summary()!.lastUpdated) }}</strong>. {{ summary()!.attribution }}
      </p>

      <div class="grid2">
        <section aria-labelledby="map-h">
          <h2 id="map-h">Map</h2>
          <dw-map [items]="summary()!.items" [selectedId]="selectedId()" (picked)="select($event)" />
        </section>

        <section aria-labelledby="detail-h" class="detail" aria-live="polite">
          <h2 id="detail-h">Selected location</h2>
          @if (!selectedId()) {
            <p class="state">Choose a location on the map or in the table to see its indicator, inputs and timestamps.</p>
          } @else if (detailLoading()) {
            <p class="state" role="status">Loading…</p>
          } @else if (detailError()) {
            <p class="state error" role="alert">{{ detailError() }}</p>
          } @else {
          @if (detail(); as d) {
            <h3>{{ d.location.name }} <span class="muted">· {{ d.location.region }}</span></h3>
            <p><dw-badge [level]="d.riskLevel" [score]="d.riskScore" /></p>

            @if (d.message) { <p class="state warn">{{ d.message }}</p> }
            @if (d.lastKnown) {
              <p class="muted">Last known value before data went stale: {{ d.lastKnown.riskScore }}/100
                ({{ fmt(d.lastKnown.calculatedAt) }}). Do not rely on it.</p>
            }

            <dl class="facts">
              <dt>Data as of</dt><dd>{{ fmt(d.asOf) }}</dd>
              <dt>Latest observation</dt><dd>{{ fmt(d.dataQuality.latestObservationAt) }}</dd>
              <dt>Calculated</dt><dd>{{ fmt(d.calculatedAt) }}</dd>
              <dt>Data quality</dt><dd>{{ statusText(d.dataQuality.status) }}
                @if (d.dataQuality.missingInputs.length) { — missing: {{ missing(d.dataQuality.missingInputs) }} }</dd>
              <dt>Ruleset</dt><dd>{{ d.methodology.version }} (prototype assumptions, not calibrated)</dd>
            </dl>

            <h4>Contributing inputs</h4>
            <table>
              <caption class="sr">Rainfall inputs used for the indicator</caption>
              <thead><tr><th scope="col">Input</th><th scope="col">Value</th><th scope="col">Type</th></tr></thead>
              <tbody>
                <tr><th scope="row">Rainfall, last 24 h</th><td>{{ mm(d.indicators.recentRainfall?.accum24h) }}</td><td>Observed (model analysis)</td></tr>
                <tr><th scope="row">Rainfall, last 72 h</th><td>{{ mm(d.indicators.recentRainfall?.accum72h) }}</td><td>Observed (model analysis)</td></tr>
                <tr><th scope="row">Peak hourly, last 24 h</th><td>{{ mm(d.indicators.recentRainfall?.peakHourly24h) }}</td><td>Observed (model analysis)</td></tr>
                <tr><th scope="row">Rainfall, next 24 h</th><td>{{ mm(d.indicators.forecastRainfall?.accum24h) }}</td><td>Forecast</td></tr>
                <tr><th scope="row">Rainfall, next 48 h</th><td>{{ mm(d.indicators.forecastRainfall?.accum48h) }}</td><td>Forecast</td></tr>
              </tbody>
            </table>
            @if (d.contributions['recent']) {
              <p class="muted">Sub-scores: recent {{ d.contributions['recent'].score }} × {{ d.contributions['recent'].weight }}
                + forecast {{ d.contributions['forecast'].score }} × {{ d.contributions['forecast'].weight }}.</p>
            }

            <dw-rain-chart [series]="d.series" />

            <h4>Recent indicator history</h4>
            @if (history().length) {
              <table>
                <caption class="sr">Indicator values for recent hours</caption>
                <thead><tr><th scope="col">Hour (UTC)</th><th scope="col">Indicator</th><th scope="col">Past 24 h (mm)</th><th scope="col">Next 24 h (mm)</th></tr></thead>
                <tbody>
                  @for (h of recentHistory(); track h.asOf) {
                    <tr><td>{{ fmt(h.asOf) }}</td><td><dw-badge [level]="h.riskLevel" [score]="h.riskScore" /></td>
                      <td>{{ h.recentAccum24h ?? 'n/a' }}</td><td>{{ h.forecastAccum24h ?? 'n/a' }}</td></tr>
                  }
                </tbody>
              </table>
            } @else { <p class="muted">No history yet.</p> }

            <h4>Limitations</h4>
            <ul>@for (l of d.methodology.limitations; track l) { <li>{{ l }}</li> }</ul>
            <p>Official information:
              @for (l of d.officialLinks; track l.url; let last = $last) {
                <a [href]="l.url" target="_blank" rel="noopener noreferrer">{{ l.name }}</a>{{ last ? '' : ' · ' }}
              }
            </p>
            <p class="muted">{{ d.attribution }}</p>
          }
          }
        </section>
      </div>

      <section aria-labelledby="list-h">
        <h2 id="list-h">All locations (table view)</h2>
        <label class="inline">Filter by name
          <input type="search" [value]="filter()" (input)="filter.set($any($event.target).value)" placeholder="e.g. Pune" />
        </label>
        <table>
          <caption class="sr">Monitored locations with their latest indicator</caption>
          <thead><tr><th scope="col">Location</th><th scope="col">Indicator</th><th scope="col">Data quality</th><th scope="col">Calculated</th><th scope="col"><span class="sr">Action</span></th></tr></thead>
          <tbody>
            @for (it of filtered(); track it.location.locationId) {
              <tr [class.selected]="it.location.locationId === selectedId()">
                <th scope="row">{{ it.location.name }}<br><span class="muted">{{ it.location.region }}</span></th>
                <td><dw-badge [level]="it.risk.riskLevel" [score]="it.risk.riskScore" /></td>
                <td>{{ statusText(it.risk.dataQuality.status) }}</td>
                <td>{{ fmt(it.risk.calculatedAt) }}</td>
                <td><button type="button" (click)="select(it.location.locationId)"
                  [attr.aria-label]="'View details for ' + it.location.name">View details</button></td>
              </tr>
            } @empty { <tr><td colspan="5">No locations match “{{ filter() }}”.</td></tr> }
          </tbody>
        </table>
        <p class="muted"><a routerLink="/subscriptions">Subscribe to a location</a> to get an email when an indicator reaches a threshold you choose.</p>
      </section>
    }
  `,
})
export class DashboardComponent implements OnInit {
  private api = inject(ApiService);
  private route = inject(ActivatedRoute);
  private router = inject(Router);

  summary = signal<Summary | null>(null);
  error = signal('');
  selectedId = signal<string | null>(null);
  detail = signal<RiskDetail | null>(null);
  detailLoading = signal(false);
  detailError = signal('');
  history = signal<HistoryPoint[]>([]);
  filter = signal('');

  filtered = computed(() => {
    const q = this.filter().trim().toLowerCase();
    const items = this.summary()?.items ?? [];
    return q ? items.filter((i) => i.location.name.toLowerCase().includes(q)) : items;
  });
  recentHistory = computed(() => [...this.history()].reverse().slice(0, 12));

  fmt = fmtUtc;
  mm = fmtMm;
  statusText = (s: string) => STATUS_TEXT[s] ?? s;
  missing = (xs: string[]) => xs.map(humanizeInput).join(', ');

  ngOnInit(): void {
    this.api.summary().subscribe({
      next: (s) => this.summary.set(s),
      error: () => this.error.set('Current data could not be loaded. Please try again later.'),
    });
    this.route.paramMap.subscribe((p) => {
      const id = p.get('id');
      this.selectedId.set(id);
      if (id) this.load(id);
    });
  }

  select(id: string): void {
    void this.router.navigate(['/dashboard', id]);
  }

  private load(id: string): void {
    this.detailLoading.set(true);
    this.detailError.set('');
    this.detail.set(null);
    this.history.set([]);
    this.api.risk(id).subscribe({
      next: (d) => {
        if (this.selectedId() !== id) return;
        this.detail.set(d);
        this.detailLoading.set(false);
      },
      error: (e) => {
        this.detailLoading.set(false);
        this.detailError.set(
          e?.status === 404
            ? 'Current data is not available for this location. This does not mean the risk is low.'
            : 'Details could not be loaded. Please try again later.',
        );
      },
    });
    this.api.history(id).subscribe({ next: (h) => this.selectedId() === id && this.history.set(h), error: () => undefined });
  }
}
