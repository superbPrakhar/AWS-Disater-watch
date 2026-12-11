# DisasterWatch

## AWS-Powered Disaster Risk Monitoring, Prediction & Early-Warning Platform

> **Project type:** Full-stack cloud application + geospatial
> analytics + machine learning\
> **Primary focus:** AWS architecture, serverless computing, data
> engineering, geospatial visualization, and responsible risk
> communication\
> **Suggested level:** Advanced undergraduate / portfolio project\
> **Suggested implementation timeline:** 4--6 weeks\
> **Deployment approach:** AWS serverless-first, with optional managed
> ML components

------------------------------------------------------------------------

## 1. Project Overview

DisasterWatch is a cloud-based platform that brings together
environmental observations, weather forecasts, geographic information,
and historical event data to help users understand potential disaster
risks in a selected area.

The platform ingests data from approved public data sources, validates
and standardizes it, calculates transparent risk indicators, and
presents the results on an interactive map and dashboard. Users can
subscribe to locations and receive notifications when monitored
indicators cross configured thresholds.

The first release should focus on **one clearly scoped hazard**, such as
rainfall-related flood risk. Additional hazards---heat, cyclone,
wildfire, or landslide---can be added after the core data pipeline is
reliable.

### Important scope and safety statement

DisasterWatch is an **educational decision-support and
situational-awareness project**, not an official emergency-warning
service. Its scores are estimates based on available data and
assumptions. It must never claim to guarantee that a disaster will or
will not occur, replace local authorities, or direct people to take
emergency action. The interface must show data timestamps, source
attribution, uncertainty, and links to official alerts. In a real
deployment, operational warnings must come from the relevant authorized
agencies.

------------------------------------------------------------------------

## 2. Problem Statement

Environmental and hazard information is often spread across multiple
sources and presented in formats that are difficult for non-specialists
to interpret. A user may need to check several websites to understand
recent rainfall, forecast conditions, historical incidents, and local
exposure.

DisasterWatch aims to provide a single, understandable view by:

1.  Collecting environmental data from configured sources.
2.  Converting source data into a consistent format.
3.  Associating observations with geographic areas.
4.  Calculating explainable risk indicators.
5.  Showing recent conditions and trends on a map.
6.  Allowing users to subscribe to locations and notification
    thresholds.
7.  Maintaining a record of data provenance and notification activity.

### Example user story

A resident selects a district on the map. DisasterWatch displays the
latest available rainfall observations, forecast rainfall, the time the
data was retrieved, and an illustrative risk category. If a configured
threshold is crossed, the system sends a notification that explains the
indicator and links to official local information.

------------------------------------------------------------------------

## 3. Goals and Non-Goals

### Goals

-   Build a secure, deployable AWS application.
-   Demonstrate event-driven and serverless architecture.
-   Ingest and process environmental data.
-   Store raw and processed datasets separately.
-   Display location-based information on an interactive map.
-   Produce understandable, traceable risk indicators.
-   Support user accounts, saved locations, and notification
    preferences.
-   Include monitoring, testing, cost controls, and documentation.

### Non-goals for the initial version

-   Replacing government or meteorological warnings.
-   Providing guaranteed predictions or evacuation instructions.
-   Performing high-resolution hydrodynamic flood simulation.
-   Claiming clinical, public-safety, or regulatory certification.
-   Automatically dispatching emergency services.
-   Treating missing data as evidence of low risk.

------------------------------------------------------------------------

## 4. Users and Roles

  -----------------------------------------------------------------------
  Role                                Capabilities
  ----------------------------------- -----------------------------------
  Visitor                             View public dashboard and available
                                      public data

  Registered user                     Save locations and configure
                                      notification preferences

  Analyst                             Review data quality, trends, and
                                      model evaluation

  Administrator                       Manage data sources, system
                                      configuration, and access

  System service                      Ingest, validate, process, and
                                      evaluate data
  -----------------------------------------------------------------------

Apply least-privilege access. Administrative capabilities must not be
available to ordinary users.

------------------------------------------------------------------------

## 5. Core Features

### 5.1 Environmental data ingestion

-   Retrieve data from configured public APIs or downloadable datasets.
-   Support scheduled ingestion and controlled manual refresh.
-   Record source, retrieval time, observation time, units, and license.
-   Retry temporary failures with bounded backoff.
-   Avoid duplicate records using stable source identifiers or
    deterministic keys.

### 5.2 Data validation and normalization

-   Validate required fields and numeric ranges.
-   Normalize timestamps to UTC while retaining source timezone
    metadata.
-   Convert units to a documented standard.
-   Detect missing, stale, duplicated, and implausible values.
-   Quarantine invalid records rather than silently dropping them.

### 5.3 Risk indicator engine

For the initial flood-oriented prototype, calculate indicators such as:

-   Recent accumulated rainfall over documented time windows.
-   Forecast rainfall over documented time windows.
-   Rainfall intensity, where source data supports it.
-   Data freshness and completeness.
-   Optional static geographic context, such as elevation or proximity
    to mapped waterways, only when licensed and validated.

Use a transparent, configurable ruleset before attempting machine
learning. A simple weighted score is easier to audit and explain than an
opaque model.

### 5.4 Interactive map and dashboard

-   Map locations or geographic grid cells.
-   Display the selected area's latest observations.
-   Show risk category, score, and contributing indicators.
-   Show data source and last-updated timestamp.
-   Distinguish observed data from forecast data.
-   Provide a table/list alternative for accessibility.
-   Show a clear "insufficient or stale data" state.

