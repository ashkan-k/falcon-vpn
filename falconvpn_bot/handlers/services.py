"""سرویس های من — لیست سرویس‌ها، جزئیات و عملیات هر سرویس."""
from __future__ import annotations

import logging
from datetime import datetime
from io import BytesIO

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputFile, Update
from telegram.ext import ContextTypes

from config import BOT_USERNAME, format_price_fa, to_fa_digits
from utils.catalog import plan_title
from utils.guide_link import guide_url
from utils.helpers import (
    bytes_to_gb,
    days_left,
    extract_direct_link,
    fmt_gb,
    is_trial_username,
    rtl,
    to_shamsi,
    traffic_bar,
    user_menu_keyboard,
)
from utils.keyboard import (
    delete_confirm_keyboard,
    guide_inline_keyboard,
    payment_inline_keyboard,
    service_detail_keyboard,
    services_list_keyboard,
    volume_topup_keyboard,
)
from utils.qrcode_png import make_config_qr_png

logger = logging.getLogger(__name__)

VOLUME_TOPUP_PRICE_PER_GB = 3_000
MAX_EXTRA_GB = 500

STATUS_LABELS = {
    "active": "✅ فعال",
    "disabled": "⏸ غیرفعال موقت",
    "limited": "⚠️ حجم تمام شده",
    "expired": "⏰ منقضی شده",
    "on_hold": "⏸ معلق",
}

UPGRADE_HINT = (
    "\nبرای فعال‌سازی مجدد از «♻️ تمدید سرویس» استفاده کنید یا برای افزودن "
    "فقط حجم به همین سرویس، «➕ افزایش حجم» را بزنید."
)


async def _menu(context: ContextTypes.DEFAULT_TYPE, user_id: int):
    return await user_menu_keyboard(context.bot_data["db"], user_id)


async def fetch_services(context: ContextTypes.DEFAULT_TYPE, user_id: int) -> list[dict]:
    """همه کانفیگ‌های کاربر از Marzban (+ یوزرنیم ذخیره‌شده در ربات)."""
    marzban = context.bot_data["marzban"]
    db = context.bot_data["db"]
    configs = await marzban.users_for_telegram(user_id)
    if not configs:
        bot_user = await db.get_user(user_id)
        stored = (bot_user or {}).get("marzban_username")
        if stored:
            one = await marzban.get_user(stored)
            if one:
                configs = [one]
    return configs


async def _location_for(db, user_id: int, username: str) -> str:
    """لوکیشن سروری که این کانفیگ روی آن ساخته شده است."""
    try:
        row = await db._fetchone(
            """
            SELECT o.server_id FROM orders o
            WHERE o.user_id = ? AND o.status = 'paid'
              AND (
                o.renew_username = ?
                OR (o.config_name IS NOT NULL AND o.config_name != ''
                    AND ? LIKE '%' || o.config_name)
              )
            ORDER BY o.id DESC LIMIT 1
            """,
            (user_id, username, username),
        )
        if row and row.get("server_id"):
            server = await db._fetchone(
                "SELECT name, location FROM panel_vpnserver WHERE id = ?",
                (row["server_id"],),
            )
            if server:
                return str(server.get("location") or server.get("name") or "")
    except Exception:
        logger.warning("خواندن لوکیشن سرویس %s ناموفق بود", username, exc_info=True)
    return ""


def _service_stats(svc: dict) -> dict:
    used = int(svc.get("used_traffic") or 0)
    limit = int(svc.get("data_limit") or 0)
    used_gb = bytes_to_gb(used)
    limit_gb = bytes_to_gb(limit) if limit else 0
    remaining_gb = max(0.0, round(limit_gb - used_gb, 2)) if limit else None
    expire = svc.get("expire")
    left = days_left(expire)
    percent = int(round(min(100.0, used / limit * 100))) if limit else None
    return {
        "used": used,
        "limit": limit,
        "used_gb": used_gb,
        "limit_gb": limit_gb,
        "remaining_gb": remaining_gb,
        "expire": expire,
        "days": left,
        "percent": percent,
    }


