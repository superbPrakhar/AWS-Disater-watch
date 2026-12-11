# API specification

Base URL: the `ApiUrl` stack output (HTTP API, stage = environment). JSON only. CORS allows the CloudFront
origin and `http://localhost:4200`. Default throttle: 25 req/s, burst 50.

Auth: routes marked **JWT** need `Authorization: Bearer <Cognito ID token>`. User identity is always the verified
`sub` claim; a user id in a request is never trusted.

| Method | Route | Auth | Purpose |
|---|---|---|---|
| GET | `/health` | none | Liveness |
| GET | `/locations/search?q=&limit=` | none | Search locations (`q` ≤ 64 chars, `limit` 1-50) |
| GET | `/locations/{locationId}/risk` | none | Latest indicator + hourly series |
| GET | `/locations/{locationId}/history?limit=` | none | Indicator history, oldest first (`limit` 1-168) |
| GET | `/dashboard/summary` | none | All locations with latest indicator |
| GET | `/subscriptions` | JWT | Caller's subscriptions |
| POST | `/subscriptions` | JWT | Create `{locationId, threshold, [hazardType="flood"], [channel="email"], [enabled]}` |
| PATCH | `/subscriptions/{subscriptionId}` | JWT | Update `{threshold?, enabled?}` (pause = `enabled:false`) |
| DELETE | `/subscriptions/{subscriptionId}` | JWT | Delete (204) |
| GET | `/notifications?limit=&nextToken=` | JWT | Caller's notification history |
| GET | `/admin/source-health` | JWT + group `admin` or `analyst` | Provider/pipeline health |

`threshold` ∈ `watch_indicator`, `elevated_indicator`, `high_indicator`.

## Example: `GET /locations/{locationId}/risk`

```json
{
  "locationId": "in-mumbai",
  "location": {"locationId": "in-mumbai", "name": "Mumbai", "region": "Maharashtra", "latitude": 19.076, "longitude": 72.8777},
  "hazardType": "flood",
  "riskScore": 38,
  "riskLevel": "watch_indicator",
  "calculatedAt": "2026-12-12T06:20:00Z",
  "asOf": "2026-12-12T06:00:00Z",
  "dataQuality": {"status": "validated", "latestObservationAt": "2026-12-12T06:00:00Z", "stale": false, "missingInputs": [], "coverage": {"recent24h": 1.0, "recent72h": 1.0, "forecast24h": 1.0, "forecast48h": 1.0}},
  "indicators": {
    "recentRainfall": {"accum24h": 42.5, "accum72h": 60.1, "peakHourly24h": 8.2, "unit": "mm", "window": "72 h ending 2026-12-12T06:00:00Z (model analysis, not gauge readings)"},
    "forecastRainfall": {"accum24h": 18.0, "accum48h": 25.4, "unit": "mm", "window": "48 h starting 2026-12-12T06:00:00Z (forecast)"}
  },
  "contributions": {"recent": {"score": 41.2, "weight": 0.5}, "forecast": {"score": 28.4, "weight": 0.5}},
  "methodology": {"type": "configurable_weighted_rules", "version": "prototype-1.0", "limitations": ["Not an official warning", "Not validated for emergency decision-making", "Thresholds are prototype assumptions, not calibrated local standards"]},
  "sources": [{"provider": "open-meteo", "retrievedAt": "2026-12-12T06:10:00Z"}],
  "attribution": "Weather data by Open-Meteo.com (CC BY 4.0)",
  "series": {"start": "...", "stepHours": 1, "observedUntil": "2026-12-12T06:00:00Z", "unit": "mm", "values": [0.0, 0.2, null]}
}
```

(Illustrative values.) When data is insufficient or stale: `riskScore: null`, `riskLevel: "insufficient_data"`,
a `message`, and possibly `lastKnown`.

## Errors

```json
{"error": {"code": "DATA_UNAVAILABLE", "message": "Current data is not available for this location.", "requestId": "..."}}
```

| Status | Used for |
|---|---|
| 200 / 201 / 204 | Success / created / deleted |
| 400 | Invalid id, body, field or `nextToken`; oversized body (> 8 KB) |
| 401 | Missing/invalid token (API Gateway) or missing claims |
| 403 | Authenticated but not in the required group |
| 404 | Unknown location, or subscription absent **or owned by someone else** (same answer, no enumeration) |
| 409 | Duplicate subscription for the location, or limit of 10 reached |
| 429 | API Gateway throttling |
| 500 | Unexpected error: generic message, details only in logs |