### 5.5 User subscriptions and notifications

-   Save monitored locations.
-   Configure notification preferences.
-   Send email notifications when configured indicator thresholds are
    crossed.
-   Deduplicate repeated alerts.
-   Include the reason for the notification, source timestamp,
    uncertainty, and official information links.
-   Allow users to pause or delete subscriptions.

### 5.6 Audit and operational monitoring

-   Record ingestion runs and failures.
-   Record ruleset version used for each score.
-   Record notification attempts and delivery status.
-   Track Lambda errors, duration, throttling, and queue depth.
-   Provide an administrative view of source freshness and pipeline
    health.

------------------------------------------------------------------------

## 6. Recommended Technology Stack

  -----------------------------------------------------------------------
  Layer                   Technology              Purpose
  ----------------------- ----------------------- -----------------------
  Frontend                Angular + TypeScript    Dashboard and user
                                                  interface

  UI styling              CSS / Angular Material  Responsive interface

  Maps                    Leaflet or MapLibre GL  Interactive geographic
                          JS                      visualization

  Backend API             Amazon API Gateway +    REST API and business
                          AWS Lambda              logic

  Runtime                 Python 3.x for          Data processing and
                          processing; Node.js     application services
                          optional for API        

  Authentication          Amazon Cognito          User sign-up, sign-in,
                                                  and token management

  Object storage          Amazon S3               Raw data, processed
                                                  exports, and static
                                                  frontend

  NoSQL database          Amazon DynamoDB         Users, subscriptions,
                                                  latest indicators, and
                                                  metadata

  Event scheduling        Amazon EventBridge      Periodic ingestion
                          Scheduler / rules       

  Messaging               Amazon SQS              Buffering and
                                                  decoupling processing
                                                  tasks

  Notifications           Amazon SNS or Amazon    Email or other
                          SES                     supported notifications

  Monitoring              Amazon CloudWatch       Logs, metrics, alarms,
                                                  dashboards

  Secrets                 AWS Secrets Manager or  API credentials and
                          Systems Manager         configuration
                          Parameter Store         

  Infrastructure as code  AWS SAM or AWS CDK      Repeatable deployment

  CI/CD                   GitHub Actions + AWS    Automated test and
                          deployment role         deployment

  Optional ML             Amazon SageMaker        Training and hosting a
                                                  validated model

  Optional geospatial     Amazon Athena with      Analysis over stored
  queries                 suitable geospatial     datasets
                          functions               
  -----------------------------------------------------------------------

**Cost-conscious recommendation:** Start with S3, Lambda, API Gateway,
DynamoDB, EventBridge, SQS, Cognito, and CloudWatch. Add SageMaker,
Athena, or other services only when the project has a real requirement
for them.

------------------------------------------------------------------------

## 7. High-Level AWS Architecture

``` mermaid
flowchart TD
    A[Public Environmental Data Sources] --> B[EventBridge Scheduler]
    B --> C[Ingestion Lambda]
    C --> D[S3 Raw Data Bucket]
    C --> E[SQS Processing Queue]
    E --> F[Validation and Processing Lambda]
    F --> G[S3 Curated Data Bucket]
    F --> H[DynamoDB Latest Indicators]
    F --> I[Risk Indicator Lambda]
    I --> H
    I --> J[SQS Notification Queue]
    J --> K[Notification Lambda]
    K --> L[Amazon SES or SNS]

    M[User Browser] --> N[CloudFront]
    N --> O[S3 Angular Frontend]
    M --> P[API Gateway]
    P --> Q[Cognito Authorizer]
    Q --> R[API Lambda]
    R --> H
    R --> S[DynamoDB Users and Subscriptions]

    T[CloudWatch Logs and Metrics] --- C
    T --- F
    T --- I
    T --- K
    T --- R
```

### Architecture explanation

1.  **EventBridge Scheduler** starts ingestion at a configured interval.
2.  **Ingestion Lambda** calls approved data providers and stores the
    original response in S3.
3.  The ingestion function sends a processing message to **SQS**.
4.  **Processing Lambda** validates, normalizes, and writes curated
    records to S3 and the latest-state table in DynamoDB.
5.  **Risk Indicator Lambda** applies a versioned, explainable ruleset.
6.  The latest indicator is stored in DynamoDB.
7.  If a user's configured condition is met, a notification event is
    sent through SQS.
8.  **Notification Lambda** sends a message using SES or SNS and records
    the attempt.
9.  The Angular frontend is hosted in S3 and delivered through
    CloudFront.
10. API Gateway routes authenticated requests to Lambda functions.
    Cognito provides user authentication.
11. CloudWatch collects logs, metrics, and alarms across the system.

------------------------------------------------------------------------

## 8. AWS Services in Detail

### 8.1 Amazon S3

Use separate prefixes or buckets for raw and curated data.

Suggested layout:

``` text
s3://disasterwatch-data-<environment>/
├── raw/
│   └── provider=<provider>/
│       └── year=YYYY/month=MM/day=DD/
├── curated/
│   └── hazard=flood/
│       └── year=YYYY/month=MM/day=DD/
├── exports/
├── reference/
└── model-artifacts/
```

Recommended controls:

-   Enable Block Public Access.
-   Enable server-side encryption.
-   Use lifecycle policies to expire temporary files.
-   Use versioning where recovery requirements justify it.
-   Restrict access with bucket policies and IAM roles.
-   Do not place user credentials or secrets in S3 objects.