def _volume_line(stats: dict) -> str:
    if not stats["limit"]:
        return f"📥 مصرف: <b>{fmt_gb(stats['used_gb'])} گیگابایت</b> · ♾ نامحدود"
    bar = traffic_bar(stats["used"], stats["limit"])
    return (
        f"📊 حجم: <b>{fmt_gb(stats['used_gb'])}</b> از "
        f"<b>{fmt_gb(stats['limit_gb'])} گیگابایت</b>\n"
        f"<code>{bar}</code> {to_fa_digits(stats['percent'])}٪\n"
        f"📦 باقی‌مانده: <b>{fmt_gb(stats['remaining_gb'])} گیگابایت</b>"
    )


def _days_line(stats: dict) -> str:
    if stats["days"] is None:
        return "📅 روزهای باقی‌مانده: <b>نامحدود</b>"
    if stats["days"] <= 0:
        return "📅 روزهای باقی‌مانده: <b>۰ روز</b> — سرویس منقضی شده است"
    return f"📅 روزهای باقی‌مانده: <b>{to_fa_digits(stats['days'])} روز</b>"


async def _detail_text(context: ContextTypes.DEFAULT_TYPE, user_id: int, svc: dict) -> str:
    db = context.bot_data["db"]
    username = str(svc.get("username") or "")
    stats = _service_stats(svc)
    status = str(svc.get("status") or "")
    location = await _location_for(db, user_id, username)
    lines = [
        f"📦 <b>سرویس {username}</b>",
    ]
    if location:
        lines.append(f"📍 لوکیشن: <b>{location}</b>")
    lines.append(f"🔰 وضعیت: <b>{STATUS_LABELS.get(status, status or 'نامشخص')}</b>")
    lines.append("")
    lines.append(_volume_line(stats))
    lines.append("")
    lines.append(_days_line(stats))
    if stats["expire"]:
        lines.append(f"⏳ انقضا: <b>{to_shamsi(stats['expire'])}</b>")
    if status == "disabled":
        lines.append("")
        lines.append("🔌 اتصال شما در حال حاضر قطع است؛ با «▶️ فعال سازی موقت» دوباره وصل شوید.")
    elif status in {"limited", "expired"}:
        lines.append("")
        lines.append(UPGRADE_HINT.strip())
    if is_trial_username(username):
        lines.append("")
        lines.append("🎁 این سرویس تست رایگان است و قابل حذف نیست؛ در پایان مدت یا حجم خودش بسته می‌شود.")
    lines.append("")
    lines.append("یکی از گزینه‌های زیر را انتخاب کنید:")
    return "\n".join(lines)


async def _get_service(context: ContextTypes.DEFAULT_TYPE, username: str) -> dict | None:
    return await context.bot_data["marzban"].get_user(username)


async def _guide_setting_enabled(context: ContextTypes.DEFAULT_TYPE) -> bool:
    """آیا دکمهٔ «راهنمای اتصال» از پنل ادمین فعال شده است؟ (پیش‌فرض: خاموش)"""
    db = (context.bot_data or {}).get("db")
    if not db:
        return False
    try:
        value = await db.get_setting("guide_button_enabled", "0")
    except Exception:
        return False
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


async def _detail_markup(
    context: ContextTypes.DEFAULT_TYPE,
    username: str,
    status: str,
    *,
    emphasize_toggle: bool = False,
) -> InlineKeyboardMarkup:
    """کیبورد صفحه سرویس؛ دکمه راهنما فقط وقتی در پنل فعال شده باشد نمایش داده می‌شود."""
    show_guide = await _guide_setting_enabled(context)
    return service_detail_keyboard(
        username,
        status,
        guide_url=guide_url(username) if show_guide else None,
        is_trial=is_trial_username(username),
        emphasize_toggle=emphasize_toggle,
        show_guide=show_guide,
    )


