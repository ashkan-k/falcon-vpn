# تحویل راند پنجم — Falcon VPN Bot + Admin

تاریخ: ۱۴۰۵/۰۹/۰۵ · تست‌ها: [test_round5_scenarios.py](../falconvpn_bot/tests/test_round5_scenarios.py) — ۴۸ تست پاس

## خلاصهٔ تغییرات بر اساس موارد درخواستی

### ۱) دکمهٔ راهنمای اتصال — قابل تنظیم از پنل ادمین (پیش‌فرض: خاموش)
- تنظیم جدید `guide_button_enabled` در [bot_settings.html](../falconvpn_admin/templates/panel/bot_settings.html) و ذخیره در [views.py](../falconvpn_admin/panel/views.py).
- ربات در [services.py](../falconvpn_bot/handlers/services.py) (`_guide_setting_enabled`) و [keyboard.py](../falconvpn_bot/utils/keyboard.py) (`service_detail_keyboard(..., show_guide=...)`) دکمه را فقط وقتی نشان می‌دهد که تنظیم روشن باشد. پیش‌فرض `"0"` است.

### ۲) قیمت‌گذاری پلن‌های حجمی — ۳٬۰۰۰ تومان/گیگ
- [catalog.py](../falconvpn_bot/utils/catalog.py): `VOLUME_SEED` با قیمت `gb * 3000`.
- [database.py](../falconvpn_bot/database.py): seed و `_apply_volume_pricing_once()` — یک‌بارمصرف با پرچم `volume_pricing_3000_applied_v1` تا ویرایش دستی ادمین بازنویسی نشود.
- ادمین: [plan_defaults.py](../falconvpn_admin/panel/plan_defaults.py) + [apps.py](../falconvpn_admin/panel/apps.py) همان منطق را برای پنل دارد.
- تست: `test_real_db_volume_pricing_3000_per_gb` و `test_real_db_second_boot_does_not_reprice`.

### ۳) دکمهٔ «کپی لینک دعوت»
- [keyboard.py](../falconvpn_bot/utils/keyboard.py): `trial_invite_keyboard` حالا از `api_kwargs={"copy_text": ...}` استفاده می‌کند و `url` ندارد؛ دیگر ربات start نمی‌شود و لینک در کلیپ‌بورد کپی می‌شود. تست: `test_invite_button_uses_copy_text_not_url`.

### ۴) خرید چندتایی (تعداد > ۱)
- سیاست نام کانفیگ در [buy.py](../falconvpn_bot/handlers/buy.py): `_parse_config_names` — یک نام پایه (پسوند خودکار ۲،۳،…) یا دقیقاً N نام جدا با کاما/خط جدید؛ نام تکراری/نامعتبر رد می‌شود.
- باگ نام تصادفی در [helpers.py](../falconvpn_bot/utils/helpers.py): `random_config_name` دیگر عدد ندارد و همیشه از `sanitize_config_name` عبور می‌کند.
- ستون‌های `quantity`, `unit_price`, `config_names` (JSON) در سفارش‌ها ([database.py](../falconvpn_bot/database.py)، [models.py](../falconvpn_admin/panel/models.py)).
- **مانیتورینگ ادمین**: [order_detail.html](../falconvpn_admin/templates/panel/order_detail.html) بخش «کانفیگ‌های سفارش» با وضعیت زندهٔ Marzban (وضعیت، مصرف/حجم، انقضا) از طریق `resolve_order_configs` در [services.py](../falconvpn_admin/panel/services.py) و `_config_entry_display` در [views.py](../falconvpn_admin/panel/views.py).

### ۵) افزایش حجم دلخواه برای اشتراک منقضی
- فلو جدید در [services.py](../falconvpn_bot/handlers/services.py): دکمهٔ «افزایش حجم» برای وضعیت‌های `expired`/`limited`، `svc:addvol*`، `awaiting_extra_gb`، `_begin_volume_topup`؛ سفارش با `kind="volume_topup"` و `extra_gb`.
- فعال‌سازی: `activate_volume_topup` در [shop.py](../falconvpn_bot/handlers/shop.py) → `MarzbanAPI.extend_user(add_gb=...)` در [marzban_api.py](../falconvpn_bot/marzban_api.py) — ۳۰ روز تمدید + حجم اضافه بدون ریست ترافیک.
- ادمین: `_fulfill_volume_topup` در [wordpress_sync.py](../falconvpn_admin/panel/wordpress_sync.py) و `SyncMarzban.add_volume` در [marzban.py](../falconvpn_admin/panel/marzban.py).
- تست: `test_volume_topup_on_expired_config`، `test_extra_gb_text_flow_creates_order`، `test_extra_gb_text_persian_digits`.

### ۶ و ۷) راست‌به‌چپ / تاریخ و آیدی
- [helpers.py](../falconvpn_bot/utils/helpers.py): `ltr_mark` حالا با `LRI…PDI` ایزولهٔ LTR واقعی می‌سازد (ترتیب «تاریخ بعد ساعت» تضمین می‌شود)؛ `rtl` به هر خط جداگانه `RLM` می‌زند تا «🧾 تراکنش های من» و امثال آن برعکس نشوند. `to_shamsi` همان `ltr_mark` را استفاده می‌کند.

### ۸) QR جداگانه برای هر کانفیگ سفارش چندتایی
- `activate_subscription` و `send_activation_messages` در [shop.py](../falconvpn_bot/handlers/shop.py): برای هر کانفیگ یک QR + یک پیام متن جدا + یک پیام جمع‌بندی. تست: `test_activation_quantity_2_sends_separate_qr_per_config` (۲ کانفیگ، ۲ QR، بدون لینک دوبل در یک پیام).
- ادمین: `_create_vpns`/`_notify_user`/`order_resend` در [wordpress_sync.py](../falconvpn_admin/panel/wordpress_sync.py) و [views.py](../falconvpn_admin/panel/views.py) برای چند کانفیگ و `volume_topup` به‌روز شدند؛ label هر QR نام کانفیگ را دارد.

### ۹) «افزودن مستقیم VPN به برنامه» — about:blank
- [service.html](../falconvpn_admin/templates/guide/service.html): به‌جای `window.open(..., '_blank')` (که در WebView تلگرام/اینستاگرام `about:blank` می‌داد) از `window.location.href` با fallback کپی لینک استفاده می‌شود.

## تست‌ها
- ربات: `BOT_TOKEN=test pytest tests` → **۴۸ passed** (شامل ۲۸ تست جدید سناریو).
- ادمین: `pytest panel` با `config.test_settings` → **۱۴ passed**.
- `python manage.py check` → بدون خطا.
