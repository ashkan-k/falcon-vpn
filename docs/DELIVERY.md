# تحویل نهایی — سامانه CRM / مرکز تماس فینوپال

**تاریخ تحویل:** ۱۴۰۵/۰۹/۰۲  
**محدوده:** پیادهسازی صفر تا صد پنل CRM و مرکز تماس فینوپال با بکاند Laravel 12 و فرانت React 19، مطابق الزامات مرتبط با CRM/Call Center مستند شاپرک (`مرکز تماس.pdf`).

---

## ۱. لینکهای مستقیم سامانه

| صفحه | لینک |
|---|---|
| ورود | http://127.0.0.1:5174/crm/login |
| نمای کلی | http://127.0.0.1:5174/crm/dashboard |
| درخواستها | http://127.0.0.1:5174/crm/requests |
| شکایات | http://127.0.0.1:5174/crm/complaints |
| مشتریان | http://127.0.0.1:5174/crm/customers |
| تماسها | http://127.0.0.1:5174/crm/calls |
| تلفن گویا | http://127.0.0.1:5174/crm/ivr |
| نظرسنجی و رضایت | http://127.0.0.1:5174/crm/surveys |
| گزارشها | http://127.0.0.1:5174/crm/reports |
| شاخصهای عملیاتی | http://127.0.0.1:5174/crm/kpi |
| کاربران و دسترسیها | http://127.0.0.1:5174/crm/users |
| لاگ ممیزی | http://127.0.0.1:5174/crm/audit |
| نگهداری سوابق | http://127.0.0.1:5174/crm/retention |
| تنظیمات | http://127.0.0.1:5174/crm/settings |
| پایگاه دانش و کانال‌ها | http://127.0.0.1:5174/crm/knowledge |
| منابع انسانی و شیفت‌ها | http://127.0.0.1:5174/crm/workforce |
| برون‌سپاری و نظارت | http://127.0.0.1:5174/crm/outsourcing |
| نقشه انطباق | http://127.0.0.1:5174/crm/compliance |

**حساب آزمایشی:** `m.jafari@finopal.ir` / `secret123`

---

## ۲. فازها و مدارک تحویلی

| فاز | گزارش تحویل | تست ویژوال دستی | ویدیو تست |
|---|---|---|---|
| ۱ — اسکفولد و پوسته | [delivery](phase-1-delivery.md) | [manual](phase-1-manual-visual-test.md) | [webm](videos/phase-1-scaffold-auth.webm) |
| ۲ — دامنه و دادهها | [delivery](phase-2-delivery.md) | [manual](phase-2-manual-visual-test.md) | [webm](videos/phase-2-domain-data.webm) |
| ۳ — API و RBAC | [delivery](phase-3-delivery.md) | [manual](phase-3-manual-visual-test.md) | [webm](videos/phase-3-api-rbac.webm) |
| ۴ — فرانت اصلی | [delivery](phase-4-delivery.md) | [manual](phase-4-manual-visual-test.md) | [webm](videos/phase-4-frontend-core.webm) |
| ۵ — مرکز تماس و انطباق | [delivery](phase-5-delivery.md) | [manual](phase-5-manual-visual-test.md) | [webm](videos/phase-5-callcenter-admin.webm) |
| ۶ — تست نهایی | [delivery](phase-6-delivery.md) | [manual](phase-6-manual-visual-test.md) | [webm](videos/phase-6-acceptance.webm) |

### تسک‌های اصلاحی (۱۴۰۵/۰۹/۰۲)

| تسک | گزارش تحویل | تست ویژوال دستی | ویدیو تست |
|---|---|---|---|
| ۱ — پایدارسازی و رفع خطای ۵۰۰ | [delivery](task-1-delivery.md) | [manual](task-1-manual-visual-test.md) | [webm](videos/task-1-stability-and-500-fix.webm) |
| ۲ — پوشش ۳۰ بند PDF | [delivery](task-2-delivery.md) | [manual](task-2-manual-visual-test.md) | [webm](videos/task-2-pdf-30-clause-coverage.webm) |
| ۳ — پذیرش نهایی | [delivery](task-3-delivery.md) | [manual](task-3-manual-visual-test.md) | [webm](videos/task-3-final-acceptance.webm) |
| کنترل دسترسی نقش‌ها | [تسک ۲ §۷](task-2-delivery.md) | [سناریو ۱۷](task-2-manual-visual-test.md) | [webm](videos/task-3b-rbac-guard.webm) |

### دور دوم اصلاحی (۱۴۰۵/۰۹/۰۴) — یکپارچگی CRUD، فارسی‌سازی و تاریخ شمسی

