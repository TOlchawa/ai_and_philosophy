#!/usr/bin/env bash
# One-off: let olchawa.net load its own script (theme.js, light/dark toggle) and fonts (Literata).
# Adds script-src 'self' and font-src 'self' to the live CSP. Only files from olchawa.net itself
# are allowed, no inline scripts and no other domains. Safe to run twice.
# Run on the server:  sudo bash update-csp.sh
set -euo pipefail
CONF=/etc/nginx/sites-available/olchawa.net
if grep -q "font-src 'self'" "$CONF"; then
  echo "config already has the new CSP"   # still test + reload below, in case a previous run failed there
else
  cp "$CONF" "$CONF.bak-$(date +%Y%m%d%H%M%S)"
  sed -i "s|default-src 'none'; style-src 'self'; img-src|default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src|" "$CONF"
  grep -q "font-src 'self'" "$CONF" || { echo "CSP line not found, nothing changed"; exit 1; }
fi
nginx -t && systemctl reload nginx && echo "done: CSP updated, nginx reloaded"
