"""اجرای پنل Django روی دیتابیس شبیه‌ساز + Marzban قلابی (فقط تست محلی)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "falconvpn_admin"))
sys.path.insert(0, str(ROOT))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ.setdefault("DJANGO_DEBUG", "1")
os.environ.setdefault("DB_PATH", str(ROOT / "scripts" / "sim" / "state" / "bot_sim.db"))
os.environ.setdefault("MARZBAN_URL", "http://127.0.0.1:8099")
os.environ.setdefault("MARZBAN_USERNAME", "ashkan")
os.environ.setdefault("MARZBAN_PASSWORD", "demo")
os.environ.setdefault("GUIDE_SECRET", "falcon-guide-dev-secret")
os.environ.setdefault("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost")

from django.core.management import execute_from_command_line  # noqa: E402

if __name__ == "__main__":
    execute_from_command_line(["manage.py", *sys.argv[1:]])
