"""صفحهٔ لاگ کاربران — فقط مدیر."""
from __future__ import annotations

from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .access import manager_required
from .models import BotUser
from .services import client_for
from .user_logs import FIELD_CATALOG, collect_user_log
from .views import _base_ctx


@manager_required
def logs_list(request):
    q = (request.GET.get("q") or "").strip()
    try:
        qs = BotUser.objects.all()
        if q:
            filters = (
                Q(username__icontains=q)
                | Q(first_name__icontains=q)
                | Q(marzban_username__icontains=q)
            )
            if q.isdigit():
                filters = filters | Q(user_id=int(q))
            qs = qs.filter(filters)
        total_users = BotUser.objects.count()
        with_vpn = (
            BotUser.objects.exclude(marzban_username__isnull=True)
            .exclude(marzban_username="")
            .count()
        )
    except Exception:
        qs = []
        total_users = 0
        with_vpn = 0
    page_obj = Paginator(qs, 30).get_page(request.GET.get("page"))
    ctx = _base_ctx("logs")
    ctx.update(
        {
            "page_obj": page_obj,
            "q": q,
            "catalog": FIELD_CATALOG,
            "total_users": total_users,
            "with_vpn": with_vpn,
        }
    )
    return render(request, "panel/logs.html", ctx)


@manager_required
def logs_user(request, user_id: int):
    user = get_object_or_404(BotUser, user_id=user_id)
    snapshot = collect_user_log(user, client_for())
    ctx = _base_ctx("logs")
    ctx.update(snapshot)
    return render(request, "panel/log_detail.html", ctx)