### 8.2 AWS Lambda

Suggested functions:

  -----------------------------------------------------------------------
  Function                            Responsibility
  ----------------------------------- -----------------------------------
  `ingest-provider`                   Retrieve provider data and save raw
                                      payload

  `validate-normalize`                Validate and standardize data

  `calculate-risk`                    Calculate and persist risk
                                      indicators

  `get-dashboard`                     Return dashboard data

  `manage-subscriptions`              Create, update, and delete
                                      subscriptions

  `evaluate-subscriptions`            Find subscriptions matching new
                                      indicators

  `send-notification`                 Send and record notifications

  `admin-source-health`               Return source and pipeline health
  -----------------------------------------------------------------------

Keep each function focused. Use environment variables for non-secret
configuration and a secret store for credentials. Set timeouts and
memory based on measured workload. Make functions idempotent because
event-driven systems can deliver messages more than once.

### 8.3 Amazon API Gateway

Example routes:

  Method   Route                               Purpose
  -------- ----------------------------------- -----------------------------------
  GET      `/health`                           Basic service health
  GET      `/locations/search`                 Search supported locations
  GET      `/locations/{locationId}/risk`      Latest risk indicator
  GET      `/locations/{locationId}/history`   Historical observations
  GET      `/dashboard/summary`                Dashboard summary
  GET      `/subscriptions`                    List current user's subscriptions
  POST     `/subscriptions`                    Create a subscription
  PATCH    `/subscriptions/{subscriptionId}`   Update a subscription
  DELETE   `/subscriptions/{subscriptionId}`   Delete a subscription
  GET      `/notifications`                    List user's notification history

Require Cognito authorization for user-specific routes. Validate all
path parameters, query parameters, request bodies, and ownership checks
in the backend.

### 8.4 Amazon DynamoDB

Use on-demand capacity initially for a small prototype, then review
usage and cost.

Suggested tables:

**`DisasterWatchLocations`**

  Attribute           Description
  ------------------- --------------------------------------------
  `locationId` (PK)   Stable location identifier
  `name`              Display name
  `region`            State, district, or region
  `latitude`          Latitude
  `longitude`         Longitude
  `geometryRef`       Optional S3 reference to boundary geometry
  `updatedAt`         Metadata update timestamp

**`DisasterWatchIndicators`**

  Attribute           Description
  ------------------- -----------------------------------
  `locationId` (PK)   Location identifier
  `observedAt` (SK)   Observation or calculation time
  `hazardType`        Hazard category
  `riskScore`         Illustrative score, if calculable
  `riskLevel`         Category
  `indicators`        Component values
  `dataQuality`       Freshness/completeness status
  `rulesetVersion`    Ruleset used
  `sourceRefs`        References to source records

**`DisasterWatchSubscriptions`**

  Attribute               Description
  ----------------------- --------------------------------
  `userId` (PK)           Cognito subject identifier
  `subscriptionId` (SK)   Subscription identifier
  `locationId`            Monitored location
  `hazardType`            Selected hazard
  `threshold`             User-selected threshold
  `channel`               Supported notification channel
  `enabled`               Whether subscription is active
  `createdAt`             Creation timestamp

**`DisasterWatchNotifications`**

  Attribute               Description
  ----------------------- --------------------------------------
  `userId` (PK)           User identifier
  `notificationId` (SK)   Notification identifier
  `locationId`            Related location
  `indicatorId`           Related indicator
  `status`                Pending, sent, failed, or suppressed
  `dedupeKey`             Duplicate prevention key
  `createdAt`             Creation timestamp
  `sentAt`                Delivery attempt timestamp

Design indexes around actual query patterns. Avoid table scans in
frequently called API routes. Define TTL only for records that have a
clear retention policy.

### 8.5 Amazon Cognito

-   Create a User Pool for registration and sign-in.
-   Use hosted UI or an Angular-compatible authentication flow.
-   Configure callback and sign-out URLs for each environment.
-   Use authorization-code flow with PKCE for browser applications.
-   Validate JWTs in API Gateway or the backend.
-   Store the Cognito `sub` as the stable user identifier.
-   Never trust a `userId` supplied by the browser without matching it
    to the verified token.

### 8.6 Amazon SQS

Use queues to decouple ingestion, processing, and notification tasks.

Recommended configuration:

-   Configure a visibility timeout longer than the expected processing
    time.
-   Configure a dead-letter queue (DLQ).
-   Set a bounded receive count.
-   Make consumers idempotent.
-   Monitor approximate age of oldest message and DLQ message count.
-   Use batch processing where appropriate.

### 8.7 Amazon SES / SNS

Use SES for email notifications when the sender identity and account
configuration are ready. SNS can support other delivery patterns where
appropriate.

Notification content should be factual and cautious:

-   Identify the location and monitored indicator.
-   State the observation or forecast timestamp.
-   Explain why the user's configured threshold was met.
-   State that the indicator is not an official warning.
-   Link to official local sources.
-   Avoid unsupported instructions or alarming certainty.

### 8.8 Amazon CloudWatch

Create logs and metrics for:

-   Ingestion success and failure.
-   Data freshness by provider.
-   Invalid record count.
-   Processing duration.
-   Lambda errors, throttles, and duration.
-   SQS queue depth and message age.
-   DLQ message count.
-   Notification success and failure.
-   API Gateway 4xx and 5xx responses.

