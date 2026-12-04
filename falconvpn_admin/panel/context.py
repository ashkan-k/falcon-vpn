from datetime import datetime
from zoneinfo import ZoneInfo

from .access import is_manager
from .jalali import format_jalali

_WEEKDAYS = ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]
_TEHRAN = ZoneInfo("Asia/Tehran")


def panel_flags(request):
    from .models import Order, Ticket

    user = getattr(request, "user", None)
    pending = receipts = tickets = 0
    if getattr(user, "is_authenticated", False) and getattr(user, "is_staff", False):
        try:
            pending = Order.objects.filter(status__in=["pending", "awaiting_review"]).count()
            receipts = (
                Order.objects.filter(status="awaiting_review")
                .exclude(receipt_file__isnull=True)
                .exclude(receipt_file="")
                .count()
            )
            tickets = Ticket.objects.filter(status="open").count()
        except Exception:
            pending = receipts = tickets = 0
    now = datetime.now(_TEHRAN)
    return {
        "is_manager": bool(user and is_manager(user)),
        "today_jalali": format_jalali(now, "date", isolate=False),
        "today_weekday": _WEEKDAYS[now.weekday()],
        "nav_pending": pending,
        "nav_receipts": receipts,
        "nav_tickets": tickets,
        # ساخت تیکت در ربات حذف شده؛ با True فقط تاریخچه تیکت‌های قدیمی نمایش داده می‌شود.
        "show_tickets_nav": False,
    }
