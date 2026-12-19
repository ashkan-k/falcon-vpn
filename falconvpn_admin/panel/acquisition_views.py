"""صفحهٔ منابع ورود کاربران و لینک‌های ردیابی کمپین — فقط مدیر."""
from __future__ import annotations

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .access import manager_required
from .acquisition import (
    PERIOD_CHOICES,
    SOURCE_META,
    bot_username,
    build_report,
    campaign_link,
    normalize_code,
    normalize_period,
    validate_code,
)
from .models import MarketingCampaign
from .services import log_action
from .views import _base_ctx


def _back(request):
    url = reverse("panel:acquisition")
    days = (request.POST.get("days") or "").strip()
    return redirect(f"{url}?days={days}" if days.isdigit() else url)


@manager_required
def acquisition(request):
    days = normalize_period(request.GET.get("days"))
    source = (request.GET.get("source") or "").strip()
    if source not in SOURCE_META:
        source = ""
    ctx = _base_ctx("acquisition")
    ctx.update(
        {
            "report": build_report(days, source),
            "days": days,
            "period_choices": PERIOD_CHOICES,
            "channel_choices": MarketingCampaign.CHANNEL_CHOICES,
            "bot_username": bot_username(),
            "link_example": campaign_link("insta_story"),
        }
    )
    return render(request, "panel/acquisition.html", ctx)


@manager_required
@require_POST
def campaign_create(request):
    title = (request.POST.get("title") or "").strip()[:120]
    code = normalize_code(request.POST.get("code") or "")
    channel = (request.POST.get("channel") or "other").strip()
    note = (request.POST.get("note") or "").strip()[:255]
    if channel not in dict(MarketingCampaign.CHANNEL_CHOICES):
        channel = "other"
    if not title:
        messages.error(request, "عنوان کمپین را وارد کنید.")
        return _back(request)
    error = validate_code(code)
    if error:
        messages.error(request, error)
        return _back(request)
    MarketingCampaign.objects.create(
        code=code,
        title=title,
        channel=channel,
        note=note,
        created_by=request.user.get_username(),
    )
    log_action(request.user.get_username(), "campaign_create", code, title)
    messages.success(request, f"لینک ردیابی ساخته شد: {campaign_link(code)}")
    return _back(request)


@manager_required
@require_POST
def campaign_toggle(request, campaign_id: int):
    camp = get_object_or_404(MarketingCampaign, id=campaign_id)
    camp.is_active = not camp.is_active
    camp.save(update_fields=["is_active"])
    log_action(
        request.user.get_username(),
        "campaign_toggle",
        camp.code,
        "active" if camp.is_active else "disabled",
    )
    return _back(request)


@manager_required
@require_POST
def campaign_delete(request, campaign_id: int):
    camp = get_object_or_404(MarketingCampaign, id=campaign_id)
    code = camp.code
    camp.delete()
    log_action(request.user.get_username(), "campaign_delete", code)
    messages.success(request, f"کمپین {code} حذف شد؛ آمار کاربرانی که با آن آمده‌اند حفظ می‌شود.")
    return _back(request)