Create alarms for sustained failures, growing queue backlogs, stale
data, and unexpected cost or usage patterns.

------------------------------------------------------------------------

## 9. Data Sources and Data Governance

Use data providers with clear terms, attribution requirements, and
permitted usage. Check current API documentation, rate limits,
licensing, geographic coverage, and whether commercial use is allowed
before integration.

Potential source categories:

  -----------------------------------------------------------------------
  Data category           Example source type     Usage
  ----------------------- ----------------------- -----------------------
  Weather observations    National or regional    Recent conditions
                          meteorological provider 

  Weather forecasts       Authorized forecast API Forecast context

  Historical rainfall     Open government or      Baseline analysis
                          research dataset        

  Geographic boundaries   Official administrative Map regions
                          boundary dataset        

  Elevation               Licensed digital        Optional terrain
                          elevation dataset       context

  Historical incidents    Official disaster       Historical evaluation
                          records                 
  -----------------------------------------------------------------------

Possible providers to investigate include national meteorological
agencies, open government data portals, and reputable global datasets.
For an India-focused project, investigate relevant official Government
of India and state sources. Confirm the current API and licensing terms
directly with each provider.

### Data provenance requirements

For every ingested record, retain:

-   Provider name and dataset identifier.
-   Source URL or endpoint identifier, where permitted.
-   Retrieval timestamp.
-   Source observation timestamp.
-   Original units and normalized units.
-   Geographic resolution.
-   License or attribution reference.
-   Validation status.
-   Processing version.

Never present synthetic demonstration data as live observations. Clearly
label generated sample data in development and screenshots.

------------------------------------------------------------------------

## 10. Data Model and Standard Format

Normalize provider responses into a common internal structure.

Example observation:

``` json
{
  "recordId": "provider-record-unique-id",
  "provider": "configured-provider",
  "dataset": "rainfall-observation",
  "locationId": "sample-location-001",
  "hazardType": "flood",
  "observedAt": "2026-12-12T00:00:00Z",
  "retrievedAt": "2026-12-12T00:10:00Z",
  "metric": "rainfall",
  "value": 42.5,
  "unit": "mm",
  "quality": "validated",
  "sourceReference": "provider-reference",
  "schemaVersion": "1.0"
}
```

The values above are illustrative, not a live observation.

### Data quality states

-   `validated`: passed configured validation checks.
-   `suspect`: plausible but requires caution.
-   `invalid`: failed validation and quarantined.
-   `missing`: expected data was not available.
-   `stale`: older than the configured freshness window.

Missing, invalid, or stale information must not be converted into a
low-risk score.

------------------------------------------------------------------------

## 11. Risk Indicator Methodology

### 11.1 Start with explainable rules

The first release should use a transparent indicator system. For
example, rainfall-related risk can consider:

-   Accumulated observed rainfall over selected windows.
-   Forecast accumulated rainfall over selected windows.
-   Rainfall intensity where reliable data is available.
-   Data freshness and completeness.
-   Optional validated geographic context.

Thresholds must be selected from appropriate local standards, validated
datasets, or clearly documented prototype assumptions. Do not copy
generic thresholds and present them as universally valid.

### 11.2 Example scoring framework

A prototype may calculate a normalized score from 0 to 100 using a
configurable weighted combination:

\[ S = w_1R + w_2F + w_3G \]

Where:

-   \(R\) is a normalized recent-observation indicator.
-   \(F\) is a normalized forecast indicator.
-   \(G\) is an optional validated geographic-context indicator.
-   (w_1, w_2, w_3) are documented weights whose sum is 1.

This is an illustrative design, not a scientifically validated disaster
model. If an input is unavailable, do not silently assign it zero.
Either calculate a clearly marked partial score using an approved
missing-data policy or return `insufficient_data`.

Example display categories for a prototype:

  ------------------------------------------------------------------------
                         Score Example label         Display behavior
  ---------------------------- --------------------- ---------------------
                         0--24 Lower indicator       Show contributing
                                                     data and timestamp

                        25--49 Watch indicator       Explain which inputs
                                                     increased the score

                        50--74 Elevated indicator    Emphasize uncertainty
                                                     and source links

                       75--100 High indicator        Prominently show that
                                                     this is not an
                                                     official warning
  ------------------------------------------------------------------------

These categories are arbitrary demonstration bands until calibrated and
validated for a defined geography and hazard. Do not label them as
official warning levels.

### 11.3 Model development: optional phase

Only add machine learning after collecting a suitable historical dataset
with reliable labels.

Potential models:

-   Logistic regression for a baseline classifier.
-   Random forest for a non-linear baseline.
-   Gradient boosting for structured data.
-   Time-series models for forecasting, if the dataset supports it.

Evaluation should use time-aware splits to avoid leakage. Report
precision, recall, F1, calibration, false-positive rate, false-negative
rate, and performance across regions and seasons. For a safety-relevant
use case, false negatives and uncertainty require particular attention.

Do not deploy a model solely because it has high accuracy on a random
train/test split. Compare against simple baselines and document
limitations.

------------------------------------------------------------------------

## 12. Frontend Application Design

Suggested pages:

### 12.1 Landing page

-   Project purpose and limitations.
-   Data source and last-updated summary.
-   Link to the dashboard.
-   Prominent statement that this is not an official warning service.

### 12.2 Dashboard

-   Interactive map.
-   Location search.
-   Selected location summary.
-   Latest observations and forecasts.
-   Risk indicator and contributing factors.
-   Data freshness and quality status.
-   Historical trend chart.
-   Official information links.

