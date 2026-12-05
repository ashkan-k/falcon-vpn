"""بررسی زنده پس از استقرار راند سوم (روی سرور اجرا می‌شود).

    .\\falconvpn_admin\\.venv\\Scripts\\python.exe scripts\\verify_round3_prod.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "76.13.146.52"
USER = "root"
PASSWORD = os.getenv("FALCON_VPS_PASSWORD", "")
if not PASSWORD:
    secret = Path(__file__).resolve().parent / ".vps_password"
    if secret.exists():
        PASSWORD = secret.read_text(encoding="utf-8").strip()
if not PASSWORD:
    raise SystemExit("set FALCON_VPS_PASSWORD or create scripts/.vps_password")

REMOTE = r"""
set -uo pipefail
echo "=== services ==="
for s in falcon-admin falcon-bot apache2; do printf '%s=' "$s"; systemctl is-active "$s"; done

echo "=== db columns ==="
sqlite3 /root/data/bot.db "PRAGMA table_info(orders);" | awk -F'|' '{print $2}' | grep -E '^(reviewed_by|quantity|unit_price|kind)$' | sort

echo "=== env keys (count only) ==="
printf 'bot ADMIN_IDS lines='; grep -c '^ADMIN_IDS=' /root/falcon-bot/.env || true
printf 'bot NOTIFY_IDS lines='; grep -c '^NOTIFY_IDS=' /root/falcon-bot/.env || true
printf 'admin BOT_TOKEN lines='; grep -c '^BOT_TOKEN=' /opt/falcon-admin/.env || true
printf 'bot BOT_TOKEN lines='; grep -c '^BOT_TOKEN=' /root/falcon-bot/.env || true
printf 'admin NOTIFY_IDS lines='; grep -c '^NOTIFY_IDS=' /opt/falcon-admin/.env || true
printf 'admin ALERT_ADMIN_IDS lines='; grep -c '^ALERT_ADMIN_IDS=' /opt/falcon-admin/.env || true

echo "=== deployed guide template ==="
grep -c 'id="add-vpn-btn"' /opt/falcon-admin/templates/guide/service.html || true
grep -c 'ev.preventDefault()' /opt/falcon-admin/templates/guide/service.html || true

echo "=== django live checks ==="
cd /opt/falcon-admin
.venv/bin/python manage.py shell <<'PY'
import base64
from django.contrib.auth import get_user_model
from django.test import Client
from panel.models import Order
from panel.guide_views import _sign
from panel.services import client_for
from panel.marzban import pick_direct_link

checks = []
def chk(name, ok, detail=""):
    checks.append((name, bool(ok), detail))

user = get_user_model().objects.filter(is_superuser=True).first()
chk("superuser exists", user is not None, str(getattr(user, "username", "")))
from django.conf import settings
chk("panel NOTIFY_IDS configured", len(settings.NOTIFY_IDS) > 0, str(len(settings.NOTIFY_IDS)))
chk("panel ADMIN_IDS configured", len(settings.ADMIN_IDS) > 0, str(len(settings.ADMIN_IDS)))
chk("panel BOT_TOKEN configured", bool(settings.BOT_TOKEN))
c = Client()
if user:
    c.force_login(user)

host = "ashkanmasoumian.com"
html = c.get("/falcon/plans/", HTTP_HOST=host).content.decode("utf-8", "replace")
chk("plans page has type filters", "?cat=unlimited" in html and "?cat=volume" in html)
chk("plans page has bot filter card", "?src=bot" in html and "🤖 ربات" in html)
html = c.get("/falcon/plans/add/", HTTP_HOST=host).content.decode("utf-8", "replace")
chk("plan form has category + js", 'name="category"' in html and "syncFields" in html)
html = c.get("/falcon/orders/", HTTP_HOST=host).content.decode("utf-8", "replace")
chk("orders page renders", "سفارش" in html)

order = None
username = ""
guide_client = client_for()
for candidate in Order.objects.filter(status="paid", config_name__isnull=False).exclude(config_name="").order_by("-id")[:20]:
    candidate_user = (candidate.renew_username or "").strip() or f"falcon_{candidate.user_id}_{candidate.config_name}"
    try:
        data = guide_client.get_user(candidate_user) if guide_client.configured else None
    except Exception:
        data = None
    if data and pick_direct_link(data):
        order = candidate
        username = candidate_user
        break
chk("paid order with live config found", bool(username), username)
payload = base64.urlsafe_b64encode(username.encode()).decode().rstrip("=")
token = f"{payload}.{_sign(payload)}"
res = c.get(f"/s/{token}/", HTTP_HOST=host)
html = res.content.decode("utf-8", "replace")
chk("guide page 200", res.status_code == 200, str(res.status_code))
chk("guide add-vpn button + JS", 'id="add-vpn-btn"' in html and "ev.preventDefault()" in html and ("inApp" in html or "window.location.href" in html))
chk("guide has vless link", "vless://" in html and 'data-link="vless://' in html)
open("/tmp/falcon_guide_token.txt", "w").write(token)

for name, ok, detail in checks:
    print(("PASS" if ok else "FAIL"), name, detail)
PY

echo "=== live guide via HTTPS ==="
TOKEN=$(cat /tmp/falcon_guide_token.txt)
curl -s -o /tmp/falcon_guide.html -w 'live_guide_http=%{http_code}\n' "https://ashkanmasoumian.com/s/$TOKEN/"
grep -q 'id="add-vpn-btn"' /tmp/falcon_guide.html && echo 'live_guide_has_add_button=yes' || echo 'live_guide_has_add_button=no'
grep -q 'data-link="vless://' /tmp/falcon_guide.html && echo 'live_guide_has_data_link=yes' || echo 'live_guide_has_data_link=no'
grep -q 'ev.preventDefault()' /tmp/falcon_guide.html && echo 'live_guide_has_prevent_default=yes' || echo 'live_guide_has_prevent_default=no'
rm -f /tmp/falcon_guide_token.txt /tmp/falcon_guide.html

echo "=== live panel login ==="
curl -s -o /dev/null -w 'panel_login_http=%{http_code}\n' https://ashkanmasoumian.com/falcon/login/
"""

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(HOST, username=USER, password=PASSWORD, timeout=25,
               look_for_keys=False, allow_agent=False)
try:
    stdin, stdout, stderr = client.exec_command("bash -s", timeout=300)
    stdin.write(REMOTE.replace("\r\n", "\n"))
    stdin.flush()
    stdin.channel.shutdown_write()
    out = stdout.read().decode("utf-8", "replace")
    err = stderr.read().decode("utf-8", "replace")
    code = stdout.channel.recv_exit_status()
    print(out)
    if err.strip():
        print("--- STDERR ---")
        print(err)
    print(f"--- EXIT {code} ---")
finally:
    client.close()
