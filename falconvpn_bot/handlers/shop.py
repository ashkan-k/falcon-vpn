"""هندلر خرید اشتراک و فرآیند پرداخت"""
from __future__ import annotations

import logging
import secrets
from io import BytesIO

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputFile, Update
from telegram.ext import ContextTypes

from config import format_price, format_price_fa
from utils.helpers import build_activation_message, extract_direct_link, user_menu_keyboard
from utils.keyboard import (
    BTN_CANCEL_ORDER,
    BTN_PAY_CARD,
    BTN_PAY_ONLINE,
    awaiting_receipt_keyboard,
    payment_keyboard,
    plan_key_from_label,
    plans_keyboard,
)
from utils.plans_meta import (
    TRIAL_PLAN_ID,
    format_plan_volume,
    is_trial_plan,
    plan_data_limit_bytes,
)
from utils.qrcode_png import make_config_qr_png

logger = logging.getLogger(__name__)


async def _active_plans(context: ContextTypes.DEFAULT_TYPE) -> dict:
    plans = await context.bot_data["db"].get_plans_dict(active_only=True)
    # پلن آزمایشی فقط از دکمه اختصاصی منو فعال می‌شود، نه از لیست خرید/تمدید
    return {k: v for k, v in plans.items() if not is_trial_plan(v, k)}


async def _menu_keyboard(context: ContextTypes.DEFAULT_TYPE, user_id: int):
    return await user_menu_keyboard(context.bot_data["db"], user_id)


