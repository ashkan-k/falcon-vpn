"""QA زندهٔ هشدار حجم: مصرف ساختگی، ارسال واقعی به حساب مالک، بدون تغییر در Marzban.

مراحل: ۸۲٪ (پیام ۸۰) → تکرار بی‌اثر → ۹۴٪ (پیام ۹۰) → تکرار بی‌اثر
→ حجم تمام‌شده (پیام اتمام) → تکرار بی‌اثر. سپس پاک‌سازی رکوردهای تست.
اجرا: python qa_volume_alert_live.py
"""
from __future__ import annotations

import sys

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "76.13.146.52"
PASSWORD = os.environ.get("FALCON_VPS_PASSWORD", "")
OWNER = "ashkan_k81"

INNER = r"""
import os, django, time
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from datetime import datetime, timedelta
from panel.models import BotUser, AlertLog
from panel.management.commands.falcon_watch import (
    send_volume_alerts, volume_cycle_key, _volume_alert_text, _volume_exhausted_text,
)

owner = BotUser.objects.filter(username__iexact="OWNER_NAME").first()
if not owner:
    raise SystemExit("OWNER_NOT_FOUND")
uid = int(owner.user_id)
print("OWNER", uid, owner.username)

GB = 1024 ** 3
expire = int((datetime.now() + timedelta(days=20)).timestamp())
data = {
    "username": f"falcon_qa_test_{uid}",
    "status": "active",
    "data_limit": 10 * GB,
    "used_traffic": 0,
    "expire": expire,
}
cycle = volume_cycle_key(data)
print("TEST_CYCLE", cycle)

checks = []

def step(label, used_gb, status, expected):
    data["used_traffic"] = int(used_gb * GB)
    data["status"] = status
    out = send_volume_alerts(uid, data)
    ok = out == expected
    checks.append(ok)
    pct = round(used_gb / 10 * 100, 1)
    print(f"{'PASS' if ok else 'FAIL'} {label}: used={used_gb}GB pct={pct} sent={out} expected={expected}")
    time.sleep(4)

step("A_first_80pct", 8.2, "active", ["volume_80"])
step("A_repeat_same_day", 8.2, "active", [])
step("A_repeat_next_run", 8.5, "active", [])
step("B_second_90pct", 9.4, "active", ["volume_90"])
step("B_repeat", 9.6, "active", [])
step("C_exhausted", 10.0, "limited", ["volume_full"])
step("C_repeat", 10.0, "limited", [])
step("C_over_limit", 10.4, "active", [])

# فقط رکوردهای همین تست پاک می‌شوند (کلید دورهٔ ساختگی با دورهٔ واقعی فرق دارد)
deleted = AlertLog.objects.filter(
    user_id=uid, cycle_key=cycle,
    kind__in=("volume_80", "volume_90", "volume_full"),
).delete()
print("CLEANUP_DELETED", deleted)
print("REMAINING_TEST_ROWS", AlertLog.objects.filter(user_id=uid, cycle_key=cycle).count())

print("== متن پیام ۸۰٪ ==")
data.update(used_traffic=int(8.2 * GB), status="active")
print(_volume_alert_text(data, 80))
print("== متن پیام اتمام حجم ==")
data.update(used_traffic=10 * GB, status="limited")
print(_volume_exhausted_text(data))

print("QA_VOLUME_RESULT", "PASS" if all(checks) else "FAIL", f"{sum(checks)}/{len(checks)}")
"""

REMOTE = (
    "set -e\ncd /opt/falcon-admin\n"
    "/opt/falcon-admin/.venv/bin/python - <<'PYEOF'\n"
    + INNER.replace("OWNER_NAME", OWNER)
    + "PYEOF\n"
)


def main() -> None:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(HOST, username="root", password=PASSWORD, timeout=25,
                   look_for_keys=False, allow_agent=False)
    _, stdout, stderr = client.exec_command(REMOTE, timeout=300)
    out = stdout.read().decode("utf-8", "replace")
    print(out)
    err = stderr.read().decode("utf-8", "replace")
    if err.strip():
        print("STDERR:", err[-2000:])
    client.close()
    if "QA_VOLUME_RESULT PASS" not in out:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
