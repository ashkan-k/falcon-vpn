"""توابع کمکی"""
from __future__ import annotations

import html
import re
import secrets
import string
from datetime import datetime
from urllib.parse import urlparse

import jdatetime

from config import format_price_fa, to_fa_digits

_DIRECT_SCHEMES = ("vless://", "vmess://", "trojan://", "ss://", "hy2://", "hysteria://")


def generate_marzban_username(user_id: int) -> str:
    """ساخت یک نام کاربری یکتا برای Marzban (حداکثر ۳۲ کاراکتر)."""
    suffix = "".join(secrets.choice(string.ascii_lowercase + string.digits) for _ in range(4))
    return build_marzban_username(user_id, suffix)


_RANDOM_WORDS = (
    "falcon",
    "sky",
    "cloud",
    "storm",
    "wind",
    "rocket",
    "star",
    "moon",
    "sun",
    "river",
    "ocean",
    "tiger",
    "lion",
    "eagle",
    "wolf",
    "hawk",
    "fox",
    "bear",
    "panda",
    "comet",
    "nova",
    "orbit",
    "pulse",
    "flash",
    "bolt",
    "wave",
    "peak",
    "stone",
    "iron",
    "gold",
    "silver",
)


# سقف یوزرنیم Marzban: ۳ تا ۳۲ کاراکتر (a-z, 0-9, _)
MARZBAN_USERNAME_MAX = 32


def marzban_name_prefix(user_id: int) -> str:
    return f"falcon_{int(user_id)}_"


def max_config_name_length(user_id: int, *, reserve_suffix: int = 2) -> int:
    """حداکثر طول نام سفارشی تا یوزرنیم نهایی از ۳۲ کاراکتر Marzban رد نشود.

    ``reserve_suffix`` برای رقم‌های تعداد/تلاش مجدد (مثلاً name2) جا می‌گذارد.
    """
    room = MARZBAN_USERNAME_MAX - len(marzban_name_prefix(user_id)) - max(0, int(reserve_suffix))
    return max(2, min(20, room))


def build_marzban_username(user_id: int, suffix: str) -> str:
    """یوزرنیم Marzban را با برش امن پسوند تا سقف ۳۲ کاراکتر می‌سازد."""
    prefix = marzban_name_prefix(user_id)
    budget = max(0, MARZBAN_USERNAME_MAX - len(prefix))
    cleaned = re.sub(r"[^a-z0-9_]", "", (suffix or "").strip().lower())[:budget]
    return f"{prefix}{cleaned}"


def random_config_name(max_len: int = 12) -> str:
    """یک نام انگلیسی خوانا و معتبر برای کانفیگ (فقط حروف a-z).

    پیش‌فرض کوتاه‌تر از ۲۰ است تا با پیشوند ``falcon_{telegram_id}_``
    از سقف ۳۲ کاراکتر Marzban رد نشود.
    """
    limit = max(2, min(20, int(max_len or 12)))
    first = secrets.choice(_RANDOM_WORDS)
    second = secrets.choice([w for w in _RANDOM_WORDS if w != first])
    name = f"{first}{second}"
    if len(name) < limit:
        name += secrets.choice(string.ascii_lowercase)
    return name[:limit]


def sanitize_config_name(raw: str, *, max_len: int = 20) -> str | None:
    """نام کانفیگ: حروف انگلیسی a-z، عدد 0-9 و زیرخط (_).

    فارسی و بقیه نمادها رد می‌شوند. اگر نام معتبر ولی بلندتر از سقف مجاز
    (به‌خاطر محدودیت ۳۲ کاراکتر یوزرنیم Marzban) باشد، تا ``max_len`` بریده می‌شود.
    """
    limit = max(2, min(20, int(max_len or 20)))
    text = (raw or "").strip().lower()
    # فقط a-z / 0-9 / _ — بدون محدودیت طول در این مرحله
    if not text or not re.fullmatch(r"[a-z0-9_]+", text):
        return None
    if len(text) < 2:
        return None
    # سقف طول به‌خاطر پیشوند falcon_{telegram_id}_
    text = text[:limit]
    # فقط زیرخط نباشد؛ حداقل یک حرف یا عدد لازم است
    if not re.search(r"[a-z0-9]", text):
        return None
    # «trial» نام رزرو شده برای سرویس تست رایگان است (برای جلوگیری از اشتباه در شناسایی)
    if text.startswith("trial"):
        return None
    return text


def bytes_to_gb(b: int | float) -> float:
    return round(b / (1024 ** 3), 2)


def fmt_gb(value: int | float | None) -> str:
    """نمایش حجم با ارقام فارسی و یک رقم اعشار در صورت نیاز."""
    number = round(float(value or 0), 2)
    text = f"{number:.2f}".rstrip("0").rstrip(".")
    return to_fa_digits(text.replace(".", "٫"))


