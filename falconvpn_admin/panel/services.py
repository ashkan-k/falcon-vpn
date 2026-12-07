"""کارهای مشترک پنل: فاکتور، لاگ، کلاینت سرور، پیام لینک."""
from __future__ import annotations

import html
from datetime import datetime

from django.conf import settings
from django.contrib.auth.models import Group

from .labels import SUBJECT_TYPE_LABELS, action_label, status_label
from .marzban import SyncMarzban, pick_direct_link
from .models import AuditLog, HealthBeat, Invoice, VpnServer

_ACTION_SUBJECT = {
    "ban": "user",
    "unban": "user",
    "user_create": "user",
    "user_edit": "user",
    "user_delete": "user",
    "approve": "order",
    "reject": "order",
    "order_delete": "order",
    "order_cancel": "order",
    "broadcast": "broadcast",
    "settings": "settings",
    "resend_link": "user",
    "extend": "user",
    "vpn_status": "user",
    "reset_traffic": "user",
    "direct_message": "user",
    "referral_percent": "user",
    "user_note": "user",
    "user_tag": "user",
    "gift": "user",
    "refund": "order",
    "resend_order": "order",
    "ticket_answered": "ticket",
    "ticket_reply": "ticket",
    "discount_create": "discount",
    "discount_toggle": "discount",
    "server_create": "server",
    "server_update": "server",
    "server_default": "server",
    "server_toggle": "server",
    "server_delete": "server",
    "reseller_save": "reseller",
    "reseller_balance": "reseller",
    "staff_save": "staff",
    "password_change": "staff",
    "auto_paid": "order",
    "wallet_adjust": "user",
    "login": "staff",
    "logout": "staff",
    "expense_create": "accounting",
    "expense_delete": "accounting",
    "withdrawal_create": "accounting",
    "withdrawal_delete": "accounting",
    "partner_rename": "accounting",
    "order_skip_accounting": "order",
    "order_include_accounting": "order",
    "accounting_settle": "accounting",
}


def _client_ip(request) -> str:
    if request is None:
        return ""
    forwarded = (request.META.get("HTTP_X_FORWARDED_FOR") or "").split(",")[0].strip()
    return forwarded or (request.META.get("REMOTE_ADDR") or "")


def log_action(
    admin_name: str,
    action: str,
    target: str = "",
    detail: str = "",
    *,
    request=None,
    subject_type: str = "",
    subject_description: str = "",
) -> None:
    """ثبت لاگ فعالیت با برچسب فارسی و متادیتای درخواست (مشابه سه سکه)."""
    if request is None:
        from .request_context import get_current_request

        request = get_current_request()

    subject = subject_type or _ACTION_SUBJECT.get(action, "")
    subject_fa = SUBJECT_TYPE_LABELS.get(subject, subject)
    if not subject_description and target:
        subject_description = f"{subject_fa}: {target}" if subject_fa else str(target)
    detail_text = status_label(detail) if detail in {
        "pending", "paid", "failed", "cancelled", "awaiting_review", "active", "disabled", "open", "answered", "closed"
    } else (detail or "")

    AuditLog.objects.create(
        admin_name=admin_name or "system",
        action=action,
        action_display=action_label(action),
        target=(target or "")[:128],
        subject_type=subject[:32],
        subject_description=(subject_description or "")[:255],
        detail=detail_text[:2000],
        ip_address=_client_ip(request)[:64],
        user_agent=((request.META.get("HTTP_USER_AGENT") if request else "") or "")[:255],
        url=((request.get_full_path() if request else "") or "")[:255],
        method=((request.method if request else "") or "")[:16],
    )


def issue_invoice(order_id: int) -> Invoice:
    number = f"FV-{int(order_id):06d}"
    invoice, _ = Invoice.objects.get_or_create(
        order_id=order_id, defaults={"number": number}
    )
    return invoice


def ensure_panel_defaults() -> None:
    Group.objects.get_or_create(name="manager")
    Group.objects.get_or_create(name="support")
    if VpnServer.objects.exists():
        return
    if not settings.MARZBAN_URL:
        return
    VpnServer.objects.create(
        name="سرور اصلی",
        location="آلمان",
        api_url=settings.MARZBAN_URL,
        username=settings.MARZBAN_USERNAME,
        password=settings.MARZBAN_PASSWORD,
        inbound_tag="VLESS_REALITY_443",
        is_default=True,
        is_active=True,
    )


def client_for(server: VpnServer | None = None) -> SyncMarzban:
    ensure_panel_defaults()
    chosen = server
    if chosen is None:
        chosen = (
            VpnServer.objects.filter(is_active=True, is_default=True).first()
            or VpnServer.objects.filter(is_active=True).first()
        )
    if chosen is None:
        return SyncMarzban()
    return SyncMarzban.for_credentials(
        chosen.api_url, chosen.username, chosen.password, chosen.inbound_tag
    )


