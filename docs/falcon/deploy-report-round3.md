# گزارش استقرار راند سوم — Falcon VPN

**آخرین استقرار:** ۱۴ آذر ۱۴۰۵ (2026-12-05 05:49 UTC) — استقرار کامل پس از `git pull`
**استقرار اولیه راند سوم:** ۱۱ آذر ۱۴۰۵ (2026-12-02 11:59 UTC)
**سرور:** `root@76.13.146.52`
**مسیرها:** پنل `/opt/falcon-admin` · ربات `/root/falcon-bot` · دیتابیس `/root/data/bot.db`
**نسخه بکاپ آخرین استقرار:** `20261205_054915`
**نسخه بکاپ استقرار اولیه:** `20261202_115857`

---

## ۱) خلاصه

| مورد | نتیجه |
|---|---|
| استقرار کد (پنل + ربات) | ✅ `DEPLOY_OK` |
| staging import gate | ✅ `bot import gate OK` + `System check identified no issues` |
| migrate / collectstatic | ✅ بدون migration جدید (`No migrations to apply`) |
| سرویس‌ها | ✅ `falcon-admin active` · `falcon-bot active` · `apache2 active` |
| ستون‌های جدید دیتابیس | ✅ `reviewed_by` · `quantity` · `unit_price` · `kind` |
| اعلان ادمین در پنل | ✅ `NOTIFY_IDS` و `ADMIN_IDS` تنظیم شد (۲ گیرنده) |
| صفحه زنده پنل | ✅ `https://ashkanmasoumian.com/falcon/login/` → `200` |
| صفحه زنده `/s/<token>/` | ✅ `200` + دکمه `add-vpn-btn` + `data-link="vless://…"` + `ev.preventDefault()` |

---

## ۲) بکاپ‌ها

| مورد | مسیر |
|---|---|
| کد پنل (آخرین استقرار) | `/opt/falcon-admin-backups/pre_20261205_054915.tgz` |
| کد ربات (آخرین استقرار) | `/root/falcon-bot-backups/pre_20261205_054915.tgz` |
| دیتابیس (آخرین استقرار) | `/root/db-backups/bot_20261205_054915.db` |
| کد پنل (استقرار اولیه) | `/opt/falcon-admin-backups/pre_20261202_115857.tgz` |
| کد ربات (استقرار اولیه) | `/root/falcon-bot-backups/pre_20261202_115857.tgz` |
| دیتابیس (استقرار اولیه) | `/root/db-backups/bot_20261202_115857.db` |
| env پنل (قبل از افزودن NOTIFY_IDS) | `/root/falcon-admin.env.backup.20261202_120*` |
| کانفیگ Apache (قبل از افزودن route /s/) | `/root/site-le-ssl.conf.bak-*` |

---

## ۳) تغییرات منتقل‌شده

| بخش | تعداد فایل changed | توضیح |
|---|---:|---|
| پنل `/opt/falcon-admin` | ۱۸۳ | `panel/views.py`، `panel/schema.py`، `panel/models.py`، `templates/panel/plans.html`، `templates/panel/plan_form.html`، `templates/guide/service.html`، `config/settings.py` و فایل‌های استاتیک/قالب |
| ربات `/root/falcon-bot` | ۲۰ | `handlers/admin.py`، `handlers/services.py`، `handlers/shop.py`، `handlers/dashboard.py`، `handlers/commerce.py`، `handlers/buy.py`، `database.py`، `utils/helpers.py`، `utils/keyboard.py`، `config.py` و بقیه |

> تعداد ۱۸۳ فایل پنل شامل فایل‌های استاتیک و قالب‌هایی است که هش آن‌ها به‌دلیل تفاوت خط‌پایان/نسخه محلی با سرور متفاوت بود؛ فایل جدیدی اضافه نشد (`new: 0`).
>
> در استقرار مجدد ۲۰۲۶-۱۲-۰۵، پس از `git pull` تا `6cf8fea`، تعداد فایل‌های تغییرکرده `admin_delta=29` و `bot_delta=20` بود (۶ فایل جدید ربات: `handlers/buy.py`، `handlers/payments.py`، `handlers/services.py`، `handlers/trial.py`، `utils/catalog.py`، `utils/guide_link.py`).

---

## ۴) تنظیم اعلان ادمین در پنل

کد پنل به `settings.NOTIFY_IDS` نیاز دارد تا بعد از تایید/رد سفارش، به ادمین‌های دیگر تلگرام پیام بدهد. در `.env` پنل این کلیدها نبودند، بنابراین بدون چاپ مقدارها از `.env` ربات کپی شدند:

- `ADMIN_IDS` (۲ گیرنده)
- `NOTIFY_IDS` (۲ گیرنده)

بررسی پس از ری‌استارت:

```
notify_count 2
admin_count 2
bot_token True
service=active
```

بکاپ env پنل قبل از تغییر در `/root/falcon-admin.env.backup.*` نگه داشته شد.

---

## ۵) بررسی‌های زنده

خروجی `scripts/verify_round3_prod.py`:

