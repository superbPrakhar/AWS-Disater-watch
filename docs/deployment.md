# Deployment

Deploying creates billable AWS resources. A budget alert is not a spending cap: check Billing during development.

## Prerequisites

1. AWS account with MFA on the root user and **no root access keys**; deploy using an SSO/IAM role.
2. Install AWS CLI v2, AWS SAM CLI, Python 3.12, Node 20+ (`aws configure sso`, then `aws sts get-caller-identity`).
3. Pick a region (e.g. `ap-south-1`) and verify an SES sender identity in it. New accounts are in the SES sandbox,
   so recipients must also be verified until you request production access.
4. Re-check Open-Meteo's terms for your use (see `data-dictionary.md`).

## Deploy

```powershell
./scripts/deploy.ps1 -Environment dev -SenderEmail you@example.com -AlarmEmail you@example.com
```

The script: `sam validate --lint` → `sam build` → `sam deploy` (you review the change set) → seeds the Locations
table → builds Angular → writes `config.json` from stack outputs → syncs to the frontend bucket → invalidates CloudFront.
`./scripts/deploy.sh` does the same on bash.

## After deploy

1. Create a Cognito user (sign up through the hosted UI, confirm the email). For an admin view add them to group `admin`
   (`aws cognito-idp admin-add-user-to-group`).
2. Run the first ingestion rather than waiting for the schedule:
   `aws lambda invoke --function-name <IngestFunctionName output> --payload '{}' out.json`.
3. Check CloudWatch dashboard `DisasterWatch-<env>`, the S3 `raw/` and `curated/` prefixes, and the dashboard in the browser.
4. Confirm the alarm-email subscription (SNS sends a confirmation message).
5. Walk the checklist in the original specification, section 22.

## Operations

- **Manual refresh**: invoke the ingest function with `{"locationIds": ["in-mumbai"]}`.
- **DLQ messages**: inspect in SQS; fix the cause, then redrive from the DLQ console.
- **Ruleset change**: edit `ruleset.json`, bump version, test, redeploy.
- **Roll back**: redeploy the previous git commit (`sam deploy`), or `aws cloudformation` rollback for a failed update.
  The data bucket has `DeletionPolicy: Retain`; DynamoDB tables are deleted with the stack, so export first if needed.
- **Tear down** (dev): empty the frontend bucket, delete the stack, then delete the retained data bucket if no longer needed.

## Cost levers

`IngestionRate` (default hourly), the number of locations, log retention (`LogRetentionDays`), S3 lifecycle rules,
`MonthlyBudgetUsd`. There is no NAT gateway or always-on compute. CloudFront uses `PriceClass_100`.
