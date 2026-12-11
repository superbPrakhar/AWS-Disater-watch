import { Component, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { ApiService } from '../core/api.service';
import { fmtUtc } from '../core/format';
import { Summary } from '../core/models';
import { DisclaimerComponent } from '../shared/ui.components';

@Component({
  selector: 'dw-landing',
  imports: [RouterLink, DisclaimerComponent],
  template: `
    <section class="hero">
      <h1>Rainfall-related flood indicators, with the evidence shown</h1>
      <p class="lead">
        DisasterWatch combines recent rainfall analysis and short-range rainfall forecasts into a
        transparent, explainable indicator for a pilot set of locations in Maharashtra, India.
        Every number comes with its data source, timestamp and limits.
      </p>
      <p><a class="button" routerLink="/dashboard">Open the dashboard</a></p>
    </section>

    <dw-disclaimer />

    <section aria-labelledby="how">
      <h2 id="how">How to read it</h2>
      <ul>
        <li><strong>Indicator bands</strong> (Lower, Watch, Elevated, High) are demonstration bands from documented prototype assumptions. They are <em>not</em> official warning levels.</li>
        <li><strong>Insufficient or stale data</strong> is shown as its own state. Missing data is never treated as low risk.</li>
        <li><strong>Past hours</strong> are model analysis, not rain-gauge readings; <strong>forecast hours</strong> can change.</li>
      </ul>
    </section>

    <section aria-labelledby="status">
      <h2 id="status">Data status</h2>
      @if (summary) {
        <p>Latest calculation: <strong>{{ fmt(summary.lastUpdated) }}</strong>. {{ summary.attribution }}.</p>
      } @else { <p class="muted">Loading…</p> }
    </section>
  `,
})
export class LandingComponent {
  summary: Summary | null = null;
  fmt = fmtUtc;
  constructor() {
    inject(ApiService).summary().subscribe({ next: (s) => (this.summary = s), error: () => undefined });
  }
}