async def claim_trial(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """فعال‌سازی یک‌بارهٔ پلن تست رایگان ۵۰۰ مگابایت."""
    user = update.effective_user
    db = context.bot_data["db"]
    if await db.has_used_trial(user.id):
        await update.message.reply_text(
            "🎁 شما قبلاً تست رایگان را دریافت کرده‌اید.\n"
            "برای ادامه از «🛒 خرید اشتراک» پلن مورد نظرتان را انتخاب کنید.",
            reply_markup=await _menu_keyboard(context, user.id),
        )
        return

    settings = await _bot_settings(context)
    if _is_on(settings, "maintenance_mode", False):
        await update.message.reply_text(
            settings.get("maintenance_message") or "🛠 ربات موقتاً در دسترس نیست.",
            reply_markup=await _menu_keyboard(context, user.id),
            parse_mode="HTML",
        )
        return

    plan = await db.get_plan(TRIAL_PLAN_ID)
    if not plan or not plan.get("is_active"):
        await update.message.reply_text(
            "⚠️ تست رایگان فعلاً در دسترس نیست. لطفاً بعداً دوباره تلاش کنید.",
            reply_markup=await _menu_keyboard(context, user.id),
        )
        return

    order_id = await db.create_order(
        user_id=user.id,
        plan_name=TRIAL_PLAN_ID,
        amount=0,
        payment_method="trial",
        config_name="trial",
    )
    ok = await activate_subscription(context, user.id, order_id)
    if ok:
        await db.mark_trial_used(user.id)
        await update.message.reply_text(
            "✨ <b>تست رایگان ۵۰۰ مگابایت فعال شد!</b>\n"
            "کیفیت را بسنجید؛ در صورت رضایت از «🛒 خرید اشتراک» پلن مناسب را انتخاب کنید.\n"
            "<i>این هدیه فقط یک‌بار برای هر کاربر است.</i>",
            reply_markup=await _menu_keyboard(context, user.id),
            parse_mode="HTML",
        )
    else:
        await update.message.reply_text(
            "❌ فعال‌سازی تست رایگان ناموفق بود. لطفاً چند دقیقه دیگر دوباره تلاش کنید "
            "یا با پشتیبانی تماس بگیرید.",
            reply_markup=await _menu_keyboard(context, user.id),
        )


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


async def show_plans(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """نمایش لیست پلن‌ها (خرید جدید)."""
    context.user_data.pop("renew_username", None)
    context.user_data.pop("awaiting_renew_pick", None)
    context.user_data.pop("awaiting_renew_plan", None)
    context.user_data.pop("renew_choices", None)
    context.user_data["checkout_mode"] = "buy"
    await _show_plan_picker(update, context, mode="buy")


async def _show_plan_picker(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    *,
    mode: str = "buy",
    renew_username: str | None = None,
) -> None:
    # اگر وسط ارسال رسید بوده و برگشته، دیگر رسید را به سفارش قبلی وصل نکن
    context.user_data.pop("awaiting_receipt", None)
    context.user_data.pop("awaiting_receipt_order_id", None)
    settings = await _bot_settings(context)
    if _is_on(settings, "maintenance_mode", False):
        await update.message.reply_text(
            settings.get("maintenance_message")
            or "🛠 ربات موقتاً در دسترس نیست.",
            reply_markup=await _menu_keyboard(context, update.effective_user.id),
            parse_mode="HTML",
        )
        return

    if not _is_on(settings, "shop_enabled", True):
        await update.message.reply_text(
            "🔒 خرید اشتراک فعلاً غیرفعال است.\nلطفاً بعداً تلاش کنید یا با پشتیبانی تماس بگیرید.",
            reply_markup=await _menu_keyboard(context, update.effective_user.id),
        )
        return

    plans = await _active_plans(context)
    if not plans:
        await update.message.reply_text(
            "⚠️ در حال حاضر پلن فعالی موجود نیست. لطفاً بعداً تلاش کنید.",
            reply_markup=await _menu_keyboard(context, update.effective_user.id),
        )
        return

    is_renew = mode == "renew"
    if is_renew:
        context.user_data["checkout_mode"] = "renew"
        context.user_data["awaiting_renew_plan"] = True
        if renew_username:
            context.user_data["renew_username"] = renew_username
        username = (context.user_data.get("renew_username") or renew_username or "").strip()
        lines = [
            "🔄 <b>تمدید همان کانفیگ</b>",
            "",
            "این مرحله <b>خرید کانفیگ جدید نیست</b>.",
            "پس از پرداخت، همین کانفیگ تمدید می‌شود "
            "(مصرف ریست می‌شود و حجم/مدت پلن انتخابی اعمال می‌گردد).",
            "",
            f"👤 کانفیگ انتخاب‌شده:\n<code>{username}</code>",
            "",
            "<b>پلن تمدید را انتخاب کنید:</b>",
            "",
        ]
        for plan in plans.values():
            lines.append(
                f"{plan['emoji']} <b>{plan['name']}</b> — "
                f"{format_price_fa(plan['price'])} تومان"
            )
            lines.append("")  # فاصله ملایم بین آیتم‌ها
        lines.append("👇 از دکمه‌های پایین، پلن تمدید را بزنید.")
    else:
        context.user_data["awaiting_renew_plan"] = False
        lines = [
            "🛒 <b>خرید اشتراک جدید</b>",
            "",
            "✨ تمام پلن‌ها با <b>کاربر نامحدود</b> ارائه می‌شوند؛ "
            "یعنی می‌توانید روی چند دستگاه همزمان وصل شوید.",
            "",
            "<b>پلن موردنظر را انتخاب کنید:</b>",
            "",
        ]
        for plan in plans.values():
            lines.append(
                f"{plan['emoji']} <b>{plan['name']}</b> — "
                f"{format_price_fa(plan['price'])} تومان"
            )
            lines.append("")  # فاصله ملایم بین آیتم‌ها
        lines.append("👇 یکی از پلن‌ها را از منوی کیبورد انتخاب کنید.")

    await update.message.reply_text(
        "\n".join(lines),
        reply_markup=plans_keyboard(plans),
        parse_mode="HTML",
    )


async def start_renew(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """شروع تمدید: انتخاب کانفیگ (در صورت چندتایی) سپس پلن."""
    from telegram import ReplyKeyboardMarkup

    from handlers.commerce import clear_checkout_state
    from utils.keyboard import BTN_BACK, BTN_BUY

    clear_checkout_state(context)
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
            "🔄 <b>تمدید اشتراک</b>\n\n"
            "کانفیگ فعالی برای تمدید پیدا نشد.\n"
            "ابتدا از «خرید اشتراک» یک کانفیگ تهیه کنید.",
            parse_mode="HTML",
            reply_markup=ReplyKeyboardMarkup([[BTN_BUY], [BTN_BACK]], resize_keyboard=True),
        )
        return

    if len(configs) == 1:
        username = str(configs[0].get("username") or "").strip()
        context.user_data["renew_username"] = username
        context.user_data["checkout_mode"] = "renew"
        await _show_plan_picker(
            update, context, mode="renew", renew_username=username
        )
        return

    choices = {}
    rows = []
    for cfg in configs:
        username = str(cfg.get("username") or "").strip()
        if not username:
            continue
        label = f"👤 {username}"
        choices[label] = username
        rows.append([label])
    if not choices:
        await update.message.reply_text(
            "کانفیگ معتبری برای تمدید پیدا نشد.",
            reply_markup=await _menu_keyboard(context, user_id),
        )
        return
    rows.append([BTN_BACK])
    context.user_data["awaiting_renew_pick"] = True
    context.user_data["renew_choices"] = choices
    context.user_data["checkout_mode"] = "renew"
    await update.message.reply_text(
        "🔄 <b>تمدید اشتراک</b>\n\n"
        "چند کانفیگ دارید.\n"
        "ابتدا کانفیگی که می‌خواهید <b>همان را تمدید کنید</b> انتخاب کنید "
        "(کانفیگ جدید ساخته نمی‌شود):",
        parse_mode="HTML",
        reply_markup=ReplyKeyboardMarkup(rows, resize_keyboard=True),
    )


async def handle_renew_pick(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    label = (update.message.text or "").strip()
    username = (context.user_data.get("renew_choices") or {}).get(label)
    if not username:
        await update.message.reply_text("این کانفیگ در لیست نیست.")
        return
    context.user_data["awaiting_renew_pick"] = False
    context.user_data["renew_username"] = username
    context.user_data["checkout_mode"] = "renew"
    await _show_plan_picker(
        update, context, mode="renew", renew_username=username
    )


async def select_plan(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """انتخاب پلن و نمایش فاکتور"""
    settings = await _bot_settings(context)
    renew_username = (context.user_data.get("renew_username") or "").strip()
    is_renew = bool(
        renew_username
        or context.user_data.get("checkout_mode") == "renew"
        or context.user_data.get("awaiting_renew_plan")
    )

    if not _is_on(settings, "shop_enabled", True) or _is_on(settings, "maintenance_mode", False):
        if is_renew and renew_username:
            await _show_plan_picker(
                update, context, mode="renew", renew_username=renew_username
            )
        else:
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
            reply_markup=await _menu_keyboard(context, user_id),
        )
        return

    if is_renew:
        from handlers.commerce import ask_referral_code, clear_checkout_state

        if not renew_username:
            await update.message.reply_text(
                "کانفیگ تمدیدی مشخص نیست. دوباره «تمدید اشتراک» را بزنید.",
                reply_markup=await _menu_keyboard(context, user_id),
            )
            return
        # تمدید: بدون نام کانفیگ جدید؛ همان یوزرنیم حفظ می‌شود
        clear_checkout_state(context, keep_plan=False)
        context.user_data["plan_key"] = plan_key
        context.user_data["renew_username"] = renew_username
        context.user_data["checkout_mode"] = "renew"
        context.user_data["awaiting_renew_plan"] = False
        context.user_data["checkout_server"] = None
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
            reply_markup=await _menu_keyboard(context, update.effective_user.id),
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
            reply_markup=await _menu_keyboard(context, update.effective_user.id),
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
            reply_markup=await _menu_keyboard(context, update.effective_user.id),
        )
        return
    await update.message.reply_text(
        "منوی اصلی:",
        reply_markup=await _menu_keyboard(context, update.effective_user.id),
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
            reply_markup=await _menu_keyboard(context, update.effective_user.id),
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
            reply_markup=await _menu_keyboard(context, update.effective_user.id),
        )
        return

    if order.get("status") in {"paid", "cancelled", "failed"}:
        await update.message.reply_text(
            "این سفارش دیگر قابل پرداخت نیست. لطفاً دوباره خرید را شروع کنید.",
            reply_markup=await _menu_keyboard(context, update.effective_user.id),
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
        f"بعد از واریز، <b>عکس رسید</b> یا <b>شماره پیگیری</b> را همین‌جا بفرستید.\n"
        f"پس از تایید ادمین، اشتراک فعال می‌شود.\n\n"
        f"برای انصراف، «لغو سفارش» را بزنید."
    )
    await update.message.reply_text(
        text,
        parse_mode="HTML",
        reply_markup=awaiting_receipt_keyboard(),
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
        reply_markup=await _menu_keyboard(context, update.effective_user.id),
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
            reply_markup=await _menu_keyboard(context, user_id),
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
        reply_markup=await _menu_keyboard(context, user_id),
    )

    from config import NOTIFY_IDS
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

    for admin_id in NOTIFY_IDS:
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


async def send_activation_messages(
    bot,
    chat_id: int,
    text: str,
    reply_markup=None,
    direct_link: str | None = None,
) -> None:
    """ارسال پیام فعال‌سازی: ابتدا QR کد، سپس متن کانفیگ و منو."""
    if direct_link:
        try:
            png = make_config_qr_png(direct_link)
            await bot.send_photo(
                chat_id=chat_id,
                photo=InputFile(BytesIO(png), filename="falcon-config-qr.png"),
                caption="📱 <b>QR کد کانفیگ</b>\nبا اسکنر برنامه VPN اسکن کنید.",
                parse_mode="HTML",
            )
        except Exception as exc:
            logger.warning("ارسال QR کانفیگ ناموفق: %s", exc)

    try:
        await bot.send_message(
            chat_id=chat_id,
            text=text,
            reply_markup=reply_markup,
            parse_mode="HTML",
        )
    except Exception as exc:
        logger.warning("ارسال پیام فعال‌سازی ناموفق: %s", exc)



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
    renew_username = (order.get("renew_username") or "").strip()
    is_renew = bool(renew_username)
    config_name = (order.get("config_name") or "").strip() or None

    limit_bytes = plan_data_limit_bytes(plan)
    if is_renew:
        marzban_username = renew_username
        result = await marzban.renew_user(
            marzban_username,
            plan["data_limit_gb"],
            plan["days"],
            data_limit_bytes=limit_bytes,
        )
    else:
        marzban_username, result = await marzban.create_fresh_user(
            user_id,
            plan["data_limit_gb"],
            plan["days"],
            name=config_name,
            data_limit_bytes=limit_bytes,
        )

    if not result:
        if temporary:
            await marzban.close()
        logger.error(
            "%s Marzban ناموفق — user=%s order=%s username=%s",
            "تمدید" if is_renew else "فعال‌سازی",
            user_id,
            order_id,
            marzban_username,
        )
        return False

    await db.set_marzban_username(user_id, marzban_username)
    await db.update_order_status(order_id, "paid")
    await db.update_order_payments_status(order_id, "paid")

    # کمیسیون رفرال — هر خرید موفق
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
                        f"این مبلغ به کیف پولتان اضافه شد؛ صرفاً برای خرید VPN "
                        f"داخل ربات قابل استفاده است و امکان برداشت نقدی ندارد."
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

    volume = format_plan_volume(plan)
    if is_renew:
        if direct_link:
            import html as html_mod

            link_block = f"<code>{html_mod.escape(direct_link, quote=False)}</code>"
        else:
            link_block = (
                "⚠️ لینک اتصال از سرور دریافت نشد.\n"
                "لطفاً با پشتیبانی تماس بگیرید."
            )
        invoice_block = ""
        if invoice:
            invoice_block = (
                f"🧾 <b>شماره پیگیری سفارش:</b> <code>{invoice}</code>\n"
                f"<i>این کد را برای پیگیری تمدید یا پشتیبانی نگه دارید.</i>\n"
            )
        text = (
            f"✅ <b>اشتراک شما تمدید شد!</b>\n\n"
            f"📦 پلن: <b>{plan['name']}</b>\n"
            f"📊 حجم: <b>{volume}</b>\n"
            f"📅 مدت افزوده‌شده: <b>{plan['days']} روز</b>\n"
            f"👤 کانفیگ: <code>{marzban_username}</code>\n"
            + invoice_block
            + "\n"
            f"مصرف قبلی ریست شد و حجم/مدت پلن جدید روی همین کانفیگ اعمال گردید.\n\n"
            f"🔗 <b>لینک اتصال</b>\n{link_block}\n\n"
            f"🦅 با تشکر از انتخاب شما — Falcon VPN"
        )
    else:
        text = build_activation_message(
            plan_name=plan["name"],
            data_limit_gb=plan["data_limit_gb"],
            days=plan["days"],
            marzban_username=marzban_username,
            direct_link=direct_link,
            invoice_number=invoice or None,
            volume_label=volume,
        )
    menu = await _menu_keyboard(context, user_id)
    await send_activation_messages(context.bot, user_id, text, menu, direct_link)

    if is_trial_plan(plan):
        try:
            await db.mark_trial_used(user_id)
        except Exception:
            logger.warning("ثبت trial_used برای user=%s ناموفق بود", user_id)

    try:
        context.user_data.pop("renew_username", None)
        context.user_data.pop("checkout_mode", None)
    except Exception:
        pass
    return True
