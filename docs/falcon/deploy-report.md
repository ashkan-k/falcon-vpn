# گزارش استقرار روی سرور (Production)

**تاریخ:** ۱۰ آذر ۱۴۰۵ — ۱۸:۰۹ UTC
**وضعیت:** مستقر و سالم ✅ (هر دو سرویس active و enabled)
**نسخه بکاپ:** `20261201_180919`

---

## ۱) سرور و مسیرها

| مورد | مقدار |
|---|---|
| سرور | `srv1748767` — `76.13.146.52` |
| پنل ادمین | `/opt/falcon-admin` (gunicorn روی `127.0.0.1:8011`) |
| ربات | `/root/falcon-bot` (venv مستقل، Polling) |
| دیتابیس مشترک | `/root/data/bot.db` (SQLite) |
| سرویس‌ها | `falcon-admin` · `falcon-bot` · `falcon-watch.timer` (هر ۱۰ دقیقه) |
| وب‌سرور | Apache2 روی `127.0.0.1:4443` (TLS در Xray، دامنه `ashkanmasoumian.com`) |
| Marzban | `127.0.0.1:8000` (پشت `/dashboard/`) |

## ۲) چه چیزی روی سرور تغییر کرد

### الف) کد
- **ربات:** ۱۹ فایل (۱۳ تغییر + ۶ فایل جدید: `handlers/buy.py`, `handlers/services.py`, `handlers/trial.py`, `handlers/payments.py`, `utils/catalog.py`, `utils/guide_link.py`).
- **پنل:** ۲۲ فایل (۱۰ تغییر + `panel/guide_views.py` و `templates/guide/service.html`).
- کد قدیمی قبل از جایگزینی در `/opt/falcon-admin-backups/pre_20261201_180919.tgz` و `/root/falcon-bot-backups/pre_20261201_180919.tgz` بکاپ شد.

### ب) متغیرهای محیطی
| فایل | کلید | مقدار |
|---|---|---|
| `/opt/falcon-admin/.env` | `GUIDE_SECRET` | یک کلید ۴۸ کاراکتری تصادفی (همان مقدار در ربات) |
| `/root/falcon-bot/.env` | `GUIDE_SECRET` | همان کلید |
| `/root/falcon-bot/.env` | `PUBLIC_GUIDE_BASE` | `https://ashkanmasoumian.com` |

بکاپ `.env`ها: `/root/db-backups/admin.env.20261201_180905` و `bot.env.20261201_180905`.

### ج) مسیر وب جدید
در vhost امن (`/etc/apache2/sites-available/site-le-ssl.conf`) این دو خط اضافه شد تا صفحه راهنمای اتصال از بیرون باز شود:

```apache
ProxyPass /s/ http://127.0.0.1:8011/s/
ProxyPassReverse /s/ http://127.0.0.1:8011/s/
```

بکاپ کانفیگ: `/root/db-backups/site-le-ssl.conf.20261201_180953` — تست کانفیگ: `Syntax OK` — Apache ری‌لود شد.

### د) دیتابیس
مهاجرت خودکار ربات هنگام استارت اجرا شد (بدون تغییر داده):

- ستون‌های جدید `orders`: `quantity`, `unit_price`, `kind`
- ستون‌های جدید `plans`: `category`, `months`, `bot_only`
- ستون‌های جدید `users`: `trial_credit`, `invite_rewarded`
- جدول جدید `wallet_transactions`
- ۲۳ پلن جدید با `bot_only=1` (۱۸ حجمی + ۳ نامحدود + ۲ تست)

`pragma integrity_check` → `ok`. تعداد فعلی: ۳۴ پلن، ۳۷ کاربر، ۹۱ سفارش.

## ۳) نتیجه بررسی‌ها

| بررسی | نتیجه |
|---|---|
| `https://ashkanmasoumian.com/falcon/login/` | **200** |
| `https://ashkanmasoumian.com/falcon/dashboard/` | 302 (ریدایرکت به لاگین برای کاربر مهمان — درست) |
| `https://ashkanmasoumian.com/dashboard/` (Marzban) | **200** |
| `https://ashkanmasoumian.com/` (سایت) | **200** |
| `https://ashkanmasoumian.com/s/INVALID/` | **404** (توکن جعلی رد می‌شود) |
| صفحه راهنمای اتصال با توکن واقعی | **200** + داده زنده سرویس (حجم، روز، QR، لینک vless، ۵ تب سیستم‌عامل) |
| رندر پنل (dashboard/orders/plans/users/settings) | همه **200**، بدون خطای قالب، بدون آیتم تیکت |
| لیست پلن‌ها در پنل | شامل «سرویس نامحدود»، «۵۰۰ گیگابایت» و «تست هدیه» |
| لاگ ربات | ورود موفق به تلگرام (`@FalconVPNs_bot`) و Marzban، بدون Error/Traceback |
| `falcon-watch` بعد از استقرار | اجرای موفق (`status=0`) |

