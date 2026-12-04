#!/usr/bin/env bash
# READ-ONLY look at the server before any change. Run: sudo bash inspect.sh
# Prints what is installed and how memoritta.com / olchawa.net are served today.
set -u
section() { printf '\n===== %s =====\n' "$1"; }

section "System";        . /etc/os-release && echo "$PRETTY_NAME"; uname -r
section "Web servers";   for s in nginx apache2 caddy lighttpd; do
                           printf '%-9s %s\n' "$s" "$(systemctl is-active "$s" 2>/dev/null)"; done
section "Listening on 80/443"; ss -ltnp 2>/dev/null | grep -E ':(80|443)\s' || echo none
section "nginx sites";   ls -l /etc/nginx/sites-enabled/ /etc/nginx/conf.d/ 2>/dev/null
section "server_name lines"; grep -rn "server_name" /etc/nginx/ 2>/dev/null
section "Mentions of olchawa"; grep -rln "olchawa" /etc/nginx /etc/apache2 2>/dev/null || echo none
section "Mentions of memoritta"; grep -rln "memoritta" /etc/nginx /etc/apache2 2>/dev/null || echo none
section "Certificates";  ls /etc/letsencrypt/live/ 2>/dev/null || echo "no letsencrypt"
section "Tools";         for t in rsync rrsync certbot goaccess htpasswd; do
                           printf '%-9s %s\n' "$t" "$(command -v $t || echo missing)"; done
                         ls /usr/share/doc/rsync/scripts/rrsync* 2>/dev/null
section "SSH user restrictions"; grep -Ei '^\s*(AllowUsers|AllowGroups|PasswordAuthentication|PermitRootLogin)' \
                           /etc/ssh/sshd_config /etc/ssh/sshd_config.d/*.conf 2>/dev/null || echo "no explicit restrictions"
section "User deploy";   id deploy 2>/dev/null || echo "does not exist"
section "Firewall";      ufw status 2>/dev/null || echo "ufw not available"
section "Disk";          df -h / | tail -1
