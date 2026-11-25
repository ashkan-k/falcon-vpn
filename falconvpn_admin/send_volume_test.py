"""ارسال یک‌باره پیام تست هشدار ۸۰٪ حجم به @ashkan_k81 با اعداد نمونه."""
from __future__ import annotations

import sys
import time

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "76.13.146.52"
PASSWORD = os.environ.get("FALCON_VPS_PASSWORD", "")

REMOTE = r"""
set -e
cd /opt/falcon-admin
/opt/falcon-admin/.venv/bin/python <<'PY'
import os, django, time
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from panel.models import BotUser
from panel.services import client_for
from panel.management.commands.falcon_watch import _volume_alert_text
from panel.views import _telegram_send

u = BotUser.objects.filter(username__iexact="ashkan_k81").first()
print("user_row", None if not u else (u.user_id, u.username, u.marzban_username))
if not u:
    raise SystemExit("USER_NOT_FOUND")

client = client_for()
live = client.get_user(u.marzban_username) if u.marzban_username else None
# نمونه تستی: حدود ۸۲٪ مصرف تا متن با اعداد هم‌خوان باشد
gb = 1024 ** 3
username = (live or {}).get("username") or u.marzban_username or f"falcon_{u.user_id}"
expire = (live or {}).get("expire")
data = {
    "username": username,
    "status": (live or {}).get("status") or "active",
    "data_limit": 10 * gb,
    "used_traffic": int(8.2 * gb),
    "expire": expire,
}
text = _volume_alert_text(data)
# برچسب تست کوتاه در ابتدا تا با هشدار واقعی اشتباه نشود
text = "🧪 <b>پیام تستی هشدار حجم</b>\n\n" + text
print("MESSAGE_BEGIN")
print(text)
print("MESSAGE_END")
ok = _telegram_send(int(u.user_id), text)
print("SEND_OK" if ok else "SEND_FAIL", "ts", int(time.time()))
PY
"""


def main() -> None:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(
        HOST,
        username="root",
        password=PASSWORD,
        timeout=25,
        look_for_keys=False,
        allow_agent=False,
    )
    _, stdout, stderr = client.exec_command(REMOTE, timeout=60)
    out = stdout.read().decode("utf-8", "replace")
    err = stderr.read().decode("utf-8", "replace")
    print(out)
    if err.strip():
        print("STDERR:", err[-2000:])
    client.close()
    if "SEND_OK" not in out:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
