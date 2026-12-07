#!/usr/bin/env bash
# Visit counter for olchawa.net from nginx logs. Nothing is added to the blog pages.
# Sets the /stats/ password (if not set yet), installs the hourly job and runs it once.
# Run on the server from the copied deploy/server folder:  sudo bash stats-setup.sh
# Safe to re-run. Touches only olchawa.net stats files.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
STATS=/var/www/olchawa-stats
PW=/etc/nginx/olchawa-stats.htpasswd
[[ $EUID -eq 0 ]] || { echo "run with sudo"; exit 1; }
for t in goaccess htpasswd python3; do
  command -v "$t" >/dev/null || { echo "missing: $t (run setup.sh first)"; exit 1; }
done

echo "== password for https://olchawa.net/stats/"
if [[ -s "$PW" ]]; then
  echo "already set (to change it: sudo htpasswd $PW stats)"
else
  # htpasswd reading from a pipe or /dev/null would save an EMPTY password. Refuse.
  [[ -t 0 ]] || { echo "no terminal: run with ssh -t so you can type the password"; exit 1; }
  echo "Choose a password (user: stats)"
  htpasswd -c "$PW" stats
  chown root:www-data "$PW" && chmod 640 "$PW"
fi

echo "== hourly job"
install -d -m 755 "$STATS" /var/lib/goaccess/olchawa /usr/local/lib/olchawa-stats
install -m 644 "$HERE/stats/posts.py" /usr/local/lib/olchawa-stats/posts.py
install -m 755 "$HERE/stats/olchawa-stats.cron" /etc/cron.hourly/olchawa-stats

echo "== first run (can take a moment)"
/etc/cron.hourly/olchawa-stats && echo "ok: https://olchawa.net/stats/ and /stats/posts.html"