async def show_services(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """لیست سرویس‌ها با دکمه‌های شیشه‌ای (از منوی پایین یا دکمه صفحه اصلی)."""
    user = update.effective_user
    services = await fetch_services(context, user.id)
    if update.callback_query:
        reply = update.callback_query.message.reply_text
        await update.callback_query.answer()
    else:
        reply = update.message.reply_text

    if not services:
        await reply(
            "🔗 <b>سرویس های من</b>\n\n"
            "هنوز سرویسی ندارید.\n"
            "با «🛒 خرید سرویس» اولین سرویس خود را بسازید.",
            reply_markup=services_list_keyboard([]),
            parse_mode="HTML",
        )
        return

    active = sum(1 for s in services if s.get("status") == "active")
    await reply(
        f"🔗 <b>سرویس های من</b>\n\n"
        f"تعداد سرویس‌ها: <b>{to_fa_digits(len(services))}</b> "
        f"(فعال: {to_fa_digits(active)})\n\n"
        "برای مشاهده جزئیات و مدیریت، روی سرویس بزنید:",
        reply_markup=services_list_keyboard(services),
        parse_mode="HTML",
    )


async def open_service(
    update: Update, context: ContextTypes.DEFAULT_TYPE, username: str
) -> None:
    query = update.callback_query
    await query.answer()
    svc = await _get_service(context, username)
    if not svc:
        await query.message.reply_text(
            "❌ این سرویس پیدا نشد. ممکن است حذف شده باشد.",
            reply_markup=services_list_keyboard(
                await fetch_services(context, update.effective_user.id)
            ),
        )
        return
    text = await _detail_text(context, update.effective_user.id, svc)
    await query.message.reply_text(
        text,
        reply_markup=await _detail_markup(context, username, str(svc.get("status") or "")),
        parse_mode="HTML",
        disable_web_page_preview=True,
    )


async def service_volume(update: Update, context: ContextTypes.DEFAULT_TYPE, username: str) -> None:
    query = update.callback_query
    await query.answer()
    svc = await _get_service(context, username)
    if not svc:
        await query.message.reply_text("❌ سرویس پیدا نشد.")
        return
    stats = _service_stats(svc)
    text = (
        f"📊 <b>اطلاعات حجمی {username}</b>\n\n"
        f"{_volume_line(stats)}\n"
    )
    if stats["limit"]:
        text += (
            f"📥 مصرف‌شده: <b>{fmt_gb(stats['used_gb'])} گیگابایت</b>\n"
            f"🧮 سهم مصرف: <b>{to_fa_digits(stats['percent'])}٪</b>\n"
        )
    else:
        text += "♾ این سرویس نامحدود است و محدودیت حجمی ندارد.\n"
    if str(svc.get("status")) in {"limited", "expired"}:
        text += UPGRADE_HINT
    await query.message.reply_text(
        text,
        reply_markup=await _detail_markup(context, username, str(svc.get("status") or "")),
        parse_mode="HTML",
    )


async def service_days(update: Update, context: ContextTypes.DEFAULT_TYPE, username: str) -> None:
    query = update.callback_query
    await query.answer()
    svc = await _get_service(context, username)
    if not svc:
        await query.message.reply_text("❌ سرویس پیدا نشد.")
        return
    stats = _service_stats(svc)
    text = f"📅 <b>روزهای باقی‌مانده {username}</b>\n\n{_days_line(stats)}\n"
    if stats["expire"]:
        text += f"⏳ تاریخ انقضا: <b>{to_shamsi(stats['expire'])}</b>\n"
    if stats["days"] is not None and stats["days"] <= 3:
        text += "\n⚠️ کمتر از ۳ روز باقی مانده؛ برای جلوگیری از قطعی، سرویس را تمدید کنید."
    await query.message.reply_text(
        text,
        reply_markup=await _detail_markup(context, username, str(svc.get("status") or "")),
        parse_mode="HTML",
    )


async def service_guide(update: Update, context: ContextTypes.DEFAULT_TYPE, username: str) -> None:
    query = update.callback_query
    await query.answer()
    svc = await _get_service(context, username)
    if not svc:
        await query.message.reply_text("❌ سرویس پیدا نشد.")
        return
    url = guide_url(username)
    text = (
        f"🧭 <b>راهنمای اتصال {username}</b>\n\n"
        "اطلاعات سرویس (حجم، روز باقی‌مانده و لینک) همراه با راهنمای گام‌به‌گام "
        "برای اندروید، آیفون، ویندوز، مک و لینوکس در این صفحه است:"
    )
    await query.message.reply_text(
        text,
        parse_mode="HTML",
        reply_markup=guide_inline_keyboard(url),
        disable_web_page_preview=True,
    )


async def service_configs(update: Update, context: ContextTypes.DEFAULT_TYPE, username: str) -> None:
    query = update.callback_query
    await query.answer()
    svc = await _get_service(context, username)
    if not svc:
        await query.message.reply_text("❌ سرویس پیدا نشد.")
        return
    link = extract_direct_link(svc)
    if not link:
        await query.message.reply_text(
            "⚠️ لینک اتصال از سرور دریافت نشد.\n"
            "از «🔄 بروزرسانی و دریافت لینک جدید» استفاده کنید یا با پشتیبانی تماس بگیرید.",
        )
        return
    try:
        png = make_config_qr_png(link)
        await query.message.reply_photo(
            photo=InputFile(BytesIO(png), filename="falcon-config-qr.png"),
            caption=f"📱 <b>QR کد {username}</b>\nبا اسکنر برنامه VPN اسکن کنید.",
            parse_mode="HTML",
        )
    except Exception:
        logger.warning("ارسال QR برای %s ناموفق بود", username)
    await query.message.reply_text(
        f"📥 <b>کانفیگ {username}</b>\n\n"
        f"<code>{link}</code>\n\n"
        "روی لینک بزنید تا کپی شود، سپس در برنامه VPN گزینه "
        "Import from clipboard را انتخاب کنید.",
        parse_mode="HTML",
        disable_web_page_preview=True,
    )


async def service_refresh(update: Update, context: ContextTypes.DEFAULT_TYPE, username: str) -> None:
    """خواندن دوباره کانفیگ از سرور و دادن لینک تازه (مثلاً بعد از تعویض دامنه)."""
    query = update.callback_query
    await query.answer("در حال دریافت لینک تازه از سرور…")
    svc = await _get_service(context, username)
    if not svc:
        await query.message.reply_text(
            "❌ این سرویس روی سرور پیدا نشد. اگر تازه حذف شده باشد، دیگر لینکی ندارد.",
            reply_markup=await _detail_markup(context, username, ""),
        )
        return
    link = extract_direct_link(svc)
    if not link:
        await query.message.reply_text(
            "⚠️ سرور هنوز لینکی برای این سرویس برنگرداند.\n"
            "چند دقیقه بعد دوباره تلاش کنید؛ اگر مشکل ادامه داشت با پشتیبانی تماس بگیرید.",
            reply_markup=InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            "🔄 تلاش مجدد", callback_data=f"svc:refresh:{username}"
                        )
                    ],
                    [
                        InlineKeyboardButton(
                            "🔙 بازگشت به سرویس", callback_data=f"svc:open:{username}"
                        )
                    ],
                ]
            ),
        )
        return
    stamp = to_shamsi(datetime.now())
    refresh_rows: list[list[InlineKeyboardButton]] = []
    if await _guide_setting_enabled(context):
        refresh_rows.append(
            [InlineKeyboardButton("🧭 راهنمای اتصال", url=guide_url(username))]
        )
    refresh_rows.extend(
        [
            [
                InlineKeyboardButton(
                    "📥 QR کانفیگ", callback_data=f"svc:cfg:{username}"
                )
            ],
            [
                InlineKeyboardButton(
                    "🔙 بازگشت به سرویس", callback_data=f"svc:open:{username}"
                )
            ],
        ]
    )
    await query.message.reply_text(
        f"🔄 <b>لینک تازه {username}</b>\n\n"
        f"<code>{link}</code>\n\n"
        f"🕒 زمان دریافت: {stamp}\n"
        "این لینک از خود سرور خوانده شده است؛ اگر دامنه یا تنظیمات سرور عوض شده باشد، "
        "همین لینک جدید را در برنامه VPN حذف و دوباره Import کنید.\n"
        "اگر در برنامه QR را اسکن می‌کنید، کد قبلی را پاک و از «📥 دریافت کانفیگ ها» کد تازه بگیرید.",
        parse_mode="HTML",
        disable_web_page_preview=True,
        reply_markup=InlineKeyboardMarkup(refresh_rows),
    )


