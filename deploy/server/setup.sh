#!/usr/bin/env bash
# One-time server setup for olchawa.net. Run AFTER reading inspect.sh output:
#   sudo bash setup.sh "ssh-ed25519 AAAA... github-deploy-olchawa" you@example.com
# Arg 1: the PUBLIC deploy key (never the private one).
# Arg 2: e-mail for Let's Encrypt expiry notices.
# Safe to re-run. Does not touch any other site (memoritta.com).
set -euo pipefail
PUBKEY="${1:?usage: setup.sh '<public deploy key>' <email>}"
EMAIL="${2:?usage: setup.sh '<public deploy key>' <email>}"
HERE="$(cd "$(dirname "$0")" && pwd)"
SITE=/var/www/olchawa.net
STATS=/var/www/olchawa-stats

[[ $EUID -eq 0 ]] || { echo "run with sudo"; exit 1; }
[[ "$PUBKEY" == ssh-* ]] || { echo "arg 1 must be a public key (ssh-ed25519 ...)"; exit 1; }
systemctl is-active --quiet nginx || { echo "nginx is not running - stop, the plan assumes nginx"; exit 1; }
other=$(grep -rl "olchawa" /etc/nginx/sites-enabled /etc/nginx/conf.d 2>/dev/null | grep -v '/olchawa.net$' || true)
[[ -z "$other" ]] || { echo "olchawa is already configured in: $other - stop and decide first"; exit 1; }

echo "== packages"
apt-get update -qq
apt-get install -y -qq rsync certbot python3-certbot-nginx goaccess apache2-utils >/dev/null

echo "== rrsync"
RRSYNC=$(command -v rrsync || true)
if [[ -z "$RRSYNC" ]]; then
  RRSYNC=/usr/local/bin/rrsync
  zcat /usr/share/doc/rsync/scripts/rrsync.gz > "$RRSYNC" 2>/dev/null \
    || cp /usr/share/doc/rsync/scripts/rrsync "$RRSYNC"
  chmod 755 "$RRSYNC"
fi

echo "== user deploy (no password, no sudo, rsync into $SITE only)"
id deploy >/dev/null 2>&1 || adduser --system --group --shell /bin/sh --home /home/deploy deploy
install -d -o deploy -g deploy -m 755 "$SITE"
install -d -o deploy -g deploy -m 700 /home/deploy/.ssh
printf 'command="%s %s",restrict %s\n' "$RRSYNC" "$SITE" "$PUBKEY" > /home/deploy/.ssh/authorized_keys
chown deploy:deploy /home/deploy/.ssh/authorized_keys && chmod 600 /home/deploy/.ssh/authorized_keys
[[ -f "$SITE/index.html" ]] || echo '<!DOCTYPE html><title>olchawa.net</title><p>Soon.' > "$SITE/index.html"

echo "== stats directory and password"
install -d -m 755 "$STATS" /var/lib/goaccess/olchawa
if [[ ! -f /etc/nginx/olchawa-stats.htpasswd ]]; then
  echo "Choose a password for https://olchawa.net/stats/ (user: stats)"
  htpasswd -c /etc/nginx/olchawa-stats.htpasswd stats
  chown root:www-data /etc/nginx/olchawa-stats.htpasswd && chmod 640 /etc/nginx/olchawa-stats.htpasswd
fi

echo "== nginx + HTTPS (Let's Encrypt)"
if [[ ! -f /etc/letsencrypt/live/olchawa.net/fullchain.pem ]]; then
  # The final config needs the certificate, so first a temporary HTTP-only site for certbot.
  echo "server { listen 80; listen [::]:80; server_name olchawa.net www.olchawa.net; root $SITE; }" \
    > /etc/nginx/sites-available/olchawa.net
  ln -sf /etc/nginx/sites-available/olchawa.net /etc/nginx/sites-enabled/olchawa.net
  nginx -t && systemctl reload nginx
  certbot certonly --nginx --non-interactive --agree-tos -m "$EMAIL" \
    -d olchawa.net -d www.olchawa.net
fi
# The repo file is the whole config (HTTPS included). Later changes: olchawa-sync (sync/).
install -m 644 "$HERE/nginx-olchawa.net.conf" /etc/nginx/sites-available/olchawa.net
ln -sf /etc/nginx/sites-available/olchawa.net /etc/nginx/sites-enabled/olchawa.net
nginx -t && systemctl reload nginx

echo "== GoAccess hourly report"
cat > /etc/cron.hourly/olchawa-stats <<CRON
#!/bin/sh
LOG=/var/log/nginx/olchawa.net.access.log
[ -s "\$LOG" ] || exit 0
goaccess "\$LOG" --log-format=COMBINED --ignore-crawlers \
  --persist --restore --db-path=/var/lib/goaccess/olchawa \
  --anonymize-ip -o $STATS/index.tmp.html >/dev/null 2>&1 \
  && mv $STATS/index.tmp.html $STATS/index.html
CRON
chmod 755 /etc/cron.hourly/olchawa-stats

echo
echo "Done. Add to GitHub secret DEPLOY_KNOWN_HOSTS the output of:"
echo "  ssh-keyscan -t ed25519 olchawa.net"