def days_left(expire_ts: int | float | None) -> int | None:
    """روزهای باقی‌ماندهٔ سرویس (گرد به بالا، حداقل صفر)."""
    if not expire_ts:
        return None
    import math

    remaining = float(expire_ts) - datetime.now().timestamp()
    return max(0, int(math.ceil(remaining / 86400)))


def traffic_bar(used: int, total: int, width: int = 10) -> str:
    """نوار مصرف ساده برای نمایش در تلگرام."""
    if total <= 0:
        return "♾ نامحدود"
    ratio = min(1.0, max(0.0, used / total))
    filled = int(round(ratio * width))
    return "".join("█" if i < filled else "░" for i in range(width))


RLM = "\u200f"  # Right-to-Left Mark
LRI = "\u2066"  # Left-to-Right Isolate
PDI = "\u2069"  # Pop Directional Isolate


def rtl(text: str) -> str:
    """متن فارسی را راست‌چین می‌کند.

    هر خط جداگانه با RLM شروع می‌شود؛ چون تلگرام هر خط را یک پاراگراف
    مستقل می‌بیند و یک نشانهٔ ابتدای متن برای خطوط بعد کافی نیست. بدون این
    کار، خطوطی مثل «🧾 تراکنش های من» ممکن است چپ‌به‌راست و برعکس رندر شوند.
    """
    if not text:
        return text
    return "\n".join(f"{RLM}{line}" if line else line for line in text.split("\n"))


def ltr_mark(text: str) -> str:
    """نگه‌داشتن ترتیب عدد/تاریخ در متن RTL بدون جابه‌جا شدن خط.

    با LRI/PDI یک ایزولهٔ چپ‌به‌راست می‌سازیم تا تاریخ و عدد دقیقاً به همان
    ترتیب منطقی (اول تاریخ، بعد ساعت) و چپ‌به‌راست نمایش داده شوند. RLM که
    قبلاً استفاده می‌شد فقط جهت پاراگراف را عوض می‌کرد و ترتیب اجزای عددی را
    تضمین نمی‌کرد.
    """
    value = str(text or "").strip()
    if not value or value == "—":
        return value or "—"
    return f"{LRI}{value}{PDI}"


def to_shamsi(dt: datetime | int | float | None) -> str:
    """تبدیل تاریخ میلادی یا timestamp به شمسی (تاریخ سپس ساعت، LTR، ارقام فارسی)."""
    if dt is None:
        return "—"
    if isinstance(dt, (int, float)):
        dt = datetime.fromtimestamp(dt)
    jdt = jdatetime.datetime.fromgregorian(datetime=dt)
    return ltr_mark(to_fa_digits(jdt.strftime("%Y/%m/%d %H:%M")))


def is_trial_username(username: str | None) -> bool:
    """آیا این کانفیگ، یکی از سرویس‌های تست رایگان است؟ (۵۰۰ مگ یا هدیه ۵ گیگ)"""
    return bool(re.search(r"_trial\d*$", str(username or "").strip(), re.IGNORECASE))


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

    def rank(link: str) -> tuple[int, int, int, int]:
        lower = link.lower()
        return (
            ":443?" in lower or ":443#" in lower,
            "security=reality" in lower,
            # بدون Vision سازگاری بهتری روی کلاینت‌های مختلف دارد
            "flow=xtls-rprx-vision" not in lower,
            "sni=www.cloudflare.com" in lower or "sni=www.google.com" in lower,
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
    location: str | None = None,
    guide_url: str | None = None,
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

    location_block = f"📍 لوکیشن: <b>{html.escape(location)}</b>\n" if location else ""
    guide_block = ""
    if guide_url:
        guide_block = (
            f"\n🧭 <b>راهنمای اتصال:</b>\n{html.escape(guide_url, quote=False)}\n"
        )

    volume = volume_label or f"{data_limit_gb} GB"
    return rtl(
        f"✅ <b>اشتراک شما فعال شد!</b>\n\n"
        f"📦 پلن: <b>{plan_name}</b>\n"
        f"📊 حجم: <b>{volume}</b>\n"
        f"📅 مدت: <b>{days} روز</b>\n"
        f"{location_block}"
        f"👤 یوزرنیم پنل: <code>{marzban_username}</code>\n"
        + invoice_block
        + "\n"
        f"🔗 <b>لینک اتصال شما</b>\n"
        f"روی لینک بزنید تا کپی شود:\n"
        f"{link_block}\n"
        + guide_block
        + "\n"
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
    """منوی اصلی؛ دکمه تست همیشه هست تا کاربر پیام دعوت را ببیند."""
    from utils.keyboard import main_menu_keyboard

    return main_menu_keyboard(user_id, show_trial=True)
