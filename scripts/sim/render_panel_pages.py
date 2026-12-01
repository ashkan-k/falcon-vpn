"""رندر صفحات پنل با کلاینت تست (بدون مرورگر) برای گرفتن خطای قالب."""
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

User = get_user_model()
user = User.objects.filter(is_superuser=True).first() or User.objects.create_superuser(
    "admin", "admin@example.com", "Falcon@2026"
)
c = Client()
c.force_login(user)

pages = [
    "/falcon/plans/",
    "/falcon/plans/?cat=volume",
    "/falcon/plans/?cat=unlimited&state=active",
    "/falcon/plans/?cat=trial",
    "/falcon/plans/?src=bot&months=3",
    "/falcon/plans/add/",
    f"/falcon/plans/{os.environ.get('PLAN_ID', 'vol_50_1')}/edit/",
    "/falcon/orders/",
    "/falcon/dashboard/",
]
for path in pages:
    try:
        res = c.get(path, HTTP_HOST="127.0.0.1")
        print(f"{path:<45} {res.status_code} len={len(res.content)}")
        if res.status_code >= 500:
            print(res.content.decode("utf-8", "replace")[:800])
    except Exception as exc:
        print(f"{path:<45} EXC {type(exc).__name__}: {exc}")
