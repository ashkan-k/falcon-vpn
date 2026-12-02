# گزارش تحویل — اصلاحات Falcon VPN (۶ تسک)

**تاریخ:** ۱۰ آذر ۱۴۰۵
**وضعیت کلی:** همه ۶ تسک پیاده‌سازی و با ویدیوی اسکرین‌رکورد تست شده‌اند ✅

هر تسک دو فایل دارد: **گزارش تحویل** (چه ساخته شد، چطور تست شد، لینک مستقیم صفحات) و **تست ویژوال دستی** (چک‌لیست قدم‌به‌قدم برای اینکه خودتان همان سناریو را اجرا کنید). ویدیوها در پوشه [`docs/videos`](../videos) هستند.

## به‌روزرسانی راند دوم (۱۰ آذر ۱۴۰۵)

اصلاحات درخواستی دور دوم (دکمه راهنمای URL، تاریخ‌های شمسی/LTR صفحه راهنما، تایید عملکرد دکمه بروزرسانی لینک، تجربه بهتر غیرفعال‌سازی، قفل حذف سرویس تست، کامندهای ربات و اصلاحات پنل) در سند جداگانه آمده است:

➡️ **[تغییرات راند دوم](round-2-changes.md)**

ویدیوهای به‌روزشده: [task-05-service-detail.webm](../videos/task-05-service-detail.webm) · [task-06-guide-page.webm](../videos/task-06-guide-page.webm)

## به‌روزرسانی راند سوم (۱۱ آذر ۱۴۰۵)

ده اصلاح ربات (رسید ادمین، دکمه افزایش موجودی در کیف پول، پیام موفقیت جدا، پیام جداگانه حجم/روز، چند QR برای چند کانفیگ، امنیت نام کانفیگ، برچسب QR، چیدمان تراکنش‌ها، RTL و دکمه VPN صفحه راهنما) و تغییرات پنل برای نوع/فیلتر پلن در سند جداگانه آمده است:

➡️ **[گزارش تحویل راند سوم](round-3-delivery.md)** · **[تست ویژوال دستی راند سوم](round-3-manual-visual-test.md)**

ویدیوها: [تسک ۱](../videos/task-01-admin-review.webm) · [تسک ۲](../videos/task-02-wallet-topup-button.webm) · [تسک ۳](../videos/task-03-toggle-success-message.webm) · [تسک ۴](../videos/task-04-volume-days-separate.webm) · [تسک ۵](../videos/task-05-multi-config-qr.webm) · [تسک ۶](../videos/task-06-config-name-security.webm) · [تسک ۷](../videos/task-07-qr-label.webm) · [تسک ۸](../videos/task-08-transactions-ui.webm) · [تسک ۹](../videos/task-09-rtl-alignment.webm) · [تسک ۱۰](../videos/task-10-vpn-deeplink.webm)

## فهرست تسک‌ها

