#!/bin/bash
set -u
ADMIN=/opt/falcon-admin
PY_ADMIN=$ADMIN/.venv/bin/python

echo "=== user's example guide URL ==="
for U in \
  "https://ashkanmasoumian.com/s/ZmFsY29uXzM4MDcyMTYxN19kZmdkZ2ZkZw.cb191580c079c174d54f/" \
  "https://ashkanmasoumian.com/s/ZmFsY29uXzM4MDcyMTYxN190cmlhbA.ee970f167a58543f8b03/"; do
  code=$(curl -s -o /tmp/g.html -w "%{http_code}" "$U")
  echo "URL tail: ${U: -28}  http=$code  bytes=$(wc -c < /tmp/g.html)"
  grep -o '<bdi class="ltr-num">[^<]*</bdi>' /tmp/g.html | head -2
done

echo
echo "=== live Marzban data used by refresh button ==="
cd $ADMIN
$PY_ADMIN - <<'PY'
import os, sys
sys.path.insert(0, "/opt/falcon-admin")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from panel.marzban import pick_direct_link
from panel.services import client_for
from panel.models import VpnServer

srv = VpnServer.objects.filter(is_active=True).first()
cli = client_for(srv)
print("server:", getattr(srv, "name", "-"), getattr(srv, "location", "-"))
for uname in ("falcon_380721617_dfgdgfdg", "falcon_380721617_trial"):
    u = cli.get_user(uname)
    if not u:
        print(uname, "-> not found on this server")
        continue
    link = pick_direct_link(u) or ""
    host = link.split("@")[1].split(":")[0] if "@" in link else "-"
    print(uname, "| status:", u.get("status"), "| used:", u.get("used_traffic"),
          "| expire:", u.get("expire"), "| link host:", host)
PY

echo
echo "=== panel plan form (after fix) ==="
cd $ADMIN
$PY_ADMIN manage.py shell -c "
from django.test import Client
from django.contrib.auth import get_user_model
u=get_user_model().objects.filter(is_superuser=True).first(); c=Client(); c.force_login(u)
r=c.get('/falcon/plans/add/', HTTP_HOST='127.0.0.1')
b=r.content.decode()
print('add form:', r.status_code, 'months-fa:', '۱ ماهه' in b, 'category:', 'نوع سرویس' in b)
r=c.get('/falcon/plans/plan_5g/edit/', HTTP_HOST='127.0.0.1')
print('edit form:', r.status_code)
" 2>&1 | tail -3
