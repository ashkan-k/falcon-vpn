#!/usr/bin/env bash
# Read-only: historical trial usage vs. bot gating.
set -uo pipefail

echo "== top plan_name in orders =="
sqlite3 /root/data/bot.db "select plan_name, count(*) from orders group by plan_name order by 2 desc limit 12;"

echo
echo "== trial-like orders =="
sqlite3 /root/data/bot.db "select count(*) from orders where plan_name like '%trial%' or plan_name like '%تست%';"

echo
echo "== marzban users with trial in name =="
U=$(grep '^MARZBAN_USERNAME=' /opt/falcon-admin/.env | cut -d= -f2-)
P=$(grep '^MARZBAN_PASSWORD=' /opt/falcon-admin/.env | cut -d= -f2-)
curl -s -u "$U:$P" http://127.0.0.1:8000/api/users > /tmp/mz_users.json
python3 - <<'EOF'
import json
d = json.load(open('/tmp/mz_users.json'))
us = [u.get('username','') for u in d.get('users', [])]
print('marzban total:', len(us))
tr = [u for u in us if 'trial' in u]
print('trial users:', len(tr), tr[:8])
pref = [u for u in us if u.startswith('falcon_')]
print('falcon_ users:', len(pref))
EOF

echo
echo "== users table columns =="
sqlite3 /root/data/bot.db "PRAGMA table_info(users);" | awk -F'|' '{print $2}' | tr '\n' ' '
echo
echo "== bot_settings keys =="
sqlite3 /root/data/bot.db "select key, substr(value,1,40) from bot_settings limit 20;" 2>/dev/null || true