| # | تسک | ویدیو | گزارش تحویل | تست ویژوال دستی |
|---|---|---|---|---|
| ۱ | تست رایگان: لوکیشن + یک‌بار + هدیه ۵ گیگ با دعوت | [task-01-trial.webm](../videos/task-01-trial.webm) | [task-01-trial-delivery.md](task-01-trial-delivery.md) | [task-01-trial-manual-visual-test.md](task-01-trial-manual-visual-test.md) |
| ۲ | داشبورد من: پروفایل متنی + افزایش موجودی + تراکنش‌ها | [task-02-dashboard.webm](../videos/task-02-dashboard.webm) | [task-02-dashboard-delivery.md](task-02-dashboard-delivery.md) | [task-02-dashboard-manual-visual-test.md](task-02-dashboard-manual-visual-test.md) |
| ۳ | خرید سرویس: حجمی / نامحدود + تعداد + نام کانفیگ + پرداخت | [task-03-buy.webm](../videos/task-03-buy.webm) | [task-03-buy-service-delivery.md](task-03-buy-service-delivery.md) | [task-03-buy-manual-visual-test.md](task-03-buy-manual-visual-test.md) |
| ۴ | حذف تیکت + دکمه شیشه‌ای «سرویس های من» در صفحه اصلی | [task-04-menu-support.webm](../videos/task-04-menu-support.webm) | [task-04-menu-support-delivery.md](task-04-menu-support-delivery.md) | [task-04-menu-support-manual-visual-test.md](task-04-menu-support-manual-visual-test.md) |
| ۵ | صفحه جزئیات سرویس (حجم، روز، کانفیگ، رفرش، غیرفعال، تمدید، حذف) | [task-05-service-detail.webm](../videos/task-05-service-detail.webm) | [task-05-service-detail-delivery.md](task-05-service-detail-delivery.md) | [task-05-service-detail-manual-visual-test.md](task-05-service-detail-manual-visual-test.md) |
| ۶ | صفحه وب راهنمای اتصال با اطلاعات زنده + QR + ۵ سیستم‌عامل | [task-06-guide-page.webm](../videos/task-06-guide-page.webm) | [task-06-guide-page-delivery.md](task-06-guide-page-delivery.md) | [task-06-guide-page-manual-visual-test.md](task-06-guide-page-manual-visual-test.md) |

## ۱) تست رایگان
پیام فعال‌سازی حالا `📍 لوکیشن` سرور را دارد. تست فقط یک‌بار است؛ بار دوم پیام دعوت + لینک اختصاصی می‌آید و به‌ازای هر کاربر **تازه** یک تست هدیه **۵ گیگ / ۳ روز** داده می‌شود. جزئیات: [task-01-trial-delivery.md](task-01-trial-delivery.md)

## ۲) داشبورد من
پروفایل به‌صورت متن (نام تلگرامی، آیدی عددی، آیدی انگلیسی، تعداد سرویس‌ها، موجودی) + دو دکمه شیشه‌ای «افزایش موجودی» و «تراکنش های من». افزایش موجودی از پنل تایید و کیف پول شارژ می‌شود و تراکنش با تاریخ شمسی ثبت می‌گردد. جزئیات: [task-02-dashboard-delivery.md](task-02-dashboard-delivery.md)

## ۳) خرید سرویس
«خرید اشتراک» → «خرید سرویس» با دو شاخه 🟠 حجمی (۱/۳/۶ ماه، همان ماتریس درخواستی) و 🔵 نامحدود (۱/۲/۳ ماه). بعد از انتخاب: اطلاعات خرید → «چه تعداد میخواهید؟» → نام کانفیگ (با دکمه نام تصادفی) → پرداخت (کارت به کارت / درگاه / کیف پول). جزئیات و جدول قیمت: [task-03-buy-service-delivery.md](task-03-buy-service-delivery.md)

## ۴) حذف تیکت + سرویس های من
بخش تیکت از ربات حذف شد و «📞 پشتیبانی» ماند. در صفحه اصلی دکمه شیشه‌ای `🔗 سرویس های من` (کنار `🛒 خرید سرویس`) اضافه شد. جزئیات: [task-04-menu-support-delivery.md](task-04-menu-support-delivery.md)

## ۵) صفحه جزئیات سرویس
اطلاعات حجمی، روزهای باقی‌مانده، راهنمای اتصال، دریافت کانفیگ/QR، بروزرسانی لینک، غیرفعال/فعال موقت، تمدید و حذف کامل. جزئیات: [task-05-service-detail-delivery.md](task-05-service-detail-delivery.md)

## ۶) صفحه راهنمای اتصال
صفحه وب مستقل `/s/<token>/` با اطلاعات زنده سرویس، QR، لینک قابل کپی و راهنمای گام‌به‌گام برای اندروید/آیفون/ویندوز/مک/لینوکس. جزئیات: [task-06-guide-page-delivery.md](task-06-guide-page-delivery.md)

