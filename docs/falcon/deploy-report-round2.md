# گزارش استقرار راند دوم — Falcon VPN

**تاریخ:** ۱۰ آذر ۱۴۰۵ (۱ دسامبر ۲۰۲۶)
**سرور:** `root@76.13.146.52` · پنل `/opt/falcon-admin` · ربات `/root/falcon-bot` · دیتابیس `/root/data/bot.db`

## ۱) خلاصه

| مرحله | نتیجه |
|---|---|
| استقرار کد (پنل + ربات) | ✅ `DEPLOY_OK` |
| staging import gate | ✅ `bot import gate OK` + `System check identified no issues` |
| migrate / collectstatic | ✅ بدون migration جدید (مدل پلن `managed=False`) |
| سرویس‌ها | ✅ `falcon-admin` active · `falcon-bot` active · `apache2` active |
| خطای ربات در لاگ | ✅ هیچ error/traceback در ۲۵ خط آخر |
| کامندهای تلگرام | ✅ `getMyCommands` شش کامند فارسی را برمی‌گرداند |
| صفحه راهنما | ✅ `200` با تاریخ‌های شمسی/LTR |

## ۲) نسخه‌ها و بکاپ‌ها

| نسخه | زمان (UTC) | بکاپ کد | بکاپ دیتابیس |
|---|---|---|---|
| راند اول | `20261201_180919` | `/opt/falcon-admin-backups/pre_20261201_180919.tgz` · `/root/falcon-bot-backups/pre_20261201_180919.tgz` | `/root/db-backups/bot_20261201_180919.db` |
| راند دوم (۱) | `20261201_193309` | `pre_20261201_193309.tgz` + `bot` | `/root/db-backups/bot_20261201_193309.db` |
| راند دوم (۲) | `20261201_1936xx` | — (فقط قالب) | — |
| راند دوم (۳) | `20261201_1939xx` | — (فقط `handlers/services.py`) | — |

> استقرار دوم/سوم فقط برای دو اصلاح کوچک بود: اضافه‌کردن `{% load jalali_tags %}` به فرم پلن (خطای `Invalid filter: 'fa'` در صفحه‌ی «پلن جدید») و گسترش تشخیص سرویس تست به سفارش‌های قدیمی (`plan_name LIKE 'plan_trial%'`).

## ۳) چه چیزی روی سرور عوض شد

**پنل (`/opt/falcon-admin`)**

- `panel/views.py` — فیلترهای لیست پلن، اعتبارسنجی نوع/مدت/منبع، `_validate_plan_data`
- `panel/models.py` — `Plan.kind_label` / `Plan.limit_label` / `Order.plan_display`
- `panel/plan_defaults.py` — `ALTER TABLE` خودکار ستون‌های `category`, `months`, `bot_only`
- `panel/guide_views.py` — تاریخ کامل شمسی برای «آخرین بروزرسانی»
- `templates/guide/service.html` — `bdi.ltr-num` برای تاریخ‌ها
- `templates/panel/plans.html` — فیلتر + ستون‌های نوع/مدت/منبع
- `templates/panel/plan_form.html` — فیلدهای نوع/مدت/منبع + `{% load jalali_tags %}`
- `static/panel/css/falcon-ui.css` — گرید فیلتر

**ربات (`/root/falcon-bot`)**

- `main.py` — `BOT_COMMANDS` + `register_bot_commands` + هندلرهای `/buy`, `/services`, `/dashboard`, `/support`, `/help`
- `handlers/services.py` — راهنمای URL، رفرش واقعی، تجربه غیرفعال‌سازی، قفل حذف تست
- `utils/keyboard.py` — دکمه URL، حذف دکمه حذف برای تست، تاگل در ردیف اول
- `utils/helpers.py` — `to_shamsi` فارسی/LTR، `is_trial_username`، رزرو نام `trial`

## ۴) بررسی‌های انجام‌شده روی سرور