| تسک | گزارش تحویل | تست ویژوال دستی | ویدیو تست |
|---|---|---|---|
| ۴ — یکپارچگی CRUD و رفع باگ «ثبت تماس» | [delivery](task-4-delivery.md) | [manual](task-4-manual-visual-test.md) | [webm](videos/task-4-crud-integrity.webm) |
| ۵ — معادل فارسی همهٔ مقادیر | [delivery](task-5-delivery.md) | [manual](task-5-manual-visual-test.md) | [webm](videos/task-5-persian-labels.webm) |
| ۶ — تاریخ شمسی و چیدمان چپ‌به‌راست | [delivery](task-6-delivery.md) | [manual](task-6-manual-visual-test.md) | [webm](videos/task-6-jalali-dates.webm) |

**خلاصهٔ نتایج دور دوم:**

| سنجه | نتیجه |
|---|---|
| تست CRUD از طریق API | ۴۰ از ۴۰ موفق |
| تست CRUD از طریق رابط کاربری | ۱۶ از ۱۶ موفق |
| خطای HTTP/جاوااسکریپت در تست‌ها | صفر |
| واژهٔ انگلیسی شمارشی در صفحات | صفر |
| تاریخ میلادی در صفحات | صفر |
| صفحه‌های اسکن‌شده | ۱۷ صفحه + همهٔ تب‌ها |

---

## ۳. تصاویر اسکرین

تمامی صفحات در حالت بارگذاریشده و دسکتاپ ۱۴۴۰×۹۰۰ ثبت شدند:

[dashboard](screenshots/dashboard.png) ·
[requests](screenshots/requests.png) ·
[complaints](screenshots/complaints.png) ·
[customers](screenshots/customers.png) ·
[calls](screenshots/calls.png) ·
[ivr](screenshots/ivr.png) ·
[surveys](screenshots/surveys.png) ·
[reports](screenshots/reports.png) ·
[kpi](screenshots/kpi.png) ·
[users](screenshots/users.png) ·
[audit](screenshots/audit.png) ·
[retention](screenshots/retention.png) ·
[settings](screenshots/settings.png) ·
[compliance](screenshots/compliance.png) ·
[mobile dashboard](screenshots/mobile-dashboard.png) ·
[mobile requests](screenshots/mobile-requests.png)

---

## ۴. خلاصه نتایج بررسی فنی

