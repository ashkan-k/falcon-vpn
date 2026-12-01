"""تست رایگان: یک‌بار ۵۰۰ مگ، و ۵ گیگ هدیه با دعوت یک کاربر تازه."""
from __future__ import annotations

import logging

from telegram import Update
from telegram.ext import ContextTypes

from config import BOT_USERNAME, to_fa_digits
from utils.helpers import user_menu_keyboard
from utils.keyboard import trial_invite_keyboard
from utils.plans_meta import TRIAL_5G_PLAN_ID, TRIAL_PLAN_ID

logger = logging.getLogger(__name__)


def _reply_target(update: Update):
    if update.callback_query:
        return update.callback_query.message.reply_text
    return update.message.reply_text


def _invite_text(user_id: int) -> str:
    return (
        "🎁 <b>تست رایگان شما قبلاً فعال شده است</b>\n\n"
        "هر کاربر فقط <b>یک‌بار</b> می‌تواند تست رایگان ۵۰۰ مگابایت بگیرد.\n\n"
        "اما یک راه دیگر دارید: یک نفر را به ربات دعوت کنید و "
        "<b>۵ گیگابایت تست هدیه</b> بگیرید.\n\n"
        f"🔗 لینک دعوت شما:\n<code>https://t.me/{BOT_USERNAME}?start=ref_{user_id}</code>\n\n"
        "به محض اینکه دوستتان با این لینک وارد ربات شود، "
        "۵ گیگ هدیه برای شما فعال می‌شود."
    )


async def claim_trial(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """فعال‌سازی تست ۵۰۰ مگ (بار اول) یا تست هدیه ۵ گیگ (با دعوت)."""
    user = update.effective_user
    db = context.bot_data["db"]
    reply = _reply_target(update)
    if update.callback_query:
        await update.callback_query.answer()

    settings = await db.get_settings(["maintenance_mode", "maintenance_message"])
    if db.setting_bool(settings.get("maintenance_mode"), False):
        await reply(
            settings.get("maintenance_message") or "🛠 ربات موقتاً در دسترس نیست.",
            reply_markup=await user_menu_keyboard(db, user.id),
            parse_mode="HTML",
        )
        return

    used = await db.has_used_trial(user.id)
    credit = await db.get_trial_credit(user.id)

    if used and credit <= 0:
        await reply(
            _invite_text(user.id),
            reply_markup=trial_invite_keyboard(BOT_USERNAME, user.id),
            parse_mode="HTML",
            disable_web_page_preview=True,
        )
        return

    from handlers.shop import activate_subscription

    if not used:
        plan_id = TRIAL_PLAN_ID
        gift = False
    else:
        plan_id = TRIAL_5G_PLAN_ID
        gift = True
        if not await db.consume_trial_credit(user.id):
            await reply(
                _invite_text(user.id),
                reply_markup=trial_invite_keyboard(BOT_USERNAME, user.id),
                parse_mode="HTML",
                disable_web_page_preview=True,
            )
            return

    plan = await db.get_plan(plan_id)
    if not plan:
        await reply(
            "⚠️ تست رایگان فعلاً در دسترس نیست. لطفاً بعداً دوباره تلاش کنید.",
            reply_markup=await user_menu_keyboard(db, user.id),
        )
        if gift:
            await db.add_trial_credit(user.id, 1)
        return

    servers = await db.list_servers()
    server = servers[0] if servers else None
    order_id = await db.create_order(
        user_id=user.id,
        plan_name=plan_id,
        amount=0,
        payment_method="trial",
        config_name="trial",
        server_id=int(server["id"]) if server and server.get("id") is not None else None,
        kind="trial",
    )
    ok = await activate_subscription(context, user.id, order_id)
    if ok:
        try:
            await db.mark_trial_used(user.id)
        except Exception:
            logger.warning("ثبت trial_used برای %s ناموفق بود", user.id)
        if gift:
            await reply(
                "🎁 <b>تست هدیه ۵ گیگابایت فعال شد!</b>\n"
                "ممنون که دوستتان را به Falcon VPN دعوت کردید.",
                reply_markup=await user_menu_keyboard(db, user.id),
                parse_mode="HTML",
            )
        return

    if gift:
        await db.add_trial_credit(user.id, 1)
    await reply(
        "❌ فعال‌سازی تست رایگان ناموفق بود. لطفاً چند دقیقه دیگر دوباره تلاش کنید "
        "یا با پشتیبانی تماس بگیرید.",
        reply_markup=await user_menu_keyboard(db, user.id),
    )


async def trial_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    db = context.bot_data["db"]
    user_id = update.effective_user.id
    credit = await db.get_trial_credit(user_id)
    if credit <= 0:
        await query.answer(
            "هنوز کسی با لینک شما وارد ربات نشده است. لینک را برای دوستتان بفرستید.",
            show_alert=True,
        )
        return
    await query.answer(f"🎁 {to_fa_digits(credit)} تست هدیه آماده است")
    await claim_trial(update, context)
