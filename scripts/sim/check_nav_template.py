"""بررسی origin قالب سایدبار و مقدار فلگ تیکت در رندر واقعی."""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "falconvpn_admin"))
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ["DJANGO_DEBUG"] = "1"
os.environ.setdefault("DB_PATH", str(ROOT / "scripts" / "sim" / "state" / "bot_sim.db"))
os.environ.setdefault("MARZBAN_URL", "http://127.0.0.1:8099")
os.environ.setdefault("GUIDE_SECRET", "falcon-guide-dev-secret")

import django  # noqa: E402

django.setup()

from django.template.loader import get_template  # noqa: E402

tpl = get_template("panel/includes/nav.html")
print("origin:", tpl.origin.name)
print("DEBUG:", __import__("django.conf", fromlist=["settings"]).settings.DEBUG)

from django.test import Client  # noqa: E402

c = Client()
print("login ok:", c.login(username="admin", password="Falcon@2026"))
res = c.get("/falcon/dashboard/", HTTP_HOST="127.0.0.1")
html = res.content.decode("utf-8", "replace")
print("status:", res.status_code, "tickets in html:", "/falcon/tickets/" in html)
print("show_tickets_nav in ctx:", res.context.get("show_tickets_nav") if res.context else "n/a")
