# Security and safety notes

## Implemented in code / template

| Control | Where |
|---|---|
| Authentication: Cognito, authorization-code + PKCE, no client secret | `UserPoolClient`, `auth.service.ts` |
| JWT verified by API Gateway for user/admin routes; identity from `sub` only | `HttpApi` authorizer, `require_user` |
| Ownership: subscription keys include the caller's `userId`; other users get 404 | `subscriptions.py`, tests |
| Admin routes need Cognito group `admin` or `analyst` (checked server-side) | `require_group` |
| Input validation: id regexes, enum thresholds, unknown fields rejected, 8 KB body cap, `limit` bounds, pagination token bound to caller | `get_dashboard`, `manage_subscriptions`, `dynamo.decode_token` |
| Least-privilege IAM per function, scoped to table/queue/prefix ARNs; SES limited to the sender address | `template.yaml` |
| S3: Block Public Access, SSE-S3, TLS-only bucket policies; frontend bucket reachable only through CloudFront OAC | `template.yaml` |
| SQS SSE, DLQs, bounded retries; DynamoDB encrypted at rest (AWS-owned key by default) | `template.yaml` |
| CORS limited to the CloudFront origin and localhost; throttling 25 req/s | `HttpApi` |
| HSTS, nosniff, frame-deny, referrer policy headers | CloudFront response headers policy |
| No stack traces/secrets in errors; logs omit tokens and email addresses | `make_handler`, `metrics.log` |
| No secrets in the repo; `.env`, `samconfig.toml` are git-ignored | `.gitignore` |
| CI: tests, cfn-lint, `npm audit` (high); deploy via OIDC short-lived role | `.github/workflows` |

## Residual risks and decisions to make

- **Tokens in `sessionStorage`**: simplest SPA approach, exposed to any XSS. Mitigate with a strict CSP (not yet set
  because Leaflet tiles/Cognito need allow-listing) or move to a backend-for-frontend with HttpOnly cookies.
- **Cognito MFA is off** and advanced security features are not enabled. Turn MFA on for admin users before production.
- **No WAF** on CloudFront/API. Add AWS WAF rate rules if the site is public for long.
- **Public read API**: anyone can call the data routes; throttling is global, not per client.
- **SES sandbox**: new accounts can only send to verified addresses until production access is granted.
- **Provider dependence**: Open-Meteo outage => stale data => `insufficient_data` (by design), alarmed after 3 h.
- **DynamoDB uses AWS-owned keys**; use a customer-managed KMS key if policy requires it.
- Root account: enable MFA, create no access keys, deploy with an SSO/role principal (see `docs/deployment.md`).

## Responsible communication

Every surface (landing, dashboard, notifications, footer) states this is not an official warning, shows data
timestamps, data kind (analysis vs forecast), data quality and links to IMD/NDMA/India-WRIS (verify the links are
still current). Insufficient/stale data is never shown as low risk and never triggers an alert.
