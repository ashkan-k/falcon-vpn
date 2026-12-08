"""پرداخت، رسید و فعال‌سازی سرویس."""
from __future__ import annotations

import asyncio
import html as html_mod
import json
import logging
import secrets
from io import BytesIO

from telegram import InputFile, Update
from telegram.ext import ContextTypes

from config import format_price_fa, to_fa_digits
from utils.catalog import plan_title, plan_volume_label
from utils.guide_link import guide_url
from utils.helpers import (
    build_activation_message,
    bytes_to_gb,
    extract_direct_link,
    fmt_gb,
    rtl,
    to_shamsi,
    user_menu_keyboard,
)
from utils.keyboard import (
    BTN_CANCEL_ORDER,
    admin_order_keyboard,
    awaiting_receipt_keyboard,
)
from utils.plans_meta import (
    TRIAL_5G_PLAN_ID,
    TRIAL_PLAN_ID,
    format_plan_volume,
    is_trial_plan,
    plan_data_limit_bytes,
)
from utils.qrcode_png import make_config_qr_png

logger = logging.getLogger(__name__)


def _replier(update: Update):
    """پاسخ به پیام متنی یا callback (دکمه شیشه‌ای)."""
    if update.callback_query:
        return update.callback_query.message.reply_text
    return update.message.reply_text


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


async def _location_for_order(context: ContextTypes.DEFAULT_TYPE, order: dict) -> str:
    server_id = order.get("server_id")
    if not server_id:
        return ""
    try:
        row = await context.bot_data["db"]._fetchone(
            "SELECT name, location FROM panel_vpnserver WHERE id = ?", (server_id,)
        )
    except Exception:
        return ""
    if not row:
        return ""
    return str(row.get("location") or row.get("name") or "")


async def pay_online(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """پرداخت آنلاین از فروشگاه وردپرس."""
    settings = await _bot_settings(context)
    if not _is_on(settings, "online_payment_enabled", True):
        await _replier(update)("🔒 پرداخت آنلاین فعلاً غیرفعال است.")
        return

    reply = _replier(update)
    order_id = context.user_data.get("order_id")
    if not order_id:
        await reply(
            "سفارش فعالی نیست. اول سرویس را انتخاب کنید.",
            reply_markup=await user_menu_keyboard(
                context.bot_data["db"], update.effective_user.id
            ),
        )
        return

    db = context.bot_data["db"]
    order = await db.get_order(order_id)
    if not order:
        await reply("❌ سفارش یافت نشد.")
        return
    if order.get("status") == "paid":
        await reply(
            "این سفارش قبلاً پرداخت و فعال شده است.",
            reply_markup=await user_menu_keyboard(
                context.bot_data["db"], update.effective_user.id
            ),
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
    private_hosts = {"", "localhost", "127.0.0.1", "0.0.0.0", "::1"}
    if (
        not site.startswith("http://") and not site.startswith("https://")
    ) or host in private_hosts or host.startswith("192.168.") or host.startswith("10."):
        await reply(
            "⚠️ آدرس فروشگاه در پنل درست نیست.\n\n"
            "باید دامنه عمومی وردپرس باشد (مثلاً https://shop.example.com)، "
            "نه localhost.\n"
            "تلگرام لینک لوکال را باز نمی‌کند.\n\n"
            "از کارت به کارت استفاده کنید یا آدرس عمومی را در "
            "تنظیمات پرداخت پنل ذخیره کنید."
        )
        return

    token = await db.get_pending_gateway_token(order_id)
    if not token:
        token = secrets.token_urlsafe(24)
        await db.create_payment(order_id, "finopal", token)

    pay_url = f"{site}/falcon-pay/{token}/"
    plan = await db.get_plan(order["plan_name"]) or {}
    kind = (order.get("kind") or "service")
    is_topup = kind == "topup"
    is_volume_topup = kind == "volume_topup"
    if is_topup:
        title_line = "➕ <b>افزایش موجودی کیف پول</b>"
        item_line = "💰 مبلغ شارژ"
    elif is_volume_topup:
        title_line = "💳 <b>پرداخت افزایش حجم</b>"
        item_line = (
            f"👤 کانفیگ: <code>{order.get('renew_username') or '—'}</code>\n"
            f"📊 حجم افزوده: <b>{to_fa_digits(int(order.get('extra_gb') or 0))} گیگابایت</b>"
        )
    else:
        title_line = "💳 <b>پرداخت آنلاین</b>"
        item_line = f"📦 پلن: <b>{plan.get('name', order['plan_name'])}</b>"
    text = (
        f"{title_line}\n\n"
        f"{item_line}\n"
        f"💰 مبلغ: <b>{format_price_fa(order['amount'])} تومان</b>\n"
        f"🆔 سفارش: <code>{order_id}</code>\n\n"
        f"روی دکمه زیر بزنید. چند ثانیه در سایت فروشگاه می‌مانید "
        f"و بعد به درگاه فینوپال منتقل می‌شوید.\n"
        f"بعد از پرداخت به همان سایت برمی‌گردید و نتیجه اینجا ارسال می‌شود.\n\n"
        f"اگر پنجره را بستید، دوباره «درگاه پرداخت» را بزنید."
    )
    from telegram import InlineKeyboardMarkup, InlineKeyboardButton

    try:
        await reply(
            text,
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("پرداخت در سایت", url=pay_url)]]
            ),
        )
    except Exception as exc:
        logger.warning("دکمه پرداخت رد شد (%s)؛ لینک متنی ارسال می‌شود", exc)
        await reply(
            text + f'\n\n🔗 <a href="{pay_url}">پرداخت در سایت</a>',
            parse_mode="HTML",
            reply_markup=await user_menu_keyboard(db, update.effective_user.id),
        )
        return
    await reply(
        "منوی اصلی:",
        reply_markup=await user_menu_keyboard(db, update.effective_user.id),
    )


