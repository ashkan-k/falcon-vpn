"""داشبورد کاربر: مشخصات، موجودی، افزایش موجودی و تراکنش‌ها."""
from __future__ import annotations

import logging
from datetime import datetime

from telegram import Update
from telegram.ext import ContextTypes

from config import format_price_fa, to_fa_digits
from utils.helpers import rtl, to_fa_digits as _fa, to_shamsi, user_menu_keyboard
from utils.keyboard import (
    dashboard_inline_keyboard,
    topup_amounts_keyboard,
    topup_methods_keyboard,
)

logger = logging.getLogger(__name__)

TOPUP_MIN = 10_000
TOPUP_MAX = 5_000_000


def _reply_target(update: Update):
    if update.callback_query:
        return update.callback_query.message.reply_text
    return update.message.reply_text


def _edit_target(update: Update):
    if update.callback_query:
        return update.callback_query.message.edit_text
    return update.message.reply_text


def _stamp(raw: str) -> str:
    """تاریخ تراکنش: میلادی ISO → شمسی با ارقام فارسی."""
    text = (raw or "").strip()
    if not text:
        return ""
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return to_shamsi(datetime.strptime(text, fmt))
        except ValueError:
            continue
    return _fa(text)


async def _profile_text(context: ContextTypes.DEFAULT_TYPE, user) -> str:
    db = context.bot_data["db"]
    marzban = context.bot_data["marzban"]
    services = []
    try:
        services = await marzban.users_for_telegram(user.id)
    except Exception:
        logger.warning("دریافت سرویس‌های %s برای داشبورد ناموفق بود", user.id)
    count = len(services)
    if not count:
        try:
            count = await db.count_services(user.id)
        except Exception:
            count = 0
    wallet = await db.get_wallet(user.id)
    username = f"@{user.username}" if user.username else "—"
    name = user.first_name or "—"
    from utils.helpers import ltr_mark
    return rtl(
        "📊 <b>داشبورد من</b>\n\n"
        f"📛 نام تلگرامی: <b>{name}</b>\n"
        f"🆔 آیدی عددی: <code>{ltr_mark(user.id)}</code>\n"
        f"🏷 آیدی انگلیسی: <code>{ltr_mark(username)}</code>\n"
        f"📦 تعداد سرویس ها: <b>{to_fa_digits(count)}</b>\n"
        f"💰 موجودی کیف پول: <b>{format_price_fa(wallet)} تومان</b>"
    )


async def show_dashboard(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    db = context.bot_data["db"]
    await db.create_user(user.id, user.username, user.first_name)
    text = await _profile_text(context, user)
    reply = _reply_target(update)
    if update.callback_query:
        await update.callback_query.answer()
    await reply(
        text,
        reply_markup=dashboard_inline_keyboard(),
        parse_mode="HTML",
        disable_web_page_preview=True,
    )


async def dashboard_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    data = (query.data or "").strip()
    parts = data.split(":")
    action = parts[1] if len(parts) > 1 else ""

    if action == "home":
        await query.answer()
        text = await _profile_text(context, update.effective_user)
        await query.message.edit_text(
            text, reply_markup=dashboard_inline_keyboard(), parse_mode="HTML"
        )
        return

    if action == "tx":
        await _show_transactions(update, context)
        return

    if action == "topup":
        await _topup_router(update, context, parts[2:])
        return

    await query.answer("این گزینه در دسترس نیست", show_alert=True)


async def _show_transactions(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    db = context.bot_data["db"]
    user_id = update.effective_user.id
    rows = await db.list_wallet_tx(user_id, limit=10)
    balance = await db.get_wallet(user_id)
    if not rows:
        text = rtl(
            "🧾 <b>تراکنش های من</b>\n\n"
            "هنوز تراکنشی ثبت نشده است.\n"
            "با دعوت دوستان یا افزایش موجودی، تراکنش‌ها اینجا نمایش داده می‌شوند.\n\n"
            f"💰 موجودی فعلی: <b>{format_price_fa(balance)} تومان</b>"
        )
    else:
        kind_emoji = {
            "topup": "💰",
            "purchase": "🛒",
            "refund": "↩️",
            "referral": "🎁",
            "invite": "🎁",
        }
        kind_label = {
            "topup": "افزایش موجودی",
            "purchase": "خرید سرویس",
            "refund": "بازپرداخت",
            "referral": "پاداش دعوت",
            "invite": "هدیه دعوت",
        }
        lines = [
            "🧾 <b>تراکنش های من</b>",
            "",
            f"💰 موجودی فعلی: <b>{format_price_fa(balance)} تومان</b>",
            "",
        ]
        for index, row in enumerate(rows, start=1):
            amount = int(row.get("amount") or 0)
            sign = "➕" if amount > 0 else "➖"
            amount_text = format_price_fa(abs(amount))
            description = (row.get("description") or "").strip() or "تراکنش"
            created = _stamp(str(row.get("created_at") or ""))
            kind = str(row.get("kind") or "").strip().lower()
            emoji = kind_emoji.get(kind, "💳")
            label = kind_label.get(kind, kind.capitalize())
            lines.append(f"┌─ {emoji} <b>{label}</b>")
            lines.append(f"│ 💵 مبلغ: {sign} <b>{amount_text} تومان</b>")
            lines.append(f"│ 📝 توضیح: {description}")
            if created:
                lines.append(f"│ 🕒 تاریخ: {created}")
            lines.append("└───────────────────")
            lines.append("")
        lines.append("")
        lines.append(
            "ℹ️ موجودی کیف پول فقط برای خرید سرویس داخل ربات قابل استفاده است "
            "و امکان برداشت نقدی ندارد."
        )
        text = rtl("\n".join(lines))
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup

    await query.message.reply_text(
        text,
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton("🔙 بازگشت به داشبورد", callback_data="dash:home")]]
        ),
    )


