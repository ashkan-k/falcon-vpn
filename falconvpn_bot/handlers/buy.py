"""فرآیند خرید سرویس: حجمی/نامحدود → مدت → حجم → تعداد → نام → پرداخت."""
from __future__ import annotations

import logging

from telegram import Update
from telegram.ext import ContextTypes

from config import format_price_fa, to_fa_digits
from utils.catalog import (
    CATEGORY_UNLIMITED,
    CATEGORY_VOLUME,
    DURATIONS,
    category_label,
    category_emoji,
    duration_label,
    plan_short_volume,
    plan_title,
    plan_volume_label,
)
from utils.helpers import random_config_name, sanitize_config_name, user_menu_keyboard
from utils.keyboard import (
    buy_categories_keyboard,
    buy_durations_keyboard,
    buy_quantity_keyboard,
    buy_servers_keyboard,
    buy_volume_keyboard,
    config_name_keyboard,
    payment_inline_keyboard,
)

logger = logging.getLogger(__name__)

MAX_QUANTITY = 10

STATE_KEYS = (
    "awaiting_config_name",
    "awaiting_quantity",
    "awaiting_server",
    "server_choices",
    "plan_key",
    "checkout_category",
    "checkout_months",
    "checkout_server",
    "checkout_mode",
    "quantity",
    "unit_price",
    "config_name",
    "renew_username",
    "order_id",
)


def clear_buy_state(context: ContextTypes.DEFAULT_TYPE) -> None:
    for key in STATE_KEYS:
        context.user_data.pop(key, None)


def _is_renew(context: ContextTypes.DEFAULT_TYPE) -> bool:
    return bool((context.user_data.get("renew_username") or "").strip())


async def show_buy_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """ورود به خرید سرویس از منوی پایین یا دکمه شیشه‌ای."""
    clear_buy_state(context)
    context.user_data["checkout_mode"] = "buy"
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.message.edit_text(
            "🛒 <b>خرید سرویس</b>\n\nنوع سرویس را انتخاب کنید:",
            reply_markup=buy_categories_keyboard(),
            parse_mode="HTML",
        )
        return
    await update.message.reply_text(
        "🛒 <b>خرید سرویس</b>\n\nنوع سرویس را انتخاب کنید:",
        reply_markup=buy_categories_keyboard(),
        parse_mode="HTML",
    )


async def start_renew(
    update: Update, context: ContextTypes.DEFAULT_TYPE, username: str
) -> None:
    """شروع تمدید همان کانفیگ (بدون ساخت کانفیگ جدید)."""
    clear_buy_state(context)
    context.user_data["checkout_mode"] = "renew"
    context.user_data["renew_username"] = username
    text = (
        f"♻️ <b>تمدید سرویس</b>\n\n"
        f"👤 کانفیگ: <code>{username}</code>\n\n"
        "پس از پرداخت، همین کانفیگ تمدید می‌شود "
        "(حجم پلن جدید اعمال و مصرف ریست می‌شود).\n\n"
        "نوع سرویس را انتخاب کنید:"
    )
    if update.callback_query:
        await update.callback_query.message.edit_text(
            text, reply_markup=buy_categories_keyboard(renew=True), parse_mode="HTML"
        )
        return
    await update.message.reply_text(
        text, reply_markup=buy_categories_keyboard(renew=True), parse_mode="HTML"
    )