async def pay_card(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """پرداخت کارت به کارت."""
    settings = await _bot_settings(context)
    reply = _replier(update)
    if not _is_on(settings, "card_payment_enabled", True):
        await reply("🔒 پرداخت کارت به کارت فعلاً غیرفعال است.")
        return

    order_id = context.user_data.get("order_id")
    if not order_id:
        await reply(
            "سفارش فعالی نیست. اول سرویس را انتخاب کنید.",
            reply_markup=await user_menu_keyboard(
                context.bot_data["db"], update.effective_user.id
            ),
        )
        return

    db = context.bot_data["db"]
    order = await db.get_order(order_id)
    if not order:
        await reply("❌ سفارش یافت نشد.")
        return

    card = await db.pick_random_payment_card()
    if not card:
        await reply(
            "⚠️ هیچ کارت فعالی در پنل ثبت نشده است.\nلطفاً با پشتیبانی تماس بگیرید.",
            reply_markup=await user_menu_keyboard(db, update.effective_user.id),
        )
        return

    if order.get("status") in {"paid", "cancelled", "failed"}:
        await reply(
            "این سفارش دیگر قابل پرداخت نیست. لطفاً دوباره خرید را شروع کنید.",
            reply_markup=await user_menu_keyboard(db, update.effective_user.id),
        )
        return

    plan = await db.get_plan(order["plan_name"]) or {}
    kind = (order.get("kind") or "service")
    is_topup = kind == "topup"
    is_volume_topup = kind == "volume_topup"
    amount = int(order["amount"] or 0)
    plan_price = int(plan.get("price") or 0)
    if (
        not is_topup
        and not is_volume_topup
        and plan_price > 0
        and amount != plan_price * max(1, int(order.get("quantity") or 1))
    ):
        amount = plan_price * max(1, int(order.get("quantity") or 1))
        logger.warning("مبلغ سفارش %s با پلن اصلاح شد: %s", order_id, amount)
        await db.update_order_amount(order_id, amount)

    await db.create_payment(order_id, "card", f"card:{card['id']}|{card['number']}")
    context.user_data["order_id"] = order_id
    context.user_data["awaiting_receipt"] = True
    context.user_data["awaiting_receipt_order_id"] = int(order_id)
    context.user_data["shown_card_id"] = card["id"]

    bank_line = f"🏛 بانک: <b>{card['bank']}</b>\n" if card.get("bank") else ""
    if is_topup:
        title = "➕ <b>افزایش موجودی — کارت به کارت</b>"
        item = f"💰 مبلغ شارژ: <b>{format_price_fa(amount)} تومان</b>"
    elif is_volume_topup:
        title = "🏦 <b>پرداخت افزایش حجم — کارت به کارت</b>"
        item = (
            f"👤 کانفیگ: <code>{order.get('renew_username') or '—'}</code>\n"
            f"📊 حجم افزوده: <b>{to_fa_digits(int(order.get('extra_gb') or 0))} گیگابایت</b>"
        )
    else:
        quantity = max(1, int(order.get("quantity") or 1))
        title = "🏦 <b>پرداخت کارت به کارت</b>"
        item = (
            f"📦 پلن: <b>{plan.get('name', order['plan_name'])}</b>\n"
            f"📊 حجم: <b>{plan_volume_label(plan)}</b>\n"
            f"👥 تعداد: <b>{to_fa_digits(quantity)}</b>"
        )
    text = rtl(
        f"{title}\n\n"
        f"{item}\n"
        f"💳 شماره کارت:\n<code>{card['number']}</code>\n\n"
        f"{bank_line}"
        f"👤 به نام: <b>{card['holder'] or '—'}</b>\n"
        f"💰 مبلغ: <b>{format_price_fa(amount)} تومان</b>\n"
        f"🆔 سفارش: <code>{order_id}</code>\n\n"
        f"⚠️ مبلغ را دقیقاً همین عدد واریز کنید.\n"
        f"بعد از واریز، <b>عکس رسید</b> یا <b>شماره پیگیری</b> را همین‌جا بفرستید.\n"
        f"پس از تایید ادمین، سفارش شما فعال می‌شود.\n\n"
        f"برای انصراف، «لغو سفارش» را بزنید."
    )
    await reply(text, parse_mode="HTML", reply_markup=awaiting_receipt_keyboard())


async def pay_wallet(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """پرداخت کامل از کیف پول (غیرقابل برداشت نقدی)."""
    db = context.bot_data["db"]
    reply = _replier(update)
    user_id = update.effective_user.id
    order_id = context.user_data.get("order_id")
    order = await db.get_order(order_id) if order_id else None
    if not order or int(order["user_id"]) != user_id:
        await reply(
            "سفارش پیدا نشد.",
            reply_markup=await user_menu_keyboard(db, user_id),
        )
        return
    if (order.get("kind") or "service") == "topup":
        await reply("برای افزایش موجودی نمی‌توانید از خود کیف پول استفاده کنید.")
        return
    if order.get("status") == "paid":
        await reply(
            "این سفارش قبلاً فعال شده است.",
            reply_markup=await user_menu_keyboard(db, user_id),
        )
        return
    amount = int(order["amount"] or 0)
    if amount <= 0:
        await reply("مبلغ سفارش نامعتبر است.")
        return
    wallet = await db.get_wallet(user_id)
    if wallet < amount:
        await reply(
            f"موجودی کیف پول کافی نیست.\n\n"
            f"مبلغ سفارش: <b>{format_price_fa(amount)} تومان</b>\n"
            f"موجودی شما: <b>{format_price_fa(wallet)} تومان</b>\n\n"
            f"می‌توانید «درگاه پرداخت» را بزنید یا از کارت به کارت استفاده کنید.",
            parse_mode="HTML",
        )
        return
    if not await db.try_debit_wallet(
        user_id,
        amount,
        kind="purchase",
        description=f"خرید سرویس — سفارش {order_id}",
    ):
        await reply(
            "کسر از کیف پول ناموفق بود. دوباره تلاش کنید.",
            reply_markup=await user_menu_keyboard(db, user_id),
        )
        return
    await db.create_payment(order_id, "wallet")
    ok = await activate_subscription(context, user_id, order_id)
    if not ok:
        await db.add_wallet(
            user_id,
            amount,
            kind="refund",
            description=f"بازگشت وجه — سفارش {order_id}",
        )
        await reply(
            "فعال‌سازی ناموفق بود. مبلغ به کیف پول برگردانده شد.",
            reply_markup=await user_menu_keyboard(db, user_id),
        )
        return
    context.user_data.pop("order_id", None)


pay_balance = pay_wallet


async def cancel_order(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """لغو سفارش."""
    order_id = context.user_data.get("order_id")
    db = context.bot_data["db"]
    if order_id:
        await db.update_order_status(order_id, "cancelled")
    from handlers.buy import clear_buy_state

    clear_buy_state(context)
    context.user_data.pop("awaiting_receipt", None)
    context.user_data.pop("awaiting_receipt_order_id", None)
    await _replier(update)(
        "❌ سفارش لغو شد.\n\nهر زمان خواستید دوباره خرید کنید.",
        reply_markup=await user_menu_keyboard(db, update.effective_user.id),
    )


async def handle_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """دریافت رسید از کاربر (عکس یا متن) و ذخیره برای پنل ادمین."""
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
            reply_markup=await user_menu_keyboard(db, user_id),
        )
        return

    receipt_file = None
    receipt_note = None
    photo_saved = False

    if update.message.photo:
        from datetime import datetime

        from config import RECEIPTS_DIR

        photo = update.message.photo[-1]
        filename = f"order_{order_id}_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        dest = RECEIPTS_DIR / filename
        RECEIPTS_DIR.mkdir(parents=True, exist_ok=True)
        last_exc: Exception | None = None
        for attempt in range(1, 4):
            try:
                tg_file = await context.bot.get_file(photo.file_id)
                await tg_file.download_to_drive(custom_path=str(dest))
                receipt_file = filename
                photo_saved = True
                break
            except Exception as exc:
                last_exc = exc
                logger.warning(
                    "دانلود رسید سفارش %s تلاش %s/3 ناموفق: %s",
                    order_id,
                    attempt,
                    exc,
                )
                await asyncio.sleep(1.2 * attempt)
        receipt_note = update.message.caption or "رسید تصویری"
        if not photo_saved:
            # سفارش گیر نکند؛ فایل تلگرام را نگه می‌داریم و به ادمین فوروارد می‌کنیم.
            receipt_file = f"tg:{photo.file_id}"
            logger.error(
                "دانلود رسید سفارش %s بعد از 3 تلاش ناموفق بود — ذخیره file_id. err=%s",
                order_id,
                last_exc,
            )
    elif update.message.text:
        receipt_note = update.message.text.strip()

    await db.set_order_receipt(order_id, receipt_file, receipt_note)
    context.user_data["awaiting_receipt"] = False
    context.user_data.pop("awaiting_receipt_order_id", None)

    plan = await db.get_plan(order["plan_name"]) or {}
    kind = (order.get("kind") or "service")
    if kind == "topup":
        title = "افزایش موجودی کیف پول"
    elif kind == "volume_topup":
        title = f"افزایش حجم {order.get('renew_username') or ''}".strip()
    else:
        title = plan.get("name", order["plan_name"])
    await update.message.reply_text(
        rtl(
            f"✅ رسید شما دریافت شد.\n\n"
            f"📦 مورد: <b>{title}</b>\n"
            f"💰 مبلغ: <b>{format_price_fa(order['amount'])} تومان</b>\n"
            f"🆔 شماره سفارش: <code>{order_id}</code>\n\n"
            f"⏳ ادمین در حال بررسی رسید شماست.\n"
            f"پس از تایید، سفارش شما فعال خواهد شد."
        ),
        parse_mode="HTML",
        reply_markup=await user_menu_keyboard(db, user_id),
    )

    from config import NOTIFY_IDS

    order = await db.get_order(order_id)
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
                f"📦 مورد: {title}\n"
                f"💰 مبلغ: {format_price_fa(order['amount'])} تومان\n"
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
    link_labels: list[tuple[str, str]] | None = None,
    qr_label: str | None = None,
) -> None:
    """ارسال پیام فعال‌سازی: برای هر کانفیگ یک QR، سپس متن آن کانفیگ/لینک‌ها."""
    qr_items: list[tuple[str, str]] = []
    if link_labels:
        qr_items = [(label, link) for label, link in link_labels if link]
    elif direct_link:
        qr_items = [(qr_label or "کانفیگ", direct_link)]

    for label, link in qr_items:
        try:
            png = make_config_qr_png(link)
            caption = (
                f"📱 <b>QR کد {html_mod.escape(label)}</b>\n"
                "با اسکنر برنامه VPN اسکن کنید."
            )
            await bot.send_photo(
                chat_id=chat_id,
                photo=InputFile(BytesIO(png), filename="falcon-config-qr.png"),
                caption=caption,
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


async def activate_topup(
    context: ContextTypes.DEFAULT_TYPE, order: dict
) -> bool:
    """تایید افزایش موجودی — شارژ کیف پول."""
    db = context.bot_data["db"]
    order_id = int(order["id"])
    user_id = int(order["user_id"])
    amount = int(order.get("amount") or 0)
    if amount <= 0:
        return False
    await db.add_wallet(
        user_id,
        amount,
        kind="topup",
        description=f"افزایش موجودی — سفارش {order_id}",
    )
    await db.update_order_status(order_id, "paid")
    await db.update_order_payments_status(order_id, "paid")
    from utils.helpers import ltr_mark
    try:
        await context.bot.send_message(
            chat_id=user_id,
            text=rtl(
                f"✅ <b>موجودی شما افزایش یافت</b>\n\n"
                f"💰 مبلغ: <b>{format_price_fa(amount)} تومان</b>\n"
                f"👛 موجودی جدید: <b>{format_price_fa(await db.get_wallet(user_id))} تومان</b>\n"
                f"🆔 سفارش: <code>{ltr_mark(order_id)}</code>"
            ),
            parse_mode="HTML",
            reply_markup=await user_menu_keyboard(db, user_id),
        )
    except Exception:
        logger.warning("پیام شارژ کیف پول برای %s ارسال نشد", user_id)
    return True


async def activate_volume_topup(
    context: ContextTypes.DEFAULT_TYPE, order: dict
) -> bool:
    """تایید سفارش «افزایش حجم»: فقط حجم به همان کانفیگ اضافه می‌شود."""
    db = context.bot_data["db"]
    from handlers.commerce import marzban_for_order

    order_id = int(order["id"])
    user_id = int(order["user_id"])
    username = (order.get("renew_username") or "").strip()
    gb = int(order.get("extra_gb") or 0)
    if not username or gb <= 0:
        logger.error("سفارش افزایش حجم %s داده معتبر ندارد", order_id)
        return False

    marzban, temporary = await marzban_for_order(context, order)
    try:
        result = await marzban.extend_user(username, add_gb=gb)
        if not result:
            logger.error("افزایش حجم %s برای سفارش %s ناموفق بود", username, order_id)
            return False
        link = extract_direct_link(result)
    finally:
        if temporary:
            await marzban.close()

    await db.update_order_status(order_id, "paid")
    await db.update_order_payments_status(order_id, "paid")
    try:
        invoice = await db.ensure_invoice(order_id)
    except Exception:
        invoice = ""
    context.user_data.pop("order_id", None)

    limit_bytes = int((result or {}).get("data_limit") or 0)
    expire = (result or {}).get("expire")
    limit_line = (
        f"📊 حجم کل سرویس: <b>{fmt_gb(bytes_to_gb(limit_bytes))} گیگابایت</b>\n"
        if limit_bytes
        else ""
    )
    expire_line = (
        f"⏳ انقضای جدید: <b>{to_shamsi(int(expire))}</b>\n"
        if expire
        else ""
    )
    invoice_line = (
        f"🧾 شماره پیگیری: <code>{invoice}</code>\n" if invoice else ""
    )
    text = rtl(
        f"✅ <b>حجم سرویس شما افزایش یافت</b>\n\n"
        f"👤 کانفیگ: <code>{username}</code>\n"
        f"➕ حجم افزوده: <b>{to_fa_digits(gb)} گیگابایت</b>\n"
        f"{limit_line}"
        f"{expire_line}"
        f"{invoice_line}"
        "\nمصرف قبلی ریست نشد و حجم جدید روی همان کانفیگ اعمال شد.\n"
        "اگر سرویس منقضی بود، ۳۰ روز فرصت استفاده دوباره فعال شد.\n\n"
        + (
            f"🔗 <b>لینک اتصال</b>\n<code>{html_mod.escape(link, quote=False)}</code>"
            if link
            else "⚠️ لینک اتصال از سرور خوانده نشد؛ از «🔗 سرویس های من» دوباره دریافت کنید."
        )
    )
    try:
        await send_activation_messages(
            context.bot,
            user_id,
            text,
            await user_menu_keyboard(db, user_id),
            direct_link=link or None,
            qr_label=f"کانفیگ {username}",
        )
    except Exception:
        logger.warning("ارسال پیام افزایش حجم برای %s ناموفق بود", user_id)
    return True


def _config_names_from_order(order: dict, quantity: int) -> list[str]:
    """نام‌های کانفیگ سفارش را از ستون JSON برمی‌گرداند (سازگار با سفارش‌های قدیمی)."""
    raw = order.get("config_names")
    if raw:
        try:
            values = json.loads(raw)
        except (TypeError, ValueError):
            values = []
        if isinstance(values, list):
            cleaned = [str(v).strip().lower() for v in values if str(v).strip()]
            if cleaned:
                return cleaned[:quantity]
    legacy = (order.get("config_name") or "").strip()
    return [legacy] if legacy else []


async def activate_subscription(
    context: ContextTypes.DEFAULT_TYPE,
    user_id: int,
    order_id: int,
) -> bool:
    """فعال‌سازی سفارش: شارژ کیف پول یا ساخت/تمدید/افزایش حجم سرویس(ها)."""
    db = context.bot_data["db"]
    from handlers.commerce import marzban_for_order

    order = await db.get_order(order_id)
    if not order:
        return False

    kind = (order.get("kind") or "service")
    if kind == "topup":
        return await activate_topup(context, order)
    if kind == "volume_topup":
        return await activate_volume_topup(context, order)

    plan = await db.get_plan(order["plan_name"])
    if not plan:
        logger.error("پلن نامعتبر برای سفارش %s: %s", order_id, order.get("plan_name"))
        return False

    marzban, temporary = await marzban_for_order(context, order)
    renew_username = (order.get("renew_username") or "").strip()
    is_renew = bool(renew_username)
    config_name = (order.get("config_name") or "").strip() or None
    quantity = max(1, int(order.get("quantity") or 1))
    location = await _location_for_order(context, order)
    guide_enabled = False
    try:
        guide_enabled = str(
            await db.get_setting("guide_button_enabled", "0")
        ).strip().lower() in {"1", "true", "yes", "on"}
    except Exception:
        guide_enabled = False

    limit_bytes = plan_data_limit_bytes(plan)
    created: list[tuple[str, dict]] = []
    invoice = ""
    try:
        if is_renew:
            result = await marzban.renew_user(
                renew_username,
                plan["data_limit_gb"],
                plan["days"],
                data_limit_bytes=limit_bytes,
            )
            if not result:
                return False
            created.append((renew_username, result))
        else:
            names = _config_names_from_order(order, quantity)
            from utils.helpers import max_config_name_length

            for index in range(quantity):
                # چند نام جدا → همان نام‌ها؛ یک نام پایه → base, base2, ...
                if len(names) > 1:
                    base = names[index] if index < len(names) else config_name
                elif names:
                    root = names[0]
                    if quantity > 1 and index > 0:
                        num = str(index + 1)
                        keep = max_config_name_length(user_id, reserve_suffix=len(num))
                        base = f"{root[:keep]}{num}"
                    else:
                        base = root[: max_config_name_length(user_id)]
                else:
                    root = config_name
                    if root and quantity > 1 and index > 0:
                        num = str(index + 1)
                        keep = max_config_name_length(user_id, reserve_suffix=len(num))
                        base = f"{root[:keep]}{num}"
                    else:
                        base = root
                # اگر نام خالی/خیلی‌بلند باشد create_fresh_user کوتاه/تصادفی می‌سازد
                username, result = await marzban.create_fresh_user(
                    user_id,
                    plan["data_limit_gb"],
                    plan["days"],
                    name=base,
                    data_limit_bytes=limit_bytes,
                )
                if not username or not result:
                    logger.error(
                        "ساخت کانفیگ %s/%s برای سفارش %s ناموفق بود",
                        index + 1,
                        quantity,
                        order_id,
                    )
                    continue
                created.append((username, result))
    finally:
        if temporary:
            await marzban.close()

    if not created:
        return False

    await db.set_marzban_username(user_id, created[-1][0])
    await db.update_order_status(order_id, "paid")
    await db.update_order_payments_status(order_id, "paid")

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
                        f"(مبلغ خرید: <b>{format_price_fa(order_amount)} تومان</b>).\n"
                        f"سهم شما: <b>{reward['percent']}٪</b> = "
                        f"<b>{format_price_fa(reward['amount'])} تومان</b>\n"
                        f"این مبلغ به کیف پولتان اضافه شد؛ صرفاً برای خرید VPN "
                        f"داخل ربات قابل استفاده است و امکان برداشت نقدی ندارد."
                    ),
                    parse_mode="HTML",
                )
            except Exception:
                pass
    except Exception as exc:
        logger.warning("اعمال رفرال برای سفارش %s ناموفق: %s", order_id, exc)

    links: list[tuple[str, str]] = []
    for username, result in created:
        direct = extract_direct_link(result)
        if not direct:
            fetched = await marzban.get_user(username)
            direct = extract_direct_link(fetched)
        if direct:
            links.append((username, direct))

    try:
        invoice = await db.ensure_invoice(order_id)
    except Exception:
        logger.warning("صدور فاکتور برای سفارش %s ناموفق بود", order_id)

    volume = format_plan_volume(plan)
    menu = await user_menu_keyboard(db, user_id)
    location_line = f"📍 لوکیشن: <b>{location}</b>\n" if location else ""

    if is_renew:
        link = links[0][1] if links else ""
        link_block = (
            f"<code>{html_mod.escape(link, quote=False)}</code>"
            if link
            else "⚠️ لینک اتصال از سرور دریافت نشد.\nلطفاً با پشتیبانی تماس بگیرید."
        )
        invoice_block = ""
        if invoice:
            invoice_block = (
                f"🧾 <b>شماره پیگیری سفارش:</b> <code>{invoice}</code>\n"
                f"<i>این کد را برای پیگیری تمدید یا پشتیبانی نگه دارید.</i>\n"
            )
        guide_line = (
            f"🧭 راهنمای اتصال:\n{guide_url(renew_username)}\n\n"
            if guide_enabled
            else ""
        )
        text = rtl(
            f"✅ <b>اشتراک شما تمدید شد!</b>\n\n"
            f"📦 پلن: <b>{plan_title(plan)}</b>\n"
            f"📊 حجم: <b>{volume}</b>\n"
            f"📅 مدت افزوده‌شده: <b>{plan['days']} روز</b>\n"
            f"{location_line}"
            f"👤 کانفیگ: <code>{renew_username}</code>\n"
            + invoice_block
            + "\n"
            f"مصرف قبلی ریست شد و حجم/مدت پلن جدید روی همین کانفیگ اعمال گردید.\n\n"
            f"🔗 <b>لینک اتصال</b>\n{link_block}\n\n"
            + guide_line
            + "🦅 با تشکر از انتخاب شما — Falcon VPN"
        )
        await send_activation_messages(
            context.bot, user_id, text, menu, link or None
        )
        return True

    if len(created) == 1:
        username = created[0][0]
        link = links[0][1] if links else None
        text = build_activation_message(
            plan_name=plan_title(plan),
            data_limit_gb=plan["data_limit_gb"],
            days=plan["days"],
            marzban_username=username,
            direct_link=link,
            invoice_number=invoice or None,
            volume_label=volume,
            location=location or None,
            guide_url=guide_url(username) if guide_enabled else None,
        )
        await send_activation_messages(context.bot, user_id, text, menu, link)
    else:
        missing = len(created) - len(links)
        warning = (
            f"\n⚠️ {missing} کانفیگ بدون لینک ساخته شد؛ با پشتیبانی تماس بگیرید."
            if missing
            else ""
        )
        summary = rtl(
            f"✅ <b>سرویس‌های شما فعال شد!</b>\n\n"
            f"📦 پلن: <b>{plan_title(plan)}</b>\n"
            f"📊 حجم هر کانفیگ: <b>{volume}</b>\n"
            f"📅 مدت: <b>{plan['days']} روز</b>\n"
            f"{location_line}"
            f"👥 تعداد: <b>{to_fa_digits(len(created))}</b>\n"
            f"🧾 شماره پیگیری: <code>{invoice}</code>\n"
            f"{warning}\n"
            f"برای مدیریت هر کانفیگ از «🔗 سرویس های من» استفاده کنید.\n\n"
            f"🦅 با تشکر از انتخاب شما — Falcon VPN"
        )
        # هر کانفیگ جداگانه با QR اختصاصی خودش ارسال می‌شود.
        for index, (username, result) in enumerate(created, start=1):
            link = next((lnk for uname, lnk in links if uname == username), "")
            label = f"کانفیگ {to_fa_digits(index)} — {username}"
            block = rtl(
                f"🔗 <b>{label}</b>\n\n"
                f"👤 یوزرنیم: <code>{html_mod.escape(username)}</code>\n"
                + (
                    f"<code>{html_mod.escape(link, quote=False)}</code>"
                    if link
                    else "⚠️ لینک این کانفیگ از سرور دریافت نشد."
                )
            )
            await send_activation_messages(
                context.bot,
                user_id,
                block,
                None,
                direct_link=link or None,
                qr_label=label,
            )
        await context.bot.send_message(
            chat_id=user_id,
            text=summary,
            reply_markup=menu,
            parse_mode="HTML",
        )

    if is_trial_plan(plan):
        try:
            await db.mark_trial_used(user_id)
        except Exception:
            logger.warning("ثبت trial_used برای user=%s ناموفق بود", user_id)

    context.user_data.pop("renew_username", None)
    context.user_data.pop("checkout_mode", None)
    return True


async def show_plans(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """سازگاری: ورود به خرید سرویس جدید."""
    from handlers.buy import show_buy_menu

    await show_buy_menu(update, context)
