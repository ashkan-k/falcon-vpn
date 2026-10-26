"""هندلر خرید اشتراک و فرآیند پرداخت"""
from __future__ import annotations

import logging
import secrets

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, Update
from telegram.ext import ContextTypes

from config import format_price
from utils.helpers import build_activation_message, extract_direct_link
from utils.keyboard import (
    BTN_BACK,
    BTN_CANCEL_ORDER,
    BTN_PAY_CARD,
    BTN_PAY_ONLINE,
    main_menu_keyboard,
    payment_keyboard,
    plan_key_from_label,
    plans_keyboard,
)

logger = logging.getLogger(__name__)


async def _active_plans(context: ContextTypes.DEFAULT_TYPE) -> dict:
    return await context.bot_data["db"].get_plans_dict(active_only=True)


async def _bot_settings(context: ContextTypes.DEFAULT_TYPE) -> dict[str, str]:
    return await context.bot_data["db"].get_settings(
        [
            "shop_enabled",
            "online_payment_enabled",
            "card_payment_enabled",
            "maintenance_mode",
            "maintenance_message",
        ]
    )


def _is_on(settings: dict, key: str, default: bool = True) -> bool:
    val = settings.get(key)
    if val is None or val == "":
        return default
    return str(val).strip().lower() in {"1", "true", "yes", "on"}


def _pay_kb(settings: dict):
    return payment_keyboard(
        online_enabled=_is_on(settings, "online_payment_enabled", True),
        card_enabled=_is_on(settings, "card_payment_enabled", True),
    )


async def show_plans(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    *,
    renew: bool = False,
) -> None:
    """نمایش لیست پلن‌ها (خرید یا تمدید)."""
    # اگر وسط ارسال رسید بوده و برگشته، دیگر رسید را به سفارش قبلی وصل نکن
    context.user_data.pop("awaiting_receipt", None)
    context.user_data.pop("awaiting_receipt_order_id", None)
    if not renew:
        context.user_data.pop("renew_username", None)
        context.user_data.pop("renew_choices", None)
        context.user_data.pop("awaiting_renew_target", None)

    settings = await _bot_settings(context)
    if _is_on(settings, "maintenance_mode", False):
        await update.message.reply_text(
            settings.get("maintenance_message")
            or "🛠 ربات موقتاً در دسترس نیست.",
            reply_markup=main_menu_keyboard(update.effective_user.id),
            parse_mode="HTML",
        )
        return

    if not _is_on(settings, "shop_enabled", True):
        await update.message.reply_text(
            "🔒 خرید اشتراک فعلاً غیرفعال است.\nلطفاً بعداً تلاش کنید یا با پشتیبانی تماس بگیرید.",
            reply_markup=main_menu_keyboard(update.effective_user.id),
        )
        return

    plans = await _active_plans(context)
    if not plans:
        await update.message.reply_text(
            "⚠️ در حال حاضر پلن فعالی موجود نیست. لطفاً بعداً تلاش کنید.",
            reply_markup=main_menu_keyboard(update.effective_user.id),
        )
        return

    renew_user = (context.user_data.get("renew_username") or "").strip()
    if renew or renew_user:
        title = "🔄 <b>انتخاب پلن تمدید</b>"
        intro = (
            f"کانفیگ انتخاب‌شده: <code>{renew_user}</code>\n\n"
            if renew_user
            else ""
        )
        hint = (
            "با پرداخت موفق، حجم و مهلت همین کانفیگ طبق پلن انتخابی تمدید می‌شود "
            "(مصرف فعلی صفر و مهلت از باقی‌مانده فعلی حساب می‌شود).\n\n"
            "یکی از پلن‌های زیر را انتخاب کنید:\n"
        )
    else:
        title = "🛒 <b>انتخاب پلن اشتراک</b>"
        intro = ""
        hint = (
            "✨ همه پلن‌ها با <b>کاربر نامحدود</b> ارائه می‌شوند؛ "
            "یعنی روی چند دستگاه همزمان بدون محدودیت کاربر وصل می‌شوید.\n"
            "اینترنت آزاد، پایدار و مناسب استفاده روزمره.\n\n"
            "یکی از پلن‌های زیر را از منوی پایین انتخاب کنید:\n"
        )

    text = f"{title}\n\n{intro}{hint}"
    for plan in plans.values():
        text += f"\n{plan['emoji']} <b>{plan['name']}</b> — {format_price(plan['price'])} تومان"

    await update.message.reply_text(
        text, reply_markup=plans_keyboard(plans), parse_mode="HTML"
    )


