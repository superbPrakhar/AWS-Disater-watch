# Risk indicator methodology (ruleset `prototype-1.0`)

**Status: prototype, unvalidated.** The numbers below are documented assumptions chosen to exercise the
system. They are not calibrated to any local standard and must not be presented as official warning levels.
The live definition is `backend/shared/config/ruleset.json`; the engine is `backend/shared/risk.py`.

## Inputs (hourly precipitation from Open-Meteo, converted to mm)

Open-Meteo's value at time *T* is the accumulation over the preceding hour. Hours up to the retrieval hour
(`as_of`) are **model analysis** (labelled "observed (model analysis)", not rain-gauge readings); later hours
are **forecast**.

| Group | Component | Window | Full-scale (= 100) | Weight in group |
|---|---|---|---|---|
| Recent (R) | accum_24h | last 24 h | 100 mm | 0.4 |
| Recent (R) | accum_72h | last 72 h | 200 mm | 0.4 |
| Recent (R) | peak_hourly_24h | max hour, last 24 h | 40 mm/h | 0.2 |
| Forecast (F) | accum_24h | next 24 h | 100 mm | 0.5 |
| Forecast (F) | accum_48h | next 48 h | 150 mm | 0.5 |

## Formula

`component = min(value / fullScale, 1) * 100`; `R`, `F` = weighted means of their components;
`S = 0.5·R + 0.5·F` (a geographic term `G` exists with weight 0, disabled until licensed, validated data is added),
rounded half-up to an integer 0-100.

| Score | Level label |
|---|---|
| 0-24 | Lower indicator |
| 25-49 | Watch indicator |
| 50-74 | Elevated indicator |
| 75-100 | High indicator |

## Missing-data policy (`insufficient_data`)

A score is produced **only** if every window has at least 90% hourly coverage (`minCoverage`) and the data is fresh.
Otherwise `riskScore` is absent and `riskLevel = insufficient_data`; it is never converted to zero/low.

| Condition | Result |
|---|---|
| A required window below 90% coverage | `insufficient_data`, status `missing`, input named in `missingInputs` |
| Newest usable observation older than 6 h, or calculation lagging the as-of hour by more than 4 h | status `stale` |
| Stored indicator older than 4 h when read | presented as `insufficient_data` / `stale`, previous value shown only as "last known" |
| Hourly value > 300 mm | `invalid`: quarantined, excluded |
| Hourly value > 100 mm | `suspect`: used, flagged |

## Changing the ruleset

Edit `ruleset.json`, bump `version`, run `pytest` (the loader rejects weights that do not sum to 1 or bands with
gaps). Each stored indicator records the `rulesetVersion` that produced it. Calibrating thresholds against local
historical events (time-aware splits, precision/recall, false-negative rate) is required before any claim of
predictive value; see specification section 11.3.
