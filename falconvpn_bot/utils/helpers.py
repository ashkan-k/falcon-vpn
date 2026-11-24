"""توابع کمکی"""
from __future__ import annotations

import html
import secrets
import string
from datetime import datetime
from urllib.parse import urlparse

import jdatetime

_DIRECT_SCHEMES = ("vless://", "vmess://", "trojan://", "ss://", "hy2://", "hysteria://")


def generate_marzban_username(user_id: int) -> str:
    """ساخت یک نام کاربری یکتا برای Marzban"""
    suffix = "".join(secrets.choice(string.ascii_lowercase + string.digits) for _ in range(4))
    return f"falcon_{user_id}_{suffix}"


def sanitize_config_name(raw: str) -> str | None:
    """نام کانفیگ: فقط حروف انگلیسی a-z، بدون عدد و فارسی و نماد."""
    import re

    text = (raw or "").strip().lower()
    if not text or not re.fullmatch(r"[a-z]{2,20}", text):
        return None
    return text


def bytes_to_gb(b: int | float) -> float:
    return round(b / (1024 ** 3), 2)


def ltr_mark(text: str) -> str:
    """نگه‌داشتن ترتیب چپ‌به‌راست در متن RTL تلگرام (مثلاً تاریخ سپس ساعت)."""
    value = (text or "").strip()
    if not value or value == "—":
        return value or "—"
    return f"\u2066{value}\u2069"


def to_shamsi(dt: datetime | int | float | None) -> str:
    """تبدیل تاریخ میلادی یا timestamp به شمسی (تاریخ سپس ساعت، LTR)."""
    if dt is None:
        return "—"
    if isinstance(dt, (int, float)):
        dt = datetime.fromtimestamp(dt)
    jdt = jdatetime.datetime.fromgregorian(datetime=dt)
    return ltr_mark(jdt.strftime("%Y/%m/%d %H:%M"))


def normalize_subscription_url(raw: str, base_url: str) -> str | None:
    """لینک اشتراک واقعی را به یک آدرس کامل تبدیل می‌کند.

    فقط مسیرهایی که `/sub/` دارند قبول می‌شوند. لینک مستقیم پروتکل ساخته نمی‌شود.
    """
    value = (raw or "").strip()
    if not value:
        return None
    lower = value.lower()
    if lower.startswith(_DIRECT_SCHEMES):
        return None
    if "/sub/" not in value:
        return None

    if lower.startswith(("http://", "https://")):
        parsed = urlparse(value)
        if "/sub/" not in (parsed.path or ""):
            return None
        return value

    if value.startswith("/"):
        base = (base_url or "").strip().rstrip("/")
        if not base.startswith(("http://", "https://")):
            return None
        return f"{base}{value}"
    return None


def extract_direct_link(user_data: dict | None) -> str | None:
    """بهترین لینک vless آمادهٔ کپی را از پاسخ Marzban برمی‌گرداند."""
    if not user_data:
        return None
    vless = [
        link.strip()
        for link in (user_data.get("links") or [])
        if isinstance(link, str) and link.strip().lower().startswith("vless://")
    ]
    if not vless:
        return None

    def rank(link: str) -> tuple[int, int, int]:
        lower = link.lower()
        return (
            ":443?" in lower or ":443#" in lower,
            "flow=xtls-rprx-vision" in lower,
            "security=reality" in lower,
        )

    return max(vless, key=rank)


def extract_subscription_url(user_data: dict | None, base_url: str) -> str | None:
    """از پاسخ Marzban فقط Subscription URL همان کاربر را برمی‌گرداند."""
    if not user_data:
        return None

    candidates: list[str] = []
    sub = user_data.get("subscription_url")
    if isinstance(sub, str):
        candidates.append(sub)
    for link in user_data.get("links") or []:
        if isinstance(link, str):
            candidates.append(link)

    for raw in candidates:
        normalized = normalize_subscription_url(raw, base_url)
        if normalized:
            return normalized
    return None


def build_activation_message(
    *,
    plan_name: str,
    data_limit_gb: int,
    days: int,
    marzban_username: str,
    direct_link: str | None,
    invoice_number: str | None = None,
    volume_label: str | None = None,
) -> str:
    """متن پیام موفقیت خرید؛ لینک vless آمادهٔ کپی در برنامه."""
    if direct_link:
        link_block = f"<code>{html.escape(direct_link, quote=False)}</code>"
    else:
        link_block = (
            "⚠️ لینک اتصال از سرور دریافت نشد.\n"
            "لطفاً با پشتیبانی تماس بگیرید تا لینک اختصاصی برایتان ارسال شود."
        )

    invoice_block = ""
    if invoice_number:
        invoice_block = (
            f"🧾 <b>شماره پیگیری سفارش:</b> <code>{html.escape(invoice_number)}</code>\n"
            f"<i>این کد را برای پیگیری خرید یا پشتیبانی نگه دارید.</i>\n"
        )

    volume = volume_label or f"{data_limit_gb} GB"
    return (
        f"✅ <b>اشتراک شما فعال شد!</b>\n\n"
        f"📦 پلن: <b>{plan_name}</b>\n"
        f"📊 حجم: <b>{volume}</b>\n"
        f"📅 مدت: <b>{days} روز</b>\n"
        f"👤 یوزرنیم پنل: <code>{marzban_username}</code>\n"
        + invoice_block
        + "\n"
        f"🔗 <b>لینک اتصال شما</b>\n"
        f"روی لینک بزنید تا کپی شود:\n"
        f"{link_block}\n\n"
        f"📱 <b>نحوه اتصال:</b>\n"
        f"۱. برنامه را نصب کنید "
        f"(اندروید: v2rayNG، آیفون: Streisand، ویندوز: v2rayN)\n"
        f"۲. لینک بالا را کپی کنید یا QR کد را اسکن کنید\n"
        f"۳. در برنامه Import from clipboard / Scan QR را بزنید و وصل شوید\n\n"
        f"🦅 با تشکر از انتخاب شما — Falcon VPN"
    )


def format_traffic(used: int, total: int) -> str:
    """فرمت نمایش ترافیک"""
    used_gb = bytes_to_gb(used)
    total_gb = bytes_to_gb(total)
    remaining_gb = max(0, total_gb - used_gb)
    return (
        f"📊 حجم کل: {total_gb} GB\n"
        f"📥 مصرف‌شده: {used_gb} GB\n"
        f"📦 باقی‌مانده: {remaining_gb} GB"
    )


async def user_menu_keyboard(db, user_id: int):
    """منوی اصلی؛ دکمه تست رایگان فقط اگر هنوز استفاده نشده باشد."""
    from utils.keyboard import main_menu_keyboard

    used = await db.has_used_trial(user_id)
    return main_menu_keyboard(user_id, show_trial=not used)
