# DisasterWatch

Serverless AWS platform that ingests public weather data, validates it, computes an
**explainable rainfall-related flood indicator**, shows it on a map/dashboard, and emails
subscribers when their chosen threshold is reached.

> **Not an official warning service.** DisasterWatch is an educational decision-support
> prototype. Indicators are estimates built from public data and documented prototype
> assumptions; they are not calibrated or validated for emergency use. Follow your local
> authorities for official alerts.

Scope of this MVP (per the project specification in [docs/original-specification.md](docs/original-specification.md)):
one hazard (rainfall-related flood), one provider ([Open-Meteo](https://open-meteo.com/)),
one pilot geography (8 representative points in Maharashtra, India), rule-based scoring, no ML.

## What is in the repo

| Path | Contents |
|---|---|
| `backend/` | Python 3.12 Lambdas (`functions/`), shared logic (`shared/`), pytest suite (`tests/`) |
| `infrastructure/template.yaml` | AWS SAM: S3, DynamoDB, SQS+DLQs, Lambda, HTTP API, Cognito, EventBridge Scheduler, CloudFront, alarms, dashboard, budget |
| `frontend/disasterwatch-ui/` | Angular 19 + Leaflet dashboard (accessible table alternative, sample mode) |
| `data/` | Pilot locations and the observation JSON schema |
| `scripts/` | `seed_locations.py`, `validate_data.py`, `generate_sample_data.py`, `deploy.ps1` / `deploy.sh` |
| `docs/` | Architecture, API, data dictionary, risk methodology, security, testing, deployment |

## Pipeline

```
EventBridge Scheduler -> ingest (raw JSON to S3, SQS msg) -> validate-normalize (curated + quarantine in S3)
  -> calculate-risk (DynamoDB indicator, DynamoDB Stream) -> evaluate-subscriptions -> SQS -> send-notification (SES)
Browser -> CloudFront -> S3 (Angular)      Browser -> HTTP API (Cognito JWT) -> Lambdas -> DynamoDB
```

## Run locally (no AWS account needed)

```powershell
# backend tests
cd backend
python -m pip install -r requirements-dev.txt
python -m pytest -q

# frontend in sample mode (synthetic, clearly-labelled data)
cd ..\frontend\disasterwatch-ui
npm ci
npm start          # http://localhost:4200
```

Sample mode is the default whenever `public/config.json` has no `apiBaseUrl`. It shows a permanent
"SAMPLE DATA" banner and keeps subscriptions in your browser only. Regenerate the sample files with
`python scripts/generate_sample_data.py frontend/disasterwatch-ui/public/sample`.

## Deploy

See [docs/deployment.md](docs/deployment.md). In short: install AWS CLI + SAM CLI, verify an SES sender,
then `./scripts/deploy.ps1 -SenderEmail you@example.com -AlarmEmail you@example.com`. Deployment creates
billable resources; set a budget first and read [docs/security.md](docs/security.md).

## Status

Implemented and unit-tested locally: ingestion adapter, validation/quarantine, risk engine, API handlers
(including ownership checks), notification de-duplication, frontend build. **Not yet run against real AWS
services** (no AWS account or SAM CLI was available when this was built): the template passes `cfn-lint`
but has not been deployed, and the live Open-Meteo call and SES delivery are untested.
