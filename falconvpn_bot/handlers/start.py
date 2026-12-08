"""هندلر شروع و ثبت‌نام"""
from __future__ import annotations

import logging
import re

from telegram import Update
from telegram.ext import ContextTypes

from handlers.channel import is_channel_member, prompt_join
from utils.keyboard import home_inline_keyboard, main_menu_keyboard

logger = logging.getLogger(__name__)

DEFAULT_WELCOME = (
    "🦅 <b>به Falcon VPN خوش آمدید!</b>\n\n"
    "سلام {name} عزیز 👋\n\n"
    "با ما اینترنت آزاد، سریع و امن رو تجربه کنید.\n\n"
    "🎁 <b>هدیه خوش‌آمدگویی:</b> یک‌بار می‌توانید "
    "<b>۵۰۰ مگابایت تست رایگان</b> بگیرید و کیفیت سرویس را امتحان کنید "
    "— از دکمه «تست رایگان ۵۰۰ مگ» در منو استفاده کنید.\n\n"
    "از منوی پایین گزینه مورد نظرتون رو انتخاب کنید:"
)


def _parse_referrer(args: list[str] | None) -> int | None:
    if not args:
        return None
    raw = (args[0] or "").strip()
    m = re.fullmatch(r"(?:ref[_-]?)?(\d{5,15})", raw, flags=re.I)
    if not m:
        return None
    return int(m.group(1))


async def _notify_inviter(context: ContextTypes.DEFAULT_TYPE, referrer_id: int) -> None:
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup

    text = (
        "🎁 <b>یک نفر با لینک دعوت شما وارد ربات شد!</b>\n\n"
        "به پاس دعوت شما، یک <b>تست هدیه ۵ گیگابایت</b> برایتان فعال شد.\n"
        "برای دریافت، دکمه زیر را بزنید."
    )
    try:
        await context.bot.send_message(
            chat_id=referrer_id,
            text=text,
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            "🎁 دریافت تست ۵ گیگ", callback_data="trial:check"
                        )
                    ]
                ]
            ),
        )
    except Exception as exc:
        logger.warning("اطلاع به دعوت‌کننده %s ناموفق: %s", referrer_id, exc)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    db = context.bot_data["db"]

    existing = await db.get_user(user.id)
    await db.create_user(user.id, user.username, user.first_name)

    # دیپ‌لینک هدیه حجم (قبل از خوش‌آمدگویی عادی)
    try:
        from handlers.gift_claim import try_handle_volume_gift

        if await try_handle_volume_gift(update, context):
            return
    except Exception:
        logger.exception("پردازش لینک هدیه ناموفق بود")

    referrer_id = _parse_referrer(context.args)
    referral_note = ""
    if referrer_id and referrer_id != user.id:
        ok = await db.set_referred_by(user.id, referrer_id)
        if ok:
            if existing is None:
                credited = await db.credit_inviter_once(user.id)
                if credited:
                    await _notify_inviter(context, credited)
            referral_note = (
                "\n\n🎁 با کد دعوت وارد شدید؛ دوستتان با ورود شما "
                "تست هدیه ۵ گیگ گرفت."
            )

    context.user_data.clear()

    settings = await db.get_settings(
        ["maintenance_mode", "maintenance_message", "welcome_message"]
    )
    trial_used = await db.has_used_trial(user.id)
    trial_credit = await db.get_trial_credit(user.id)
    menu = main_menu_keyboard(user.id, show_trial=True)

    if str(settings.get("maintenance_mode", "0")).strip() in {"1", "true", "yes", "on"}:
        msg = settings.get("maintenance_message") or "🛠 ربات موقتاً در دسترس نیست."
        await update.message.reply_text(
            msg,
            reply_markup=menu,
            parse_mode="HTML",
        )
        return

    if not await is_channel_member(context, user.id):
        await prompt_join(update, context)
        return

    template = (settings.get("welcome_message") or "").strip() or DEFAULT_WELCOME
    try:
        text = template.format(name=user.first_name or "کاربر")
    except (KeyError, ValueError, IndexError):
        text = template.replace("{name}", user.first_name or "کاربر")
    text = text + referral_note
    if not trial_used and "تست رایگان" not in text:
        text += (
            "\n\n🎁 <b>هدیه خوش‌آمدگویی:</b> یک‌بار "
            "<b>۵۰۰ مگابایت تست رایگان</b> از دکمه منو بگیرید."
        )
    elif trial_used and trial_credit > 0:
        text += (
            f"\n\n🎁 <b>{trial_credit}</b> تست هدیه ۵ گیگ آماده دریافت است "
            "— از دکمه «تست رایگان» بگیرید."
        )

    await update.message.reply_text(
        text,
        reply_markup=menu,
        parse_mode="HTML",
    )
    await update.message.reply_text(
        "🔗 دسترسی سریع به سرویس‌های شما:",
        reply_markup=home_inline_keyboard(),
    )
