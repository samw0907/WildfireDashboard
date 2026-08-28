#!/usr/bin/env bash
# Swaps the live site's index.html for a static "currently offline" notice,
# to stop CloudFront/S3 pointing at a dead backend between job applications.
# Only touches index.html - the real app bundle stays in the bucket
# untouched, so `deploy.sh` alone is all that's needed to bring it back.
set -euo pipefail

BUCKET="wildfiredashboard-frontend"
DISTRIBUTION_ID="E1VCY3J0XQGN24"

cd "$(dirname "$0")"

aws s3 cp frontend/offline.html "s3://$BUCKET/index.html" \
  --cache-control "no-cache, must-revalidate" --content-type "text/html"
aws cloudfront create-invalidation --distribution-id "$DISTRIBUTION_ID" --paths "/*"

echo "Offline placeholder is live. Run deploy.sh (once the backend is back up) to restore the real app."