async def buy_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    data = (query.data or "").strip()
    parts = data.split(":")
    action = parts[1] if len(parts) > 1 else ""

    if action == "home":
        await show_buy_menu(update, context)
        return

    if action == "cancel":
        await query.answer("خرید لغو شد")
        clear_buy_state(context)
        await query.message.edit_text("خرید لغو شد. هر زمان خواستید دوباره شروع کنید.")
        await query.message.reply_text(
            "منوی اصلی:",
            reply_markup=await user_menu_keyboard(
                context.bot_data["db"], update.effective_user.id
            ),
        )
        return

    if action == "cat":
        category = parts[2] if len(parts) > 2 else ""
        await _show_durations(update, context, category)
        return

    if action == "mon":
        category = parts[2] if len(parts) > 2 else ""
        try:
            months = int(parts[3])
        except (IndexError, ValueError):
            await query.answer("درخواست نامعتبر", show_alert=True)
            return
        await _show_plans(update, context, category, months)
        return

    if action == "plan":
        plan_id = parts[2] if len(parts) > 2 else ""
        await _pick_plan(update, context, plan_id)
        return

    if action == "srv":
        try:
            server_id = int(parts[2])
        except (IndexError, ValueError):
            await query.answer("سرور نامعتبر", show_alert=True)
            return
        await _pick_server(update, context, server_id)
        return

    if action == "qty":
        value = parts[2] if len(parts) > 2 else ""
        await _pick_quantity(update, context, value)
        return

    if action == "name":
        value = parts[2] if len(parts) > 2 else ""
        if value == "random":
            await _random_name(update, context)
            return
    if action == "back":
        target = parts[2] if len(parts) > 2 else ""
        if target == "cat":
            await _show_categories(update, context)
            return
        if target == "mon":
            category = parts[3] if len(parts) > 3 else ""
            await _show_durations(update, context, category)
            return
    await query.answer("این گزینه در دسترس نیست", show_alert=True)


