#!/usr/bin/env bash
# Build and deploy DisasterWatch. Usage: ./scripts/deploy.sh dev you@example.com [alarm@example.com]
# Prereqs: AWS CLI, SAM CLI, Node 20, Python; credentials for a non-root principal; SES-verified sender.
set -euo pipefail
ENVIRONMENT="${1:-dev}"; SENDER="${2:?sender email required}"; ALARM="${3:-}"
cd "$(dirname "$0")/.."
STACK="disasterwatch-$ENVIRONMENT"
CONFIRM="--confirm-changeset"; [ -n "${CI:-}" ] && CONFIRM="--no-confirm-changeset --no-fail-on-empty-changeset"

sam validate --lint -t infrastructure/template.yaml
sam build -t infrastructure/template.yaml --build-dir .aws-sam/build
sam deploy -t .aws-sam/build/template.yaml --stack-name "$STACK" --capabilities CAPABILITY_IAM \
  --resolve-s3 $CONFIRM \
  --parameter-overrides "Environment=$ENVIRONMENT" "SenderEmail=$SENDER" "AlarmEmail=$ALARM"

out() { aws cloudformation describe-stacks --stack-name "$STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text; }
API=$(out ApiUrl); SITE=$(out SiteUrl); BUCKET=$(out FrontendBucketName); DIST=$(out CloudFrontDistributionId)
POOL=$(out UserPoolId); CLIENT=$(out UserPoolClientId); DOMAIN=$(out CognitoDomain); TABLE=$(out LocationsTableName)

python scripts/seed_locations.py --table "$TABLE"

( cd frontend/disasterwatch-ui
  npm ci
  npm run build -- --configuration production
  cat > dist/disasterwatch-ui/browser/config.json <<EOF
{"apiBaseUrl":"$API","cognitoDomain":"$DOMAIN","clientId":"$CLIENT","userPoolId":"$POOL","sampleMode":false}
EOF
  aws s3 sync dist/disasterwatch-ui/browser "s3://$BUCKET" --delete
  aws cloudfront create-invalidation --distribution-id "$DIST" --paths "/*" >/dev/null )

echo "Deployed: $SITE"
