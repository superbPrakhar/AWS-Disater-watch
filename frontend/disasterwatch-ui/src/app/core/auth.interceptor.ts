import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { from, switchMap } from 'rxjs';
import { AuthService } from './auth.service';
import { ConfigService } from './config.service';

/** Attach the ID token only to requests for our own API. */
export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const cfg = inject(ConfigService);
  const auth = inject(AuthService);
  const base = cfg.cfg.apiBaseUrl;
  if (cfg.sampleMode || !base || !req.url.startsWith(base)) return next(req);
  return from(auth.getIdToken()).pipe(
    switchMap((token) => next(token ? req.clone({ setHeaders: { Authorization: `Bearer ${token}` } }) : req)),
  );
};
