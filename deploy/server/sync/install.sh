#!/usr/bin/env bash
# Install olchawa-sync: the server keeps its olchawa.net config in line with the repo by itself.
# Run on the server from the copied deploy/server folder:
#   sudo bash sync/install.sh             install, show a dry run, turn on the 10-minute job
#   sudo bash sync/install.sh --no-cron   install and show a dry run only (job stays off)
# Safe to re-run; this is also how olchawa-sync itself gets updated.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
[[ $EUID -eq 0 ]] || { echo "run with sudo"; exit 1; }
CRON=1; [[ "${1:-}" == --no-cron ]] && CRON=0

for t in git python3 curl nginx flock timeout; do
  command -v "$t" >/dev/null || { echo "missing: $t (apt-get install $t)"; exit 1; }
done
[[ -f /etc/nginx/sites-available/olchawa.net ]] || { echo "olchawa.net not set up yet: run setup.sh first"; exit 1; }

echo "== user olchawa-stats (runs the hourly stats; no login, no sudo; reads nginx logs via group adm)"
id olchawa-stats >/dev/null 2>&1 || adduser --system --group --no-create-home --home /nonexistent olchawa-stats
usermod -aG adm olchawa-stats

echo "== files"
install -d -m 755 /usr/local/lib/olchawa-sync
install -m 644 "$HERE/check-nginx.py" /usr/local/lib/olchawa-sync/check-nginx.py
install -m 755 "$HERE/olchawa-sync" /usr/local/sbin/olchawa-sync
install -d -m 700 /var/lib/olchawa-sync /var/lib/olchawa-sync/backups
first=/var/lib/olchawa-sync/backups/olchawa.net.before-sync
[[ -f $first ]] || cp -p /etc/nginx/sites-available/olchawa.net "$first"
cat > /etc/logrotate.d/olchawa-sync <<'ROT'
/var/log/olchawa-sync.log {
    monthly
    rotate 6
    compress
    missingok
    notifempty
}
ROT

echo "== dry run (nothing is changed)"
/usr/local/sbin/olchawa-sync --check || true

if [[ $CRON == 1 ]]; then
  printf '%s\n' "# olchawa.net: apply server config from GitHub (main). See /usr/local/sbin/olchawa-sync" \
    "*/10 * * * * root /usr/local/sbin/olchawa-sync" > /etc/cron.d/olchawa-sync
  chmod 644 /etc/cron.d/olchawa-sync
  echo "== on: runs every 10 minutes. Log: /var/log/olchawa-sync.log"
  echo "   Turn off: sudo rm /etc/cron.d/olchawa-sync"
else
  echo "== job is OFF. Run once by hand: sudo olchawa-sync   Turn on: sudo bash sync/install.sh"
fi
