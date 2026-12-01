#!/usr/bin/env bash
set -uo pipefail
echo "== users with marzban_username =="
sqlite3 /root/data/bot.db "select user_id, marzban_username from users where coalesce(marzban_username,'')<>'' limit 8;"
echo
echo "== recent paid orders =="
sqlite3 /root/data/bot.db "select id, user_id, plan_name, config_name, renew_username from orders where status='paid' order by id desc limit 6;"
echo
echo "== marzban usernames (token) =="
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
for name in ("users", "list_users", "get_users"):
    print(name, hasattr(c, name))
print([m for m in dir(c) if "user" in m.lower()][:20])
PY