نمونه آدرس صفحه راهنما (توکن هر کاربر یکتاست و از ربات ساخته می‌شود):

```
https://ashkanmasoumian.com/s/<token>/
```

## ۴) بکاپ‌ها

| فایل | توضیح |
|---|---|
| `/root/db-backups/bot_20261201_180919.db` | دیتابیس قبل از استقرار |
| `/opt/falcon-admin-backups/pre_20261201_180919.tgz` | کد پنل قبل از استقرار |
| `/root/falcon-bot-backups/pre_20261201_180919.tgz` | کد ربات قبل از استقرار |
| `/root/db-backups/*.env.20261201_180905` | `.env`های قبلی |
| `/root/db-backups/site-le-ssl.conf.20261201_180953` | کانفیگ قبلی Apache |

## ۵) بازگشت به نسخه قبل (در صورت نیاز)

```bash
systemctl stop falcon-bot falcon-admin
tar -xzf /opt/falcon-admin-backups/pre_20261201_180919.tgz -C /opt/falcon-admin
tar -xzf /root/falcon-bot-backups/pre_20261201_180919.tgz -C /root/falcon-bot
cp /root/db-backups/admin.env.20261201_180905 /opt/falcon-admin/.env
cp /root/db-backups/bot.env.20261201_180905 /root/falcon-bot/.env
cp /root/db-backups/site-le-ssl.conf.20261201_180953 /etc/apache2/sites-available/site-le-ssl.conf
systemctl reload apache2
systemctl start falcon-admin falcon-bot
```

برای بازگرداندن دیتابیس (فقط اگر لازم شد؛ داده‌های جدید از دست می‌رود):

```bash
systemctl stop falcon-bot falcon-admin
cp /root/db-backups/bot_20261201_180919.db /root/data/bot.db
rm -f /root/data/bot.db-wal /root/data/bot.db-shm
systemctl start falcon-admin falcon-bot
```

## ۶) کارهایی که از سمت شما لازم است

1. در ربات `/start` بزنید تا **منوی جدید** (بدون تیکت، با «خرید سرویس» و «سرویس های من») روی حساب شما بیاید؛ کیبورد قبلی در کلاینت تلگرام تا اولین پیام باقی می‌ماند.
2. یک خرید آزمایشی با مبلغ کم انجام دهید و رسید را در پنل تایید کنید تا مسیر «ساخت کانفیگ + پیام به کاربر» روی داده واقعی هم دیده شود (در محیط تست به دلیل خالی بودن `BOT_TOKEN` این پیام ارسال نمی‌شد؛ روی سرور `BOT_TOKEN` ست است و پیام می‌رود).
3. اگر شماره کارت/پشتیبانی را از پنل تنظیم می‌کنید، یادتان باشد مقدار `bot_settings` بر `.env` اولویت دارد.

## ۷) نکات

- **تیکت:** ساخت تیکت در ربات حذف شد و آیتم تیکت از سایدبار/داشبورد پنل پنهان است. تاریخچه تیکت‌های قدیمی در دیتابیس مانده و با آدرس مستقیم `/falcon/tickets/` (فقط مدیر) قابل مشاهده است.
- **پلن هدیه ۵ گیگ** با `is_active=0` ذخیره شده تا در فروشگاه دیده نشود؛ منطق تست هدیه آن را با شناسه می‌خواند و غیرفعال بودنش مانع کار نیست (در تست محلی هم همین‌طور بود).
- **قیمت‌ها:** قیمت ۳/۶ ماهه و نامحدود انتخابی است؛ از پنل → پلن‌ها قابل ویرایش است: <https://ashkanmasoumian.com/falcon/plans/>
- **لینک راهنما در پیام‌های ربات** حالا با دامنه واقعی ساخته می‌شود (`PUBLIC_GUIDE_BASE`).
