"""کیبوردهای ربات — منوی پایین صفحه و دکمه‌های شیشه‌ای (Inline)."""
from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup

from config import format_price_fa, is_admin, to_fa_digits
from utils.catalog import (
    CATEGORY_LABELS,
    category_emoji,
    category_label,
    duration_label,
    plan_short_volume,
)

# برچسب دکمه‌های منوی اصلی
BTN_BUY = "🛒 خرید سرویس"
BTN_SERVICES = "🔗 سرویس های من"
BTN_TRIAL = "🎁 تست رایگان ۵۰۰ مگ"
BTN_DASHBOARD = "📊 داشبورد من"
BTN_SUPPORT = "📞 پشتیبانی"
BTN_WALLET = "💰 کیف پول و دعوت"
BTN_HELP = "ℹ️ راهنما"
BTN_NO_DISCOUNT = "بدون کد تخفیف"
BTN_NO_REFERRAL = "کد دعوت ندارم"
BTN_ADMIN = "🛠 پنل ادمین"
BTN_BACK = "🔙 بازگشت"

# دکمه‌های پرداخت (متن‌های قدیمی برای سازگاری)
BTN_PAY_ONLINE = "💳 پرداخت آنلاین"
BTN_PAY_CARD = "🏦 کارت به کارت"
BTN_PAY_WALLET = "💰 پرداخت از کیف پول"
BTN_CANCEL_ORDER = "❌ لغو سفارش"
BTN_CANCEL = "❌ انصراف"
BTN_RENEW = "🔄 تمدید اشتراک"

# دکمه‌های ادمین
BTN_ADMIN_STATS = "📊 آمار"
BTN_ADMIN_USERS = "👥 لیست کاربران"
BTN_ADMIN_BROADCAST = "📨 ارسال همگانی"
BTN_ADMIN_PENDING = "✅ تایید پرداخت"

# سازگاری با کدهای قدیمی
BTN_RESELLER = BTN_WALLET
BTN_PAY_BALANCE = BTN_PAY_WALLET


def main_menu_keyboard(
    user_id: int | None = None,
    *,
    show_trial: bool = True,
) -> ReplyKeyboardMarkup:
    rows = []
    if show_trial:
        rows.append([BTN_TRIAL])
    rows.extend(
        [
            [BTN_BUY, BTN_SERVICES],
            [BTN_DASHBOARD, BTN_WALLET],
            [BTN_SUPPORT, BTN_HELP],
        ]
    )
    if user_id is not None and is_admin(user_id):
        rows.append([BTN_ADMIN])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True)


def home_inline_keyboard() -> InlineKeyboardMarkup:
    """دکمه شیشه‌ای صفحه اصلی — بالای منوی پایین."""
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🔗 سرویس های من", callback_data="svc:list"),
                InlineKeyboardButton("🛒 خرید سرویس", callback_data="buy:home"),
            ]
        ]
    )


# ───── خرید سرویس ─────


def buy_categories_keyboard(*, renew: bool = False) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                f"{category_emoji('volume')} سرویس حجمی", callback_data="buy:cat:volume"
            ),
            InlineKeyboardButton(
                f"{category_emoji('unlimited')} سرویس نامحدود",
                callback_data="buy:cat:unlimited",
            ),
        ]
    ]
    rows.append(
        [
            InlineKeyboardButton(
                "❌ انصراف" if renew else "🔙 بازگشت به منو",
                callback_data="buy:cancel",
            )
        ]
    )
    return InlineKeyboardMarkup(rows)


def buy_durations_keyboard(category: str, durations: tuple[int, ...]) -> InlineKeyboardMarkup:
    buttons = [
        InlineKeyboardButton(
            f"🤔 {duration_label(months)}", callback_data=f"buy:mon:{category}:{months}"
        )
        for months in durations
    ]
    rows = [[btn] for btn in buttons]
    rows.append([InlineKeyboardButton("🔙 بازگشت", callback_data="buy:back:cat")])
    return InlineKeyboardMarkup(rows)


