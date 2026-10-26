from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from panel.jalali import _DIGITS, format_jalali
from panel.labels import (
    action_label,
    payment_method_label,
    payment_type_label,
    role_label,
    status_label,
    subject_type_label,
    tag_label,
)

register = template.Library()


@register.filter(name="jdate")
def jdate(value, kind="datetime"):
    text = format_jalali(value, kind or "datetime")
    if not text or text == "—":
        return text
    return format_html('<span class="date-ltr" dir="ltr">{}</span>', text)


@register.filter(name="toman")
def toman(value):
    try:
        number = int(value or 0)
    except (TypeError, ValueError):
        return value
    text = f"{number:,}".translate(_DIGITS)
    return format_html('<span class="date-ltr" dir="ltr">{}</span>', text)


@register.filter(name="fa")
def fa(value):
    return str(value).translate(_DIGITS)


@register.filter(name="fa_action")
def fa_action(value):
    return action_label(value)


@register.filter(name="fa_status")
def fa_status(value):
    return status_label(value)


@register.filter(name="fa_pay_type")
def fa_pay_type(value):
    return payment_type_label(value)


@register.filter(name="fa_pay_method")
def fa_pay_method(value):
    return payment_method_label(value)


@register.filter(name="fa_role")
def fa_role(value):
    return role_label(value)


@register.filter(name="fa_tag")
def fa_tag(value):
    return tag_label(value)


@register.filter(name="fa_subject")
def fa_subject(value):
    return subject_type_label(value)


@register.filter(name="fa_detail")
def fa_detail(value):
    """ترجمه‌ی جزئیات کوتاه انگلیسی مثل pending / paid."""
    if value is None or value == "":
        return "—"
    text = str(value).strip()
    mapped = status_label(text)
    if mapped != text:
        return mapped
    mapped = payment_method_label(text)
    if mapped != text:
        return mapped
    return text