```
=== services ===
falcon-admin active | falcon-bot active | apache2 active

=== plans schema ===
columns: id,name,data_limit_gb,days,price,emoji,is_active,sort_order,category,months,bot_only
trial = 2 | unlimited = 3 | volume = 29 | total = 34 | bot_only = 23
trial plans: plan_trial_500m (فعال), plan_trial_5g (خاموش)

=== panel pages (test client با کاربر مدیر) ===
/falcon/plans/                         200  filter-grid
/falcon/plans/?cat=unlimited           200  filter-grid
/falcon/plans/?cat=trial&state=active  200  filter-grid
/falcon/plans/?src=bot&months=1        200  filter-grid
/falcon/plans/add/                     200
/falcon/plans/plan_5g/edit/            200
/falcon/dashboard/                     200

=== guide page (لینک واقعی کاربر) ===
http=200 bytes=18858
<bdi class="ltr-num">۱۴۰۵/۰۹/۱۰ ۲۳:۰۷</bdi>   ← آخرین بروزرسانی
<bdi class="ltr-num">۱۴۰۵/۱۰/۰۴ ۱۳:۴۸</bdi>   ← انقضا
no latin date ✅

=== telegram getMyCommands ===
{"ok":true,"result":[{"command":"start","description":"شروع ربات و منوی اصلی"},
{"command":"buy",...},{"command":"services",...},{"command":"dashboard",...},
{"command":"support",...},{"command":"help",...}]}

=== trial guard روی داده واقعی ===
falcon_380721617_trial     -> trial? True
falcon_1018883853_trial    -> trial? True
falcon_380721617_dfgdgfdg  -> trial? False   (سرویس پولی)
falcon_1018883853_gelare   -> trial? False   (سرویس پولی)
```

**بررسی دکمه‌ی «بروزرسانی و دریافت لینک جدید»:** همان منبعی که دکمه استفاده می‌کند روی سرور تست شد — `MarzbanAPI.get_user('falcon_380721617_dfgdgfdg')` مقدار زنده برگرداند (`status=active`, `used=8.28GB`, `expire=1798193938`, `link host=76.13.146.52`). چون هندلر در هر کلیک همین تابع را صدا می‌زند و لینک را از پاسخ تازه با `pick_direct_link` می‌سازد، لینک تحویلی همیشه آخرین مقدار سرور است؛ تست تغییر دامنه/SNI در شبیه‌ساز هم این را تأیید کرد.

## ۵) بازگشت به نسخه قبل

```bash
systemctl stop falcon-bot falcon-admin
tar -xzf /opt/falcon-admin-backups/pre_20261201_193309.tgz -C /opt/falcon-admin
tar -xzf /root/falcon-bot-backups/pre_20261201_193309.tgz -C /root/falcon-bot
systemctl start falcon-admin falcon-bot
```

برای بازگرداندن دیتابیس (فقط اگر لازم شد):

```bash
systemctl stop falcon-bot falcon-admin
cp /root/db-backups/bot_20261201_193309.db /root/data/bot.db
rm -f /root/data/bot.db-wal /root/data/bot.db-shm
systemctl start falcon-admin falcon-bot
```

## ۶) کارهایی که از سمت شما لازم است

1. در تلگرام یک‌بار `/start` بزنید؛ لیست کامندها با تایپ `/` باید دیده شود (سرور آن را ثبت کرده است).
2. روی یکی از سرویس‌های خودتان «🧭 راهنمای اتصال» را بزنید؛ باید مستقیم `https://ashkanmasoumian.com/s/...` باز شود.
3. سرویس تست رایگان را باز کنید؛ دکمه‌ی «حذف سرویس» نباید وجود داشته باشد.
4. در پنل → پلن‌ها، فیلتر «نوع = نامحدود» و «مدت = ۳ ماهه» را امتحان کنید.

## ۷) نکات

- سرویس `falcon_380721617_trial` در حال حاضر روی Marzban وجود ندارد (کاربر قبلاً حذفش کرده بود)؛ سفارش `#132` در دیتابیس نشان می‌دهد همان تست ۵۰۰ مگابایت (`plan_trial_500m`، `config_name=trial`) بوده است. از این پس حذف آن ممکن نیست.
- داده‌های تاریخی تست در دیتابیس با `kind='service'` ثبت شده‌اند؛ به همین دلیل تشخیص سرویس تست علاوه بر `kind='trial'`، `plan_name LIKE 'plan_trial%'` و `payment_method='trial'` را هم بررسی می‌کند.
- قیمت پلن‌های ۳/۶ ماهه و نامحدود همچنان انتخاب من است و از پنل قابل تغییر است.
