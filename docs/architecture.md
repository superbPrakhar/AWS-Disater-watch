# Architecture

```mermaid
flowchart TD
    A[Open-Meteo API] --> B[EventBridge Scheduler]
    B --> C[ingest Lambda]
    C --> D[(S3 raw/)]
    C --> E[[SQS ProcessingQueue + DLQ]]
    E --> F[validate-normalize Lambda]
    F --> G[(S3 curated/ + quarantine/)]
    F --> H[[SQS RiskQueue + DLQ]]
    H --> I[calculate-risk Lambda]
    I --> J[(DynamoDB Indicators + Stream)]
    J --> K[evaluate-subscriptions Lambda]
    K --> L[[SQS NotificationQueue + DLQ]]
    L --> M[send-notification Lambda]
    M --> N[Amazon SES]
    U[Browser] --> CF[CloudFront] --> FE[(S3 Angular app)]
    U --> API[HTTP API + Cognito JWT authorizer]
    API --> GD[get-dashboard] & MS[manage-subscriptions] & AD[admin-source-health]
```

## Design decisions

- **Serverless-first, no VPC, no NAT**: nothing runs when idle, so a small pilot costs little.
- **Two queues in the processing chain** (not one): each stage can fail, retry (3 receives) and land in its
  own DLQ independently, with partial-batch failure reporting so one bad message does not replay a batch.
- **Idempotency by deterministic keys**: S3 keys derive from location + retrieval time, record IDs from
  provider/location/metric/hour, indicator sort key is the as-of hour, and notification IDs derive from
  subscription + level + UTC day. Re-delivered messages overwrite or are suppressed, never duplicate.
- **Raw vs curated vs quarantine** are separate S3 prefixes so any score can be traced back to the original
  payload (`sourceRefs` on each indicator holds the keys).
- **DynamoDB Streams** trigger subscription evaluation, so notifications follow actual indicator writes.
- **HTTP API + JWT authorizer** (not REST API): cheaper and sufficient. The browser sends the Cognito *ID* token
  because the backend needs the verified `email` and group claims.
- **Stale is computed at read time too**: an indicator older than `maxIndicatorAgeHours` is presented as
  `insufficient_data` even if the pipeline has stopped, so a dead pipeline cannot show an old "low" score.
- **Locations are read with a cached Scan**: acceptable for ~8 rows; switch to an S3 manifest or index before
  scaling the geography.

## Components

| Lambda | Trigger | Reads | Writes |
|---|---|---|---|
| `ingest_provider` | Scheduler | Locations | S3 raw, Processing SQS, Runs |
| `validate_normalize` | Processing SQS | S3 raw | S3 curated/quarantine, Risk SQS |
| `calculate_risk` | Risk SQS | S3 curated | Indicators |
| `evaluate_subscriptions` | Indicators stream | Subscriptions (GSI) | Notification SQS |
| `send_notification` | Notification SQS | Locations | Notifications, SES |
| `get_dashboard` | HTTP API (public) | Locations, Indicators | n/a |
| `manage_subscriptions` | HTTP API (JWT) | Subscriptions, Notifications | Subscriptions |
| `admin_source_health` | HTTP API (JWT, admin/analyst) | Runs, Indicators, SQS attrs | n/a |

## Not in the MVP

SageMaker/ML, Athena, polygon boundaries, SMS, multi-hazard. See the original specification, section 23.
