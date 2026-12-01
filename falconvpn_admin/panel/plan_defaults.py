"""پیش‌فرض‌های پلن و تنظیمات ربات — فقط کلیدهای خالی seed می‌شوند."""

DEFAULT_PLANS = [
    # data_limit_gb=0؛ حجم واقعی ۵۰۰MB در helpers پلن آزمایشی اعمال می‌شود
    ("plan_trial_500m", "تست رایگان ۵۰۰ مگابایت", 0, 3, 0, "🎁", 0),
    ("plan_5g", "۵ گیگابایت — ۱ ماهه", 5, 30, 45_000, "🌱", 1),
    ("plan_10g", "۱۰ گیگابایت — ۱ ماهه", 10, 30, 85_000, "⚡", 2),
    ("plan_15g", "۱۵ گیگابایت — ۱ ماهه", 15, 30, 105_000, "🚀", 3),
    ("plan_20g", "۲۰ گیگابایت — ۱ ماهه", 20, 30, 140_000, "🔥", 4),
    ("plan_30g", "۳۰ گیگابایت — ۱ ماهه", 30, 30, 210_000, "💎", 5),
    ("plan_40g", "۴۰ گیگابایت — ۱ ماهه", 40, 30, 270_000, "🎯", 6),
    ("plan_50g", "۵۰ گیگابایت — ۱ ماهه", 50, 30, 325_000, "⭐", 7),
    ("plan_75g", "۷۵ گیگابایت — ۱ ماهه", 75, 30, 475_000, "🚀", 8),
    ("plan_100g", "۱۰۰ گیگابایت — ۱ ماهه", 100, 30, 600_000, "👑", 9),
    ("plan_150g", "۱۵۰ گیگابایت — ۱ ماهه", 150, 30, 850_000, "💠", 10),
    ("plan_200g", "۲۰۰ گیگابایت — ۱ ماهه", 200, 30, 1_100_000, "🏆", 11),
]

DEFAULT_SETTINGS = {
    "shop_enabled": "1",
    "online_payment_enabled": "1",
    "card_payment_enabled": "1",
    "card_number": "",
    "card_holder": "",
    "support_username": "@FalconVPN_Support",
    "support_email": "support@falconvpn.com",
    "support_text": "",
    "welcome_message": (
        "🦅 <b>به Falcon VPN خوش آمدید!</b>\n\n"
        "سلام {name} عزیز 👋\n\n"
        "با ما اینترنت آزاد، سریع و امن رو تجربه کنید.\n\n"
        "🎁 <b>هدیه خوش‌آمدگویی:</b> یک‌بار می‌توانید "
        "<b>۵۰۰ مگابایت تست رایگان</b> بگیرید و کیفیت سرویس را امتحان کنید "
        "— از دکمه «تست رایگان ۵۰۰ مگ» در منو استفاده کنید.\n\n"
        "از منوی پایین گزینه مورد نظرتون رو انتخاب کنید:"
    ),
    "help_message": "",
    "maintenance_mode": "0",
    "maintenance_message": "🛠 ربات موقتاً در حال به‌روزرسانی است. لطفاً کمی بعد دوباره تلاش کنید.",
    "zarinpal_merchant": "",
    "wp_site_url": "",
    "wp_sync_secret": "",
    "referral_enabled": "1",
    "referral_percent": "10",
}

SETTING_KEYS = list(DEFAULT_SETTINGS.keys())


def ensure_plans_table() -> None:
    from django.db import connection

    with connection.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS plans (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                data_limit_gb INTEGER NOT NULL,
                days INTEGER NOT NULL DEFAULT 30,
                price INTEGER NOT NULL,
                emoji TEXT DEFAULT '⚡',
                is_active INTEGER DEFAULT 1,
                sort_order INTEGER DEFAULT 0
            )
            """
        )
        # ستون‌های جدید (نوع/مدت/منبع) — ممکن است ربات هنوز ALTER نکرده باشد
        cur.execute("PRAGMA table_info(plans)")
        columns = {row[1] for row in cur.fetchall()}
        if "category" not in columns:
            cur.execute("ALTER TABLE plans ADD COLUMN category TEXT DEFAULT 'volume'")
        if "months" not in columns:
            cur.execute("ALTER TABLE plans ADD COLUMN months INTEGER DEFAULT 1")
        if "bot_only" not in columns:
            cur.execute("ALTER TABLE plans ADD COLUMN bot_only INTEGER DEFAULT 0")
        cur.execute(
            "UPDATE plans SET category='trial' WHERE id IN ('plan_trial_500m','plan_trial_5g')"
        )
        cur.execute("UPDATE plans SET months=1 WHERE months IS NULL OR months = 0")


def seed_default_plans() -> None:
    """پلن‌های جاافتاده را اضافه می‌کند و قیمت یا نام پلن‌های موجود را عوض نمی‌کند."""
    from django.db import IntegrityError
    from django.db.models import F

    from .models import Plan

    ensure_plans_table()
    existing = set(Plan.objects.values_list("id", flat=True))
    for plan_id, name, gb, days, price, emoji, sort_order in DEFAULT_PLANS:
        if plan_id in existing:
            continue
        if plan_id == "plan_15g":
            # جای خالی بین ۱۰ و ۲۰ گیگ؛ فقط اگر ترتیب قدیمی هنوز سر جایش باشد
            Plan.objects.filter(id="plan_30g", sort_order=4).update(sort_order=5)
            Plan.objects.filter(id="plan_20g", sort_order=3).update(sort_order=F("sort_order") + 1)
        try:
            Plan.objects.create(
                id=plan_id,
                name=name,
                data_limit_gb=gb,
                days=days,
                price=price,
                emoji=emoji,
                is_active=True,
                sort_order=sort_order,
            )
        except IntegrityError:
            continue


def ensure_bot_settings_table() -> None:
    """جدول bot_settings را در صورت نبودن می‌سازد."""
    from django.db import connection

    with connection.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS bot_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL DEFAULT '',
                updated_at TEXT DEFAULT (datetime('now','localtime'))
            )
            """
        )


def seed_default_settings() -> None:
    from django.conf import settings as dj_settings

    from .models import BotSetting
    from .payment_cards import migrate_legacy_single_card
    from .referral import ensure_referral_schema

    ensure_bot_settings_table()
    ensure_referral_schema()
    defaults = dict(DEFAULT_SETTINGS)
    # اگر env پنل مقدار کارت داشت، برای seed اولیه استفاده کن
    card = getattr(dj_settings, "CARD_NUMBER", "") or ""
    holder = getattr(dj_settings, "CARD_HOLDER", "") or ""
    if card:
        defaults["card_number"] = card
    if holder:
        defaults["card_holder"] = holder

    existing = set(BotSetting.objects.values_list("key", flat=True))
    for key, value in defaults.items():
        if key in existing:
            continue
        BotSetting.put(key, value)
    migrate_legacy_single_card()
