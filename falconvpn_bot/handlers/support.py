"""هندلر پشتیبانی و راهنما"""
from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes

from utils.helpers import user_menu_keyboard

# دو پیام کوتاه‌تر و خوانا؛ بدون خط‌های تکراری ━━━
HELP_PARTS = [
    (
        "ℹ️ <b>راهنمای Falcon VPN</b>\n\n"
        "<b>۱) خرید اشتراک</b>\n"
        "• «خرید اشتراک» را از منو بزنید\n"
        "• پلن را انتخاب کنید و نام انگلیسی کانفیگ را بفرستید\n"
        "• در صورت نیاز کد دعوت را وارد کنید\n"
        "• پرداخت را انجام دهید (کیف پول / آنلاین / کارت‌به‌کارت)\n"
        "• پس از تایید، لینک اتصال برایتان ارسال می‌شود\n\n"
        "<b>۲) تمدید اشتراک</b>\n"
        "از «داشبورد من» → «تمدید اشتراک»\n"
        "کانفیگ فعلی را انتخاب کنید، پلن تمدید را بزنید و پرداخت کنید.\n"
        "<i>کانفیگ جدید ساخته نمی‌شود؛ همان کانفیگ تمدید می‌شود.</i>\n\n"
        "<b>۳) داشبورد من</b>\n"
        "حجم مصرفی، باقی‌مانده، وضعیت، تاریخ انقضا و لینک اتصال "
        "همه کانفیگ‌ها را اینجا ببینید."
    ),
    (
        "ℹ️ <b>آموزش اتصال</b>\n\n"
        "<b>📱 اندروید — v2rayNG</b>\n"
        "۱. اپ را از Google Play نصب کنید\n"
        "۲. لینک <code>vless://</code> را از ربات کپی کنید\n"
        "۳. در اپ روی <b>+</b> بزنید → "
        "<b>Import config from clipboard</b>\n"
        "۴. کانفیگ را انتخاب و دکمه اتصال را بزنید ✅\n\n"
        "<b>🍎 آیفون / آیپد — Streisand</b>\n"
        "۱. Streisand را از App Store نصب کنید\n"
        "۲. لینک را کپی کنید → در اپ "
        "<b>Import from Clipboard</b>\n"
        "۳. پروفایل را فعال و سوییچ اتصال را روشن کنید ✅\n"
        "<i>جایگزین: V2Box یا Shadowrocket</i>\n\n"
        "<b>💻 ویندوز — v2rayN</b>\n"
        "۱. آخرین نسخه را دانلود و اجرا کنید\n"
        "۲. لینک را کپی کنید → "
        "<b>Servers → Import bulk URL from clipboard</b>\n"
        "۳. سرور را فعال کنید و "
        "<b>Set system proxy</b> را بزنید ✅\n\n"
        "<b>🍏 مک</b>\n"
        "V2Box یا Streisand → Import از Clipboard → اتصال ✅\n\n"
        "<b>🐧 لینوکس</b>\n"
        "v2rayA / Nekoray / Hiddify → Import لینک → اتصال ✅\n\n"
        "<b>اگر وصل نشد</b>\n"
        "• لینک را دوباره Import کنید\n"
        "• ساعت دستگاه را خودکار بگذارید\n"
        "• حجم/انقضا را از داشبورد چک کنید\n\n"
        "سوال دارید؟ از «تیکت» یا «پشتیبانی» پیام بدهید.\n"
        "🦅 Falcon VPN"
    ),
]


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
        reply_markup=await user_menu_keyboard(db, update.effective_user.id),
        parse_mode="HTML",
    )


async def show_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """نمایش راهنمای استفاده — دو پیام مرتب."""
    db = context.bot_data["db"]
    custom = (await db.get_setting("help_message", "")).strip()
    markup = await user_menu_keyboard(db, update.effective_user.id)

    if custom:
        await update.message.reply_text(
            custom,
            reply_markup=markup,
            parse_mode="HTML",
            disable_web_page_preview=True,
        )
        return

    await update.message.reply_text(
        HELP_PARTS[0],
        parse_mode="HTML",
        disable_web_page_preview=True,
    )
    await update.message.reply_text(
        HELP_PARTS[1],
        reply_markup=markup,
        parse_mode="HTML",
        disable_web_page_preview=True,
    )