### 12.3 Location details

-   Location metadata.
-   Observation history.
-   Forecast context.
-   Indicator history.
-   Source attribution.
-   Ruleset version and calculation timestamp.

### 12.4 User account

-   Sign-in and sign-out.
-   Saved locations.
-   Notification subscriptions.
-   Notification history.
-   Privacy and account settings.

### 12.5 Admin / analyst view

-   Provider status.
-   Latest successful ingestion.
-   Failed ingestion runs.
-   Invalid and quarantined records.
-   Queue and processing health.
-   Ruleset configuration and version history.

### Accessibility requirements

-   Do not rely on color alone to communicate risk.
-   Use text labels and icons alongside map colors.
-   Provide keyboard-accessible controls.
-   Include a table alternative to the map.
-   Use sufficient contrast and meaningful chart labels.
-   Communicate uncertainty and stale data in text.

------------------------------------------------------------------------

## 13. Backend API Contract

Example response for `GET /locations/{locationId}/risk`:

``` json
{
  "locationId": "sample-location-001",
  "hazardType": "flood",
  "riskScore": 38,
  "riskLevel": "watch_indicator",
  "calculatedAt": "2026-12-12T00:15:00Z",
  "dataQuality": {
    "status": "validated",
    "latestObservationAt": "2026-12-12T00:00:00Z",
    "stale": false,
    "missingInputs": []
  },
  "indicators": {
    "recentRainfall": {
      "value": 42.5,
      "unit": "mm",
      "window": "provider-defined-window"
    },
    "forecastRainfall": {
      "value": 18.0,
      "unit": "mm",
      "window": "provider-defined-window"
    }
  },
  "methodology": {
    "type": "configurable_weighted_rules",
    "version": "prototype-1.0",
    "limitations": [
      "Not an official warning",
      "Not validated for emergency decision-making"
    ]
  },
  "sources": [
    {
      "provider": "configured-provider",
      "retrievedAt": "2026-12-12T00:10:00Z"
    }
  ]
}
```

The values are mock examples. Production responses must be populated
from actual validated records.

### Error response format

``` json
{
  "error": {
    "code": "DATA_UNAVAILABLE",
    "message": "Current data is not available for this location.",
    "requestId": "example-request-id"
  }
}
```

Use consistent HTTP status codes:

-   `200`: successful request.
-   `201`: resource created.
-   `400`: invalid request.
-   `401`: unauthenticated.
-   `403`: unauthorized.
-   `404`: resource not found.
-   `409`: conflicting state.
-   `429`: rate limit exceeded.
-   `500`: unexpected server error.
-   `503`: dependency unavailable.

Do not expose stack traces, secrets, provider credentials, or internal
infrastructure details in API errors.

------------------------------------------------------------------------

## 14. Suggested Repository Structure

``` text
disasterwatch/
├── README.md
├── LICENSE
├── .gitignore
├── .env.example
├── docs/
│   ├── architecture.md
│   ├── api-specification.md
│   ├── data-dictionary.md
│   ├── risk-methodology.md
│   ├── security.md
│   ├── testing.md
│   └── deployment.md
├── frontend/
│   └── disasterwatch-ui/
│       ├── angular.json
│       ├── package.json
│       └── src/
│           ├── app/
│           │   ├── core/
│           │   ├── auth/
│           │   ├── dashboard/
│           │   ├── map/
│           │   ├── locations/
│           │   ├── subscriptions/
│           │   ├── notifications/
│           │   └── admin/
│           └── environments/
├── backend/
│   ├── functions/
│   │   ├── ingest_provider/
│   │   ├── validate_normalize/
│   │   ├── calculate_risk/
│   │   ├── get_dashboard/
│   │   ├── manage_subscriptions/
│   │   ├── evaluate_subscriptions/
│   │   └── send_notification/
│   ├── shared/
│   │   ├── config/
│   │   ├── models/
│   │   ├── providers/
│   │   ├── repositories/
│   │   └── utils/
│   └── tests/
├── infrastructure/
│   ├── template.yaml
│   ├── samconfig.toml.example
│   └── policies/
├── data/
│   ├── sample/
│   └── schemas/
├── ml/
│   ├── notebooks/
│   ├── training/
│   ├── evaluation/
│   └── model_card.md
└── scripts/
    ├── seed_sample_data.py
    ├── validate_data.py
    └── deploy.sh
```

Do not commit real `.env` files, AWS credentials, Cognito client
secrets, provider API keys, or private user data.

------------------------------------------------------------------------

## 15. Step-by-Step Implementation Roadmap

### Phase 1 --- Requirements and setup

1.  Select one initial hazard and a limited pilot geography.
2.  Identify at least one reliable data provider.
3.  Read the provider's API documentation, usage limits, and license.
4.  Define the normalized observation schema.
5.  Create a GitHub repository.
6.  Install the AWS CLI, AWS SAM CLI, Python, Node.js, and Angular CLI.
7.  Configure an AWS account with MFA and a budget alert.
8.  Create separate development and production configuration.

**Deliverable:** Requirements document, data dictionary, repository, and
initial architecture.

### Phase 2 --- Data ingestion

1.  Implement a provider adapter.
2.  Retrieve a small sample response.
3.  Validate the response structure.
4.  Save the raw response to S3.
5.  Add retrieval timestamps and provider metadata.
6.  Send a processing message to SQS.
7.  Configure retries and a dead-letter queue.
8.  Test duplicate delivery and provider failure.

