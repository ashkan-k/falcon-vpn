"""تنظیمات پروژه — خوانده‌شده از فایل .env"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env", override=True)


def _require(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"متغیر محیطی {name} تنظیم نشده است")
    return value


TOKEN: str = _require("BOT_TOKEN")

ADMIN_IDS: list[int] = [
    int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()
]

# گیرندگان اعلان‌ها (خطا/سفارش/رسید). پیش‌فرض همان ADMIN_IDS است؛
# با NOTIFY_IDS در .env می‌توان چند گیرندهٔ جدا معرفی کرد.
NOTIFY_IDS: list[int] = [
    int(x.strip()) for x in os.getenv("NOTIFY_IDS", "").split(",") if x.strip()
] or list(ADMIN_IDS)

# عضویت اجباری کانال (ربات باید ادمین کانال باشد)
CHANNEL_USERNAME = (os.getenv("CHANNEL_USERNAME") or "FalconVPNs").lstrip("@").strip()
CHANNEL_URL = (os.getenv("CHANNEL_URL") or f"https://t.me/{CHANNEL_USERNAME}").strip()
BOT_USERNAME = (os.getenv("BOT_USERNAME") or "FalconVPNs_bot").lstrip("@").strip()

# --- Marzban ---
def _normalize_marzban_url(raw: str) -> str:
    """آدرس پایه API — بدون /dashboard و بدون اسلش آخر."""
    url = raw.strip().rstrip("/")
    if url.endswith("/dashboard"):
        url = url[: -len("/dashboard")].rstrip("/")
    return url


MARZBAN_URL: str = _normalize_marzban_url(
    os.getenv("MARZBAN_URL", "https://ashkanmasoumian.com/dashboard/")
)
MARZBAN_USERNAME: str = os.getenv("MARZBAN_USERNAME", "ashkan")
MARZBAN_PASSWORD: str = os.getenv("MARZBAN_PASSWORD", "")

# --- ZarinPal ---
ZARINPAL_MERCHANT: str = os.getenv("ZARINPAL_MERCHANT", "")
ZARINPAL_CALLBACK: str = os.getenv("ZARINPAL_CALLBACK", "")

# --- کارت به کارت ---
CARD_NUMBER: str = os.getenv("CARD_NUMBER", "6037-9918-1234-5678")
CARD_HOLDER: str = os.getenv("CARD_HOLDER", "")

# --- پشتیبانی ---
SUPPORT_USERNAME: str = os.getenv("SUPPORT_USERNAME", "@FalconVPN_Support")
SUPPORT_EMAIL: str = os.getenv("SUPPORT_EMAIL", "support@falconvpn.com")

# --- صفحه راهنمای اتصال (روی پنل Django) ---
# آدرس عمومی همان پنل است؛ مسیر /s/<token>/ صفحه راهنما را نشان می‌دهد.
PUBLIC_GUIDE_BASE: str = (
    os.getenv("PUBLIC_GUIDE_BASE") or os.getenv("PUBLIC_BASE_URL") or "http://127.0.0.1:8010"
).strip().rstrip("/")

# کلید امضای لینک راهنما — باید با GUIDE_SECRET پنل یکی باشد
GUIDE_SECRET: str = os.getenv("GUIDE_SECRET", "falcon-guide-dev-secret")


# --- دیتابیس SQLite (مشترک با پنل ادمین) ---
DB_PATH: Path = Path(
    os.getenv(
        "DB_PATH",
        str(Path(__file__).resolve().parent.parent / "data" / "bot.db"),
    )
)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

# پوشه مشترک رسیدها (با پنل ادمین)
RECEIPTS_DIR: Path = Path(
    os.getenv(
        "RECEIPTS_DIR",
        str(Path(__file__).resolve().parent.parent / "media" / "receipts"),
    )
)
RECEIPTS_DIR.mkdir(parents=True, exist_ok=True)


_FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def to_fa_digits(value: object) -> str:
    return str(value).translate(_FA_DIGITS)


def format_price(amount: int | float) -> str:
    try:
        return f"{int(amount):,}"
    except (TypeError, ValueError):
        return "0"


def format_price_fa(amount: int | float) -> str:
    """قیمت با جداکننده هزارگان و ارقام فارسی."""
    return to_fa_digits(format_price(amount))


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS
