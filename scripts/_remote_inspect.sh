#!/usr/bin/env bash
# Read-only inspection before deploy (no changes).
set -uo pipefail

echo "== services =="
systemctl is-active falcon-admin falcon-bot
systemctl show -p WorkingDirectory -p ExecStart falcon-admin falcon-bot | sed 's/;.*//'

echo
echo "== admin .env keys =="
cut -d= -f1 /opt/falcon-admin/.env 2>/dev/null | sort
echo "== bot .env keys =="
cut -d= -f1 /root/falcon-bot/.env 2>/dev/null | sort

echo
echo "== GUIDE keys present? =="
grep -c '^GUIDE_SECRET=' /opt/falcon-admin/.env 2>/dev/null || echo "admin GUIDE_SECRET missing"
grep -c '^GUIDE_SECRET=' /root/falcon-bot/.env 2>/dev/null || echo "bot GUIDE_SECRET missing"
grep -c '^PUBLIC_GUIDE_BASE=' /root/falcon-bot/.env 2>/dev/null || echo "bot PUBLIC_GUIDE_BASE missing"

echo
echo "== db =="
ls -lh /root/data/ 2>/dev/null | head
echo "DB_PATH in admin unit/env:"
grep -h '^DB_PATH=' /opt/falcon-admin/.env /root/falcon-bot/.env 2>/dev/null
command -v sqlite3 && sqlite3 --version

echo
echo "== nginx sites =="
ls /etc/nginx/sites-enabled/
echo "--- server_name + location blocks for ashkanmasoumian.com ---"
for f in /etc/nginx/sites-enabled/*; do
  if grep -q 'ashkanmasoumian.com' "$f" 2>/dev/null; then
    echo "FILE: $f"
    grep -nE 'server_name|location |proxy_pass|root |listen ' "$f"
  fi
done

echo
echo "== python =="
/opt/falcon-admin/.venv/bin/python -V
/root/falcon-bot/venv/bin/python -V
/opt/falcon-admin/.venv/bin/python -m pip show django 2>/dev/null | head -2

echo
echo "== current code markers =="
ls /opt/falcon-admin/panel/guide_views.py 2>/dev/null || echo "no guide_views.py yet"
ls /root/falcon-bot/handlers/ 2>/dev/null
ls /root/falcon-bot/utils/ 2>/dev/null

echo
echo "== db schema snapshot =="
if command -v sqlite3 >/dev/null; then
  sqlite3 /root/data/bot.db ".tables"
  echo "--- plans columns ---"
  sqlite3 /root/data/bot.db "PRAGMA table_info(plans);" | awk -F'|' '{print $2}' | tr '\n' ' '
  echo
  echo "--- orders columns ---"
  sqlite3 /root/data/bot.db "PRAGMA table_info(orders);" | awk -F'|' '{print $2}' | tr '\n' ' '
  echo
  echo "--- users count / orders count ---"
  sqlite3 /root/data/bot.db "select 'users', count(*) from users union all select 'orders', count(*) from orders;"
fi
