"""برچسب‌های فارسی برای وضعیت‌ها، عملیات لاگ و مقادیر انگلیسی پنل."""
from __future__ import annotations

ACTION_LABELS: dict[str, str] = {
    "ban": "مسدود کردن کاربر",
    "unban": "رفع مسدودی کاربر",
    "user_create": "ثبت کاربر",
    "user_edit": "ویرایش کاربر",
    "user_delete": "حذف کاربر",

    "approve": "تایید سفارش",
    "reject": "رد سفارش",
    "order_delete": "حذف سفارش",
    "order_cancel": "لغو سفارش",
    "broadcast": "ارسال همگانی",
    "settings": "تغییر تنظیمات",
    "resend_link": "ارسال دوباره لینک",
    "extend": "تمدید اشتراک",
    "vpn_status": "تغییر وضعیت VPN",
    "reset_traffic": "ریست مصرف",
    "direct_message": "پیام مستقیم",
    "referral_percent": "تغییر درصد دعوت",
    "user_note": "یادداشت کاربر",
    "user_tag": "برچسب کاربر",
    "gift": "اشتراک هدیه",
    "refund": "بازگشت وجه",
    "resend_order": "ارسال دوباره سفارش",
    "ticket_answered": "علامت‌گذاری تیکت به‌عنوان پاسخ‌داده‌شده",
    "ticket_reply": "پاسخ به تیکت",
    "campaign_create": "ساخت لینک ردیابی کمپین",
    "campaign_toggle": "تغییر وضعیت کمپین",
    "campaign_delete": "حذف کمپین",
    "discount_create": "ساخت کد تخفیف",
    "discount_toggle": "تغییر وضعیت کد تخفیف",
    "server_create": "افزودن سرور",
    "server_default": "تغییر سرور پیش‌فرض",
    "reseller_save": "ذخیره نماینده",
    "reseller_balance": "تغییر موجودی نماینده",
    "staff_save": "ذخیره مدیر",
    "password_change": "تغییر رمز عبور",
    "auto_paid": "پرداخت خودکار زرین‌پال",
    "wallet_adjust": "تغییر کیف پول",
    "login": "ورود به پنل",
    "logout": "خروج از پنل",
    "expense_create": "ثبت هزینه",
    "expense_delete": "حذف هزینه",
    "withdrawal_create": "ثبت برداشت شریک",
    "withdrawal_delete": "حذف برداشت شریک",
    "partner_rename": "تغییر نام شرکا",
    "order_skip_accounting": "خارج کردن سفارش از حسابداری",
    "order_include_accounting": "برگرداندن سفارش به حسابداری",
    "accounting_settle": "صفر کردن حسابداری تا این لحظه",
}

STATUS_LABELS: dict[str, str] = {
    "pending": "در انتظار",
    "awaiting_review": "در انتظار بررسی",
    "paid": "پرداخت‌شده",
    "failed": "ناموفق",
    "cancelled": "لغو شده",
    "open": "باز",
    "answered": "پاسخ داده شده",
    "closed": "بسته",
    "active": "فعال",
    "disabled": "خاموش",
    "on_hold": "معلق",
    "expired": "منقضی",
    "limited": "محدود شده",
}

PAYMENT_TYPE_LABELS: dict[str, str] = {
    "card": "کارت‌به‌کارت",
    "online": "آنلاین",
    "wallet": "کیف پول",
    "zarinpal": "زرین‌پال",
    "finopal": "فینوپال",
}

PAYMENT_METHOD_LABELS: dict[str, str] = {
    **PAYMENT_TYPE_LABELS,
    "pending": "نامشخص",
    "receipt": "کارت‌به‌کارت",
    "card_to_card": "کارت‌به‌کارت",
    "online_wallet": "کیف پول",
}

_EMPTY_PAY_METHODS = frozenset({"", "pending", "null", "none"})


def normalize_pay_method(value: str | None) -> str:
    text = (value or "").strip().lower()
    if text in {"card_to_card", "receipt"}:
        return "card"
    if text in {"zarinpal", "finopal"}:
        return "online"
    if text in {"online_wallet"}:
        return "wallet"
    return text


def resolve_order_pay_method(
    payment_method: str | None,
    *,
    payment_types: list[str] | None = None,
    has_receipt: bool = False,
) -> str:
    """روش واقعی پرداخت سفارش را از فیلد سفارش / پرداخت‌ها / رسید استخراج می‌کند."""
    method = normalize_pay_method(payment_method)
    if method and method not in _EMPTY_PAY_METHODS:
        return method
    for raw in payment_types or []:
        candidate = normalize_pay_method(raw)
        if candidate and candidate not in _EMPTY_PAY_METHODS:
            return candidate
    if has_receipt:
        return "card"
    return "pending"


ROLE_LABELS: dict[str, str] = {
    "manager": "مدیر",
    "support": "پشتیبان",
    "staff": "مدیر",
}

TAG_LABELS: dict[str, str] = {
    "vip": "ویژه",
    "problem": "مشکل‌دار",
    "reseller": "نماینده",
}

SUBJECT_TYPE_LABELS: dict[str, str] = {
    "order": "سفارش",
    "user": "کاربر",
    "ticket": "تیکت",
    "payment": "پرداخت",
    "discount": "کد تخفیف",
    "server": "سرور",
    "staff": "مدیر",
    "settings": "تنظیمات",
    "broadcast": "پیام همگانی",
    "reseller": "نماینده",
    "accounting": "حسابداری",
}


def label_of(mapping: dict[str, str], key, fallback: str | None = None) -> str:
    if key is None or key == "":
        return "—"
    text = str(key).strip()
    if text in mapping:
        return mapping[text]
    if fallback is not None:
        return fallback
    return text


def action_label(action: str) -> str:
    return label_of(ACTION_LABELS, action)


def status_label(status: str) -> str:
    return label_of(STATUS_LABELS, status)


def payment_type_label(value: str) -> str:
    return label_of(PAYMENT_TYPE_LABELS, value)


def payment_method_label(value: str) -> str:
    return label_of(PAYMENT_METHOD_LABELS, value)


def role_label(value: str) -> str:
    return label_of(ROLE_LABELS, value)


def tag_label(value: str) -> str:
    return label_of(TAG_LABELS, value)


def subject_type_label(value: str) -> str:
    return label_of(SUBJECT_TYPE_LABELS, value)