async def service_toggle(update: Update, context: ContextTypes.DEFAULT_TYPE, username: str) -> None:
    query = update.callback_query
    marzban = context.bot_data["marzban"]
    svc = await marzban.get_user(username)
    if not svc:
        await query.answer("سرویس پیدا نشد", show_alert=True)
        await query.message.reply_text("❌ سرویس پیدا نشد.")
        return

    current = str(svc.get("status") or "")
    if current == "disabled":
        ok = await marzban.set_user_status(username, "active")
        toast = "▶️ سرویس فعال شد"
        action_fa = "فعال"
        success_line = "سرویس شما دوباره فعال شد. در برنامه VPN دکمه اتصال را روشن کنید."
    else:
        ok = await marzban.set_user_status(username, "disabled")
        toast = "⏸ سرویس غیرفعال شد"
        action_fa = "غیرفعال موقت"
        success_line = (
            "سرویس شما موقتاً غیرفعال شد. تا فعال‌سازی دوباره، اتصال برقرار "
            "نمی‌شود و حجم مصرف نمی‌شود."
        )

    if not ok:
        await query.answer("تغییر وضعیت ناموفق بود؛ دوباره تلاش کنید", show_alert=True)
        await query.message.reply_text(
            "❌ <b>عملیات ناموفق</b>\n\n"
            f"وضعیت سرویس <code>{username}</code> تغییر نکرد.\n"
            "چند لحظه بعد دوباره تلاش کنید؛ اگر مشکل ادامه داشت با پشتیبانی تماس بگیرید.",
            parse_mode="HTML",
        )
        return

    fresh = await marzban.get_user(username) or svc
    detail = await _detail_text(context, update.effective_user.id, fresh)
    detail = detail.replace("یکی از گزینه‌های زیر را انتخاب کنید:", "")
    detail = detail.replace(
        "🔌 اتصال شما در حال حاضر قطع است؛ با «▶️ فعال سازی موقت» دوباره وصل شوید.", ""
    )
    detail = "\n".join(line for line in detail.splitlines() if line.strip())
    detail = detail.rstrip() + "\n\nبرای ادامه از دکمه‌های زیر استفاده کنید 👇"
    markup = await _detail_markup(
        context, username, str(fresh.get("status") or ""), emphasize_toggle=True
    )
    await query.answer(toast)

    # ۱) پیام جزئیات همان‌جا ویرایش می‌شود (بدون متن موفقیت تکراری)
    try:
        await query.edit_message_text(
            detail,
            reply_markup=markup,
            parse_mode="HTML",
            disable_web_page_preview=True,
        )
    except Exception:
        logger.warning("ویرایش پیام سرویس %s ناموفق بود؛ پیام جدید ارسال شد", username)
        await query.message.reply_text(
            detail,
            reply_markup=markup,
            parse_mode="HTML",
            disable_web_page_preview=True,
        )

    # ۲) پیام موفقیت جداگانه و مرتب
    await query.message.reply_text(
        f"✅ <b>عملیات موفق</b>\n\n"
        f"🔌 وضعیت سرویس <code>{username}</code> به <b>{action_fa}</b> تغییر کرد.\n"
        f"📝 {success_line}\n"
        f"🕒 زمان: {to_shamsi(datetime.now())}",
        parse_mode="HTML",
        disable_web_page_preview=True,
    )


