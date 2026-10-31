"""هندلر پشتیبانی و راهنما"""
from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes

from utils.keyboard import main_menu_keyboard

DEFAULT_HELP = (
    "ℹ️ <b>راهنمای استفاده از Falcon VPN</b>\n\n"
    "<b>🛒 خرید اشتراک:</b>\n"
    "۱. روی «خرید اشتراک» کلیک کنید\n"
    "۲. پلن مورد نظر رو انتخاب کنید\n"
    "۳. روش پرداخت رو انتخاب کنید\n"
    "۴. پس از پرداخت، رسید رو ارسال کنید\n"
    "۵. پس از تایید ادمین، لینک اتصال دریافت می‌کنید\n\n"
    "<b>📱 نحوه اتصال به VPN:</b>\n"
    "🤖 <b>اندروید:</b> اپ v2rayNG رو از گوگل‌پلی نصب کنید\n"
    "🍎 <b>آیفون:</b> اپ Streisand رو از اپ‌استور نصب کنید\n"
    "💻 <b>ویندوز:</b> نرم‌افزار v2rayN رو دانلود کنید\n\n"
    "<b>مراحل اتصال:</b>\n"
    "۱. لینک اتصال رو کپی کنید\n"
    "۲. اپلیکیشن رو باز کنید\n"
    "۳. روی علامت + بزنید\n"
    "۴. گزینه «Import from clipboard» رو بزنید\n"
    "۵. روی دکمه اتصال کلیک کنید ✅\n\n"
    "<b>📊 داشبورد:</b>\n"
    "از بخش «داشبورد من» می‌تونید حجم مصرفی،\n"
    "تاریخ انقضا و وضعیت اشتراکتون رو ببینید."
)


async def show_support(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """نمایش اطلاعات پشتیبانی"""
    db = context.bot_data["db"]
    s = await db.get_settings(
        ["support_username", "support_email", "support_text"]
    )
    username = (s.get("support_username") or "@FalconVPN_Support").strip()
    email = (s.get("support_email") or "").strip()
    custom = (s.get("support_text") or "").strip()

    if custom:
        text = custom
    else:
        text = (
            f"📞 <b>پشتیبانی Falcon VPN</b>\n\n"
            f"📱 تلگرام: {username}\n"
        )
        if email:
            text += f"📧 ایمیل: {email}\n"
        text += (
            "\n⏰ پشتیبانی ۲۴ ساعته — ۷ روز هفته\n\n"
            "تیم پشتیبانی ما در کوتاه‌ترین زمان پاسخگوی شماست."
        )

    await update.message.reply_text(
        text,
        reply_markup=main_menu_keyboard(update.effective_user.id),
        parse_mode="HTML",
    )


async def show_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """نمایش راهنمای استفاده"""
    db = context.bot_data["db"]
    custom = (await db.get_setting("help_message", "")).strip()
    text = custom or DEFAULT_HELP
    await update.message.reply_text(
        text,
        reply_markup=main_menu_keyboard(update.effective_user.id),
        parse_mode="HTML",
    )
