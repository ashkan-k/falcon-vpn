"""کاتالوگ خرید سرویس — حجمی / نامحدود، مدت و حجم‌ها.

پلن‌ها در جدول `plans` نگهداری می‌شوند (قابل ویرایش از پنل ادمین) و با
`bot_only = 1` از پلن‌های قدیمی فروشگاه جدا می‌شوند.
"""
from __future__ import annotations

from config import format_price_fa, to_fa_digits

# قیمت پیش‌فرض هر گیگابایت برای پلن‌های حجمی (قابل تنظیم از پنل ادمین)
DEFAULT_VOLUME_PRICE_PER_GB = 3000

CATEGORY_VOLUME = "volume"
CATEGORY_UNLIMITED = "unlimited"

CATEGORY_LABELS = {
    CATEGORY_VOLUME: "سرویس حجمی",
    CATEGORY_UNLIMITED: "سرویس نامحدود",
}
CATEGORY_EMOJI = {
    CATEGORY_VOLUME: "🟠",
    CATEGORY_UNLIMITED: "🔵",
}

DURATIONS: dict[str, tuple[int, ...]] = {
    CATEGORY_VOLUME: (1, 3, 6),
    CATEGORY_UNLIMITED: (1, 2, 3),
}

VOLUME_GB: dict[int, tuple[int, ...]] = {
    1: (10, 20, 30, 50, 100, 200),
    3: (50, 80, 100, 150, 200, 300),
    6: (100, 150, 200, 300, 400, 500),
}

UNLIMITED_MONTHS: tuple[int, ...] = DURATIONS[CATEGORY_UNLIMITED]

VOLUME_EMOJI = {
    10: "⚡",
    20: "🔥",
    30: "💎",
    50: "⭐",
    80: "🎯",
    100: "👑",
    150: "💠",
    200: "🏆",
    300: "🚀",
    400: "🌟",
    500: "🏅",
}

UNLIMITED_EMOJI = {1: "♾", 2: "♾", 3: "♾"}

# (id, gb, months, days, price, emoji)
# سیاست قیمت‌گذاری حجمی: هر گیگابایت برابر volume_price_per_gb (پیش‌فرض ۳٬۰۰۰ تومان)
VOLUME_SEED_BASE: list[tuple[str, int, int, int, str]] = [
    ("vol_10_1", 10, 1, 30, VOLUME_EMOJI[10]),
    ("vol_20_1", 20, 1, 30, VOLUME_EMOJI[20]),
    ("vol_30_1", 30, 1, 30, VOLUME_EMOJI[30]),
    ("vol_50_1", 50, 1, 30, VOLUME_EMOJI[50]),
    ("vol_100_1", 100, 1, 30, VOLUME_EMOJI[100]),
    ("vol_200_1", 200, 1, 30, VOLUME_EMOJI[200]),
    ("vol_50_3", 50, 3, 90, VOLUME_EMOJI[50]),
    ("vol_80_3", 80, 3, 90, VOLUME_EMOJI[80]),
    ("vol_100_3", 100, 3, 90, VOLUME_EMOJI[100]),
    ("vol_150_3", 150, 3, 90, VOLUME_EMOJI[150]),
    ("vol_200_3", 200, 3, 90, VOLUME_EMOJI[200]),
    ("vol_300_3", 300, 3, 90, VOLUME_EMOJI[300]),
    ("vol_100_6", 100, 6, 180, VOLUME_EMOJI[100]),
    ("vol_150_6", 150, 6, 180, VOLUME_EMOJI[150]),
    ("vol_200_6", 200, 6, 180, VOLUME_EMOJI[200]),
    ("vol_300_6", 300, 6, 180, VOLUME_EMOJI[300]),
    ("vol_400_6", 400, 6, 180, VOLUME_EMOJI[400]),
    ("vol_500_6", 500, 6, 180, VOLUME_EMOJI[500]),
]


def build_volume_plans(price_per_gb: int | None = None) -> list[tuple[str, int, int, int, int, str]]:
    """لیست پلن‌های حجمی را با قیمت هر گیگ داده‌شده می‌سازد."""
    per_gb = int(price_per_gb or DEFAULT_VOLUME_PRICE_PER_GB)
    result = []
    for pid, gb, months, days, emoji in VOLUME_SEED_BASE:
        price = gb * per_gb
        result.append((pid, gb, months, days, price, emoji))
    return result


# برای سازگاری با کد قدیمی، VOLUME_SEED را با قیمت پیش‌فرض پر می‌کنیم
VOLUME_SEED = build_volume_plans(DEFAULT_VOLUME_PRICE_PER_GB)

UNLIMITED_SEED: list[tuple[str, int, int, int, int, str]] = [
    ("unl_1", 0, 1, 30, 590_000, UNLIMITED_EMOJI[1]),
    ("unl_2", 0, 2, 60, 1_090_000, UNLIMITED_EMOJI[2]),
    ("unl_3", 0, 3, 90, 1_490_000, UNLIMITED_EMOJI[3]),
]

CATALOG_SEED = VOLUME_SEED + UNLIMITED_SEED

TRIAL_5G_PLAN_ID = "plan_trial_5g"
TRIAL_5G_GB = 5
TRIAL_5G_DAYS = 3


def catalog_plan_name(category: str, months: int, gb: int) -> str:
    duration = duration_label(months)
    if category == CATEGORY_UNLIMITED:
        return f"سرویس نامحدود — {duration}"
    return f"{to_fa_digits(gb)} گیگابایت — {duration}"


def duration_label(months: int) -> str:
    return f"{to_fa_digits(months)} ماهه"


def duration_days(months: int) -> int:
    return int(months) * 30


def category_emoji(category: str) -> str:
    return CATEGORY_EMOJI.get(category, "⚡")


def category_label(category: str) -> str:
    return CATEGORY_LABELS.get(category, category)


def is_unlimited(plan: dict | None) -> bool:
    return (plan or {}).get("category") == CATEGORY_UNLIMITED or int(
        (plan or {}).get("data_limit_gb") or 0
    ) <= 0


def plan_volume_label(plan: dict | None) -> str:
    """برچسب حجم در متن‌ها: «۱۰ گیگابایت» یا «نامحدود»."""
    if is_unlimited(plan):
        return "نامحدود"
    gb = int((plan or {}).get("data_limit_gb") or 0)
    return f"{to_fa_digits(gb)} گیگابایت"


def plan_short_volume(plan: dict | None) -> str:
    if is_unlimited(plan):
        return "نامحدود"
    return f"{to_fa_digits(int((plan or {}).get('data_limit_gb') or 0))} گیگ"


def plan_title(plan: dict | None) -> str:
    """عنوان خوانا برای فاکتور و پیام فعال‌سازی."""
    if not plan:
        return "—"
    return str(plan.get("name") or "").strip() or plan_short_volume(plan)


def plan_price_label(plan: dict | None) -> str:
    return f"{format_price_fa(int((plan or {}).get('price') or 0))} تومان"
