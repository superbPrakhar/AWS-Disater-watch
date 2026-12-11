export type RiskLevel =
  | 'lower_indicator'
  | 'watch_indicator'
  | 'elevated_indicator'
  | 'high_indicator'
  | 'insufficient_data';

export interface AppConfig {
  apiBaseUrl: string;
  cognitoDomain: string;
  clientId: string;
  userPoolId: string;
  sampleMode: boolean;
}

export interface Location {
  locationId: string;
  name: string;
  region: string;
  latitude: number;
  longitude: number;
}

export interface DataQuality {
  status: string;
  latestObservationAt?: string | null;
  stale: boolean;
  missingInputs: string[];
  coverage?: Record<string, number>;
  suspectCount?: number;
  invalidCount?: number;
  missingCount?: number;
}

export interface OfficialLink {
  name: string;
  url: string;
}

export interface SummaryItem {
  location: Location;
  risk: {
    riskScore: number | null;
    riskLevel: RiskLevel;
    calculatedAt: string | null;
    dataQuality: DataQuality;
  };
}

export interface Summary {
  items: SummaryItem[];
  lastUpdated: string | null;
  insufficientMessage: string;
  attribution: string;
  disclaimer: string;
  officialLinks: OfficialLink[];
  sample?: boolean;
  sampleLabel?: string;
}

export interface Series {
  start: string;
  stepHours: number;
  observedUntil: string;
  unit: string;
  values: (number | null)[];
}

export interface RiskDetail {
  locationId: string;
  location: Location;
  riskScore: number | null;
  riskLevel: RiskLevel;
  calculatedAt: string;
  asOf?: string;
  dataQuality: DataQuality;
  indicators: {
    recentRainfall?: { accum24h: number | null; accum72h: number | null; peakHourly24h: number | null; unit: string; window: string };
    forecastRainfall?: { accum24h: number | null; accum48h: number | null; unit: string; window: string };
  };
  contributions: Record<string, { score: number; weight: number }>;
  methodology: { type: string; version: string; limitations: string[] };
  sources: { provider?: string; retrievedAt?: string; attribution?: string }[];
  attribution: string;
  disclaimer: string;
  officialLinks: OfficialLink[];
  message?: string;
  lastKnown?: { riskScore: number | null; riskLevel: RiskLevel; calculatedAt: string };
  series?: Series;
  sample?: boolean;
  sampleLabel?: string;
}

export interface HistoryPoint {
  asOf: string;
  riskScore: number | null;
  riskLevel: RiskLevel;
  status: string | null;
  recentAccum24h: number | null;
  forecastAccum24h: number | null;
  rulesetVersion: string;
}

export interface Subscription {
  subscriptionId: string;
  locationId: string;
  hazardType: string;
  threshold: Exclude<RiskLevel, 'lower_indicator' | 'insufficient_data'>;
  channel: string;
  enabled: boolean;
  createdAt: string;
}

export interface NotificationRecord {
  notificationId: string;
  locationId: string;
  riskLevel: RiskLevel;
  riskScore?: number;
  status: string;
  createdAt: string;
  sentAt?: string;
}

export interface AdminHealth {
  generatedAt: string;
  provider: string;
  lastSuccessfulRunAt: string | null;
  recentRuns: { startedAt: string; status: string; attempted: number; succeeded: number; failed: unknown[] }[];
  locations: { locationId: string; name: string; calculatedAt: string | null; ageMinutes: number | null; stale: boolean; status: string; invalidCount: number }[];
  queues: Record<string, Record<string, number>>;
  ruleset: { version: string; status: string };
}
