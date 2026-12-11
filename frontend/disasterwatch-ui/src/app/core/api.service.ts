import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, map, of } from 'rxjs';
import { ConfigService } from './config.service';
import {
  AdminHealth,
  HistoryPoint,
  NotificationRecord,
  RiskDetail,
  Subscription,
  Summary,
} from './models';

const SAMPLE_SUBS_KEY = 'dw.sampleSubs';

/**
 * In sample mode (no API configured) data comes from labelled synthetic JSON files and
 * subscriptions are kept in this browser only. Nothing is sent anywhere.
 */
@Injectable({ providedIn: 'root' })
export class ApiService {
  private http = inject(HttpClient);
  private cfg = inject(ConfigService);

  private get base(): string {
    return this.cfg.cfg.apiBaseUrl.replace(/\/$/, '');
  }
  private get sample(): boolean {
    return this.cfg.sampleMode;
  }

  summary(): Observable<Summary> {
    return this.http.get<Summary>(this.sample ? 'sample/summary.json' : `${this.base}/dashboard/summary`);
  }

  risk(id: string): Observable<RiskDetail> {
    const eid = encodeURIComponent(id);
    return this.http.get<RiskDetail>(this.sample ? `sample/risk/${eid}.json` : `${this.base}/locations/${eid}/risk`);
  }

  history(id: string): Observable<HistoryPoint[]> {
    const eid = encodeURIComponent(id);
    const url = this.sample ? `sample/history/${eid}.json` : `${this.base}/locations/${eid}/history?limit=48`;
    return this.http.get<{ items: HistoryPoint[] }>(url).pipe(map((r) => r.items));
  }

  // ---- subscriptions
  subscriptions(): Observable<Subscription[]> {
    if (this.sample) return of(this.readSampleSubs());
    return this.http.get<{ items: Subscription[] }>(`${this.base}/subscriptions`).pipe(map((r) => r.items));
  }

  createSubscription(body: { locationId: string; threshold: string }): Observable<Subscription> {
    if (this.sample) {
      const sub: Subscription = {
        subscriptionId: crypto.randomUUID(),
        locationId: body.locationId,
        hazardType: 'flood',
        threshold: body.threshold as Subscription['threshold'],
        channel: 'email',
        enabled: true,
        createdAt: new Date().toISOString(),
      };
      this.writeSampleSubs([...this.readSampleSubs(), sub]);
      return of(sub);
    }
    return this.http.post<Subscription>(`${this.base}/subscriptions`, { ...body, hazardType: 'flood', channel: 'email' });
  }

  updateSubscription(id: string, changes: Partial<Pick<Subscription, 'enabled' | 'threshold'>>): Observable<Subscription> {
    if (this.sample) {
      const subs = this.readSampleSubs().map((s) => (s.subscriptionId === id ? { ...s, ...changes } : s));
      this.writeSampleSubs(subs);
      return of(subs.find((s) => s.subscriptionId === id)!);
    }
    return this.http.patch<Subscription>(`${this.base}/subscriptions/${encodeURIComponent(id)}`, changes);
  }

  deleteSubscription(id: string): Observable<unknown> {
    if (this.sample) {
      this.writeSampleSubs(this.readSampleSubs().filter((s) => s.subscriptionId !== id));
      return of(null);
    }
    return this.http.delete(`${this.base}/subscriptions/${encodeURIComponent(id)}`);
  }

  notifications(nextToken?: string): Observable<{ items: NotificationRecord[]; nextToken: string | null }> {
    if (this.sample) return of({ items: [], nextToken: null });
    const q = nextToken ? `?nextToken=${encodeURIComponent(nextToken)}` : '';
    return this.http.get<{ items: NotificationRecord[]; nextToken: string | null }>(`${this.base}/notifications${q}`);
  }

  adminHealth(): Observable<AdminHealth> {
    return this.http.get<AdminHealth>(`${this.base}/admin/source-health`);
  }

  private readSampleSubs(): Subscription[] {
    try {
      return JSON.parse(localStorage.getItem(SAMPLE_SUBS_KEY) ?? '[]');
    } catch {
      return [];
    }
  }
  private writeSampleSubs(subs: Subscription[]): void {
    localStorage.setItem(SAMPLE_SUBS_KEY, JSON.stringify(subs));
  }
}