- ساخت فرانت:`npm run build` موفق — `tsc --noEmit` بدون خطا، Vite ۶ module را تبدیل و باندل نهایی را تولید کرد.
- بکاند: migrates و seeders موفق؛ ۴۱ روت API ثبت شد.
- تست API: ورود موفق و ۱۴ اندپوینت اصلی `/api/v1/*` با وضعیت `200` پاسخ دادند.
- تست مرورگر: ۱۷ صفحه + ۳ صفحهٔ جزئیات بدون خطای Console یا PageError بارگذاری شدند.
- داده زنده: جداول درخواستها، شکایات، مشتریان، تماسها، نظرسنجیها، کاربران، لاگ ممیزی، سیاستها و نقشه انطباق با دادهٔ seed شده پر شدند.
- RTL: مسیر پیشفرض راستبهچپ است؛ تغییر چیدمان به LTR و بازگشت مجدد تست شد.
- موبایل: منوی کشویی و چیدمان تکستونی در عرض ۳۹۰ پیکسل بررسی شد.
- انطباق: ۳۰ بند مستند مرکز تماس شاپرک با شماره‌گذاری اصلی (۲۷ پیاده‌شده + ۳ نیازمند تکمیل) در [نقشه انطباق](http://127.0.0.1:5174/crm/compliance) ثبت و پیادهمشده علامت خوردهاند.

---

## ۵. نحوه اجرا

```bash
# بکاند — پورت 8010
php backend/artisan serve --host=127.0.0.1 --port=8010

# فرانت — پورت 5174
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5174
```

پروکسی Vite مسیرهای `/api` و `/storage` را به پورت `8010` هدایت میکند.

---

## ۶. یادداشت مهم درباره تست دستی

فایلهای `phase-*-manual-visual-test.md` عمداً دارای ستون «نتیجه تست توسط شما» و «تاریخ/امضا» خالی هستند تا پس از بررسی چشمی توسط خودتان تکمیل شوند. بخش «پیشبررسی توسعهدهنده» نتایج خودکار من را ثبت میکند.

---

## ۷. دور چهارم — رفع باگ‌ها، خروجی‌ها، ماتریس دسترسی، اتصال نواتل و ممیزی شاپرک (۱۴۰۵/۰۹/۰۴)

| تسک | موضوع | سند تحویل | تست دستی | ویدیو |
|-----|-------|-----------|----------|-------|
| ۷ | باگ مدال، منوهای عملیات ردیف، خروجی اکسل/PDF، شدت شکایت، تاریخ شمسی، حذف بخش‌های اضافی | [task-7-delivery.md](task-7-delivery.md) | [task-7-manual-visual-test.md](task-7-manual-visual-test.md) | [task-7-ui-fixes.webm](videos/task-7-ui-fixes.webm) |
| ۸ | ماتریس دسترسی کاربران (ویرایش‌پذیر و ماندگار) و ویرایش کاربر | [task-8-delivery.md](task-8-delivery.md) | [task-8-manual-visual-test.md](task-8-manual-visual-test.md) | [task-8-access-matrix.webm](videos/task-8-access-matrix.webm) |
| ۹ | اتصال کامل به مرکز تماس نواتل + راهنمای تست واقعی | [task-9-delivery.md](task-9-delivery.md) | [task-9-manual-visual-test.md](task-9-manual-visual-test.md) | [task-9-novatel.webm](videos/task-9-novatel.webm) |
| ۱۰ | ممیزی بندبه‌بند ۳۰ بند شاپرک | [task-10-delivery.md](task-10-delivery.md) | [task-10-manual-visual-test.md](task-10-manual-visual-test.md) | [task-10-shaparak-audit.webm](videos/task-10-shaparak-audit.webm) |

### خلاصهٔ نتایج سنجش

| سنجه | نتیجه |
|------|-------|
| پیمایش همهٔ صفحات و اکشن‌ها (ui-sweep.mjs) | ۳۳/۳۳ |
| CRUD رابط کاربری (crud-probe.mjs) | ۱۶/۱۶ |
| API (api-crud2.mjs) | ۴۰/۴۰ |
| خروجی اکسل/PDF/CSV (export-test.mjs) | ۴۲/۴۲ |
| اتصال نواتل (novatel-test.mjs) | ۱۱/۱۱ |
| گردش مدرک شاهد (evidence-test.mjs) | بارگذاری ۲۰۱، تغییر وضعیت به «پیاده‌شده»، دانلود ۲۰۰، حذف ۲۰۰ |
| شاهد دادهٔ ۳۰ بند (clause-audit.mjs) | ۳۰/۳۰ |
| نشت واژهٔ لاتین (latin-scan.mjs) | ۱۶/۱۶ صفحه پاک |
| تاریخ میلادی (date-scan.mjs) | ۱۶/۱۶ صفحه پاک |

### سه باگ ریشه‌ای که این دور بسته شد

۱. **مدال بیرون از دید:** مدال/کشو داخل DOM صفحه رندر می‌شد و والدهای دارای transform/overflow آن را جابه‌جا می‌کردند → رندر با createPortal روی body + لایهٔ ثابت با اسکرول مستقل.
۲. **همهٔ منوهای عملیات ردیف بی‌اثر بودند:** هوک useOutside منوی پورتال‌شده را «بیرون» می‌دید و پیش از رویداد click آن را حذف می‌کرد → حذف آن هوک از منو و اتکا به شنوندهٔ صریح ریشه + منو.
۳. **ستون شدت «—»:** نگاشت‌های قبلی مقادیر medium/critical را نداشتند → نگاشت اختصاصی SEVERITY_LABELS (کم/متوسط/بالا/بحرانی).

### وضعیت انطباق شاپرک

- ۳۰ بند مستند، هر بند با صفحه و مسیر کد و شاهد داده: **۳۰/۳۰**
- پیاده‌شده: **۲۸** (بند ۵-۱-۲ با پیکربندی نواتل خودکار «پیاده‌شده» می‌شود)
- نیازمند سند: **۲** (۵-۱-۹ گزارش تست نفوذ/مانور تداوم خدمت، ۷-۳ نسخهٔ امضاشدهٔ NDA/SLA)؛ جای بارگذاری در همان صفحه آماده است و با بارگذاری، وضعیت خودکار تغییر می‌کند.

### اتصال نواتل

- ۱۷ سرویس از دو مستند CCaaS و CRM پیاده‌سازی شد؛ وب‌هوک سه‌رویدادی با هدر ApiKey؛ ضبط مکالمه با نگهداری یک‌ساله؛ تماس کلیکی؛ همگام‌سازی CDR؛ ارسال مشتری/شرکت/لید/تیکت به CRM نواتل.
- حالت آزمایشی (Sandbox) برای اجرای کامل جریان کار بدون توکن واقعی؛ با واردکردن توکن، مستأجر و شمارهٔ ادمین، همان کد به سرویس واقعی سوئیچ می‌شود.
- راهنمای گام‌به‌گام تست واقعی در [task-9-delivery.md](task-9-delivery.md) بخش ۵.
