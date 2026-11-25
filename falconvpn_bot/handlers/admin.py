"""هندلر پنل ادمین"""
from __future__ import annotations

import asyncio
import logging

from telegram import Update
from telegram.ext import ContextTypes

from config import format_price, is_admin
from utils.helpers import user_menu_keyboard
from utils.keyboard import (
    admin_keyboard,
    admin_order_keyboard,
    admin_user_keyboard,
)

logger = logging.getLogger(__name__)


async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """نمایش پنل ادمین"""
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("⛔ دسترسی ندارید.")
        return

    context.user_data["admin_mode"] = True
    await update.message.reply_text(
        "🛠 <b>پنل مدیریت</b>\n\nیکی از گزینه‌ها رو از منوی پایین انتخاب کنید:",
        reply_markup=admin_keyboard(),
        parse_mode="HTML",
    )


async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """آمار کلی"""
    db = context.bot_data["db"]
    total = await db.count_users()
    active = await db.count_active_users()
    revenue = await db.total_revenue()
    today = await db.today_users_count()

    text = (
        f"📊 <b>آمار سیستم</b>\n\n"
        f"👥 کل کاربران: <b>{total}</b>\n"
        f"✅ کاربران فعال: <b>{active}</b>\n"
        f"💰 درآمد کل: <b>{format_price(revenue)} تومان</b>\n"
        f"📅 کاربران امروز: <b>{today}</b>"
    )
    await update.message.reply_text(
        text, reply_markup=admin_keyboard(), parse_mode="HTML"
    )


