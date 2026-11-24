"""کیبوردهای ربات — دکمه‌های پایین صفحه"""
from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup

from config import format_price_fa, is_admin, to_fa_digits

# برچسب دکمه‌های منوی اصلی
BTN_BUY = "🛒 خرید اشتراک"
BTN_TRIAL = "🎁 تست رایگان ۵۰۰ مگ"
BTN_DASHBOARD = "📊 داشبورد من"
BTN_SUPPORT = "📞 پشتیبانی"
BTN_TICKET = "🎫 تیکت"
BTN_WALLET = "💰 کیف پول و دعوت"
BTN_HELP = "ℹ️ راهنما"
BTN_NO_DISCOUNT = "بدون کد تخفیف"
BTN_NO_REFERRAL = "کد دعوت ندارم"
BTN_ADMIN = "🛠 پنل ادمین"
BTN_BACK = "🔙 بازگشت"

# دکمه‌های پرداخت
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
            [BTN_BUY, BTN_DASHBOARD],
            [BTN_SUPPORT, BTN_TICKET],
            [BTN_WALLET, BTN_HELP],
        ]
    )
    if user_id is not None and is_admin(user_id):
        rows.append([BTN_ADMIN])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True)


def plan_button_label(plan: dict) -> str:
    """برچسب دکمه پلن — دو خطی و خوانا."""
    emoji = (plan.get("emoji") or "⚡").strip() or "⚡"
    gb = to_fa_digits(int(plan.get("data_limit_gb") or 0))
    price = format_price_fa(plan.get("price") or 0)
    return f"{emoji} {gb} گیگابایت\n{price} تومان"


def plans_keyboard(plans: dict) -> ReplyKeyboardMarkup:
    labels = [plan_button_label(plan) for plan in plans.values()]
    rows = []
    for i in range(0, len(labels), 2):
        chunk = labels[i : i + 2]
        rows.append(chunk)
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
    """فقط لغو — وقتی ربات منتظر عکس/کد رسید کارت‌به‌کارت است."""
    return ReplyKeyboardMarkup(
        [[BTN_CANCEL_ORDER]],
        resize_keyboard=True,
        one_time_keyboard=False,
    )


def dashboard_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [[BTN_RENEW], [BTN_BACK]],
        resize_keyboard=True,
    )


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
    """از متن دکمه پلن، کلید پلن را پیدا کن — فقط تطبیق دقیق (نه زیررشته)."""
    text = (text or "").strip()
    if not text:
        return None
    # اول برچسب کامل دکمه؛ وگرنه «۵ گیگ» داخل «۱۵ گیگ» اشتباه مچ می‌شود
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
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ تایید", callback_data=f"approve:{order_id}"),
            InlineKeyboardButton("❌ رد", callback_data=f"reject:{order_id}"),
        ],
    ])


def admin_user_keyboard(user_id: int, is_banned: bool) -> InlineKeyboardMarkup:
    if is_banned:
        btn = InlineKeyboardButton("✅ رفع مسدودی", callback_data=f"unban:{user_id}")
    else:
        btn = InlineKeyboardButton("🚫 مسدود کردن", callback_data=f"ban:{user_id}")
    return InlineKeyboardMarkup([[btn]])
