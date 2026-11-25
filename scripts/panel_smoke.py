"""Render-smoke the admin panel pages with Django's test client (read-only GETs).

Usage (from the falconvpn_admin directory):
    python ../scripts/panel_smoke.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ADMIN_DIR = Path.cwd()
sys.path.insert(0, str(ADMIN_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.test import Client  # noqa: E402

PATHS = [
    "/falcon/dashboard/",
    "/falcon/users/",
    "/falcon/orders/",
    "/falcon/payments/",
    "/falcon/settings/",
    "/falcon/staff/",
    "/falcon/servers/",
    "/falcon/resellers/",
    "/falcon/discounts/",
    "/falcon/tickets/",
    "/falcon/accounting/",
    "/falcon/audit/",
    "/falcon/broadcast/",
]

user = get_user_model().objects.filter(is_superuser=True).order_by("id").first()
if user is None:
    raise SystemExit("no superuser in this database")

client = Client()
client.force_login(user)
print(f"logged in as: {user.username}  |  DEBUG={django.conf.settings.DEBUG}")

failures = 0
for path in PATHS:
    try:
        resp = client.get(path, follow=False, HTTP_HOST="127.0.0.1")
        status = resp.status_code
        note = ""
        if status == 500:
            note = "  <-- SERVER ERROR"
            failures += 1
        elif status not in (200, 302):
            note = "  <-- unexpected"
            failures += 1
        print(f"  {status}  {path}{note}")
    except Exception as exc:  # noqa: BLE001
        failures += 1
        print(f"  EXC  {path}  {type(exc).__name__}: {exc}")

print("FAILURES:", failures)
client.logout()  # drop the session row this smoke test created
sys.exit(1 if failures else 0)