def make_config_qr_png(payload: str) -> bytes:
    import io

    import qrcode

    image = qrcode.make(payload or "falcon")
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def link_message(
    plan_name: str,
    data_gb,
    days,
    marzban_username: str,
    direct_link: str,
    invoice: str = "",
    *,
    volume_label: str | None = None,
) -> str:
    invoice_block = ""
    if invoice:
        invoice_block = (
            f"🧾 <b>شماره پیگیری سفارش:</b> <code>{html.escape(invoice)}</code>\n"
            f"<i>این کد را برای پیگیری خرید یا پشتیبانی نگه دارید.</i>\n"
        )
    volume = volume_label or f"{data_gb} GB"
    return (
        f"✅ <b>اشتراک شما فعال شد!</b>\n\n"
        f"📦 پلن: <b>{html.escape(plan_name)}</b>\n"
        f"📊 حجم: <b>{html.escape(str(volume))}</b>\n"
        f"📅 مدت: <b>{days} روز</b>\n"
        f"👤 یوزرنیم پنل: <code>{html.escape(marzban_username)}</code>\n"
        f"{invoice_block}\n"
        f"🔗 <b>لینک اتصال شما</b>\n"
        f"روی لینک بزنید تا کپی شود:\n"
        f"<code>{html.escape(direct_link, quote=False)}</code>\n\n"
        f"📱 برنامه را نصب کنید؛ لینک را Import کنید یا QR کد را اسکن کنید.\n\n"
        f"🦅 با تشکر از انتخاب شما — Falcon VPN"
    )


def order_config_slots(order) -> list[str]:
    """نام پایه (بدون پیشوند falcon_) هر اسلات کانفیگ سفارش را برمی‌گرداند.

    با همان سیاست ربات/سفارش‌سازی هماهنگ است: چند نام جدا، یا یک نام پایه
    که برای اسلات‌های بعدی عدد می‌گیرد (base, base2, base3, ...).
    """
    names = order.config_names_list if hasattr(order, "config_names_list") else []
    quantity = max(1, int(getattr(order, "quantity", 1) or 1))
    slots: list[str] = []
    for index in range(quantity):
        if len(names) > 1:
            slot = names[index] if index < len(names) else ""
        else:
            base = names[0] if names else ""
            if index == 0:
                slot = base
            elif base:
                slot = f"{base}{index + 1}"
            else:
                slot = ""
        if slot:
            slots.append(slot)
    return slots


def resolve_order_configs(order, client) -> list[dict]:
    """کانفیگ‌های سفارش را با وضعیت زنده از Marzban resolve می‌کند.

    هر اسلات تا ۵ واریانت (نام پایه + پسوندهای retry ساخت کانفیگ) را بررسی
    می‌کند تا کانفیگی که هنگام 충 collision به نام جایگزین ساخته شده هم پیدا شود.
    """
    entries: list[dict] = []
    used_variants: set[str] = set()
    for slot in order_config_slots(order):
        found_username = ""
        found_data = None
        variants = [slot] + [f"{slot}{i}" for i in range(2, 6)]
        for variant in variants:
            if variant in used_variants:
                continue
            candidate = f"falcon_{order.user_id}_{variant}"
            data = client.get_user(candidate)
            if data:
                found_username, found_data = candidate, data
                used_variants.add(variant)
                break
        entries.append(
            {"slot": slot, "username": found_username, "data": found_data}
        )

    renew = (getattr(order, "renew_username", None) or "").strip()
    if renew and all(e["username"] != renew for e in entries):
        entries.insert(
            0,
            {"slot": "", "username": renew, "data": client.get_user(renew)},
        )

    # fallback: آخرین یوزرنیم ذخیره‌شده برای کاربر در ربات
    if not entries or all(not e["username"] for e in entries):
        try:
            from .models import BotUser

            bot_user = BotUser.objects.filter(user_id=order.user_id).first()
            stored = (bot_user.marzban_username if bot_user else "") or ""
        except Exception:
            stored = ""
        if stored and all(e["username"] != stored for e in entries):
            entries.append(
                {"slot": "", "username": stored, "data": client.get_user(stored)}
            )
    return entries


def direct_from_result(result: dict | None, client: SyncMarzban, username: str) -> str | None:
    link = pick_direct_link(result or {})
    if link:
        return link
    fetched = client.get_user(username)
    return pick_direct_link(fetched or {})


def record_health(name: str, ok: bool, detail: str = "") -> None:
    HealthBeat.objects.update_or_create(
        name=name,
        defaults={"ok": ok, "detail": detail[:255], "checked_at": datetime.now()},
    )
