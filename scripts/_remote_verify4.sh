#!/bin/bash
set -u
ADMIN=/opt/falcon-admin
PY_ADMIN=$ADMIN/.venv/bin/python
cd $ADMIN
$PY_ADMIN - <<'PY'
import os, sys
sys.path.insert(0, "/opt/falcon-admin")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from panel.services import client_for
from panel.models import VpnServer

for srv in VpnServer.objects.all():
    cli = client_for(srv)
    if not cli.configured:
        print(srv.name, "-> not configured")
        continue
    for uname in ("falcon_380721617_trial", "falcon_380721617_dfgdgfdg"):
        u = cli.get_user(uname)
        if not u:
            print(f"[{srv.name}] {uname}: -")
            continue
        gb = (u.get("data_limit") or 0) / (1024 ** 3)
        used = (u.get("used_traffic") or 0) / (1024 ** 3)
        print(f"[{srv.name}] {uname}: status={u.get('status')} limit={gb:.3f}GB used={used:.2f}GB expire={u.get('expire')}")
PY

echo
echo "=== trial orders in DB ==="
$PY_ADMIN - <<'PY'
import os, sqlite3
con = sqlite3.connect(os.environ.get("DB_PATH", "/root/data/bot.db"))
cur = con.cursor()
for row in cur.execute(
    "SELECT id,user_id,plan_name,kind,config_name,renew_username,status,created_at "
    "FROM orders WHERE user_id IN (380721617,1018883853) ORDER BY id DESC LIMIT 12"
):
    print(row)
print("trial orders total:", cur.execute("SELECT COUNT(*) FROM orders WHERE kind='trial'").fetchone()[0])
con.close()
PY
