"""ساخت/به‌روزرسانی کاربر ادمین نمونه در دیتابیس شبیه‌ساز."""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "falconvpn_admin"))
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ.setdefault("DJANGO_DEBUG", "1")
os.environ.setdefault("DB_PATH", str(ROOT / "scripts" / "sim" / "state" / "bot_sim.db"))

import django  # noqa: E402

django.setup()

from django.contrib.auth.models import User  # noqa: E402
from panel.models import PaymentCard  # noqa: E402

if not PaymentCard.objects.exists():
    PaymentCard.objects.create(
        number="6037991812345678",
        holder="اشکان معصومیان",
        bank="بانک ملت",
        is_active=True,
        sort_order=1,
    )
    print("payment card seeded")

user, _ = User.objects.get_or_create(
    username="admin",
    defaults={"email": "admin@falconvpn.local", "is_staff": True, "is_superuser": True},
)
user.is_staff = True
user.is_superuser = True
user.is_active = True
user.set_password("Falcon@2026")
user.save()
print("admin ready:", user.username, user.is_superuser)