async def _is_trial_service(context: ContextTypes.DEFAULT_TYPE, username: str) -> bool:
    """سرویس تست رایگان را هم با نام و هم با سفارش kind='trial' می‌شناسیم."""
    if is_trial_username(username):
        return True
    db = (context.bot_data or {}).get("db")
    if not db:
        return False
    try:
        row = await db._fetchone(
            "SELECT id FROM orders WHERE (kind = 'trial' OR plan_name LIKE 'plan_trial%' "
            "OR payment_method = 'trial') AND renew_username = ? LIMIT 1",
            (username,),
        )
        if row:
            return True
        rows = await db._fetchall(
            "SELECT config_name FROM orders WHERE (kind = 'trial' OR plan_name LIKE 'plan_trial%' "
            "OR payment_method = 'trial') AND config_name IS NOT NULL "
            "ORDER BY id DESC LIMIT 300"
        )
    except Exception:
        return False
    for item in rows or []:
        name = str(item.get("config_name") or "").strip()
        if name and username.endswith(f"_{name}"):
            return True
    return False


async def service_delete_prompt(
    update: Update, context: ContextTypes.DEFAULT_TYPE, username: str
) -> None:
    query = update.callback_query
    if await _is_trial_service(context, username):
        await query.answer(
            "سرویس تست رایگان قابل حذف نیست؛ فقط یک‌بار به هر کاربر داده می‌شود.",
            show_alert=True,
        )
        return
    await query.answer()
    await query.message.reply_text(
        f"🗑 <b>حذف سرویس {username}</b>\n\n"
        "با حذف کامل، کانفیگ از سرور پاک می‌شود و لینک اتصال از کار می‌افتد.\n"
        "این کار قابل بازگشت نیست. مطمئن هستید؟",
        parse_mode="HTML",
        reply_markup=delete_confirm_keyboard(username),
    )


