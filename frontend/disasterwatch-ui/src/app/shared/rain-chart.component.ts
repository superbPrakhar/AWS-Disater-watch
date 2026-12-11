import { Component, computed, input } from '@angular/core';
import { Series } from '../core/models';

/** Hourly rainfall bars: solid = past (model analysis), hatched = forecast. Missing hours are marked. */
@Component({
  selector: 'dw-rain-chart',
  template: `
    @if (geo(); as g) {
      <figure class="chart">
        <svg [attr.viewBox]="'0 0 ' + W + ' ' + H" role="img" [attr.aria-label]="g.summary" preserveAspectRatio="none">
          <defs>
            <pattern id="hatch" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <rect width="4" height="4" fill="#fff"/><rect width="2" height="4" fill="#5a3d9a"/>
            </pattern>
          </defs>
          <title>{{ g.summary }}</title>
          @for (t of g.ticks; track t.y) {
            <line [attr.x1]="L" [attr.x2]="W - 4" [attr.y1]="t.y" [attr.y2]="t.y" class="grid"/>
            <text [attr.x]="L - 4" [attr.y]="t.y + 3" text-anchor="end" class="axis">{{ t.v }}</text>
          }
          @for (b of g.bars; track b.i) {
            @if (b.v === null) {
              <text [attr.x]="b.x + b.w / 2" [attr.y]="T + g.ph - 2" text-anchor="middle" class="gap">×</text>
            } @else {
              <rect [attr.x]="b.x" [attr.y]="b.y" [attr.width]="b.w" [attr.height]="b.h"
                [attr.fill]="b.forecast ? 'url(#hatch)' : '#1d5fa8'" [attr.stroke]="b.forecast ? '#5a3d9a' : 'none'" stroke-width="0.5"/>
            }
          }
          <line [attr.x1]="g.nowX" [attr.x2]="g.nowX" [attr.y1]="T" [attr.y2]="T + g.ph" class="now"/>
          <text [attr.x]="g.nowX - 4" [attr.y]="T + 10" text-anchor="end" class="axis">◀ past (analysis)</text>
          <text [attr.x]="g.nowX + 4" [attr.y]="T + 10" class="axis">forecast ▶</text>
          <text [attr.x]="L" [attr.y]="H - 4" class="axis">−72 h</text>
          <text [attr.x]="W - 4" [attr.y]="H - 4" text-anchor="end" class="axis">+72 h</text>
        </svg>
        <figcaption>
          Hourly rainfall (mm per hour). Solid blue = past hours (model analysis, not gauge readings);
          purple hatched = forecast; × = hour with no usable data.
          Past 24 h: {{ g.past24 }} mm · Next 24 h forecast: {{ g.next24 }} mm.
        </figcaption>
      </figure>
    }
  `,
})
export class RainChartComponent {
  series = input<Series | undefined>();
  readonly W = 720;
  readonly H = 190;
  readonly L = 34;
  readonly T = 8;

  geo = computed(() => {
    const s = this.series();
    if (!s || !s.values?.length) return null;
    const n = s.values.length;
    const pw = this.W - this.L - 4;
    const ph = this.H - this.T - 18;
    const real = s.values.filter((v): v is number => v !== null);
    const max = Math.max(5, Math.ceil(Math.max(0, ...real) / 5) * 5);
    const bw = pw / n;
    const nowIdx = Math.round((new Date(s.observedUntil).getTime() - new Date(s.start).getTime()) / 3_600_000 / s.stepHours);
    const bars = s.values.map((v, i) => {
      const h = v === null ? 0 : (v / max) * ph;
      return { i, v, x: this.L + i * bw, w: Math.max(bw - 0.6, 0.5), h, y: this.T + ph - h, forecast: i > nowIdx };
    });
    const ticks = [0, 0.5, 1].map((f) => ({ v: Math.round(max * f), y: this.T + ph - f * ph }));
    const sum = (a: number, b: number) => +s.values.slice(Math.max(a, 0), b).reduce<number>((t, v) => t + (v ?? 0), 0).toFixed(1);
    const past24 = sum(nowIdx - 23, nowIdx + 1);
    const next24 = sum(nowIdx + 1, nowIdx + 25);
    return {
      bars, ticks, ph, past24, next24,
      nowX: this.L + (nowIdx + 1) * bw,
      summary: `Hourly rainfall chart. Past 24 hours ${past24} mm, next 24 hours forecast ${next24} mm.`,
    };
  });
}