async def start_renew(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """شروع تمدید: انتخاب کانفیگ کاربر، سپس پلن و پرداخت."""
    from handlers.commerce import clear_checkout_state

    clear_checkout_state(context)
    settings = await _bot_settings(context)
    if _is_on(settings, "maintenance_mode", False):
        await update.message.reply_text(
            settings.get("maintenance_message")
            or "🛠 ربات موقتاً در دسترس نیست.",
            reply_markup=main_menu_keyboard(update.effective_user.id),
            parse_mode="HTML",
        )
        return
    if not _is_on(settings, "shop_enabled", True):
        await update.message.reply_text(
            "🔒 تمدید اشتراک فعلاً غیرفعال است.",
            reply_markup=main_menu_keyboard(update.effective_user.id),
        )
        return

    user_id = update.effective_user.id
    marzban = context.bot_data["marzban"]
    configs = await marzban.users_for_telegram(user_id)
    if not configs:
        bot_user = await context.bot_data["db"].get_user(user_id)
        stored = (bot_user or {}).get("marzban_username")
        if stored:
            one = await marzban.get_user(stored)
            if one:
                configs = [one]

    if not configs:
        await update.message.reply_text(
            "🔄 برای تمدید، ابتدا باید یک اشتراک فعال داشته باشید.\n"
            "از «خرید اشتراک» یک پلن تهیه کنید.",
            reply_markup=main_menu_keyboard(user_id),
        )
        return

    if len(configs) == 1:
        username = configs[0].get("username")
        if not username:
            await update.message.reply_text(
                "کانفیگ معتبری پیدا نشد.",
                reply_markup=main_menu_keyboard(user_id),
            )
            return
        context.user_data["renew_username"] = username
        await show_plans(update, context, renew=True)
        return

    choices = {}
    rows = []
    for cfg in configs:
        username = (cfg.get("username") or "").strip()
        if not username:
            continue
        label = f"👤 {username}"
        choices[label] = username
        rows.append([label])
    if not rows:
        await update.message.reply_text(
            "کانفیگ معتبری برای تمدید پیدا نشد.",
            reply_markup=main_menu_keyboard(user_id),
        )
        return
    rows.append([BTN_BACK])
    context.user_data["awaiting_renew_target"] = True
    context.user_data["renew_choices"] = choices
    await update.message.reply_text(
        "🔄 <b>تمدید اشتراک</b>\n\n"
        "کدام کانفیگ را می‌خواهید تمدید کنید؟",
        parse_mode="HTML",
        reply_markup=ReplyKeyboardMarkup(rows, resize_keyboard=True),
    )


async def handle_renew_target(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    label = (update.message.text or "").strip()
    chosen = (context.user_data.get("renew_choices") or {}).get(label)
    if not chosen:
        await update.message.reply_text("این کانفیگ در لیست نیست. از دکمه‌ها انتخاب کنید.")
        return
    context.user_data["awaiting_renew_target"] = False
    context.user_data["renew_username"] = chosen
    context.user_data.pop("renew_choices", None)
    await show_plans(update, context, renew=True)


async def select_plan(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """انتخاب پلن و نمایش فاکتور / شروع تمدید."""
    settings = await _bot_settings(context)
    if not _is_on(settings, "shop_enabled", True) or _is_on(settings, "maintenance_mode", False):
        await show_plans(update, context)
        return

    plans = await _active_plans(context)
    plan_key = plan_key_from_label(update.message.text.strip(), plans)
    if not plan_key or plan_key not in plans:
        await update.message.reply_text(
            "❌ پلن نامعتبر است.",
            reply_markup=plans_keyboard(plans),
        )
        return

    user_id = update.effective_user.id
    online_on = _is_on(settings, "online_payment_enabled", True)
    card_on = _is_on(settings, "card_payment_enabled", True)
    if not online_on and not card_on:
        await update.message.reply_text(
            "⚠️ در حال حاضر هیچ روش پرداختی فعال نیست.\nلطفاً با پشتیبانی تماس بگیرید.",
            reply_markup=main_menu_keyboard(user_id),
        )
        return

    renew_username = (context.user_data.get("renew_username") or "").strip()
    if renew_username:
        from handlers.commerce import ask_referral_code, clear_checkout_state

        clear_checkout_state(context, keep_plan=True)
        context.user_data["plan_key"] = plan_key
        context.user_data["renew_username"] = renew_username
        # لوکیشن همان سرور پیش‌فرض؛ کانفیگ موجود تمدید می‌شود
        db = context.bot_data["db"]
        servers = await db.list_servers()
        context.user_data["checkout_server"] = servers[0] if servers else None
        await ask_referral_code(update, context)
        return

    from handlers.commerce import ask_config_name

    await ask_config_name(update, context, plan_key)


async def pay_online(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """پرداخت آنلاین از فروشگاه وردپرس؛ مرورگر با رفرر خود سایت به فینوپال می‌رود."""
    settings = await _bot_settings(context)
    if not _is_on(settings, "online_payment_enabled", True):
        await update.message.reply_text(
            "🔒 پرداخت آنلاین فعلاً غیرفعال است.",
            reply_markup=_pay_kb(settings),
        )
        return

    order_id = context.user_data.get("order_id")
    if not order_id:
        await update.message.reply_text(
            "سفارش فعالی نیست. اول پلن رو انتخاب کنید.",
            reply_markup=main_menu_keyboard(update.effective_user.id),
        )
        return

    db = context.bot_data["db"]
    order = await db.get_order(order_id)
    if not order:
        await update.message.reply_text("❌ سفارش یافت نشد.")
        return
    if order.get("status") == "paid":
        await update.message.reply_text(
            "این سفارش قبلاً پرداخت و فعال شده است.",
            reply_markup=main_menu_keyboard(update.effective_user.id),
        )
        return

    site = (await db.get_setting("wp_site_url", "")).strip().rstrip("/")
    host = ""
    try:
        from urllib.parse import urlparse

        parsed = urlparse(site)
        host = (parsed.hostname or "").lower()
    except Exception:
        host = ""
    private_hosts = {
        "",
        "localhost",
        "127.0.0.1",
        "0.0.0.0",
        "::1",
    }
    if (
        not site.startswith("http://")
        and not site.startswith("https://")
    ) or host in private_hosts or host.startswith("192.168.") or host.startswith("10."):
        await update.message.reply_text(
            "⚠️ آدرس فروشگاه در پنل درست نیست.\n\n"
            "باید دامنه عمومی وردپرس باشد (مثلاً https://shop.example.com)، "
            "نه localhost.\n"
            "تلگرام لینک لوکال را باز نمی‌کند.\n\n"
            "از کارت به کارت استفاده کنید یا آدرس عمومی را در "
            "تنظیمات پرداخت پنل ذخیره کنید.",
            reply_markup=_pay_kb(settings),
        )
        return

    token = await db.get_pending_gateway_token(order_id)
    if not token:
        token = secrets.token_urlsafe(24)
        await db.create_payment(order_id, "finopal", token)

    pay_url = f"{site}/falcon-pay/{token}/"
    plan = await db.get_plan(order["plan_name"]) or {}
    text = (
        f"💳 <b>پرداخت آنلاین</b>\n\n"
        f"📦 پلن: <b>{plan.get('name', order['plan_name'])}</b>\n"
        f"💰 مبلغ: <b>{format_price(order['amount'])} تومان</b>\n"
        f"🆔 سفارش: <code>{order_id}</code>\n\n"
        f"روی دکمه زیر بزنید. چند ثانیه در سایت فروشگاه می‌مانید "
        f"و بعد به درگاه فینوپال منتقل می‌شوید.\n"
        f"بعد از پرداخت به همان سایت برمی‌گردید و کانفیگ اینجا ارسال می‌شود.\n\n"
        f"اگر پنجره را بستید، دوباره «پرداخت آنلاین» را بزنید."
    )
    try:
        await update.message.reply_text(
            text,
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("پرداخت در سایت", url=pay_url)]]
            ),
        )
    except Exception as exc:
        logger.warning("دکمه پرداخت رد شد (%s)؛ لینک متنی ارسال می‌شود", exc)
        await update.message.reply_text(
            text + f'\n\n🔗 <a href="{pay_url}">پرداخت در سایت</a>',
            parse_mode="HTML",
            reply_markup=main_menu_keyboard(update.effective_user.id),
        )
        return
    await update.message.reply_text(
        "منوی اصلی:",
        reply_markup=main_menu_keyboard(update.effective_user.id),
    )


async def pay_card(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """پرداخت کارت به کارت"""
    settings = await _bot_settings(context)
    if not _is_on(settings, "card_payment_enabled", True):
        await update.message.reply_text(
            "🔒 پرداخت کارت به کارت فعلاً غیرفعال است.",
            reply_markup=_pay_kb(settings),
        )
        return

    order_id = context.user_data.get("order_id")
    if not order_id:
        await update.message.reply_text(
            "سفارش فعالی نیست. اول پلن رو انتخاب کنید.",
            reply_markup=main_menu_keyboard(update.effective_user.id),
        )
        return

    db = context.bot_data["db"]
    order = await db.get_order(order_id)
    if not order:
        await update.message.reply_text("❌ سفارش یافت نشد.")
        return

    card = await db.pick_random_payment_card()
    if not card:
        await update.message.reply_text(
            "⚠️ هیچ کارت فعالی در پنل ثبت نشده است.\nلطفاً با پشتیبانی تماس بگیرید.",
            reply_markup=main_menu_keyboard(update.effective_user.id),
        )
        return

    if order.get("status") in {"paid", "cancelled", "failed"}:
        await update.message.reply_text(
            "این سفارش دیگر قابل پرداخت نیست. لطفاً دوباره خرید را شروع کنید.",
            reply_markup=main_menu_keyboard(update.effective_user.id),
        )
        return

    plan = await db.get_plan(order["plan_name"]) or {}
    amount = int(order["amount"] or 0)
    # مبلغ را از پلن فعلی هم بخوان؛ اگر سفارش قدیمی/خراب بود اصلاح کن
    plan_price = int(plan.get("price") or 0)
    if plan_price > 0 and amount != plan_price:
        logger.warning(
            "مبلغ سفارش %s (%s) با پلن %s (%s) یکی نبود — مبلغ پلن اعمال شد",
            order_id,
            amount,
            order.get("plan_name"),
            plan_price,
        )
        await db.update_order_amount(order_id, plan_price)
        amount = plan_price

    await db.create_payment(
        order_id,
        "card",
        f"card:{card['id']}|{card['number']}",
    )
    context.user_data["order_id"] = order_id
    context.user_data["awaiting_receipt"] = True
    context.user_data["awaiting_receipt_order_id"] = int(order_id)
    context.user_data["shown_card_id"] = card["id"]

    bank_line = f"🏛 بانک: <b>{card['bank']}</b>\n" if card.get("bank") else ""
    text = (
        f"🏦 <b>پرداخت کارت به کارت</b>\n\n"
        f"📦 پلن: <b>{plan.get('name', order['plan_name'])}</b>\n"
        f"💳 شماره کارت:\n<code>{card['number']}</code>\n\n"
        f"{bank_line}"
        f"👤 به نام: <b>{card['holder'] or '—'}</b>\n"
        f"💰 مبلغ: <b>{format_price(amount)} تومان</b>\n"
        f"🆔 سفارش: <code>{order_id}</code>\n\n"
        f"⚠️ مبلغ را دقیقاً همین عدد واریز کنید.\n"
        f"بعد از واریز، عکس رسید یا شماره پیگیری را بفرستید.\n"
        f"پس از تایید ادمین، اشتراک فعال می‌شود."
    )
    await update.message.reply_text(
        text,
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(update.effective_user.id),
    )


async def cancel_order(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """لغو سفارش"""
    order_id = context.user_data.get("order_id")
    db = context.bot_data["db"]

    if order_id:
        await db.update_order_status(order_id, "cancelled")

    from handlers.commerce import clear_checkout_state

    clear_checkout_state(context)

    await update.message.reply_text(
        "❌ سفارش لغو شد.\n\nهر زمان خواستید دوباره خرید کنید.",
        reply_markup=main_menu_keyboard(update.effective_user.id),
    )


async def handle_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """دریافت رسید از کاربر (عکس یا متن) و ذخیره برای پنل ادمین"""
    if not context.user_data.get("awaiting_receipt"):
        return

    order_id = context.user_data.get("awaiting_receipt_order_id") or context.user_data.get(
        "order_id"
    )
    if not order_id:
        context.user_data.pop("awaiting_receipt", None)
        return

    db = context.bot_data["db"]
    user_id = update.effective_user.id
    order = await db.get_order(int(order_id))
    if (
        not order
        or int(order["user_id"]) != user_id
        or order.get("status") in {"paid", "cancelled", "failed"}
    ):
        context.user_data.pop("awaiting_receipt", None)
        context.user_data.pop("awaiting_receipt_order_id", None)
        await update.message.reply_text(
            "سفارش فعال برای دریافت رسید پیدا نشد. دوباره خرید را شروع کنید.",
            reply_markup=main_menu_keyboard(user_id),
        )
        return

    receipt_file = None
    receipt_note = None

    if update.message.photo:
        from datetime import datetime

        from config import RECEIPTS_DIR

        photo = update.message.photo[-1]
        tg_file = await context.bot.get_file(photo.file_id)
        filename = f"order_{order_id}_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        dest = RECEIPTS_DIR / filename
        await tg_file.download_to_drive(custom_path=str(dest))
        receipt_file = filename
        receipt_note = update.message.caption or "رسید تصویری"
    elif update.message.text:
        receipt_note = update.message.text.strip()

    await db.set_order_receipt(order_id, receipt_file, receipt_note)
    context.user_data["awaiting_receipt"] = False
    context.user_data.pop("awaiting_receipt_order_id", None)

    await update.message.reply_text(
        f"✅ رسید شما دریافت شد.\n\n"
        f"📦 پلن: <b>{(await db.get_plan(order['plan_name']) or {}).get('name', order['plan_name'])}</b>\n"
        f"💰 مبلغ: <b>{format_price(order['amount'])} تومان</b>\n"
        f"🆔 شماره سفارش: <code>{order_id}</code>\n\n"
        f"⏳ ادمین در حال بررسی رسید شماست.\n"
        f"پس از تایید، اشتراک شما فعال خواهد شد.",
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(user_id),
    )

    from config import ADMIN_IDS
    from utils.keyboard import admin_order_keyboard

    order = await db.get_order(order_id)
    plan = await db.get_plan(order["plan_name"]) if order else None
    shown_card = ""
    try:
        pay_rows = await db._fetchall(
            """
            SELECT reference_id FROM payments
            WHERE order_id = ? AND payment_type = 'card'
            ORDER BY id DESC LIMIT 1
            """,
            (order_id,),
        )
        ref = (pay_rows[0].get("reference_id") or "") if pay_rows else ""
        if ref.startswith("card:") and "|" in ref:
            shown_card = ref.split("|", 1)[1]
    except Exception:
        shown_card = ""

    for admin_id in ADMIN_IDS:
        try:
            card_line = f"💳 کارت اعلام‌شده: <code>{shown_card}</code>\n" if shown_card else ""
            admin_text = (
                f"🧾 <b>رسید جدید دریافت شد</b>\n\n"
                f"👤 کاربر: <code>{user_id}</code>\n"
                f"📦 پلن: {(plan or {}).get('name', order['plan_name'] if order else '—')}\n"
                f"💰 مبلغ: {format_price(order['amount'])} تومان\n"
                f"{card_line}"
                f"🆔 سفارش: <code>{order_id}</code>\n"
                f"📝 یادداشت: {receipt_note or '—'}"
            )
            await context.bot.send_message(
                chat_id=admin_id,
                text=admin_text,
                reply_markup=admin_order_keyboard(order_id, user_id),
                parse_mode="HTML",
            )
            if update.message.photo:
                await context.bot.forward_message(
                    chat_id=admin_id,
                    from_chat_id=update.effective_chat.id,
                    message_id=update.message.message_id,
                )
        except Exception as exc:
            logger.warning("اطلاع‌رسانی به ادمین %s ناموفق: %s", admin_id, exc)


async def activate_subscription(
    context: ContextTypes.DEFAULT_TYPE,
    user_id: int,
    order_id: int,
) -> bool:
    """فعال‌سازی اشتراک کاربر پس از تایید پرداخت"""
    db = context.bot_data["db"]
    from handlers.commerce import marzban_for_order

    order = await db.get_order(order_id)
    if not order:
        return False

    plan = await db.get_plan(order["plan_name"])
    if not plan:
        logger.error("پلن نامعتبر برای سفارش %s: %s", order_id, order.get("plan_name"))
        return False

    marzban, temporary = await marzban_for_order(context, order)
    renew_username = (order.get("renew_username") or "").strip() or None
    is_renew = bool(renew_username)
    if is_renew:
        marzban_username = renew_username
        result = await marzban.renew_user(
            marzban_username,
            plan["data_limit_gb"],
            plan["days"],
        )
    else:
        config_name = (order.get("config_name") or "").strip() or None
        marzban_username, result = await marzban.create_fresh_user(
            user_id,
            plan["data_limit_gb"],
            plan["days"],
            name=config_name,
        )
    if not result:
        if temporary:
            await marzban.close()
        logger.error(
            "فعال‌سازی Marzban ناموفق — user=%s order=%s username=%s renew=%s",
            user_id,
            order_id,
            marzban_username,
            is_renew,
        )
        return False

    await db.set_marzban_username(user_id, marzban_username)
    await db.update_order_status(order_id, "paid")
    await db.update_order_payments_status(order_id, "paid")

    # کمیسیون رفرال — هر خرید/تمدید موفق
    try:
        reward = await db.apply_referral_reward(order_id)
        if reward:
            try:
                order_amount = int((await db.get_order(order_id) or {}).get("amount") or 0)
                await context.bot.send_message(
                    chat_id=int(reward["referrer_id"]),
                    text=(
                        f"🎁 <b>پاداش دعوت واریز شد</b>\n\n"
                        f"یک نفر با کد دعوت شما خرید کرد "
                        f"(مبلغ خرید: <b>{format_price(order_amount)} تومان</b>).\n"
                        f"سهم شما: <b>{reward['percent']}٪</b> = "
                        f"<b>{format_price(reward['amount'])} تومان</b>\n"
                        f"این مبلغ به کیف پولتان اضافه شد و صرفاً جهت خرید اشتراک "
                        f"VPN از طریق ربات قابل استفاده است و امکان برداشت نقدی ندارد."
                    ),
                    parse_mode="HTML",
                )
            except Exception:
                pass
    except Exception as exc:
        logger.warning("اعمال رفرال برای سفارش %s ناموفق: %s", order_id, exc)

    direct_link = extract_direct_link(result)
    if not direct_link:
        fetched = await marzban.get_user(marzban_username)
        direct_link = extract_direct_link(fetched)
    if temporary:
        await marzban.close()
    if not direct_link:
        logger.warning(
            "لینک اتصال برای سفارش %s از Marzban دریافت نشد",
            order_id,
        )

    invoice = ""
    try:
        invoice = await db.ensure_invoice(order_id)
    except Exception:
        logger.warning("صدور فاکتور برای سفارش %s ناموفق بود", order_id)
    text = build_activation_message(
        plan_name=plan["name"],
        data_limit_gb=plan["data_limit_gb"],
        days=plan["days"],
        marzban_username=marzban_username,
        direct_link=direct_link,
        invoice_number=invoice or None,
        is_renew=is_renew,
    )
    try:
        await context.bot.send_message(
            chat_id=user_id,
            text=text,
            reply_markup=main_menu_keyboard(user_id),
            parse_mode="HTML",
        )
    except Exception as exc:
        logger.warning("ارسال پیام فعال‌سازی ناموفق: %s", exc)

    return True