async def _show_categories(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    await query.message.edit_text(
        "🛒 <b>خرید سرویس</b>\n\nنوع سرویس را انتخاب کنید:",
        reply_markup=buy_categories_keyboard(renew=_is_renew(context)),
        parse_mode="HTML",
    )


async def _show_durations(
    update: Update, context: ContextTypes.DEFAULT_TYPE, category: str
) -> None:
    query = update.callback_query
    if category not in DURATIONS:
        await query.answer("نوع سرویس نامعتبر است", show_alert=True)
        return
    await query.answer()
    context.user_data["checkout_category"] = category
    await query.message.edit_text(
        f"{category_emoji(category)} <b>{category_label(category)}</b>\n\n"
        "مدت زمان را انتخاب کنید:",
        reply_markup=buy_durations_keyboard(category, DURATIONS[category]),
        parse_mode="HTML",
    )


async def _show_plans(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    category: str,
    months: int,
) -> None:
    query = update.callback_query
    if category not in DURATIONS or months not in DURATIONS[category]:
        await query.answer("مدت زمان نامعتبر است", show_alert=True)
        return
    plans = await context.bot_data["db"].get_catalog_plans(category, months)
    if not plans:
        await query.answer("برای این مدت پلنی ثبت نشده است", show_alert=True)
        return
    await query.answer()
    context.user_data["checkout_category"] = category
    context.user_data["checkout_months"] = months
    if category == CATEGORY_UNLIMITED:
        intro = "یکی از مدت‌های زیر را انتخاب کنید:"
    else:
        intro = "یکی از حجم‌های زیر را انتخاب کنید:"
    await query.message.edit_text(
        f"{category_emoji(category)} <b>{category_label(category)}</b> — "
        f"{duration_label(months)}\n\n{intro}",
        reply_markup=buy_volume_keyboard(category, months, plans),
        parse_mode="HTML",
    )


async def _pick_plan(
    update: Update, context: ContextTypes.DEFAULT_TYPE, plan_id: str
) -> None:
    query = update.callback_query
    db = context.bot_data["db"]
    plan = await db.get_catalog_plan(plan_id)
    if not plan or not plan.get("is_active"):
        await query.answer("این پلن در دسترس نیست", show_alert=True)
        return
    await query.answer()
    context.user_data["plan_key"] = plan["id"]
    context.user_data["unit_price"] = int(plan["price"])
    context.user_data["quantity"] = 1
    context.user_data.pop("config_name", None)

    servers = await db.list_servers()
    if len(servers) > 1:
        context.user_data["server_choices"] = {
            int(s["id"]): s for s in servers if s.get("id") is not None
        }
        await query.message.edit_text(
            f"🧾 <b>اطلاعات خرید</b>\n\n{_plan_info_block(plan)}\n"
            "📍 لوکیشن سرور را انتخاب کنید:",
            reply_markup=buy_servers_keyboard(servers),
            parse_mode="HTML",
        )
        return

    context.user_data["checkout_server"] = servers[0] if servers else None
    if _is_renew(context):
        await query.answer()
        await finish_checkout(update, context)
        return
    await _ask_quantity(update, context, plan)


def _plan_info_block(plan: dict) -> str:
    lines = [
        f"📦 نوع: <b>{category_label(plan.get('category') or CATEGORY_VOLUME)}</b>",
        f"⏳ مدت: <b>{duration_label(int(plan.get('months') or 1))}</b> "
        f"({to_fa_digits(int(plan.get('days') or 0))} روز)",
        f"📊 حجم: <b>{plan_volume_label(plan)}</b>",
    ]
    return "\n".join(lines)


async def _pick_server(
    update: Update, context: ContextTypes.DEFAULT_TYPE, server_id: int
) -> None:
    query = update.callback_query
    choices = context.user_data.get("server_choices") or {}
    server = choices.get(int(server_id))
    if not server:
        await query.answer("این لوکیشن در دسترس نیست", show_alert=True)
        return
    await query.answer()
    context.user_data["checkout_server"] = server
    plan = await context.bot_data["db"].get_catalog_plan(
        context.user_data.get("plan_key") or ""
    )
    if not plan:
        await query.message.edit_text("پلن پیدا نشد. دوباره خرید را شروع کنید.")
        return
    if _is_renew(context):
        await finish_checkout(update, context)
        return
    await _ask_quantity(update, context, plan)


async def _ask_quantity(
    update: Update, context: ContextTypes.DEFAULT_TYPE, plan: dict
) -> None:
    query = update.callback_query
    server = context.user_data.get("checkout_server") or {}
    location = server.get("location") or server.get("name") if server else ""
    lines = ["🧾 <b>اطلاعات خرید</b>", "", _plan_info_block(plan)]
    if location:
        lines.append(f"📍 لوکیشن: <b>{location}</b>")
    lines.append(f"💰 قیمت واحد: <b>{format_price_fa(plan['price'])} تومان</b>")
    lines.append("")
    lines.append("<b>چه تعداد میخواهید؟</b>")
    await query.message.edit_text(
        "\n".join(lines),
        reply_markup=buy_quantity_keyboard(),
        parse_mode="HTML",
    )


async def _pick_quantity(
    update: Update, context: ContextTypes.DEFAULT_TYPE, value: str
) -> None:
    query = update.callback_query
    if value == "more":
        await query.answer()
        context.user_data["awaiting_quantity"] = True
        await query.message.edit_text(
            "🔢 <b>تعداد سرویس</b>\n\n"
            f"عددی بین ۱ تا {to_fa_digits(MAX_QUANTITY)} بفرستید.\n"
            f"مثال: {to_fa_digits(2)}",
            parse_mode="HTML",
        )
        return
    try:
        quantity = int(value)
    except ValueError:
        await query.answer("تعداد نامعتبر", show_alert=True)
        return
    if not 1 <= quantity <= MAX_QUANTITY:
        await query.answer(
            f"تعداد باید بین ۱ تا {to_fa_digits(MAX_QUANTITY)} باشد", show_alert=True
        )
        return
    await query.answer()
    context.user_data["quantity"] = quantity
    context.user_data["awaiting_quantity"] = False
    plan = await context.bot_data["db"].get_catalog_plan(
        context.user_data.get("plan_key") or ""
    )
    if not plan:
        await query.message.edit_text("پلن پیدا نشد. دوباره خرید را شروع کنید.")
        return
    if _is_renew(context):
        await finish_checkout(update, context)
        return
    await _ask_config_name(update, context)


async def _ask_config_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data["awaiting_config_name"] = True
    text = (
        "🏷 <b>نام کانفیگ</b>\n\n"
        "یک نام انگلیسی برای کانفیگ بنویسید (۲ تا ۲۰ حرف، فقط a-z).\n"
        "مثال: <code>ashkan</code>\n\n"
        "⚠️ نامی که قبلاً برای شما ساخته شده، دوباره پذیرفته نمی‌شود.\n\n"
        "یا دکمه «🎲 نام تصادفی» را بزنید."
    )
    if update.callback_query:
        await update.callback_query.message.edit_text(
            text, reply_markup=config_name_keyboard(), parse_mode="HTML"
        )
        return
    await update.message.reply_text(
        text, reply_markup=config_name_keyboard(), parse_mode="HTML"
    )


async def handle_quantity_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    raw = (update.message.text or "").strip()
    normalized = raw.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
    try:
        quantity = int(normalized)
    except ValueError:
        quantity = 0
    if not 1 <= quantity <= MAX_QUANTITY:
        await update.message.reply_text(
            f"عدد معتبر نیست. عددی بین ۱ تا {to_fa_digits(MAX_QUANTITY)} بفرستید."
        )
        return
    context.user_data["quantity"] = quantity
    context.user_data["awaiting_quantity"] = False
    if _is_renew(context):
        await finish_checkout(update, context)
        return
    await _ask_config_name(update, context)


async def _first_taken_config_name(
    context: ContextTypes.DEFAULT_TYPE, user_id: int, name: str
) -> str | None:
    """اگر نام درخواستی (یا نسخه‌های شماره‌دار آن) قبلاً ساخته شده باشد، آن را برمی‌گرداند."""
    marzban = (context.bot_data or {}).get("marzban")
    if not marzban:
        return None
    quantity = max(1, int(context.user_data.get("quantity") or 1))
    candidates = [name] + [f"{name}{index + 1}" for index in range(1, quantity)]
    for candidate in candidates:
        username = f"falcon_{user_id}_{candidate}"
        try:
            existing = await marzban.get_user(username)
        except Exception:
            logger.warning("بررسی تکراری بودن نام %s ناموفق بود", username, exc_info=True)
            continue
        if existing:
            return username
    return None


async def handle_config_name_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not context.user_data.get("plan_key"):
        context.user_data["awaiting_config_name"] = False
        await update.message.reply_text(
            "جلسه خرید منقضی شده است. لطفاً دوباره از «🛒 خرید سرویس» شروع کنید.",
            reply_markup=await user_menu_keyboard(
                context.bot_data["db"], update.effective_user.id
            ),
        )
        return

    name = sanitize_config_name((update.message.text or "").strip())
    if not name:
        await update.message.reply_text(
            "فقط حروف انگلیسی (۲ تا ۲۰ حرف).\nمثال: <code>ashkan</code>",
            parse_mode="HTML",
        )
        return

    taken = await _first_taken_config_name(
        context, update.effective_user.id, name
    )
    if taken:
        await update.message.reply_text(
            "⚠️ <b>این نام قبلاً استفاده شده است</b>\n\n"
            f"کانفیگ <code>{taken}</code> از قبل برای شما ساخته شده.\n"
            "یک نام دیگر بفرستید یا «🎲 نام تصادفی» را بزنید.",
            parse_mode="HTML",
            reply_markup=config_name_keyboard(),
        )
        return

    context.user_data["config_name"] = name
    context.user_data["awaiting_config_name"] = False
    await finish_checkout(update, context)


async def _random_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer("🎲 نام تصادفی انتخاب شد")
    name = random_config_name()
    for _ in range(5):
        if not await _first_taken_config_name(
            context, update.effective_user.id, name
        ):
            break
        name = random_config_name()
    context.user_data["config_name"] = name
    context.user_data["awaiting_config_name"] = False
    await query.message.edit_text(
        f"🎲 نام کانفیگ: <code>{name}</code>\n\nدر حال ساخت فاکتور…",
        parse_mode="HTML",
    )
    await finish_checkout(update, context)


async def finish_checkout(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """ساخت سفارش و نمایش فاکتور + روش‌های پرداخت."""
    from handlers.shop import _bot_settings, _is_on, activate_subscription

    db = context.bot_data["db"]
    user_id = update.effective_user.id
    plan_key = context.user_data.get("plan_key")
    plan = await db.get_catalog_plan(plan_key) if plan_key else None
    if not plan:
        await _safe_reply(update, "پلن پیدا نشد. دوباره خرید را شروع کنید.")
        return

    is_renew = _is_renew(context)
    renew_username = (context.user_data.get("renew_username") or "").strip() or None
    quantity = 1 if is_renew else max(1, int(context.user_data.get("quantity") or 1))
    unit_price = int(plan.get("price") or 0)
    total = unit_price * quantity
    raw_name = (context.user_data.get("config_name") or "").strip()
    config_name = sanitize_config_name(raw_name) if raw_name else None
    if raw_name and not config_name:
        await _safe_reply(
            update,
            "نام کانفیگ معتبر نیست. فقط حروف انگلیسی ۲ تا ۲۰ حرف مجاز است.",
        )
        return
    server = context.user_data.get("checkout_server") or {}
    server_id = int(server["id"]) if server.get("id") is not None else None
    location = (server.get("location") or server.get("name") or "") if server else ""

    try:
        await db.cancel_open_checkouts(user_id)
    except Exception:
        logger.warning("لغو سفارش‌های باز کاربر %s ناموفق بود", user_id, exc_info=True)

    order_id = await db.create_order(
        user_id=user_id,
        plan_name=plan["id"],
        amount=total,
        payment_method="pending",
        server_id=server_id,
        config_name=None if is_renew else config_name,
        renew_username=renew_username,
        quantity=quantity,
        unit_price=unit_price,
    )
    context.user_data["order_id"] = order_id

    if total == 0:
        ok = await activate_subscription(context, user_id, order_id)
        await _safe_reply(
            update,
            "سرویس رایگان فعال شد." if ok else "فعال‌سازی ناموفق بود.",
            markup=await user_menu_keyboard(db, user_id),
        )
        return

    settings = await _bot_settings(context)
    wallet = await db.get_wallet(user_id)
    lines = [
        "🧾 <b>فاکتور سفارش</b>",
        "",
        f"📦 پلن: {plan.get('emoji', '')} <b>{plan_title(plan)}</b>",
        f"📊 حجم: <b>{plan_volume_label(plan)}</b>",
        f"📅 مدت: <b>{duration_label(int(plan.get('months') or 1))}</b>",
    ]
    if location:
        lines.append(f"📍 لوکیشن: <b>{location}</b>")
    if is_renew:
        lines.append(f"👤 کانفیگ تمدیدی: <code>{renew_username}</code>")
    else:
        prefix = f"falcon_{user_id}_{config_name}" if config_name else "خودکار"
        lines.append(f"🏷 نام کانفیگ: <code>{prefix}</code>")
        lines.append(f"👥 تعداد: <b>{to_fa_digits(quantity)}</b>")
        if quantity > 1:
            lines.append(
                f"<i>نام نهایی هر کانفیگ: {prefix}۱ … {prefix}{to_fa_digits(quantity)}</i>"
            )
    lines.extend(
        [
            f"💰 قیمت واحد: <b>{format_price_fa(unit_price)} تومان</b>",
            f"💳 مبلغ قابل پرداخت: <b>{format_price_fa(total)} تومان</b>",
            f"👛 موجودی کیف پول: <b>{format_price_fa(wallet)} تومان</b>",
            f"🆔 شماره سفارش: <code>{order_id}</code>",
            "",
            "<b>روش پرداخت را انتخاب کنید:</b>",
        ]
    )
    if is_renew:
        lines.append(
            "<i>پس از پرداخت، همین کانفیگ تمدید می‌شود و کانفیگ جدیدی ساخته نمی‌شود.</i>"
        )
    markup = payment_inline_keyboard(
        online_enabled=_is_on(settings, "online_payment_enabled", True),
        card_enabled=_is_on(settings, "card_payment_enabled", True),
    )
    context.user_data.pop("awaiting_config_name", None)
    context.user_data.pop("awaiting_quantity", None)
    await _safe_reply(update, "\n".join(lines), markup=markup)


async def _safe_reply(update: Update, text: str, *, markup=None) -> None:
    """پاسخ به پیام یا callback (بعد از edit قبلی)."""
    if update.callback_query:
        await update.callback_query.message.reply_text(
            text, reply_markup=markup, parse_mode="HTML", disable_web_page_preview=True
        )
    else:
        await update.message.reply_text(
            text, reply_markup=markup, parse_mode="HTML", disable_web_page_preview=True
        )
