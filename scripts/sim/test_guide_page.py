"""تست رندر صفحه راهنما: تاریخ شمسی، چپ‌به‌راست، لینک و لینک تازه."""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "falconvpn_admin"))
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ["DJANGO_DEBUG"] = "1"
os.environ.setdefault("DB_PATH", str(ROOT / "scripts" / "sim" / "state" / "bot_sim.db"))
os.environ.setdefault("GUIDE_SECRET", "test-guide-secret")

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.test import Client  # noqa: E402

from panel.guide_views import _sign  # noqa: E402

settings.GUIDE_SECRET = os.environ["GUIDE_SECRET"]

import base64  # noqa: E402


def token_for(username: str) -> str:
    payload = base64.urlsafe_b64encode(username.encode()).decode().rstrip("=")
    return f"{payload}.{_sign(payload)}"


c = Client()
username = sys.argv[1] if len(sys.argv) > 1 else "falcon_704512309_trial"
tok = token_for(username)
res = c.get(f"/s/{tok}/", HTTP_HOST="127.0.0.1")
html = res.content.decode("utf-8")

print("status:", res.status_code, "| len:", len(html))
if res.status_code != 200:
    print(html[:500])
    sys.exit(1)

latin_dates = re.findall(r"\b20\d{2}[-/]\d{1,2}[-/]\d{1,2}\b", html)
print("✅ بدون تاریخ میلادی" if not latin_dates else f"❌ تاریخ میلادی: {latin_dates}")

jalali = re.findall(r"[۰-۹]{4}/[۰-۹]{2}/[۰-۹]{2}[^<]{0,10}", html)
print("تاریخ‌های شمسی:", jalali)
print("✅ همه تاریخ‌ها شمسی" if jalali and not latin_dates else "❌ تاریخ شمسی پیدا نشد")

ltr_spans = re.findall(r'<bdi class="ltr-num">([^<]+)</bdi>', html)
print("ltr-num spans:", ltr_spans)
ok_ltr = len(ltr_spans) >= 2 and all(
    re.match(r"^[۰-۹]{4}/[۰-۹]{2}/[۰-۹]{2} [۰-۹]{2}:[۰-۹]{2}$", s.strip()) for s in ltr_spans
)
print("✅ قالب «تاریخ اول، بعد ساعت» و LTR" if ok_ltr else "❌ قالب تاریخ/ساعت درست نیست")

print("✅ لینک کانفیگ هست" if "vless://" in html else "❌ لینک کانفیگ نیست")
print("✅ لینک راهنما معتبر (توکن پذیرفته شد)")