async def _topup_router(
    update: Update, context: ContextTypes.DEFAULT_TYPE, parts: list[str]
) -> None:
    from handlers.gates import ensure_shop_enabled

    if not await ensure_shop_enabled(update, context):
        return
    query = update.callback_query
    if not parts:
        await query.answer()
        await query.message.edit_text(
            "➕ <b>افزایش موجودی</b>\n\n"
            "مبلغ مورد نظر را انتخاب کنید یا مبلغ دلخواه را بفرستید:",
            reply_markup=topup_amounts_keyboard(),
            parse_mode="HTML",
        )
        return

    first = parts[0]
    if first == "custom":
        await query.answer()
        context.user_data["awaiting_topup_amount"] = True
        await query.message.edit_text(
            "✏️ <b>مبلغ دلخواه</b>\n\n"
            f"مبلغ را به تومان بفرستید (حداقل {format_price_fa(TOPUP_MIN)} و "
            f"حداکثر {format_price_fa(TOPUP_MAX)} تومان).\n"
            "مثال: 150000",
            parse_mode="HTML",
        )
        return

    if first in {"card", "online"}:
        method = first
        try:
            amount = int(parts[1])
        except (IndexError, ValueError):
            await query.answer("مبلغ نامعتبر", show_alert=True)
            return
        await query.answer()
        await _create_topup(update, context, amount, method)
        return

    try:
        amount = int(first)
    except ValueError:
        await query.answer("مبلغ نامعتبر", show_alert=True)
        return
    if not TOPUP_MIN <= amount <= TOPUP_MAX:
        await query.answer(
            f"مبلغ باید بین {format_price_fa(TOPUP_MIN)} و {format_price_fa(TOPUP_MAX)} باشد",
            show_alert=True,
        )
        return
    await query.answer()
    context.user_data["topup_amount"] = amount
    await query.message.edit_text(
        f"➕ <b>افزایش موجودی</b>\n\n"
        f"💰 مبلغ: <b>{format_price_fa(amount)} تومان</b>\n\n"
        "روش پرداخت را انتخاب کنید:",
        reply_markup=topup_methods_keyboard(amount),
        parse_mode="HTML",
    )


async def handle_topup_amount(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from handlers.gates import ensure_shop_enabled

    if not await ensure_shop_enabled(update, context):
        context.user_data.pop("awaiting_topup_amount", None)
        return

    raw = (update.message.text or "").strip()
    normalized = raw.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
    normalized = normalized.replace(",", "").replace("٬", "").replace("،", "")
    try:
        amount = int(normalized)
    except ValueError:
        amount = 0
    if not TOPUP_MIN <= amount <= TOPUP_MAX:
        await update.message.reply_text(
            f"مبلغ معتبر نیست. عددی بین {format_price_fa(TOPUP_MIN)} تا "
            f"{format_price_fa(TOPUP_MAX)} تومان بفرستید."
        )
        return
    context.user_data["awaiting_topup_amount"] = False
    context.user_data["topup_amount"] = amount
    await update.message.reply_text(
        f"💰 مبلغ: <b>{format_price_fa(amount)} تومان</b>\n\nروش پرداخت را انتخاب کنید:",
        reply_markup=topup_methods_keyboard(amount),
        parse_mode="HTML",
    )


async def _create_topup(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    amount: int,
    method: str,
) -> None:
    db = context.bot_data["db"]
    user_id = update.effective_user.id
    order_id = await db.create_order(
        user_id=user_id,
        plan_name="wallet_topup",
        amount=amount,
        payment_method=method,
        kind="topup",
        unit_price=amount,
    )
    context.user_data["order_id"] = order_id
    context.user_data["topup_order_id"] = order_id
    if method == "card":
        from handlers.shop import pay_card

        await pay_card(update, context)
        return
    from handlers.shop import pay_online

    await pay_online(update, context)
