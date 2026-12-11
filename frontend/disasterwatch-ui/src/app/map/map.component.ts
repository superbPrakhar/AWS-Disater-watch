import { AfterViewInit, Component, ElementRef, EventEmitter, Input, OnChanges, OnDestroy, Output, ViewChild } from '@angular/core';
import * as L from 'leaflet';
import { levelMeta } from '../core/format';
import { SummaryItem } from '../core/models';

/**
 * Leaflet map of monitored locations. Markers carry colour AND a text tooltip; the dashboard
 * also renders the same data as an accessible table, which is the primary non-visual route.
 */
@Component({
  selector: 'dw-map',
  template: `<div #host class="map" role="region"
    aria-label="Map of monitored locations. The same information is available in the table below the map."></div>`,
})
export class MapComponent implements AfterViewInit, OnChanges, OnDestroy {
  @Input() items: SummaryItem[] = [];
  @Input() selectedId: string | null = null;
  @Output() picked = new EventEmitter<string>();
  @ViewChild('host', { static: true }) host!: ElementRef<HTMLDivElement>;

  private map?: L.Map;
  private layer = L.layerGroup();

  ngAfterViewInit(): void {
    this.map = L.map(this.host.nativeElement, { center: [18.0, 73.8], zoom: 6, keyboard: true });
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 12,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(this.map);
    this.layer.addTo(this.map);
    this.draw(true);
  }

  ngOnChanges(): void {
    if (this.map) this.draw(false);
  }

  private draw(fit: boolean): void {
    this.layer.clearLayers();
    const pts: L.LatLngExpression[] = [];
    for (const it of this.items) {
      const meta = levelMeta(it.risk.riskLevel);
      const selected = it.location.locationId === this.selectedId;
      const ll: L.LatLngExpression = [it.location.latitude, it.location.longitude];
      pts.push(ll);
      const m = L.circleMarker(ll, {
        radius: selected ? 14 : 10,
        color: selected ? '#111' : '#fff',
        weight: selected ? 3 : 2,
        fillColor: meta.color,
        fillOpacity: 0.9,
      });
      const score = it.risk.riskScore === null ? '' : ` (${it.risk.riskScore}/100)`;
      m.bindTooltip(`${it.location.name}: ${meta.icon} ${meta.label}${score}`);
      m.on('click', () => this.picked.emit(it.location.locationId));
      m.addTo(this.layer);
    }
    if (fit && pts.length) this.map!.fitBounds(L.latLngBounds(pts), { padding: [30, 30], maxZoom: 8 });
  }

  ngOnDestroy(): void {
    this.map?.remove();
  }
}