```
=== services ===
falcon-admin=active
falcon-bot=active
apache2=active

=== db columns ===
kind
quantity
reviewed_by
unit_price

=== env keys ===
bot ADMIN_IDS lines=1
bot NOTIFY_IDS lines=1
admin BOT_TOKEN lines=1
admin NOTIFY_IDS lines=1
admin ALERT_ADMIN_IDS lines=0

=== deployed guide template ===
id="add-vpn-btn" count=1
ev.preventDefault() count=1

=== django live checks ===
PASS panel NOTIFY_IDS configured 2
PASS panel ADMIN_IDS configured 2
PASS panel BOT_TOKEN configured
PASS plans page has type filters
PASS plans page has bot filter card
PASS plan form has category + js
PASS orders page renders
PASS paid order with live config found
PASS guide page 200 200
PASS guide add-vpn button + JS
PASS guide has vless link

=== live guide via HTTPS ===
live_guide_http=200
live_guide_has_add_button=yes
live_guide_has_data_link=yes
live_guide_has_prevent_default=yes

=== live panel login ===
panel_login_http=200
```

---

## ۶) لینک‌های زنده

- پنل: <https://ashkanmasoumian.com/falcon/login/>
- پلن‌ها: <https://ashkanmasoumian.com/falcon/plans/>
- سفارش‌ها: <https://ashkanmasoumian.com/falcon/orders/>
- صفحه راهنمای نمونه (توکن واقعی یک سفارش paid): با کلیک از ربات «🧭 راهنمای اتصال» یا لینک داخل پیام سرویس باز می‌شود.

> توکن صفحه راهنما امضاشده و مخصوص هر کانفیگ است؛ برای حفظ حریم کاربران، توکن واقعی در این گزارش چاپ نشده است.

---

## ۷) بازگشت به نسخه قبل (در صورت نیاز)

```bash
# کد
tar -xzf /opt/falcon-admin-backups/pre_20261202_115857.tgz -C /opt/falcon-admin
tar -xzf /root/falcon-bot-backups/pre_20261202_115857.tgz -C /root/falcon-bot

# دیتابیس (در صورت نیاز؛ سرویس‌ها را اول stop کنید)
systemctl stop falcon-bot falcon-admin
cp /root/db-backups/bot_20261202_115857.db /root/data/bot.db

# env پنل
cp /root/falcon-admin.env.backup.* /opt/falcon-admin/.env

systemctl start falcon-admin falcon-bot
systemctl is-active falcon-admin falcon-bot apache2
```

---

## ۸) استقرار مجدد پس از `git pull` (۲۰۲۶-۱۲-۰۵)

### علت دیده‌شدن منوی قدیمی
- کد مستقرشده منوی قدیمی («تیکت»، «خرید اشتراک») را نداشت؛ منوی جدید در `utils/keyboard.py` و `handlers/start.py` بود. سرویس ربات تا قبل از این استقرار با نسخهٔ قدیمی در حال اجرا بود و کیبورد قبلی هم در تلگرام برای کاربر کش شده بود.
- دو تنظیم خارج از کد نیز روی سرور از بین رفته بودند و دستی بازگردانده شدند:
  1. `ADMIN_IDS` و `NOTIFY_IDS` در `/opt/falcon-admin/.env` (اعلان ادمین پنل)
  2. مسیر Apache برای `/s/` به gunicorn پنل (بدون آن صفحه راهنما روی HTTPS خطای 404 می‌داد)

### مراحل انجام‌شده
1. `git fetch --all --prune` و `git pull --ff-only origin master` → HEAD: `6cf8fea`
2. اجرای `scripts/deploy_prod.py --apply` با venv پنل → `DEPLOY_OK`
3. بازگرداندن `ADMIN_IDS` و `NOTIFY_IDS` از env ربات به env پنل و ری‌استارت `falcon-admin`
4. افزودن route زیر به vhost و `apache2ctl configtest` + reload:

```apache
ProxyPass /s/ http://127.0.0.1:8011/s/
ProxyPassReverse /s/ http://127.0.0.1:8011/s/
```

بکاپ کانفیگ Apache: `/root/site-le-ssl.conf.bak-*`

### نتیجه بررسی زنده
```text
falcon-admin=active
falcon-bot=active
apache2=active
ADMIN_IDS 2
NOTIFY_IDS 2
live_guide_http=200
live_guide_has_add_button=yes
live_guide_has_data_link=yes
live_guide_has_prevent_default=yes
panel_login_http=200
```

- فقط یک نمونه ربات در حال اجراست: PID `37907` با `WorkingDirectory=/root/falcon-bot`
- بدون webhook و بدون خطای `Conflict` در لاگ ربات
- منوی جدید: «تست رایگان»، «خرید سرویس»، «سرویس‌های من»، «داشبورد من»، «کیف پول و دعوت»، «پشتیبانی»، «راهنما»، «پنل ادمین» — بدون «تیکت»
- تست‌ها: `52 passed` در ربات و `manage.py check` بدون خطا

> کیبورد قبلی در تلگرام تا ارسال پیام جدید باقی می‌ماند؛ برای دیدن منوی جدید یک‌بار `/start` بزنید.

---

## ۹) وضعیت نهایی

✅ همه ۱۰ مورد ربات و تغییرات پنل روی سرور مستقر شدند.
✅ دیتابیس مهاجرت خودکار را بدون خطا انجام داد.
✅ صفحه `/s/<token>/` روی HTTPS با دکمه جدید و لینک `vless://` تست شد.
✅ اعلان ادمین در پنل با ۲ گیرنده فعال است.
