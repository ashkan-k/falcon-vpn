#!/usr/bin/env bash
# Read-only: find the reverse proxy in front of the panel and its routing.
set -uo pipefail

echo "== listening sockets =="
ss -ltnp | grep -E ':(80|443|8011|8000|2083|8888) ' || true

echo
echo "== web servers present =="
for b in nginx apache2 httpd caddy openresty; do command -v $b >/dev/null && echo "have $b: $(command -v $b)"; done
ls -d /www/server/panel 2>/dev/null && echo "aaPanel present"
ls -d /usr/local/lsws 2>/dev/null && echo "OpenLiteSpeed present"

echo
echo "== nginx conf files =="
nginx -t 2>&1 | head -3
find /etc/nginx /www/server/nginx/conf -maxdepth 3 -name '*.conf' 2>/dev/null | head -30

echo
echo "== grep /falcon routing =="
grep -rn "falcon" /etc/nginx /www/server/nginx/conf /www/server/panel/vhost 2>/dev/null | head -20

echo
echo "== panel .env values (non-secret) =="
grep -E '^(DB_PATH|DJANGO_ALLOWED_HOSTS|DJANGO_CSRF_TRUSTED_ORIGINS|DJANGO_DEBUG|MARZBAN_URL|MEDIA_ROOT)=' /opt/falcon-admin/.env

echo
echo "== bot .env values (non-secret) =="
grep -E '^(DB_PATH|MARZBAN_URL|RECEIPTS_DIR|SUPPORT_USERNAME|CHANNEL_USERNAME|ADMIN_IDS|NOTIFY_IDS)=' /root/falcon-bot/.env

echo
echo "== systemd units =="
systemctl cat falcon-admin | sed -n '1,40p'
echo "----"
systemctl cat falcon-bot | sed -n '1,40p'
