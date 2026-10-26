from django.contrib import admin
from django.db.models import Count, Q, Sum
from django.utils import timezone

from .models import BotUser, Order, Payment


class FalconAdminSite(admin.AdminSite):
    site_header = "Falcon VPN"
    site_title = "Falcon VPN Admin"
    index_title = "داشبورد"
    index_template = "admin/index.html"
    login_template = "admin/login.html"
    enable_nav_sidebar = False

    def index(self, request, extra_context=None):
        extra_context = extra_context or {}
        today = timezone.now().date()

        order_stats = Order.objects.aggregate(
            total=Count("id"),
            paid=Count("id", filter=Q(status="paid")),
            pending=Count("id", filter=Q(status__in=["pending", "awaiting_review"])),
            revenue=Sum("amount", filter=Q(status="paid")),
        )
        users_total = BotUser.objects.count()
        users_active = BotUser.objects.filter(
            marzban_username__isnull=False, is_banned=False
        ).exclude(marzban_username="").count()
        users_today = BotUser.objects.filter(created_at__date=today).count()

        recent_orders = list(Order.objects.all()[:8])
        status_map = dict(Order.STATUS_CHOICES)
        for o in recent_orders:
            o.status_label = status_map.get(o.status, o.status)
            o.badge_class = {
                "paid": "badge-ok",
                "pending": "badge-warn",
                "awaiting_review": "badge-info",
                "failed": "badge-danger",
                "cancelled": "badge-muted",
            }.get(o.status, "badge-muted")

        extra_context.update(
            {
                "falcon_stats": {
                    "users_total": users_total,
                    "users_active": users_active,
                    "users_today": users_today,
                    "orders_total": order_stats["total"] or 0,
                    "orders_paid": order_stats["paid"] or 0,
                    "orders_pending": order_stats["pending"] or 0,
                    "revenue": f"{(order_stats['revenue'] or 0):,}",
                },
                "recent_orders": recent_orders,
            }
        )
        return super().index(request, extra_context=extra_context)


falcon_admin = FalconAdminSite(name="falcon_admin")
