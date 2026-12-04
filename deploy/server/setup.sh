#!/usr/bin/env bash
# One-time server setup for olchawa.net. Run AFTER reading inspect.sh output:
#   sudo bash setup.sh "ssh-ed25519 AAAA... github-deploy-olchawa" you@example.com
# Arg 1: the PUBLIC deploy key (never the private one).
# Arg 2: e-mail for Let's Encrypt expiry notices, or "-" for no e-mail.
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
# Look only for olchawa.net / www.olchawa.net. Subdomains (e.g. librus.olchawa.net) are other sites.
other=$(grep -rlP '^\s*server_name\b.*\s(www\.)?olchawa\.net[\s;]' /etc/nginx/sites-enabled /etc/nginx/conf.d 2>/dev/null \
        | grep -v '/olchawa.net$' || true)
[[ -z "$other" ]] || { echo "olchawa is already configured in: $other - stop and decide first"; exit 1; }

echo "== packages"
# Some sources of an old (EOL) release may be gone; the install below still works if the packages are found.
apt-get update -qq || echo "warning: apt-get update had errors, trying install anyway"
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
HTPASSWD=/etc/nginx/olchawa-stats.htpasswd
if [[ ! -s "$HTPASSWD" ]]; then
  if [[ -t 0 ]]; then
    echo "Choose a password for https://olchawa.net/stats/ (user: stats)"
    htpasswd -c "$HTPASSWD" stats
  else
    # No terminal: create an empty file, so /stats/ stays closed (401) until a password is set.
    touch "$HTPASSWD"
    echo "No terminal - stats password not set. Set it later with:"
    echo "  sudo htpasswd -c $HTPASSWD stats"
  fi
  chown root:www-data "$HTPASSWD" && chmod 640 "$HTPASSWD"
fi

echo "== nginx"
if [[ ! -f /etc/nginx/sites-available/olchawa.net ]]; then   # keep certbot's edits on re-run
  install -m 644 "$HERE/nginx-olchawa.net.conf" /etc/nginx/sites-available/olchawa.net
fi
ln -sf /etc/nginx/sites-available/olchawa.net /etc/nginx/sites-enabled/olchawa.net
nginx -t && systemctl reload nginx

echo "== HTTPS (Let's Encrypt)"
if [[ "$EMAIL" == "-" ]]; then MAIL_ARG=(--register-unsafely-without-email); else MAIL_ARG=(-m "$EMAIL"); fi
certbot --nginx --non-interactive --agree-tos "${MAIL_ARG[@]}" --redirect \
  -d olchawa.net -d www.olchawa.net
nginx -t && systemctl reload nginx

echo "== GoAccess hourly report"
cat > /etc/cron.hourly/olchawa-stats <<CRON
#!/bin/sh
LOG=/var/log/nginx/olchawa.net.access.log
[ -s "\$LOG" ] || exit 0
goaccess "\$LOG" --log-format=COMBINED --ignore-crawlers \
  --persist --restore --db-path=/var/lib/goaccess/olchawa \
  --anonymize-ip -o $STATS/index.html.tmp >/dev/null 2>&1 \
  && mv $STATS/index.html.tmp $STATS/index.html
CRON
chmod 755 /etc/cron.hourly/olchawa-stats

echo
echo "Done. Add to GitHub secret DEPLOY_KNOWN_HOSTS the output of:"
echo "  ssh-keyscan -t ed25519 olchawa.net"
