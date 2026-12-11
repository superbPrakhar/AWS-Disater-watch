import { RiskLevel } from './models';

/** Level presentation. Colour is never the only signal: every level has a text label and an icon. */
export const LEVEL_META: Record<RiskLevel, { label: string; icon: string; color: string }> = {
  lower_indicator: { label: 'Lower indicator', icon: '▽', color: '#2e7d32' },
  watch_indicator: { label: 'Watch indicator', icon: '◆', color: '#b58900' },
  elevated_indicator: { label: 'Elevated indicator', icon: '▲', color: '#d35400' },
  high_indicator: { label: 'High indicator', icon: '⬣', color: '#b3261e' },
  insufficient_data: { label: 'Insufficient or stale data', icon: '?', color: '#5f6368' },
};

export function levelMeta(level: RiskLevel | string | null | undefined) {
  return LEVEL_META[(level as RiskLevel) ?? 'insufficient_data'] ?? LEVEL_META.insufficient_data;
}

export function fmtUtc(iso: string | null | undefined): string {
  if (!iso) return 'not available';
  const d = new Date(iso);
  if (isNaN(d.getTime())) return 'not available';
  return d.toISOString().slice(0, 16).replace('T', ' ') + ' UTC';
}

export function fmtMm(v: number | null | undefined): string {
  return v === null || v === undefined ? 'n/a' : `${v} mm`;
}

export function humanizeInput(name: string): string {
  return name.replace(/_/g, ' ');
}

export const STATUS_TEXT: Record<string, string> = {
  validated: 'Validated',
  suspect: 'Suspect values present (used with caution)',
  missing: 'Incomplete: required inputs missing',
  stale: 'Stale: data older than the freshness window',
  invalid: 'Invalid',
};
