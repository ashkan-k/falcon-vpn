#!/usr/bin/env bash
# Post-deploy verification (read-only).
set -uo pipefail

echo "== external HTTPS =="
curl -s -o /dev/null -w 'login=%{http_code}\n'      https://ashkanmasoumian.com/falcon/login/
curl -s -o /dev/null -w 'dashboard=%{http_code}\n'  https://ashkanmasoumian.com/falcon/dashboard/
curl -s -o /dev/null -w 'plans=%{http_code}\n'      https://ashkanmasoumian.com/falcon/plans/
curl -s -o /dev/null -w 'guide_bad=%{http_code}\n'  https://ashkanmasoumian.com/s/INVALID.TOKEN/
curl -s -o /dev/null -w 'marzban=%{http_code}\n'    https://ashkanmasoumian.com/dashboard/

echo
echo "== new bot plans in DB =="
sqlite3 /root/data/bot.db "select category, count(*) from plans where bot_only=1 group by category;"
sqlite3 /root/data/bot.db "select id, name, data_limit_gb, months, price from plans where bot_only=1 order by category, months, data_limit_gb limit 6;"
echo "trial plans:"
sqlite3 /root/data/bot.db "select id, name, is_active from plans where id like 'plan_trial%';"

echo
echo "== new tables/columns =="
sqlite3 /root/data/bot.db "select name from sqlite_master where type='table' and name='wallet_transactions';"
sqlite3 /root/data/bot.db "PRAGMA table_info(orders);" | awk -F'|' '{print $2}' | tr '\n' ' '
echo
sqlite3 /root/data/bot.db "PRAGMA table_info(users);" | awk -F'|' '{print $2}' | tr '\n' ' '

echo
echo "== marzban users (via panel client) =="
cd /opt/falcon-admin
.venv/bin/python - <<'PY'
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from panel.services import client_for
from panel.models import VpnServer
srv = VpnServer.objects.filter(is_active=True).first()
c = client_for(srv)
print("server:", getattr(srv, "name", None), getattr(srv, "location", None), "configured:", c.configured)
try:
    users = c.list_users() if hasattr(c, "list_users") else None
    print("list_users type:", type(users))
    if isinstance(users, list):
        print("count:", len(users))
        print("sample:", [u.get("username") for u in users[:5]])
except Exception as exc:
    print("list_users failed:", type(exc).__name__, exc)
PY

echo
echo "== bot errors since restart =="
journalctl -u falcon-bot --since "-7 min" --no-pager | grep -iE "error|traceback|exception" | tail -10 || echo "no errors"

echo
echo "== recent bot activity =="
journalctl -u falcon-bot -n 6 --no-pager