**Deliverable:** A working ingestion pipeline with traceable raw data.

### Phase 3 --- Processing and storage

1.  Build the normalization function.
2.  Convert units and timestamps.
3.  Validate geographic and numeric fields.
4.  Quarantine invalid records.
5.  Store curated data in S3.
6.  Write latest-state records to DynamoDB.
7.  Add idempotency keys.
8.  Test missing, stale, and duplicate data.

**Deliverable:** Reliable normalized records and latest-state storage.

### Phase 4 --- Risk indicators

1.  Define the initial indicator methodology.
2.  Document thresholds and assumptions.
3.  Implement a versioned configuration.
4.  Calculate scores only when required inputs are available.
5.  Return `insufficient_data` when appropriate.
6.  Store contributing values and ruleset version.
7.  Test boundary conditions and missing-data behavior.

**Deliverable:** Explainable risk indicator API.

### Phase 5 --- Backend API and authentication

1.  Create API Gateway routes.
2.  Implement Lambda handlers.
3.  Configure Cognito.
4.  Protect user-specific routes.
5.  Validate ownership of subscriptions.
6.  Add pagination and input validation.
7.  Add consistent error responses.
8.  Test unauthorized and malformed requests.

**Deliverable:** Authenticated backend APIs.

### Phase 6 --- Frontend

1.  Create the Angular application.
2.  Build landing and dashboard pages.
3.  Add location search.
4.  Integrate Leaflet or MapLibre.
5.  Connect the risk and history APIs.
6.  Add charts and data-quality labels.
7.  Add login and account pages.
8.  Build subscription and notification pages.
9.  Test mobile layout and accessibility.

**Deliverable:** Usable web application.

### Phase 7 --- Notifications

1.  Create subscription APIs.
2.  Store user preferences.
3.  Evaluate new indicators against subscriptions.
4.  Generate deterministic deduplication keys.
5.  Send notification messages to SQS.
6.  Deliver through SES or SNS.
7.  Record success, failure, and suppression.
8.  Add unsubscribe and pause controls.

**Deliverable:** Controlled notification workflow.

### Phase 8 --- Deployment and operations

1.  Deploy infrastructure using SAM or CDK.
2.  Deploy the frontend to S3.
3.  Configure CloudFront.
4.  Configure HTTPS and domain settings if available.
5.  Configure CloudWatch dashboards and alarms.
6.  Run security and functional tests.
7.  Configure a budget alert and review actual billing.
8.  Document rollback and recovery procedures.

**Deliverable:** Deployed, monitored project with reproducible
infrastructure.

------------------------------------------------------------------------

## 16. Local Development Setup

### Prerequisites

-   AWS account.
-   AWS CLI.
-   AWS SAM CLI or AWS CDK.
-   Python 3.x.
-   Node.js LTS and npm.
-   Angular CLI.
-   Git.
-   A code editor such as Visual Studio Code.

### Clone the repository

``` bash
git clone https://github.com/<your-username>/disasterwatch.git
cd disasterwatch
```

### Frontend setup

``` bash
cd frontend/disasterwatch-ui
npm install
ng serve
```

Open the local Angular development URL printed by the CLI.

### Backend setup

Create a Python virtual environment:

``` bash
cd backend
python3 -m venv .venv
```

Activate it:

