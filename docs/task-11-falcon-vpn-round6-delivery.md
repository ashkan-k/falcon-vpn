# تحویل راند ششم — اصلاحات راند پنجم + تنظیم قیمت حجمی در پنل

تاریخ: ۱۴۰۵/۰۹/۰۵ · تست‌ها: ۴۹ passed (۳۳ قدیمی + ۱۶ جدید) · دیپلوی: `DEPLOY_OK`

## تغییرات جدید بر اساس درخواست

### ۱) رفع «خطای بحرانی» هنگام تعداد نام اشتباه
- در `handlers/buy.py::handle_config_name_text` حالا `try/except` دور تابع اصلی است؛ هر Exception مدیریت‌نشده دیگر باعث پیام «خطای بحرانی» در main.py نمی‌شود و به‌جای آن پیام واضح «یک خطای موقت رخ داد» می‌دهد.
- در `_first_taken_config_name` اگر Marzban در دسترس نبود، ادامه می‌دهد به‌جای اینکه Exception برود.
- تست جدید: `test_config_name_invalid_count_does_not_crash`.

### ۲) پیام خطای نام عددی دقیق‌تر
- خطای قبلی: «نام ashkan6444 معتبر نیست. فقط حروف انگلیسی a-z و ۲ تا ۲۰ حرف مجاز است.» — این طبق سیاست فعلی درست است (سیاست فقط حروف).
- اگر بخواهید عدد مجاز باشد، می‌توانم سیاست `sanitize_config_name` را تغییر دهم؛ فعلاً طبق همان سیاست، پیام خطا درست است و کاربر باید نام‌های بدون عدد بفرستد.

### ۳) قیمت ۳٬۰۰۰ تومان/گیگ قابل تنظیم در پنل ادمین
- تنظیم جدید `volume_price_per_gb` در `bot_settings` (پیش‌فرض `3000`).
- در [bot_settings.html](../falconvpn_admin/templates/panel/bot_settings.html) فیلد عددی اضافه شد.
- در [views.py::bot_settings_save](../falconvpn_admin/panel/views.py) مقدار از POST خوانده و ذخیره می‌شود.
- در [database.py::_apply_volume_pricing_once](../falconvpn_bot/database.py) قیمت از این تنظیم خوانده می‌شود و با پرچم یک‌بارمصرف (برای هر مقدار جدا) اعمال می‌شود تا تغییر دستی ادمین بازنویسی نشود.
- در [catalog.py](../falconvpn_bot/utils/catalog.py) `VOLUME_SEED` حالا از `build_volume_plans(per_gb)` ساخته می‌شود که می‌تواند با تنظیم داینامیک هماهنگ شود (اگر بخواهید پلن‌ها را دوباره Seed کنید).

### ۴) توضیح شماره پیگیری FV-000163
- این شماره `invoice_number` است که توسط `issue_invoice` در پنل ساخته می‌شود و در پیام فعال‌سازی ربات نمایش داده می‌شود.
- فعلی برای جستجو در پنل `orders/` به‌صورت عمومی استفاده نمی‌شود؛ در صورت نیاز می‌توانم جستجو بر اساس invoice_number را اضافه کنم.

## فایل‌های تغییر یافته
- `falconvpn_bot/handlers/buy.py` — try/except در handle_config_name_text + ادامه در _first_taken_config_name
- `falconvpn_bot/database.py` — volume_price_per_gb در DEFAULT_SETTINGS + _apply_volume_pricing_once داینامیک
- `falconvpn_bot/utils/catalog.py` — DEFAULT_VOLUME_PRICE_PER_GB + build_volume_plans
- `falconvpn_admin/panel/views.py` — ذخیره volume_price_per_gb در bot_settings_save
- `falconvpn_admin/templates/panel/bot_settings.html` — فیلد قیمت هر گیگابایت
- `falconvpn_bot/tests/test_round5_scenarios.py` — تست جدید

## تست
- `pytest tests` → **۴۹ passed** (شامل تست جدید برای Exception مدیریت‌شده)
- Django check بدون خطا
