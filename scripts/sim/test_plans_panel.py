"""تست عملکردی صفحات پلن پنل (ساخت/ویرایش/فیلتر/حذف)."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "falconvpn_admin"))
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ["DJANGO_DEBUG"] = "1"
os.environ.setdefault("DB_PATH", str(ROOT / "scripts" / "sim" / "state" / "bot_sim.db"))
os.environ.setdefault("GUIDE_SECRET", "test-secret")

import django  # noqa: E402

django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.test import Client  # noqa: E402

from panel.models import Plan  # noqa: E402

User = get_user_model()
user = User.objects.filter(is_superuser=True).first()
c = Client()
c.force_login(user)

PID = "qa_unl_9"
Plan.objects.filter(id=PID).delete()

print("== create unlimited plan ==")
res = c.post(
    "/falcon/plans/add/",
    {
        "plan_id": PID,
        "name": "تست نامحدود ۹ ماهه",
        "category": "unlimited",
        "months": "9",
        "data_limit_gb": "0",
        "days": "270",
        "price": "0",
        "emoji": "♾",
        "sort_order": "99",
        "is_active": "1",
        "bot_only": "1",
    },
    HTTP_HOST="127.0.0.1",
    follow=True,
)
plan = Plan.objects.filter(id=PID).first()
print("status:", res.status_code, "| created:", bool(plan))
if plan:
    print("   cat:", plan.category, "months:", plan.months, "gb:", plan.data_limit_gb,
          "bot_only:", plan.bot_only, "price:", plan.price)

print("== filter cat=unlimited ==")
html = c.get("/falcon/plans/?cat=unlimited", HTTP_HOST="127.0.0.1").content.decode("utf-8")
print("   plan in list:", "تست نامحدود ۹ ماهه" in html)
print("== filter months=9 ==")
html = c.get("/falcon/plans/?months=9", HTTP_HOST="127.0.0.1").content.decode("utf-8")
print("   plan in list:", "تست نامحدود ۹ ماهه" in html)
print("== filter cat=volume (should exclude) ==")
html = c.get("/falcon/plans/?cat=volume", HTTP_HOST="127.0.0.1").content.decode("utf-8")
print("   plan in list:", "تست نامحدود ۹ ماهه" in html)

print("== edit to volume 10GB ==")
res = c.post(
    f"/falcon/plans/{PID}/edit/",
    {
        "plan_id": PID,
        "name": "تست حجمی ۱۰ گیگ",
        "category": "volume",
        "months": "1",
        "data_limit_gb": "10",
        "days": "30",
        "price": "70000",
        "emoji": "⚡",
        "sort_order": "99",
        "is_active": "1",
        "bot_only": "0",
    },
    HTTP_HOST="127.0.0.1",
    follow=True,
)
plan.refresh_from_db()
print("status:", res.status_code, "| cat:", plan.category, "gb:", plan.data_limit_gb,
      "price:", plan.price, "bot_only:", plan.bot_only)

print("== validation: volume with 0 GB must fail ==")
res = c.post(
    f"/falcon/plans/{PID}/edit/",
    {
        "plan_id": PID,
        "name": "بدون حجم",
        "category": "volume",
        "months": "1",
        "data_limit_gb": "0",
        "days": "30",
        "price": "1000",
        "emoji": "⚡",
        "sort_order": "99",
        "is_active": "1",
        "bot_only": "1",
    },
    HTTP_HOST="127.0.0.1",
)
plan.refresh_from_db()
print("status:", res.status_code, "| name unchanged:", plan.name == "تست حجمی ۱۰ گیگ")

print("== delete ==")
c.post(f"/falcon/plans/{PID}/delete/", HTTP_HOST="127.0.0.1", follow=True)
print("deleted:", not Plan.objects.filter(id=PID).exists())
