#!/usr/bin/env bash
# Read-only render check of the panel pages on production (force_login, no writes).
set -uo pipefail
cd /opt/falcon-admin
.venv/bin/python - <<'PY'
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()

from django.contrib.auth import get_user_model
from django.test import Client

User = get_user_model()
user = User.objects.filter(is_superuser=True).order_by("id").first()
print("staff user:", user.username, "| superuser:", user.is_superuser)

c = Client()
c.force_login(user)
pages = ["/falcon/dashboard/", "/falcon/orders/", "/falcon/plans/", "/falcon/users/", "/falcon/settings/"]
for path in pages:
    res = c.get(path, HTTP_HOST="ashkanmasoumian.com")
    html = res.content.decode("utf-8", "replace")
    flags = []
    if "تیکت" in html:
        flags.append("HAS_TICKET_WORD")
    if "panel:tickets" in html or "/falcon/tickets/" in html:
        flags.append("HAS_TICKET_LINK")
    print(f"{path:<22} status={res.status_code} len={len(html)} {' '.join(flags)}")

# plans page must list the new catalog
res = c.get("/falcon/plans/", HTTP_HOST="ashkanmasoumian.com")
html = res.content.decode("utf-8", "replace")
for label in ["سرویس نامحدود", "۵۰۰ گیگابایت", "تست هدیه"]:
    print("plan label", label, "->", label in html)
PY
