"""تبدیل تاریخ میلادی به شمسی، بدون وابستگی اضافه.

نمایش پنل: همیشه شمسی، ارقام فارسی، چپ‌به‌راست، اول تاریخ بعد ساعت.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from django.utils.html import format_html
from django.utils.safestring import SafeString

_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_TEHRAN = ZoneInfo("Asia/Tehran")
_UTC = timezone.utc
LRI = "\u2066"  # Left-to-Right Isolate
PDI = "\u2069"  # Pop Directional Isolate


def to_jalali(gy: int, gm: int, gd: int) -> tuple[int, int, int]:
    g_days = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = (
        355666
        + (365 * gy)
        + ((gy2 + 3) // 4)
        - ((gy2 + 99) // 100)
        + ((gy2 + 399) // 400)
        + gd
        + g_days[gm - 1]
    )
    jy = -1595 + 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm = 1 + days // 31
        jd = 1 + (days % 31)
    else:
        jm = 7 + (days - 186) // 30
        jd = 1 + ((days - 186) % 30)
    return jy, jm, jd


def from_jalali(jy: int, jm: int, jd: int) -> tuple[int, int, int]:
    jy += 1595
    days = -355668 + (365 * jy) + (jy // 33) * 8 + ((jy % 33) + 3) // 4 + jd
    days += (jm - 1) * 31 if jm < 7 else (jm - 7) * 30 + 186
    gy = 400 * (days // 146097)
    days %= 146097
    if days > 36524:
        days -= 1
        gy += 100 * (days // 36524)
        days %= 36524
        if days >= 365:
            days += 1
    gy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        gy += (days - 1) // 365
        days = (days - 1) % 365
    gd = days + 1
    leap = gy % 4 == 0 and (gy % 100 != 0 or gy % 400 == 0)
    months = [0, 31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    gm = 1
    while gm <= 12 and gd > months[gm]:
        gd -= months[gm]
        gm += 1
    return gy, gm, gd


def jalali_month_start(day: date) -> date:
    jy, jm, _jd = to_jalali(day.year, day.month, day.day)
    gy, gm, gd = from_jalali(jy, jm, 1)
    return date(gy, gm, gd)


def _parse_datetime(value) -> datetime | date | None:
    """پشتیبانی از datetime/date/timestamp/رشتهٔ SQLite."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return value
    if isinstance(value, (int, float)):
        # timestamp مرزیان/یونیکس معمولاً UTC است
        return datetime.fromtimestamp(float(value), tz=_UTC)
    text = str(value).strip()
    if not text:
        return None
    for fmt in (
        "%Y-%m-%d %H:%M:%S.%f",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f%z",
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d",
    ):
        try:
            parsed = datetime.strptime(text.replace("Z", "+0000"), fmt)
            return parsed
        except ValueError:
            continue
    return None


def _to_tehran(value: datetime, *, sqlite_local: bool = True) -> datetime:
    """زمان نمایش همیشه Asia/Tehran.

    جدول‌های مشترک ربات در SQLite با ``datetime('now','localtime')`` ساعت
    دیوار تهران را می‌نویسند. Django با ``USE_TZ`` همان مقدار را به‌اشتباه
    ``+00:00`` برچسب می‌زند؛ اگر ``astimezone`` کنیم ساعت ۳٫۵ جلو می‌افتد.
    برای این فیلدها ``sqlite_local=True`` (پیش‌فرض) فقط برچسب را به تهران
    عوض می‌کند. برای timestamp واقعی UTC (مثل انقضای Marzban) باید
    ``sqlite_local=False`` بگذارید تا تبدیل واقعی انجام شود.
    """
    if sqlite_local:
        return datetime(
            value.year,
            value.month,
            value.day,
            value.hour,
            value.minute,
            value.second,
            value.microsecond,
            tzinfo=_TEHRAN,
        )
    if value.tzinfo is None:
        value = value.replace(tzinfo=_UTC)
    return value.astimezone(_TEHRAN)


def format_jalali(
    value,
    kind: str = "datetime",
    *,
    isolate: bool = True,
    western_digits: bool = False,
    sqlite_local: bool = True,
) -> str:
    """خروجی متنی شمسی.

    - ``datetime``: ۱۴۰۵/۰۹/۱۲ ۱۵:۱۲
    - ``date``: ۱۴۰۵/۰۹/۱۲
    - ``short``: ۰۹/۱۲ ۱۵:۱۲
    - ``day``: ۰۹/۱۲

    با ``isolate=True`` (پیش‌فرض) داخل LRI/PDI قرار می‌گیرد تا در صفحهٔ RTL
    ترتیب «اول تاریخ، بعد ساعت» حفظ شود.
    """
    parsed = _parse_datetime(value)
    if parsed is None:
        return "—"
    if isinstance(parsed, datetime):
        current = _to_tehran(parsed, sqlite_local=sqlite_local)
    else:
        current = datetime(parsed.year, parsed.month, parsed.day, tzinfo=_TEHRAN)
    jy, jm, jd = to_jalali(current.year, current.month, current.day)
    date_text = f"{jy:04d}/{jm:02d}/{jd:02d}"
    clock = f"{current.hour:02d}:{current.minute:02d}"
    if kind == "date":
        text = date_text
    elif kind == "short":
        text = f"{jm:02d}/{jd:02d} {clock}"
    elif kind == "day":
        text = f"{jm:02d}/{jd:02d}"
    else:
        text = f"{date_text} {clock}"
    if not western_digits:
        text = text.translate(_DIGITS)
    if isolate and text and text != "—":
        return f"{LRI}{text}{PDI}"
    return text


def format_jalali_html(
    value,
    kind: str = "datetime",
    *,
    sqlite_local: bool = True,
) -> SafeString | str:
    """نسخهٔ HTML امن با ``dir=ltr`` برای تمپلیت‌ها و فیلدهای از پیش‌رندر شده."""
    text = format_jalali(value, kind, isolate=False, sqlite_local=sqlite_local)
    if not text or text == "—":
        return text
    return format_html('<span class="date-ltr" dir="ltr">{}</span>', text)
