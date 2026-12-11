<#
.SYNOPSIS  Build and deploy DisasterWatch (backend stack + seed + frontend).
.EXAMPLE   ./scripts/deploy.ps1 -SenderEmail you@example.com -AlarmEmail you@example.com
Prereqs: AWS CLI + SAM CLI + Node 20 + Python, credentials for a NON-root principal (SSO/role),
an SES-verified SenderEmail, and a budget you are comfortable with. Review the change set SAM shows.
#>
param(
  [ValidateSet("dev","prod")][string]$Environment = "dev",
  [Parameter(Mandatory)][string]$SenderEmail,
  [string]$AlarmEmail = "",
  [string]$Region = $env:AWS_REGION
)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$stack = "disasterwatch-$Environment"
$regionArg = @(); if ($Region) { $regionArg = @("--region", $Region) }

sam validate --lint -t infrastructure/template.yaml @regionArg
sam build -t infrastructure/template.yaml --build-dir .aws-sam/build
sam deploy -t .aws-sam/build/template.yaml --stack-name $stack --capabilities CAPABILITY_IAM `
  --resolve-s3 --confirm-changeset @regionArg `
  --parameter-overrides "Environment=$Environment" "SenderEmail=$SenderEmail" "AlarmEmail=$AlarmEmail"

function Out($key) {
  aws cloudformation describe-stacks --stack-name $stack @regionArg `
    --query "Stacks[0].Outputs[?OutputKey=='$key'].OutputValue" --output text
}
$api = Out ApiUrl; $site = Out SiteUrl; $bucket = Out FrontendBucketName; $dist = Out CloudFrontDistributionId
$pool = Out UserPoolId; $client = Out UserPoolClientId; $domain = Out CognitoDomain; $table = Out LocationsTableName

$seedArgs = @("--table", $table)
if ($Region) { $seedArgs += @("--region", $Region) }
python scripts/seed_locations.py @seedArgs

# Runtime config: the frontend reads this at startup, so one build works for any environment.
$cfg = @{ apiBaseUrl = $api; cognitoDomain = $domain; clientId = $client; userPoolId = $pool; sampleMode = $false } | ConvertTo-Json
Push-Location frontend/disasterwatch-ui
npm ci
npm run build -- --configuration production
Set-Content -Path dist/disasterwatch-ui/browser/config.json -Value $cfg -Encoding utf8
aws s3 sync dist/disasterwatch-ui/browser "s3://$bucket" --delete @regionArg
aws cloudfront create-invalidation --distribution-id $dist --paths "/*" | Out-Null
Pop-Location

Write-Host "Deployed: $site"
Write-Host "Next: confirm the SES sender identity, create a Cognito user, optionally add it to the 'admin' group, then invoke the ingest function once."
