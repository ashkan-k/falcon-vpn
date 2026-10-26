"""تبدیل تاریخ میلادی به شمسی، بدون وابستگی اضافه."""
from __future__ import annotations

from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
_TEHRAN = ZoneInfo("Asia/Tehran")
_UTC = timezone.utc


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


def _to_tehran(value: datetime) -> datetime:
    """زمان ذخیره‌شده روی سرور UTC است؛ برای نمایش به ساعت ایران تبدیل می‌شود."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=_UTC)
    return value.astimezone(_TEHRAN)


def format_jalali(value, kind: str = "datetime") -> str:
    if not value:
        return "—"
    if isinstance(value, datetime):
        current = _to_tehran(value)
    elif isinstance(value, date):
        current = datetime(value.year, value.month, value.day, tzinfo=_TEHRAN)
    else:
        return str(value)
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
    return text.translate(_DIGITS)
