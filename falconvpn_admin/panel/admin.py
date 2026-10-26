"""ثبت مدل‌ها روی پنل سفارشی Falcon"""
from django.contrib import admin, messages
from django.db.models import Count, Q, Sum
from django.utils.html import format_html

from .models import BotUser, Order, Payment
from .site import falcon_admin


@admin.register(BotUser, site=falcon_admin)
class BotUserAdmin(admin.ModelAdmin):
    list_display = (
        "user_id",
        "first_name",
        "username",
        "marzban_username",
        "is_banned_badge",
        "is_admin",
        "created_at",
    )
    list_filter = ("is_banned", "is_admin")
    search_fields = ("user_id", "username", "first_name", "marzban_username")
    readonly_fields = ("user_id", "created_at")
    list_per_page = 50
    actions = ["ban_users", "unban_users"]

    @admin.display(description="وضعیت")
    def is_banned_badge(self, obj):
        if obj.is_banned:
            return format_html('<span class="badge badge-danger">مسدود</span>')
        return format_html('<span class="badge badge-ok">فعال</span>')

    @admin.action(description="مسدود کردن کاربران انتخاب‌شده")
    def ban_users(self, request, queryset):
        updated = queryset.update(is_banned=True)
        self.message_user(request, f"{updated} کاربر مسدود شد.", messages.WARNING)

    @admin.action(description="رفع مسدودی کاربران انتخاب‌شده")
    def unban_users(self, request, queryset):
        updated = queryset.update(is_banned=False)
        self.message_user(request, f"مسدودی {updated} کاربر رفع شد.", messages.SUCCESS)


@admin.register(Order, site=falcon_admin)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user_id",
        "plan_name",
        "amount_display",
        "payment_method",
        "status_badge",
        "created_at",
    )
    list_filter = ("status", "payment_method", "plan_name")
    search_fields = ("id", "user_id", "plan_name")
    readonly_fields = ("created_at",)
    list_per_page = 50
    actions = ["mark_paid", "mark_failed", "mark_awaiting_review"]
    date_hierarchy = "created_at"

    @admin.display(description="مبلغ", ordering="amount")
    def amount_display(self, obj):
        return f"{obj.amount:,} تومان"

    @admin.display(description="وضعیت")
    def status_badge(self, obj):
        labels = dict(Order.STATUS_CHOICES)
        badge = {
            "pending": "badge-warn",
            "awaiting_review": "badge-info",
            "paid": "badge-ok",
            "failed": "badge-danger",
            "cancelled": "badge-muted",
        }.get(obj.status, "badge-muted")
        label = labels.get(obj.status, obj.status)
        return format_html('<span class="badge {}">{}</span>', badge, label)

    @admin.action(description="علامت‌گذاری به عنوان پرداخت‌شده")
    def mark_paid(self, request, queryset):
        updated = queryset.update(status="paid")
        self.message_user(
            request,
            f"{updated} سفارش paid شد. (فعال‌سازی Marzban از ربات تلگرام)",
            messages.SUCCESS,
        )

    @admin.action(description="رد کردن سفارش")
    def mark_failed(self, request, queryset):
        updated = queryset.update(status="failed")
        self.message_user(request, f"{updated} سفارش رد شد.", messages.WARNING)

    @admin.action(description="ارسال به صف بررسی")
    def mark_awaiting_review(self, request, queryset):
        updated = queryset.update(status="awaiting_review")
        self.message_user(request, f"{updated} سفارش در صف بررسی قرار گرفت.", messages.INFO)


@admin.register(Payment, site=falcon_admin)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "order_id", "payment_type", "reference_id", "status", "created_at")
    list_filter = ("payment_type", "status")
    search_fields = ("id", "order_id", "reference_id")
    readonly_fields = ("created_at",)
    list_per_page = 50