async def service_delete(
    update: Update, context: ContextTypes.DEFAULT_TYPE, username: str
) -> None:
    query = update.callback_query
    if await _is_trial_service(context, username):
        await query.answer(
            "سرویس تست رایگان قابل حذف نیست؛ فقط یک‌بار به هر کاربر داده می‌شود.",
            show_alert=True,
        )
        return
    await query.answer()
    ok = await context.bot_data["marzban"].delete_user(username)
    if not ok:
        await query.message.reply_text("⚠️ حذف سرویس در سرور ناموفق بود. با پشتیبانی تماس بگیرید.")
        return
    user_id = update.effective_user.id
    await query.message.reply_text(
        f"✅ سرویس <code>{username}</code> کامل حذف شد.",
        parse_mode="HTML",
        reply_markup=await _menu(context, user_id),
    )
    await show_services(update, context)


async def service_renew(
    update: Update, context: ContextTypes.DEFAULT_TYPE, username: str
) -> None:
    query = update.callback_query
    await query.answer()
    from handlers.buy import start_renew

    await start_renew(update, context, username)


async def service_add_volume(
    update: Update, context: ContextTypes.DEFAULT_TYPE, username: str
) -> None:
    """افزودن حجم دلخواه به همین کانفیگ، حتی اگر منقضی یا تمام‌شده باشد."""
    from handlers.gates import ensure_shop_enabled

    if not await ensure_shop_enabled(update, context):
        return
    query = update.callback_query
    svc = await _get_service(context, username)
    if not svc:
        await query.answer("سرویس پیدا نشد", show_alert=True)
        return
    await query.answer()
    context.user_data.pop("awaiting_extra_gb", None)
    context.user_data.pop("addvol_username", None)
    text = rtl(
        f"➕ <b>افزایش حجم سرویس</b>\n\n"
        f"👤 کانفیگ: <code>{username}</code>\n"
        f"💵 قیمت هر گیگابایت: <b>{format_price_fa(VOLUME_TOPUP_PRICE_PER_GB)} تومان</b>\n\n"
        "حجم انتخابی <b>به همان کانفیگ فعلی اضافه می‌شود</b> و مصرف/تاریخ انقضا "
        "ریست نمی‌شود؛ برای همین حتی سرویس منقضی یا تمام‌شده هم با افزایش حجم "
        "دوباره قابل استفاده می‌شود.\n\n"
        "حجم مورد نظر را انتخاب کنید:"
    )
    await query.message.reply_text(
        text,
        parse_mode="HTML",
        reply_markup=volume_topup_keyboard(username),
    )


async def service_add_volume_custom(
    update: Update, context: ContextTypes.DEFAULT_TYPE, username: str
) -> None:
    from handlers.gates import ensure_shop_enabled

    if not await ensure_shop_enabled(update, context):
        return
    query = update.callback_query
    await query.answer()
    context.user_data["addvol_username"] = username
    context.user_data["awaiting_extra_gb"] = True
    await query.message.reply_text(
        f"✏️ <b>حجم دلخواه</b>\n\n"
        f"چند گیگابایت به سرویس <code>{username}</code> اضافه شود؟\n"
        f"عددی بین ۱ تا {to_fa_digits(MAX_EXTRA_GB)} بفرستید. مثال: {to_fa_digits(3)}\n\n"
        f"<i>مبلغ به ازای هر گیگ {format_price_fa(VOLUME_TOPUP_PRICE_PER_GB)} تومان محاسبه می‌شود.</i>",
        parse_mode="HTML",
    )


def _parse_gb(raw: str) -> int:
    text = (raw or "").strip().translate(
        str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
    )
    text = text.replace(",", "").replace("٬", "").replace("،", "")
    try:
        return int(text)
    except ValueError:
        return 0


