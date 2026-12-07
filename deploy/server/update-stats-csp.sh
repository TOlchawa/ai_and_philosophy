#!/usr/bin/env bash
# One-off: let the GoAccess report at /stats/ run. Its JavaScript compiles page templates
# with Hogan.js, which uses new Function() and needs 'unsafe-eval'. Allowed ONLY inside the
# password-protected /stats/ location; the blog itself keeps its strict CSP. Safe to run twice.
# Run on the server:  sudo bash update-stats-csp.sh
set -euo pipefail
CONF=/etc/nginx/sites-available/olchawa.net
if grep -q "'unsafe-inline' 'unsafe-eval'" "$CONF"; then
  echo "config already allows the stats report"
else
  cp "$CONF" "$CONF.bak-$(date +%Y%m%d%H%M%S)"
  sed -i "s|script-src 'self' 'unsafe-inline';|script-src 'self' 'unsafe-inline' 'unsafe-eval';|" "$CONF"
  grep -q "'unsafe-inline' 'unsafe-eval'" "$CONF" || { echo "stats CSP line not found, nothing changed"; exit 1; }
fi
nginx -t && systemctl reload nginx && echo "done: /stats/ CSP updated, nginx reloaded"
