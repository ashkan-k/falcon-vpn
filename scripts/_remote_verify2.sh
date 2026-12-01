#!/bin/bash
# بررسی راند ۲ روی سرور — بدون تغییر داده
set -u
ADMIN=/opt/falcon-admin
BOT=/root/falcon-bot
PY_ADMIN=$ADMIN/.venv/bin/python

echo "=== services ==="
systemctl is-active falcon-admin falcon-bot nginx apache2 2>/dev/null

echo
echo "=== plans schema + counts ==="
$PY_ADMIN - <<'PY'
import os, sqlite3
db = os.environ.get("DB_PATH", "/root/data/bot.db")
con = sqlite3.connect(db)
cur = con.cursor()
cols = [r[1] for r in cur.execute("PRAGMA table_info(plans)")]
print("columns:", ",".join(cols))
for row in cur.execute("SELECT category, COUNT(*) FROM plans GROUP BY category"):
    print("category", row[0], "=", row[1])
print("plans total:", cur.execute("SELECT COUNT(*) FROM plans").fetchone()[0])
print("bot_only:", cur.execute("SELECT COUNT(*) FROM plans WHERE bot_only=1").fetchone()[0])
print("trial plans:", cur.execute(
    "SELECT id,name,is_active FROM plans WHERE category='trial' ORDER BY id").fetchall())
con.close()
PY

echo
echo "=== panel pages (logged in via test client) ==="
cd $ADMIN
$PY_ADMIN manage.py shell -c "
from django.test import Client
from django.contrib.auth import get_user_model
u = get_user_model().objects.filter(is_superuser=True).first()
c = Client(); c.force_login(u)
for path in ['/falcon/plans/', '/falcon/plans/?cat=unlimited', '/falcon/plans/?cat=trial&state=active', '/falcon/plans/?src=bot&months=1', '/falcon/plans/add/', '/falcon/dashboard/']:
    r = c.get(path, HTTP_HOST='127.0.0.1')
    body = r.content.decode('utf-8', 'replace')
    mark = 'filter-grid' in body
    print(path, r.status_code, 'len', len(body), 'filter-grid' if mark else '')
" 2>&1 | grep -v "^$"

echo
echo "=== guide page (public, real token) ==="
URL="https://ashkanmasoumian.com/s/ZmFsY29uXzEwMTg4ODM4NTNfZ2VsYXJl.3e703bb3e29969bc07b8/"
code=$(curl -s -o /tmp/guide.html -w "%{http_code}" "$URL")
echo "http=$code bytes=$(wc -c < /tmp/guide.html)"
grep -o '<bdi class="ltr-num">[^<]*</bdi>' /tmp/guide.html | head -4
if grep -qE '[0-9]{4}/[0-9]{2}/[0-9]{2}' /tmp/guide.html; then echo "WARN: latin date found"; else echo "no latin date"; fi
grep -o 'vless://[^"<]*' /tmp/guide.html | head -1 | cut -c1-60

echo
echo "=== bot commands via Telegram API ==="
TOKEN=$(grep -m1 '^BOT_TOKEN=' $BOT/.env | cut -d= -f2-)
curl -s "https://api.telegram.org/bot$TOKEN/getMyCommands" | head -c 600
echo

echo
echo "=== bot errors (last 10) ==="
journalctl -u falcon-bot -n 25 --no-pager | grep -iE "error|traceback|exception" | tail -5 || echo "no errors"

echo
echo "=== apache /s/ route ==="
grep -n "ProxyPass /s/" /etc/apache2/sites-available/site-le-ssl.conf | head -2
