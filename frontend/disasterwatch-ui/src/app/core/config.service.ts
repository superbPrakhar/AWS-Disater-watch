import { Injectable } from '@angular/core';
import { AppConfig } from './models';

/** Runtime configuration (public/config.json) so one build works for any environment. */
@Injectable({ providedIn: 'root' })
export class ConfigService {
  cfg: AppConfig = { apiBaseUrl: '', cognitoDomain: '', clientId: '', userPoolId: '', sampleMode: true };

  async load(): Promise<void> {
    try {
      const res = await fetch('config.json', { cache: 'no-store' });
      if (res.ok) this.cfg = { ...this.cfg, ...(await res.json()) };
    } catch {
      /* keep defaults: sample mode */
    }
    // Without an API URL there is nothing live to show, so fall back to labelled sample data.
    if (!this.cfg.apiBaseUrl) this.cfg.sampleMode = true;
  }

  get sampleMode(): boolean {
    return this.cfg.sampleMode;
  }
}
