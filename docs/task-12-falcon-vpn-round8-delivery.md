# تحویل راند هشتم — رفع ۵۰۰ سفارش + چندکانفیگ + قیمت گیگ

تاریخ: ۱۴۰۵/۰۹/۱۳

## ریشهٔ باگ‌ها

1. **۵۰۰ روی `/falcon/orders/?q=FV-000163`**  
   دیپلوی ناقص قبلی `Q(invoice__model_number__...)` گذاشته بود؛ مدل `Invoice` فیلد `number` دارد و ForeignKey به `Order` ندارد → `FieldError`.

2. **خرید تعداد ۲ با دو نام، فقط یک کانفیگ**  
   یوزرنیم Marzban حداکثر ۳۲ کاراکتر است. برای `falcon_380721617_` فقط ۱۵ حرف برای نام می‌ماند. نام ۱۸ حرفی مثل `uhjkdsfhgjkfhdkgdg` با ۴۲۲ رد می‌شد و سفارش با یک کانفیگ paid می‌شد.

3. **ذخیره «قیمت هر گیگابایت»**  
   مقدار در تنظیمات ذخیره می‌شد ولی روی قیمت پلن‌های حجمی اعمال نمی‌شد و پیام موفقیت واضح/کامل نبود. الان با ذخیره، همه پلن‌های حجمی `حجم × نرخ` می‌شوند.

## تغییرات

- `falconvpn_admin/panel/views.py` — جستجوی FV/Invoice.number؛ اعمال قیمت حجمی هنگام ذخیره تنظیمات
- `falconvpn_admin/panel/plan_defaults.py` — `apply_volume_plan_prices` + `volume_price_per_gb` در defaults
- `falconvpn_admin/templates/panel/bot_settings.html` — متن راهنما
- `falconvpn_admin/panel/wordpress_sync.py` / `marzban.py` — سقف ۳۲ + fallback تصادفی
- `falconvpn_bot/utils/helpers.py` — helpers طول نام / یوزرنیم
- `falconvpn_bot/marzban_api.py` — truncate + fallback
- `falconvpn_bot/handlers/buy.py` / `shop.py` — اعتبارسنجی طول و ساخت چندتایی امن

## تست

- pytest bot: **۵۲ passed**
- pytest admin search/receipts: **۱۲ passed**
- دیپلوی: `DEPLOY_OK`
- شبیه‌سازی سرور: `scripts/_sim_round8.py` → `SIM_OK`
