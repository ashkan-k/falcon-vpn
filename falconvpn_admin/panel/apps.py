from django.apps import AppConfig


class PanelConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "panel"
    verbose_name = "مدیریت Falcon VPN"

    def ready(self) -> None:
        # جداول مشترک با ربات managed=False هستند؛ ستون‌های جدید را مثل ربات اضافه کن
        try:
            from .schema import ensure_shared_schema

            ensure_shared_schema()
        except Exception:
            pass
        # یک‌بار سیاست قیمت حجمی (۳٬۰۰۰ تومان/گیگ) را روی پلن‌های موجود اعمال کن
        try:
            from .plan_defaults import apply_volume_pricing_once

            apply_volume_pricing_once()
        except Exception:
            pass
