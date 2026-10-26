"""هندلر پشتیبانی و راهنما"""
from __future__ import annotations

from telegram import Update
from telegram.ext import ContextTypes

from utils.keyboard import main_menu_keyboard

DEFAULT_HELP = (
    "ℹ️ <b>راهنمای استفاده از Falcon VPN</b>\n"
    "────────────────\n\n"
    "<b>🛒 خرید اشتراک</b>\n"
    "۱. از منوی پایین «خرید اشتراک» را بزنید\n"
    "۲. پلن مناسب را انتخاب کنید\n"
    "۳. نام انگلیسی کانفیگ را وارد کنید\n"
    "۴. در صورت نیاز کد دعوت را بفرستید\n"
    "۵. روش پرداخت (کیف پول / آنلاین / کارت‌به‌کارت) را انتخاب کنید\n"
    "۶. پس از تایید پرداخت، لینک اتصال همین‌جا ارسال می‌شود\n\n"
    "<b>🔄 تمدید اشتراک</b>\n"
    "از «داشبورد من» روی «تمدید اشتراک» بزنید، کانفیگ موردنظر و پلن را انتخاب کنید "
    "و پرداخت کنید. همان کانفیگ تمدید می‌شود.\n\n"
    "<b>📊 داشبورد من</b>\n"
    "حجم مصرفی، باقی‌مانده، وضعیت آنلاین/آفلاین، تاریخ انقضا و لینک اتصال "
    "همه کانفیگ‌هایتان را ببینید.\n\n"
    "<b>💰 کیف پول و دعوت</b>\n"
    "کد دعوت خود را بفرستید؛ با خرید دوستان، درصدی به کیف پولتان واریز می‌شود. "
    "موجودی فقط برای خرید داخل ربات قابل استفاده است.\n\n"
    "────────────────\n"
    "<b>📱 آموزش اتصال — اندروید</b>\n"
    "برنامه پیشنهادی: <b>v2rayNG</b> (گوگل‌پلی یا سایت رسمی)\n"
    "۱. اپ را نصب و باز کنید\n"
    "۲. لینک <code>vless://</code> را از ربات کپی کنید\n"
    "۳. روی ＋ بالا بزنید → <b>Import config from clipboard</b>\n"
    "۴. کانفیگ ظاهرشده را انتخاب کنید\n"
    "۵. دکمه اتصال (V) پایین صفحه را بزنید تا وصل شود\n\n"
    "<b>🍎 آموزش اتصال — آیفون / آیپد</b>\n"
    "برنامه پیشنهادی: <b>Streisand</b> یا <b>V2Box</b> (اپ‌استور)\n"
    "۱. اپ را نصب کنید\n"
    "۲. لینک اتصال را از ربات کپی کنید\n"
    "۳. در Streisand: ＋ → Import from Clipboard\n"
    "۴. پروفایل را انتخاب و Connect بزنید\n"
    "۵. در صورت درخواست، اجازه VPN را Confirm کنید\n\n"
    "<b>💻 آموزش اتصال — ویندوز</b>\n"
    "نرم‌افزار پیشنهادی: <b>v2rayN</b>\n"
    "۱. نسخه مناسب را از گیت‌هاب رسمی دانلود و اجرا کنید\n"
    "۲. لینک را کپی کنید\n"
    "۳. از منو: Servers → Import bulk URL from clipboard\n"
    "۴. سرور را انتخاب و Enter / Set as active system proxy\n"
    "۵. از سینی سیستم، System proxy را روشن کنید\n\n"
    "<b>🍏 آموزش اتصال — مک</b>\n"
    "برنامه پیشنهادی: <b>V2Box</b> یا <b>Streisand</b>\n"
    "۱. اپ را نصب کنید\n"
    "۲. لینک را کپی و از Clipboard وارد کنید\n"
    "۳. پروفایل را فعال و Connect بزنید\n"
    "۴. اجازه افزودن پیکربندی VPN را بدهید\n\n"
    "<b>🖥 آموزش اتصال — لینوکس</b>\n"
    "ابزار پیشنهادی: <b>v2rayA</b> یا کلاینت‌های VLESS سازگار\n"
    "۱. کلاینت را نصب کنید\n"
    "۲. لینک vless را Import کنید\n"
    "۳. سرویس را Start و پروکسی سیستم را فعال کنید\n\n"
    "────────────────\n"
    "<b>🎫 تیکت و پشتیبانی</b>\n"
    "برای پیگیری مشکل از «تیکت» یا «پشتیبانی» استفاده کنید.\n\n"
    "🦅 Falcon VPN — اتصال پایدار، ساده و سریع"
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
    # اگر متن خیلی بلند بود، دو پیام بفرست
    markup = main_menu_keyboard(update.effective_user.id)
    if len(text) <= 3900:
        await update.message.reply_text(text, reply_markup=markup, parse_mode="HTML")
        return
    cut = text.rfind("\n\n", 0, 3500)
    if cut < 500:
        cut = 3500
    await update.message.reply_text(text[:cut].rstrip(), parse_mode="HTML")
    await update.message.reply_text(
        text[cut:].lstrip(),
        reply_markup=markup,
        parse_mode="HTML",
    )
