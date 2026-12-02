"""کارهای مشترک سفارش: پاک‌سازی وضعیت، انتخاب سرور و کیف پول/دعوت."""
from __future__ import annotations

import logging
import re

from telegram import Update
from telegram.ext import ContextTypes

from config import format_price_fa
from utils.helpers import rtl, user_menu_keyboard
from utils.keyboard import wallet_inline_keyboard

logger = logging.getLogger(__name__)


def parse_invite_code(text: str) -> int | None:
    raw = (text or "").strip()
    m = re.fullmatch(r"(?:ref[_-]?)?(\d{5,15})", raw, flags=re.I)
    if not m:
        return None
    return int(m.group(1))


def clear_checkout_state(context: ContextTypes.DEFAULT_TYPE, *, keep_plan: bool = False) -> None:
    """وضعیت خرید قبلی (از جمله منتظر رسید) را پاک می‌کند."""
    keys = [
        "awaiting_receipt",
        "awaiting_receipt_order_id",
        "shown_card_id",
        "awaiting_config_name",
        "awaiting_quantity",
        "awaiting_server",
        "awaiting_referral",
        "awaiting_discount",
        "awaiting_renew_pick",
        "awaiting_renew_plan",
        "discount",
        "config_name",
        "checkout_server",
        "checkout_referrer_id",
        "checkout_category",
        "checkout_months",
        "server_choices",
        "renew_choices",
        "renew_username",
        "checkout_mode",
        "quantity",
        "unit_price",
        "order_id",
        "topup_amount",
        "topup_order_id",
    ]
    if not keep_plan:
        keys.append("plan_key")
    for key in keys:
        context.user_data.pop(key, None)


async def show_wallet(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db = context.bot_data["db"]
    user_id = update.effective_user.id
    await db.create_user(
        user_id,
        update.effective_user.username,
        update.effective_user.first_name,
    )
    settings = await db.get_settings(["referral_enabled", "referral_percent"])
    enabled = db.setting_bool(settings.get("referral_enabled"), True)
    percent = await db.get_referrer_percent(user_id)
    wallet = await db.get_wallet(user_id)
    code = f"ref_{user_id}"

    wallet_note = (
        "موجودی کیف پول صرفاً برای خرید سرویس VPN در همین ربات قابل استفاده است "
        "و امکان برداشت نقدی ندارد."
    )
    wallet_line = f"💰 موجودی کیف پول: <b>{format_price_fa(wallet)} تومان</b>"
    if not enabled or percent <= 0:
        body = rtl(
            f"💰 <b>کد دعوت شما</b>\n\n"
            f"<code>{code}</code>\n\n"
            f"سیستم دعوت فعلاً غیرفعال است.\n"
            f"{wallet_line}\n"
            f"{wallet_note}\n\n"
            "برای شارژ کیف پول از دکمه «➕ افزایش موجودی» استفاده کنید."
        )
    else:
        body = rtl(
            f"💰 <b>کد دعوت شما</b>\n\n"
            f"<code>{code}</code>\n\n"
            f"این کد را به دوستتان بدهید تا هنگام هر خرید وارد کند.\n"
            f"اگر در یک خرید کد شما را بزند، حدود <b>{percent}٪</b> همان خرید "
            f"به کیف پول شما اضافه می‌شود.\n\n"
            f"🎁 با دعوت هر کاربر تازه به ربات هم یک تست هدیه ۵ گیگ می‌گیرید.\n\n"
            f"{wallet_line}\n"
            f"{wallet_note}\n\n"
            "برای شارژ کیف پول از دکمه «➕ افزایش موجودی» استفاده کنید."
        )
    await update.message.reply_text(
        body,
        parse_mode="HTML",
        reply_markup=wallet_inline_keyboard(),
    )


show_reseller = show_wallet


async def marzban_for_order(context: ContextTypes.DEFAULT_TYPE, order: dict):
    from marzban_api import MarzbanAPI

    default = context.bot_data["marzban"]
    server_id = order.get("server_id")
    if not server_id:
        return default, False
    row = await context.bot_data["db"]._fetchone(
        "SELECT * FROM panel_vpnserver WHERE id = ? AND is_active = 1",
        (server_id,),
    )
    if not row:
        return default, False
    api = MarzbanAPI(str(row["api_url"]).rstrip("/"), row["username"], row["password"])
    api.sale_tag = row["inbound_tag"] or "VLESS_REALITY_443"
    if not await api.login():
        await api.close()
        return default, False
    return api, True
