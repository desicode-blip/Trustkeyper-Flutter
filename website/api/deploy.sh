#!/usr/bin/env bash
# One-command deploy to Cloud Run, in the same Google project as Firebase.
# Usage:  PROJECT=your-firebase-project-id ./deploy.sh
# Secrets are read from Secret Manager (created once, see README step 3).
set -euo pipefail
: "${PROJECT:?Set PROJECT to your Firebase project id}"
REGION="${REGION:-asia-south1}"   # Mumbai
SERVICE="${SERVICE:-tk-web-api}"
SMS_PROVIDER="${SMS_PROVIDER:-msg91}"
secret_bindings="TK_SECRET=tk-web-secret:latest,RESEND_API_KEY=tk-resend-key:latest"
case "$SMS_PROVIDER" in
  msg91) secret_bindings+=",MSG91_AUTH_KEY=tk-msg91-key:latest,MSG91_TEMPLATE_ID=tk-msg91-template:latest" ;;
  disabled) ;;
  *) echo "SMS_PROVIDER must be msg91 or disabled for a cloud deployment" >&2; exit 1 ;;
esac
invocation=(--allow-unauthenticated)
if [[ "$PROJECT" == trustkeyper-app-staging ]]; then
  # Same public HTTP invocation mode as the existing staging functions.
  # The organisation blocks allUsers IAM membership; API proof/rate checks remain.
  invocation=(--no-invoker-iam-check)
fi

gcloud run deploy "$SERVICE" \
  --project "$PROJECT" --region "$REGION" --source . \
  "${invocation[@]}" --min-instances 0 --max-instances 3 --memory 256Mi \
  --set-env-vars "STORE=firestore,GCP_PROJECT=$PROJECT,SMS_PROVIDER=$SMS_PROVIDER,EMAIL_PROVIDER=resend,LEADS_TO=${LEADS_TO:-info@trustkeyper.com},EMAIL_FROM=${EMAIL_FROM:-TrustKeyper <noreply@trustkeyper.com>}" \
  --set-secrets "$secret_bindings"

echo "Deployed. Health check:"
curl -fsS "$(gcloud run services describe "$SERVICE" --project "$PROJECT" --region "$REGION" --format 'value(status.url)')/healthz" && echo