async def handle_extra_gb_text(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    from handlers.gates import ensure_shop_enabled

    if not await ensure_shop_enabled(update, context):
        context.user_data.pop("awaiting_extra_gb", None)
        context.user_data.pop("addvol_username", None)
        return
    username = (context.user_data.get("addvol_username") or "").strip()
    gb = _parse_gb(update.message.text or "")
    if not username:
        context.user_data["awaiting_extra_gb"] = False
        await update.message.reply_text(
            "جلسه افزایش حجم منقضی شده است. دوباره از «🔗 سرویس های من» شروع کنید."
        )
        return
    if not 1 <= gb <= MAX_EXTRA_GB:
        await update.message.reply_text(
            f"عدد معتبر نیست. عددی بین ۱ تا {to_fa_digits(MAX_EXTRA_GB)} بفرستید."
        )
        return
    context.user_data["awaiting_extra_gb"] = False
    context.user_data.pop("addvol_username", None)
    await _begin_volume_topup(update, context, username, gb)


async def _begin_volume_topup(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    username: str,
    gb: int,
) -> None:
    """ساخت سفارش افزایش حجم و نمایش روش‌های پرداخت."""
    from handlers.gates import ensure_shop_enabled

    if not await ensure_shop_enabled(update, context):
        return
    db = context.bot_data["db"]
    user_id = update.effective_user.id
    amount = int(gb) * VOLUME_TOPUP_PRICE_PER_GB
    try:
        await db.cancel_open_checkouts(user_id)
    except Exception:
        logger.warning("لغو سفارش‌های باز %s ناموفق بود", user_id, exc_info=True)
    order_id = await db.create_order(
        user_id=user_id,
        plan_name="volume_topup",
        amount=amount,
        payment_method="pending",
        renew_username=username,
        quantity=1,
        unit_price=amount,
        kind="volume_topup",
        extra_gb=gb,
    )
    context.user_data["order_id"] = order_id
    settings = await db.get_settings(
        ["online_payment_enabled", "card_payment_enabled"]
    )

    def _on(key: str, default: bool = True) -> bool:
        val = settings.get(key)
        if val is None or val == "":
            return default
        return str(val).strip().lower() in {"1", "true", "yes", "on"}

    text = rtl(
        f"🧾 <b>فاکتور افزایش حجم</b>\n\n"
        f"👤 کانفیگ: <code>{username}</code>\n"
        f"📊 حجم افزوده: <b>{to_fa_digits(gb)} گیگابایت</b>\n"
        f"💵 قیمت واحد: <b>{format_price_fa(VOLUME_TOPUP_PRICE_PER_GB)} تومان/گیگ</b>\n"
        f"💳 مبلغ قابل پرداخت: <b>{format_price_fa(amount)} تومان</b>\n"
        f"🆔 شماره سفارش: <code>{order_id}</code>\n\n"
        "پس از پرداخت، همین حجم به کانفیگ فعلی اضافه می‌شود.\n\n"
        "<b>روش پرداخت را انتخاب کنید:</b>"
    )
    reply = (
        update.callback_query.message.reply_text
        if update.callback_query
        else update.message.reply_text
    )
    await reply(
        text,
        parse_mode="HTML",
        reply_markup=payment_inline_keyboard(
            online_enabled=_on("online_payment_enabled", True),
            card_enabled=_on("card_payment_enabled", True),
        ),
    )


async def services_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """مسیریابی همه callbackهای بخش سرویس های من."""
    query = update.callback_query
    data = (query.data or "").strip()
    parts = data.split(":")
    action = parts[1] if len(parts) > 1 else ""
    if action == "addvolgb":
        username = parts[2] if len(parts) > 2 else ""
        gb = _parse_gb(parts[3] if len(parts) > 3 else "")
        if not username or not 1 <= gb <= MAX_EXTRA_GB:
            await query.answer("حجم نامعتبر", show_alert=True)
            return
        await query.answer()
        await _begin_volume_topup(update, context, username, gb)
        return
    username = ":".join(parts[2:]) if len(parts) > 2 else ""

    if action == "list":
        await show_services(update, context)
        return
    if not username:
        await query.answer("درخواست نامعتبر", show_alert=True)
        return
    if action == "open":
        await open_service(update, context, username)
    elif action == "vol":
        await service_volume(update, context, username)
    elif action == "days":
        await service_days(update, context, username)
    elif action == "guide":
        await service_guide(update, context, username)
    elif action == "cfg":
        await service_configs(update, context, username)
    elif action == "refresh":
        await service_refresh(update, context, username)
    elif action == "toggle":
        await service_toggle(update, context, username)
    elif action == "renew":
        await service_renew(update, context, username)
    elif action == "addvol":
        await service_add_volume(update, context, username)
    elif action == "addvolc":
        await service_add_volume_custom(update, context, username)
    elif action == "del":
        await service_delete_prompt(update, context, username)
    elif action == "delok":
        await service_delete(update, context, username)
    else:
        await query.answer("این گزینه در دسترس نیست", show_alert=True)
