# Data dictionary and governance

## Source

| Item | Value |
|---|---|
| Provider | [Open-Meteo](https://open-meteo.com/) forecast API, `hourly=precipitation`, `past_days=3`, `forecast_days=3`, `timezone=UTC` |
| Licence / attribution | CC BY 4.0; the UI, API and every email carry "Weather data by Open-Meteo.com" |
| Granularity | Point query returning model-grid data, not a gauge reading or an administrative area |
| **Before relying on it** | Re-read Open-Meteo's current terms. The free API is for non-commercial use and has rate limits; a commercial or high-volume deployment needs their commercial plan or another provider. |

Past hours are model analysis; do not describe them as measured rainfall. Sample data (`public/sample/`) is
synthetic, carries `"sample": true`, and the UI shows a permanent banner.

## Normalised observation (schemaVersion 1.0; JSON Schema in `data/schemas/`)

| Field | Meaning |
|---|---|
| `recordId` | `open-meteo:<locationId>:rainfall:<observedAt>`; deterministic, used for dedupe |
| `provider`, `dataset`, `sourceReference`, `license` | Provenance |
| `locationId`, `hazardType` | Location slug (`^[a-z0-9][a-z0-9-]{0,63}$`) and `flood` |
| `observedAt`, `retrievedAt` | UTC ISO-8601; `observedAt` is the end of the hour the value covers |
| `value`, `unit` | Rainfall in mm (normalised); `originalValue`/`originalUnit` keep the source's |
| `dataKind` | `analysis` (≤ retrieval hour) or `forecast` |
| `quality`, `qualityReasons` | `validated`, `suspect`, `invalid`, `missing`, `stale` and why |
| `sourceTimezone`, `geographicResolution` | Source metadata |
| `schemaVersion`, `processingVersion` | Contract and code versions |

## Storage

| Where | What | Retention |
|---|---|---|
| `s3://<data bucket>/raw/provider=…/year=/month=/day=/` | Original provider payload + metadata | 90 days |
| `curated/hazard=flood/…/<location>-<time>.jsonl` | Validated and suspect observations | kept |
| `quarantine/hazard=flood/…` | Invalid or missing records with reasons | 90 days |
| DynamoDB `Locations` | `locationId` (PK), name, region, lat/lon | kept |
| DynamoDB `Indicators` | `locationId` (PK), `observedAt` (SK); score, level, indicators, `dataQuality`, `rulesetVersion`, `sourceRefs`, `series`; Streams on | kept (add TTL once a policy exists) |
| DynamoDB `Subscriptions` | `userId` (PK), `subscriptionId` (SK); GSI `byLocation`; holds the verified email needed to deliver | until user deletes |
| DynamoDB `Notifications` | `userId` (PK), `notificationId` (SK = `<UTC day>#<hash>`); status `pending/sent/failed` | kept (add TTL per policy) |
| DynamoDB `Runs` | `provider` (PK), `startedAt` (SK); ingestion outcomes | TTL 90 days |

Personal data held: Cognito account (email) and the email copied onto each subscription. It is never returned by
the API and never logged.