def buy_volume_keyboard(category: str, months: int, plans: list[dict]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    chunk: list[InlineKeyboardButton] = []
    for plan in plans:
        chunk.append(
            InlineKeyboardButton(
                f"{plan.get('emoji') or '⚡'} {plan_short_volume(plan)} · "
                f"{format_price_fa(plan.get('price') or 0)}",
                callback_data=f"buy:plan:{plan['id']}",
            )
        )
        if len(chunk) == 2:
            rows.append(chunk)
            chunk = []
    if chunk:
        rows.append(chunk)
    rows.append(
        [
            InlineKeyboardButton(
                "🔙 بازگشت به مدت‌ها", callback_data=f"buy:back:mon:{category}"
            )
        ]
    )
    return InlineKeyboardMarkup(rows)


def buy_quantity_keyboard() -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton("۱", callback_data="buy:qty:1"),
            InlineKeyboardButton("۲", callback_data="buy:qty:2"),
            InlineKeyboardButton("۳", callback_data="buy:qty:3"),
        ],
        [
            InlineKeyboardButton("۴", callback_data="buy:qty:4"),
            InlineKeyboardButton("۵", callback_data="buy:qty:5"),
            InlineKeyboardButton("✏️ بیشتر", callback_data="buy:qty:more"),
        ],
        [InlineKeyboardButton("❌ انصراف", callback_data="buy:cancel")],
    ]
    return InlineKeyboardMarkup(rows)


def buy_servers_keyboard(servers: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    for server in servers:
        label = server.get("location") or server.get("name") or "سرور"
        rows.append(
            [
                InlineKeyboardButton(
                    f"📍 {label}", callback_data=f"buy:srv:{int(server['id'])}"
                )
            ]
        )
    rows.append([InlineKeyboardButton("❌ انصراف", callback_data="buy:cancel")])
    return InlineKeyboardMarkup(rows)


def config_name_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🎲 نام تصادفی", callback_data="buy:name:random")],
            [InlineKeyboardButton("❌ انصراف", callback_data="buy:cancel")],
        ]
    )


def payment_inline_keyboard(
    *,
    online_enabled: bool = True,
    card_enabled: bool = True,
    wallet_enabled: bool = True,
) -> InlineKeyboardMarkup:
    rows = []
    if card_enabled:
        rows.append([InlineKeyboardButton("🏦 کارت به کارت", callback_data="pay:card")])
    if online_enabled:
        rows.append([InlineKeyboardButton("💳 درگاه پرداخت", callback_data="pay:online")])
    if wallet_enabled:
        rows.append(
            [InlineKeyboardButton("💰 پرداخت از موجودی", callback_data="pay:wallet")]
        )
    rows.append([InlineKeyboardButton("❌ لغو سفارش", callback_data="pay:cancel")])
    return InlineKeyboardMarkup(rows)


# ───── داشبورد ─────


def dashboard_inline_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("➕ افزایش موجودی", callback_data="dash:topup"),
                InlineKeyboardButton("🧾 تراکنش های من", callback_data="dash:tx"),
            ]
        ]
    )


def wallet_inline_keyboard() -> InlineKeyboardMarkup:
    """دکمه‌های شیشه‌ای بخش کیف پول و دعوت (افزایش موجودی + تراکنش‌ها)."""
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("➕ افزایش موجودی", callback_data="dash:topup"),
                InlineKeyboardButton("🧾 تراکنش های من", callback_data="dash:tx"),
            ]
        ]
    )


def topup_amounts_keyboard() -> InlineKeyboardMarkup:
    amounts = (50_000, 100_000, 200_000, 500_000)
    rows = [
        [
            InlineKeyboardButton(
                f"{format_price_fa(amount)} تومان", callback_data=f"dash:topup:{amount}"
            )
            for amount in amounts[:2]
        ],
        [
            InlineKeyboardButton(
                f"{format_price_fa(amount)} تومان", callback_data=f"dash:topup:{amount}"
            )
            for amount in amounts[2:]
        ],
        [InlineKeyboardButton("✏️ مبلغ دلخواه", callback_data="dash:topup:custom")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="dash:home")],
    ]
    return InlineKeyboardMarkup(rows)


def topup_methods_keyboard(amount: int, *, online_enabled: bool = True, card_enabled: bool = True) -> InlineKeyboardMarkup:
    rows = []
    if card_enabled:
        rows.append(
            [
                InlineKeyboardButton(
                    "🏦 کارت به کارت", callback_data=f"dash:topup:card:{amount}"
                )
            ]
        )
    if online_enabled:
        rows.append(
            [
                InlineKeyboardButton(
                    "💳 درگاه پرداخت", callback_data=f"dash:topup:online:{amount}"
                )
            ]
        )
    rows.append([InlineKeyboardButton("🔙 بازگشت", callback_data="dash:topup")])
    return InlineKeyboardMarkup(rows)


# ───── سرویس های من ─────