``` bash
# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install dependencies from the backend requirements file once created:

``` bash
pip install -r requirements.txt
```

Run unit tests:

``` bash
pytest
```

Use local sample data for development. Do not require production
credentials to run basic unit tests.

------------------------------------------------------------------------

## 17. Infrastructure as Code

Use AWS SAM or AWS CDK so infrastructure can be recreated consistently.

A SAM template should define:

-   S3 data bucket.
-   DynamoDB tables.
-   SQS processing queue and DLQ.
-   Lambda functions and execution roles.
-   API Gateway.
-   Cognito resources or references to managed Cognito resources.
-   EventBridge schedule.
-   CloudWatch log groups and alarms.
-   Notification resources where configured.

Example SAM build and deployment workflow:

``` bash
sam validate
sam build
sam deploy --guided
```

Review the generated change set and permissions before deployment. Do
not use broad administrator permissions as the permanent application
execution role.

------------------------------------------------------------------------

## 18. Security Requirements

### Identity and access

-   Enable MFA on the AWS root account.
-   Do not create root access keys.
-   Use IAM roles and temporary credentials.
-   Apply least privilege to each Lambda function.
-   Separate development and production resources.
-   Restrict administrative API routes.

### Data protection

-   Enable encryption at rest for S3 and DynamoDB.
-   Require HTTPS for API and website traffic.
-   Avoid storing unnecessary personal information.
-   Define retention and deletion policies.
-   Do not log authentication tokens, secrets, or sensitive user data.

### Application security

-   Validate and sanitize all inputs.
-   Apply API throttling and sensible quotas.
-   Configure CORS for known frontend origins only.
-   Verify Cognito tokens.
-   Check resource ownership on every user-specific operation.
-   Use dependency scanning and keep packages updated.
-   Protect CI/CD credentials with short-lived role assumption where
    possible.

### Operational safety

-   Display data timestamps and provenance.
-   Make uncertainty visible.
-   Treat missing and stale data explicitly.
-   Keep a record of ruleset versions.
-   Clearly distinguish official alerts from project-generated
    indicators.
-   Provide a visible disclaimer on dashboard and notification messages.

------------------------------------------------------------------------

## 19. Testing Strategy

### Unit tests

Test:

-   Unit conversions.
-   Timestamp parsing.
-   Schema validation.
-   Duplicate detection.
-   Risk calculation.
-   Missing-data handling.
-   Threshold boundaries.
-   Notification deduplication.

### Integration tests

Test:

-   Provider adapter to S3.
-   S3/SQS event flow.
-   SQS to processing Lambda.
-   Processing Lambda to DynamoDB.
-   API Gateway to Lambda.
-   Cognito authorization.
-   Notification delivery using a test destination.

### Frontend tests

Test:

-   Login and logout.
-   Location search.
-   Dashboard rendering.
-   Loading, empty, error, and stale-data states.
-   Subscription creation and deletion.
-   Keyboard navigation and responsive layout.

### Security tests

Test:

-   Unauthenticated access to protected routes.
-   Cross-user access attempts.
-   Invalid JWTs.
-   Malformed request bodies.
-   Excessive request rates.
-   Secret leakage in logs and repository history.

### Example test cases

  -----------------------------------------------------------------------
  Test                    Input                   Expected result
  ----------------------- ----------------------- -----------------------
  Valid observation       Correct schema and      Accepted
                          units                   

  Missing rainfall        Required metric absent  Marked incomplete

  Duplicate event         Same idempotency key    No duplicate write

  Stale provider data     Timestamp beyond        Marked stale
                          configured freshness    

  Invalid coordinates     Out-of-range latitude   Quarantined

  Unauthenticated         No valid token          401
  subscription request                            

  User accesses another   Ownership mismatch      403 or safe 404
  user's subscription                             

  Repeated notification   Same dedupe key         Duplicate suppressed
  event                                           
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 20. Monitoring and Reliability

Create a CloudWatch dashboard containing:

-   Ingestion runs and success rate.
-   Last successful retrieval per provider.
-   Number of invalid records.
-   SQS queue depth.
-   DLQ message count.
-   Lambda error count and duration.
-   API request count and error rate.
-   Notification attempts and failures.

Suggested operational alarms:

  -----------------------------------------------------------------------
  Signal                              Example alarm condition
  ----------------------------------- -----------------------------------
  Ingestion failures                  Repeated failures over a defined
                                      period

  Stale source                        No successful refresh within
                                      configured freshness window

  DLQ depth                           One or more messages, depending on
                                      expected workload

  API errors                          5xx rate above a defined threshold

  Lambda errors                       Sustained increase in errors

  Queue backlog                       Oldest message exceeds processing
                                      objective
  -----------------------------------------------------------------------

Set thresholds based on actual workload and provider refresh schedules.
Avoid alerting on a single transient failure unless the system's
requirements justify it.

------------------------------------------------------------------------

## 21. Cost Management

AWS pricing varies by region, usage, data transfer, retention, and
service configuration. This project does not have a guaranteed fixed
monthly cost.

Cost-conscious practices:

1.  Use a small pilot geography and limited ingestion frequency.
2.  Prefer Lambda for intermittent workloads.
3.  Use DynamoDB on-demand capacity for early low-volume development.
4.  Set S3 lifecycle rules.
5.  Avoid unnecessary NAT Gateways and always-on compute.
6.  Set CloudWatch log retention.
7.  Configure AWS Budgets and billing alerts.
8.  Delete unused test resources.
9.  Review data transfer and CloudFront usage.
10. Check current AWS pricing before enabling paid services.

**Important:** AWS Free Tier eligibility and allowances change. Some
services, data transfer, email, public IPv4, and optional ML resources
may incur charges. A budget alert is not a hard spending cap. Check the
AWS Billing console frequently during development.

------------------------------------------------------------------------

## 22. Deployment Checklist

### Before deployment

-   [ ] Provider terms and data license reviewed.
-   [ ] No real secrets committed to Git.
-   [ ] AWS root MFA enabled.
-   [ ] IAM roles use least privilege.
-   [ ] S3 Block Public Access enabled.
-   [ ] DynamoDB access policies reviewed.
-   [ ] Cognito callback URLs configured.
-   [ ] API authorization tested.
-   [ ] CORS restricted to expected origins.
-   [ ] CloudWatch log retention configured.
-   [ ] AWS Budget alert configured.
-   [ ] Risk methodology and limitations documented.

### After deployment

-   [ ] Frontend loads over HTTPS.
-   [ ] API health endpoint works.
-   [ ] Login and logout work.
-   [ ] Data ingestion succeeds.
-   [ ] Source timestamps are visible.
-   [ ] Invalid data is handled safely.
-   [ ] Stale data is visibly marked.
-   [ ] Subscriptions are user-isolated.
-   [ ] Notifications are deduplicated.
-   [ ] CloudWatch alarms are active.
-   [ ] No sample data is presented as live data.

------------------------------------------------------------------------

## 23. Future Enhancements

Once the first release is stable, consider:

-   Adding a second hazard type.
-   Adding more verified regional data sources.
-   Supporting polygon-based administrative regions.
-   Adding geospatial aggregation.
-   Building historical seasonal comparisons.
-   Adding a model evaluation pipeline.
-   Using SageMaker for a carefully validated forecasting model.
-   Adding multilingual interface support.
-   Adding SMS notifications where lawful and appropriately configured.
-   Adding offline-friendly dashboard caching.
-   Building an analyst portal for data-quality review.
-   Supporting exportable reports with data provenance.

Each enhancement should have a defined data source, validation approach,
user benefit, and cost estimate.

------------------------------------------------------------------------

## 24. Suggested Project Timeline

  -----------------------------------------------------------------------
  Week                    Work                    Deliverable
  ----------------------- ----------------------- -----------------------
  1                       Scope, source research, Requirements and
                          AWS setup, schema       architecture

  2                       Ingestion, S3, SQS,     Working data pipeline
                          validation              

  3                       DynamoDB, risk rules,   Backend MVP
                          API Gateway             

  4                       Angular dashboard, map, User-facing dashboard
                          charts                  

  5                       Cognito, subscriptions, Authenticated
                          notifications           application

  6                       Testing, security,      Final deployed project
                          monitoring, deployment  
  -----------------------------------------------------------------------

If time is limited, prioritize one hazard, one geography, one provider,
a reliable pipeline, and a transparent dashboard. Do not add ML before
the data pipeline and evaluation dataset are dependable.

------------------------------------------------------------------------

## 25. Demonstration Plan

A strong project demonstration can follow this sequence:

1.  Open the DisasterWatch landing page and explain the use case.
2.  Open the dashboard and select a pilot location.
3.  Show the latest observation and forecast with timestamps.
4.  Open the indicator details and explain the contributing inputs.
5.  Demonstrate the stale-data or insufficient-data state using a
    controlled test fixture.
6.  Sign in and create a location subscription.
7.  Use a test event to demonstrate notification deduplication.
8.  Show the S3 raw and curated data layout.
9.  Show the SQS queue and Lambda processing logs.
10. Show the DynamoDB records and CloudWatch dashboard.
11. Explain security controls, cost controls, limitations, and future
    work.

Use mock data for demonstrations when necessary, and label it clearly.

------------------------------------------------------------------------

## 26. Resume Description

**DisasterWatch -- AWS-Powered Disaster Risk Monitoring Platform**\
*Technologies: AWS Lambda, API Gateway, S3, DynamoDB, SQS, EventBridge,
Cognito, CloudWatch, Angular, Python*

-   Developed a serverless, cloud-based environmental monitoring
    platform using AWS services to ingest, validate, and process
    location-based weather data.
-   Built an event-driven data pipeline using EventBridge, Lambda, S3,
    and SQS, with retry handling and dead-letter queues.
-   Implemented explainable, versioned risk indicators and exposed
    location-based insights through authenticated API Gateway endpoints.
-   Developed an Angular dashboard with interactive geospatial
    visualization, historical trends, data freshness indicators, and
    configurable notifications.
-   Applied AWS security practices including IAM least privilege,
    Cognito authentication, encryption, monitoring, and budget controls.

Only include features that have actually been implemented and tested.
Add measured outcomes only after collecting real results.

------------------------------------------------------------------------

## 27. Interview Questions to Prepare

### Architecture

1.  Why did you choose serverless architecture?
2.  What is the difference between S3 and DynamoDB?
3.  Why use SQS between Lambda functions?
4.  What happens if a Lambda function fails?
5.  What is a dead-letter queue?
6.  How does EventBridge scheduling work?
7.  How does CloudFront improve frontend delivery?
8.  How do API Gateway and Lambda work together?

### Security

9.  How does Cognito authentication work?
10. How do you protect APIs?
11. What is IAM least privilege?
12. How do you protect secrets?
13. How do you prevent one user from accessing another user's
    subscriptions?
14. How is data encrypted at rest and in transit?

### Data and analytics

15. How do you normalize data from different providers?
16. How do you handle missing or stale observations?
17. Why should raw and curated data be stored separately?
18. How do you prevent duplicate processing?
19. How did you choose and validate the risk indicator methodology?
20. How would you evaluate a future ML model without data leakage?

### Reliability and cost

21. How do you monitor the system?
22. What is Lambda idempotency?
23. How do you handle API rate limits?
24. How do you control AWS costs?
25. What would you change if the platform had to support millions of
    users?

------------------------------------------------------------------------

## 28. Project Completion Criteria

The MVP can be considered complete when:

-   [ ] At least one approved provider is integrated.
-   [ ] Raw data is stored with provenance.
-   [ ] Data is validated and normalized.
-   [ ] Processed records are stored in AWS.
-   [ ] Risk indicators are explainable and versioned.
-   [ ] Missing and stale data are handled safely.
-   [ ] The dashboard displays location-based information.
-   [ ] Cognito protects user-specific functionality.
-   [ ] Users can manage subscriptions.
-   [ ] Test notifications are deduplicated.
-   [ ] CloudWatch monitoring is configured.
-   [ ] Security and cost controls are documented.
-   [ ] The application is deployed and demonstrated.
-   [ ] The limitations and non-official status are visible.

------------------------------------------------------------------------

## 29. Final Project Positioning

DisasterWatch should be presented as a **cloud-native environmental data
and risk-indicator platform**. Its strongest engineering contribution is
the end-to-end AWS implementation: scheduled ingestion, event-driven
processing, data validation, serverless APIs, geospatial visualization,
user authentication, notifications, observability, and infrastructure
automation.

The project is most credible when it prioritizes data quality,
transparency, security, and responsible communication over claims of
highly accurate disaster prediction.

**Recommended MVP:** Start with rainfall-related monitoring for one
pilot geography, one verified data provider, an explainable indicator,
an Angular map dashboard, and a fully monitored AWS serverless pipeline.
