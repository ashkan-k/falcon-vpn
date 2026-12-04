# تحویل راند هفتم — اصلاحات critical invoice + فعال‌سازی چندتایی + تنظیم قیمت

تاریخ: ۱۴۰۵/۰۹/۰۵ · تست‌ها: ۴۹ passed · دیپلوی: `DEPLOY_OK`

## تغییرات بر اساس درخواست

### ۱) جستجوی شماره پیگیری (invoice_number) در پنل سفارشات
- در [views.py::orders_list](../falconvpn_admin/panel/views.py) فیلتر جستجو اضافه شد تا `invoice__model_number__icontains=q` را هم شامل شود.
- حالا در پنل `orders/` اگر FV-000163 را جستجو کنید، سفارش مرتبط نمایش داده می‌شود.

### ۲) رفع مشکل فعال‌سازی فقط یک کانفیگ وقتی دو نام داده شده
- در [shop.py::activate_subscription](../falconvpn_bot/handlers/shop.py) منطق loop اصلاح شد: قبلاً شرط اشتباه باعث می‌شد فقط نام اول استفاده شود. حالا اگر دو نام در `config_names` موجود باشد، هر دو استفاده می‌شوند.
- قبل: `if base and len(names) <= index and quantity > 1 and index > 0:` — شرط نامفهوم بود.
- بعد: `if index < len(names): base = names[index]` — منطق ساده و صحیح.

### ۳) ذخیره شدن قیمت هر گیگابایت در پنل ادمین
- `volume_price_per_gb` در [plan_defaults.py::DEFAULT_SETTINGS](../falconvpn_admin/panel/plan_defaults.py) اضافه شد (پیش‌فرض `3000`).
- حالا در bot_settings و نمایش و ذخیره‌سازی درست کار می‌کند.

## فایل‌های تغییر یافته
- `falconvpn_admin/panel/views.py` — جستجوی invoice_number در orders_list
- `falconvpn_admin/panel/plan_defaults.py` — volume_price_per_gb در DEFAULT_SETTINGS
- `falconvpn_bot/handlers/shop.py` — اصلاح loop فعال‌سازی چندتایی

## تست
- `pytest tests` → **۴۹ passed**
- Django check بدون خطا