STATUS_EMOJI = {
    "active": "🟢",
    "disabled": "⚪",
    "limited": "🟠",
    "expired": "🔴",
    "on_hold": "⏸",
}


def services_list_keyboard(services: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    for svc in services:
        username = str(svc.get("username") or "")
        if not username:
            continue
        emoji = STATUS_EMOJI.get(str(svc.get("status") or ""), "🔹")
        rows.append(
            [
                InlineKeyboardButton(
                    f"{emoji} {username}",
                    callback_data=f"svc:open:{username}",
                )
            ]
        )
    rows.append([InlineKeyboardButton("🛒 خرید سرویس جدید", callback_data="buy:home")])
    return InlineKeyboardMarkup(rows)


def service_detail_keyboard(
    username: str,
    status: str = "active",
    *,
    guide_url: str | None = None,
    is_trial: bool = False,
    emphasize_toggle: bool = False,
    show_guide: bool = True,
) -> InlineKeyboardMarkup:
    is_active = status not in {"disabled", "expired", "limited"}
    toggle_text = "⏸ غیرفعال سازی موقت" if is_active else "▶️ فعال سازی موقت"
    rows: list[list[InlineKeyboardButton]] = [
        [
            InlineKeyboardButton("📊 اطلاعات حجمی", callback_data=f"svc:vol:{username}"),
            InlineKeyboardButton("📅 روزهای باقی‌مانده", callback_data=f"svc:days:{username}"),
        ],
    ]
    if show_guide:
        if guide_url:
            guide_button = InlineKeyboardButton("🧭 راهنمای اتصال", url=guide_url)
        else:
            guide_button = InlineKeyboardButton(
                "🧭 راهنمای اتصال", callback_data=f"svc:guide:{username}"
            )
        rows.append(
            [
                guide_button,
                InlineKeyboardButton("📥 دریافت کانفیگ ها", callback_data=f"svc:cfg:{username}"),
            ]
        )
    else:
        rows.append(
            [InlineKeyboardButton("📥 دریافت کانفیگ ها", callback_data=f"svc:cfg:{username}")]
        )
    if status in {"expired", "limited"}:
        rows.append(
            [
                InlineKeyboardButton(
                    "➕ افزایش حجم (بدون تمدید)",
                    callback_data=f"svc:addvol:{username}",
                )
            ]
        )
    rows.extend(
        [
            [
                InlineKeyboardButton(
                    "🔄 بروزرسانی و دریافت لینک جدید",
                    callback_data=f"svc:refresh:{username}",
                )
            ],
            [
                InlineKeyboardButton(toggle_text, callback_data=f"svc:toggle:{username}"),
                InlineKeyboardButton("♻️ تمدید سرویس", callback_data=f"svc:renew:{username}"),
            ],
        ]
    )
    # سرویس تست رایگان حذف نمی‌شود؛ وگرنه کاربر می‌توانست مکرراً تست بگیرد و حذف کند.
    if not is_trial:
        rows.append(
            [InlineKeyboardButton("🗑 حذف سرویس", callback_data=f"svc:del:{username}")]
        )
    rows.append([InlineKeyboardButton("🔙 بازگشت به لیست", callback_data="svc:list")])
    if emphasize_toggle:
        # دکمه اصلی (فعال/غیرفعال) را بالا و تمام‌عرض می‌گذاریم تا کاربر گم نشود
        toggle_index = next(
            (
                idx
                for idx, row in enumerate(rows)
                if row and row[0].callback_data == f"svc:toggle:{username}"
            ),
            None,
        )
        if toggle_index is not None:
            toggle_row = rows.pop(toggle_index)
            rows.insert(0, toggle_row)
    return InlineKeyboardMarkup(rows)


def volume_topup_keyboard(username: str) -> InlineKeyboardMarkup:
    """انتخاب حجم دلخواه برای افزودن به همان سرویس (بدون ساخت/تمدید)."""
    presets = (3, 5, 10, 20, 30)
    rows: list[list[InlineKeyboardButton]] = []
    chunk: list[InlineKeyboardButton] = []
    for gb in presets:
        chunk.append(
            InlineKeyboardButton(
                f"➕ {to_fa_digits(gb)} گیگ",
                callback_data=f"svc:addvolgb:{username}:{gb}",
            )
        )
        if len(chunk) == 2:
            rows.append(chunk)
            chunk = []
    if chunk:
        rows.append(chunk)
    rows.append(
        [InlineKeyboardButton("✏️ حجم دلخواه", callback_data=f"svc:addvolc:{username}")]
    )
    rows.append(
        [InlineKeyboardButton("🔙 بازگشت به سرویس", callback_data=f"svc:open:{username}")]
    )
    return InlineKeyboardMarkup(rows)


def delete_confirm_keyboard(username: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "🗑 بله، حذف شود", callback_data=f"svc:delok:{username}"
                ),
                InlineKeyboardButton("↩️ انصراف", callback_data=f"svc:open:{username}"),
            ]
        ]
    )


