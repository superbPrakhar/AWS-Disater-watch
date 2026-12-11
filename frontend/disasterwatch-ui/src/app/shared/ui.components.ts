import { Component, Input, computed, input } from '@angular/core';
import { RiskLevel } from '../core/models';
import { levelMeta } from '../core/format';

/** Level badge: icon + text label + colour, so colour is never the only signal. */
@Component({
  selector: 'dw-badge',
  template: `<span class="badge" [style.--lvl]="meta().color" [attr.data-level]="level()">
    <span aria-hidden="true">{{ meta().icon }}</span> {{ meta().label }}
    @if (score() !== null && score() !== undefined) { <span class="score">{{ score() }}/100</span> }
  </span>`,
})
export class BadgeComponent {
  level = input<RiskLevel | string>('insufficient_data');
  score = input<number | null | undefined>(null);
  meta = computed(() => levelMeta(this.level()));
}

@Component({
  selector: 'dw-disclaimer',
  template: `<div class="disclaimer" role="note">
    <strong>Not an official warning.</strong>
    DisasterWatch is an educational prototype that estimates rainfall-related indicators from public data.
    It cannot tell you whether a disaster will or will not happen. For official alerts and instructions
    follow your local authorities (for example
    <a href="https://mausam.imd.gov.in/" target="_blank" rel="noopener noreferrer">IMD</a> and
    <a href="https://ndma.gov.in/" target="_blank" rel="noopener noreferrer">NDMA</a>).
  </div>`,
})
export class DisclaimerComponent {
  @Input() compact = false;
}