---

## نکات مهم

### الف) اگر فکر می‌کنید بخشی از قبل بود
هر فایل تحویل بخش «۶) اگر فکر می‌کنید از قبل بود» دارد: می‌گوید نسخه قبلی چه بود و الان از کجا پیدایش کنید. خلاصه:
- سرویس ها: `🔗 سرویس های من` (دکمه شیشه‌ای صفحه اصلی یا منوی پایین)
- خرید: منوی پایین → `🛒 خرید سرویس`
- کیف پول: `📊 داشبورد من` → «افزایش موجودی» / «تراکنش های من»
- تست رایگان: `🎁 تست رایگان ۵۰۰ مگ`
- پلن‌ها و قیمت‌ها: <http://127.0.0.1:8010/falcon/plans/>

### ب) قیمت‌های انتخابی من (قابل ویرایش)
قیمت‌های ۳ ماهه، ۶ ماهه و نامحدود را **شما نداده بودید**؛ من انتخاب کردم. قیمت‌های ۱ ماهه از پلن‌های موجود پروژه گرفته شده‌اند.
همه از پنل → [پلن‌ها](http://127.0.0.1:8010/falcon/plans/) قابل تغییرند.

### ج) تصاویر ضمیمه ۱ تا ۳
این سه تصویر به دستم نرسید (پوشه `attachments` خالی بود)، بنابراین ظاهر دکمه‌ها و صفحه راهنما را بر اساس توضیح متن شما طراحی کردم:
- دکمه شیشه‌ای «سرویس های من» کنار «خرید سرویس» بالا صفحه
- صفحه راهنما: RTL دارک، پیل وضعیت + کارت حجم + کارت روز + QR + تب سیستم‌عامل‌ها
اگر تصاویر را بفرستید، چیدمان را دقیقاً مطابق آن‌ها تنظیم می‌کنم.

### د) محیط تست
سه سرویس باید بالا باشند:

| سرویس | آدرس | توضیح |
|---|---|---|
| شبیه‌ساز تلگرام | <http://127.0.0.1:8765/> | ربات واقعی (همان هندلرها + دیتابیس) |
| پنل | <http://127.0.0.1:8010/falcon/login/> | `admin` / `Falcon@2026` |
| Marzban قلابی | <http://127.0.0.1:8099/api/users> | برای ساخت/حذف کانفیگ |

سناریوهای خودکار: `?flow=trial` · `?flow=dashboard` · `?flow=buy` · `?flow=menu` · `?flow=services` · `?flow=guide`

> **نکته:** پنل تست `BOT_TOKEN` ندارد، بنابراین هنگام تایید سفارش، پیام تلگرام ارسال نمی‌شود؛ ولی کیف پول/سرویس‌ها در دیتابیس ثبت می‌شوند و در داشبورد ربات دیده می‌شوند. برای ارسال واقعی، `BOT_TOKEN` را در `.env` پنل بگذارید.

### ه) راه‌اندازی مجدد
```powershell
python scripts\sim\fake_marzban.py 8099
python scripts\sim\server.py --port 8765
python scripts\run_panel_sim.py runserver 127.0.0.1:8010 --noreload
```

### و) استقرار روی سرور
همه این تغییرات روی سرور اصلی مستقر شده‌اند: [گزارش استقرار](deploy-report.md) — نسخه بکاپ `20261201_180919`، مسیر پنل `/opt/falcon-admin`، ربات `/root/falcon-bot`، دیتابیس `/root/data/bot.db`، مسیر جدید `/s/` در Apache و دستور بازگشت به نسخه قبل.

استقرار راند دوم (اصلاحات بالا) هم انجام شد: [گزارش استقرار راند دوم](deploy-report-round2.md) — نسخه `20261201_193309` و تأیید `getMyCommands` و صفحه راهنما روی سرور.

