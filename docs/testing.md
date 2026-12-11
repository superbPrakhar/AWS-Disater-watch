# Testing

```powershell
cd backend
python -m pip install -r requirements-dev.txt
python -m pytest -q          # 63 tests, no AWS account needed
```

| Area | File | Covers |
|---|---|---|
| Risk engine | `tests/test_risk.py` | weighted formula, band boundaries, clamping, coverage gaps, stale, pipeline lag, invalid/suspect handling, missing geographic input, ruleset validation, series |
| Ingest + validation | `tests/test_ingest_and_validation.py` | unit conversion, UTC parsing, analysis/forecast labelling, provenance fields, malformed payloads, quality states, coordinates, dedupe, retry/backoff and no retry on 4xx |
| Notifications + presentation | `tests/test_notify_and_presentation.py` | threshold logic (insufficient never alerts), matching, deterministic dedupe keys, email content, stale presentation |
| API handlers | `tests/test_api_handlers.py` | 401/403/404/409, malformed JSON/oversized body, ownership isolation, email never echoed, unknown fields, no internal error leakage, input validation |
| Pipeline | `tests/test_pipeline.py` | raw → curated/quarantine → indicator with in-memory S3/SQS; idempotent re-processing; unparsable payload; insufficient item has no score |

Other checks: `python scripts/validate_data.py` (ruleset + locations), `cfn-lint infrastructure/template.yaml`,
`npm run build -- --configuration production` in `frontend/disasterwatch-ui`.

## Not covered yet (do these after a first deploy)

- Integration tests against real S3/SQS/DynamoDB (e.g. moto or a dev stack), including DynamoDB Streams → SQS.
- A live Open-Meteo call and a real SES send (use a verified test recipient).
- Cognito flow end to end, invalid/expired JWTs against API Gateway, throttling (429).
- Frontend unit/e2e tests and an automated accessibility check (axe); keyboard and mobile review.
- Secret-scanning of git history; load/cost measurement.

## Demonstration fixtures

`python scripts/generate_sample_data.py <dir>` runs synthetic series through the real engine to produce every state
(all four bands, missing forecast, stale feed). Output is labelled sample data and must never be shown as live.