def guide_inline_keyboard(url: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("🌐 باز کردن صفحه راهنمای اتصال", url=url)]]
    )


def trial_invite_keyboard(bot_username: str, user_id: int) -> InlineKeyboardMarkup:
    invite = f"https://t.me/{bot_username}?start=ref_{user_id}"
    # copy_text (Bot API 7.11+) لینک را مستقیم در کلیپ‌بورد کاربر می‌گذارد؛
    # قبلاً url=invite بود و فقط خود ربات را باز می‌کرد. چون کتابخانهٔ نصب‌شده
    # ممکن است پارامتر copy_text را هنوز به‌صورت صریح نداشته باشد، از api_kwargs
    # استفاده می‌کنیم تا با نسخه‌های ۲۰.x هم کار کند.
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "🔗 کپی لینک دعوت",
                    api_kwargs={"copy_text": {"text": invite}},
                )
            ],
            [InlineKeyboardButton("🎁 بررسی هدیه ۵ گیگ", callback_data="trial:check")],
        ]
    )


# ───── سازگاری با کد قدیمی ─────


def plan_button_label(plan: dict) -> str:
    emoji = (plan.get("emoji") or "⚡").strip() or "⚡"
    label = plan_short_volume(plan)
    price = format_price_fa(plan.get("price") or 0)
    return f"{emoji} {label}\n{price} تومان"


def plans_keyboard(plans: dict) -> ReplyKeyboardMarkup:
    labels = [plan_button_label(plan) for plan in plans.values()]
    rows = []
    for i in range(0, len(labels), 2):
        rows.append(labels[i : i + 2])
    rows.append([BTN_BACK])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True)


def payment_keyboard(
    *,
    online_enabled: bool = True,
    card_enabled: bool = True,
    wallet_enabled: bool = False,
) -> ReplyKeyboardMarkup:
    rows = []
    if wallet_enabled:
        rows.append([BTN_PAY_WALLET])
    if online_enabled:
        rows.append([BTN_PAY_ONLINE])
    if card_enabled:
        rows.append([BTN_PAY_CARD])
    rows.append([BTN_CANCEL_ORDER])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True)


def awaiting_receipt_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [[BTN_CANCEL_ORDER]],
        resize_keyboard=True,
        one_time_keyboard=False,
    )


def dashboard_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup([[BTN_BACK]], resize_keyboard=True)


def admin_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [
            [BTN_ADMIN_STATS, BTN_ADMIN_USERS],
            [BTN_ADMIN_BROADCAST, BTN_ADMIN_PENDING],
            [BTN_BACK],
        ],
        resize_keyboard=True,
    )


def plan_key_from_label(text: str, plans: dict) -> str | None:
    """از متن دکمه پلن، کلید پلن را پیدا کن — فقط تطبیق دقیق."""
    text = (text or "").strip()
    if not text:
        return None
    for key, plan in plans.items():
        if text == plan_button_label(plan):
            return key
    for key, plan in plans.items():
        label = f"{plan.get('emoji', '')} {plan.get('name', '')}".strip()
        if text == label:
            return key
    for key, plan in plans.items():
        name = (plan.get("name") or "").strip()
        if name and text == name:
            return key
    return None


def admin_order_keyboard(order_id: int, user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("✅ تایید", callback_data=f"approve:{order_id}"),
                InlineKeyboardButton("❌ رد", callback_data=f"reject:{order_id}"),
            ],
        ]
    )


def admin_user_keyboard(user_id: int, is_banned: bool) -> InlineKeyboardMarkup:
    if is_banned:
        btn = InlineKeyboardButton("✅ رفع مسدودی", callback_data=f"unban:{user_id}")
    else:
        btn = InlineKeyboardButton("🚫 مسدود کردن", callback_data=f"ban:{user_id}")
    return InlineKeyboardMarkup([[btn]])


def category_title(category: str) -> str:
    return f"{category_emoji(category)} {category_label(category)}"