async def admin_users(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """جستجوی کاربر"""
    context.user_data["admin_search"] = True
    await update.message.reply_text(
        "👥 <b>جستجوی کاربر</b>\n\n"
        "نام کاربری، نام یا آیدی عددی کاربر رو بفرستید:",
        parse_mode="HTML",
        reply_markup=admin_keyboard(),
    )


async def handle_user_search(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """جستجوی کاربر توسط ادمین"""
    if not context.user_data.get("admin_search"):
        return
    context.user_data["admin_search"] = False

    db = context.bot_data["db"]
    query_text = update.message.text.strip()
    results = await db.search_users(query_text)

    if not results:
        await update.message.reply_text(
            "❌ کاربری پیدا نشد.", reply_markup=admin_keyboard()
        )
        return

    for u in results[:5]:
        text = (
            f"👤 <b>کاربر</b>\n"
            f"🆔 آیدی: <code>{u['user_id']}</code>\n"
            f"📛 نام: {u.get('first_name') or '—'}\n"
            f"🏷 یوزرنیم: @{u.get('username') or '—'}\n"
            f"🔰 Marzban: <code>{u.get('marzban_username') or '—'}</code>\n"
            f"🚫 وضعیت: {'مسدود' if u.get('is_banned') else 'فعال'}"
        )
        await update.message.reply_text(
            text,
            reply_markup=admin_user_keyboard(u["user_id"], bool(u.get("is_banned"))),
            parse_mode="HTML",
        )


async def admin_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """شروع ارسال همگانی"""
    context.user_data["broadcast"] = True
    await update.message.reply_text(
        "📨 <b>ارسال همگانی</b>\n\nمتن پیام رو بفرستید:",
        parse_mode="HTML",
        reply_markup=admin_keyboard(),
    )


async def handle_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """ارسال پیام به همه کاربران"""
    if not context.user_data.get("broadcast"):
        return
    context.user_data["broadcast"] = False

    db = context.bot_data["db"]
    text = update.message.text
    user_ids = await db.get_all_user_ids()

    sent, failed = 0, 0
    for uid in user_ids:
        try:
            await context.bot.send_message(chat_id=uid, text=text)
            sent += 1
            await asyncio.sleep(0.05)
        except Exception:
            failed += 1

    await update.message.reply_text(
        f"✅ ارسال شد: {sent}\n❌ ناموفق: {failed}",
        reply_markup=admin_keyboard(),
    )


async def admin_pending(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """نمایش سفارشات در انتظار تایید"""
    db = context.bot_data["db"]
    orders = await db.get_pending_orders()

    if not orders:
        await update.message.reply_text(
            "✅ سفارش معلقی وجود ندارد.",
            reply_markup=admin_keyboard(),
        )
        return

    await update.message.reply_text(
        "⏳ سفارشات در انتظار تایید:",
        reply_markup=admin_keyboard(),
    )
    for order in orders[:10]:
        plan = await db.get_plan(order["plan_name"]) or {}
        text = (
            f"🧾 <b>سفارش #{order['id']}</b>\n"
            f"👤 کاربر: <code>{order['user_id']}</code>\n"
            f"📦 پلن: {plan.get('name', order['plan_name'])}\n"
            f"💰 مبلغ: {format_price(order['amount'])} تومان\n"
            f"📅 تاریخ: {order['created_at']}\n"
            f"📌 وضعیت: {order['status']}"
        )
        await update.message.reply_text(
            text,
            reply_markup=admin_order_keyboard(order["id"], order["user_id"]),
            parse_mode="HTML",
        )


async def approve_order(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """تایید پرداخت و فعال‌سازی اشتراک"""
    query = update.callback_query
    if not is_admin(update.effective_user.id):
        await query.answer("⛔ دسترسی ندارید", show_alert=True)
        return


    await query.answer()
    order_id = int(query.data.split(":", 1)[1])
    db = context.bot_data["db"]
    order = await db.get_order(order_id)
    if not order:
        await query.edit_message_text(f"❌ سفارش #{order_id} یافت نشد.")
        return

    from handlers.shop import activate_subscription

    success = await activate_subscription(context, order["user_id"], order_id)

    if success:
        await query.edit_message_text(f"✅ سفارش #{order_id} تایید و اشتراک فعال شد.")
    else:
        await query.edit_message_text(f"❌ خطا در فعال‌سازی سفارش #{order_id}.")


async def reject_order(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """رد سفارش"""
    query = update.callback_query
    if not is_admin(update.effective_user.id):
        await query.answer("⛔ دسترسی ندارید", show_alert=True)
        return


    await query.answer()
    order_id = int(query.data.split(":", 1)[1])
    db = context.bot_data["db"]
    order = await db.get_order(order_id)
    if not order:
        await query.edit_message_text("❌ سفارش یافت نشد.")
        return

    await db.update_order_status(order_id, "failed")
    await db.update_order_payments_status(order_id, "failed")

    try:
        await context.bot.send_message(
            chat_id=order["user_id"],
            text=(
                f"❌ <b>پرداخت تایید نشد</b>\n\n"
                f"سفارش شماره <code>{order_id}</code> رد شد.\n\n"
                f"اگر واریز انجام شده، با پشتیبانی تماس بگیرید."
            ),
            parse_mode="HTML",
            reply_markup=await user_menu_keyboard(context.bot_data["db"], order["user_id"]),
        )
    except Exception:
        pass

    await query.edit_message_text(f"❌ سفارش #{order_id} رد شد.")


async def ban_user(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """مسدود کردن کاربر"""
    query = update.callback_query
    if not is_admin(update.effective_user.id):
        await query.answer("⛔ دسترسی ندارید", show_alert=True)
        return

    await query.answer()
    target_id = int(query.data.split(":", 1)[1])
    db = context.bot_data["db"]
    await db.ban_user(target_id)
    await query.edit_message_text(f"🚫 کاربر {target_id} مسدود شد.")


async def unban_user(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """رفع مسدودی کاربر"""
    query = update.callback_query
    if not is_admin(update.effective_user.id):
        await query.answer("⛔ دسترسی ندارید", show_alert=True)
        return

    await query.answer()
    target_id = int(query.data.split(":", 1)[1])
    db = context.bot_data["db"]
    await db.unban_user(target_id)
    await query.edit_message_text(f"✅ مسدودی کاربر {target_id} رفع شد.")
