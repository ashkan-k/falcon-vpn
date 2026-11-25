# گزارش تحویل — تسک ۶: تاریخ شمسی و چیدمان چپ‌به‌راست (تاریخ، بعد ساعت)

## درخواست شما
«تاریخ‌ها را در همهٔ صفحات و همه‌جا شمسی و چپ‌به‌راست کن (اول تاریخ و بعد ساعت)».

## آنچه انجام شد

### ۱) یک لایهٔ نمایش واحد برای تاریخ
فایل [jalali.ts](<frontend/src/lib/jalali.ts>) بازنویسی شد و همهٔ صفحه‌ها از همان استفاده می‌کنند:

| تابع | خروجی | کاربرد |
|------|-------|--------|
| `formatJalaliDate` | `۱۴۰۵/۰۹/۰۲` | ستون‌های تاریخ |
| `formatJalaliLong` | `۰۲ آذر ۱۴۰۵` | سرصفحه/کارت‌ها |
| `formatJalaliTime` | `۱۵:۳۵` | فقط ساعت |
| `formatJalaliDateTime` | `۱۴۰۵/۰۹/۰۲ ۱۵:۳۵` | ستون‌های «زمان تماس/ثبت» |
| `formatJalaliDateTimeLong` | `۰۲ آذر ۱۴۰۵، ۱۵:۳۵` | متن‌های توضیحی |

قاعده: **اول تاریخ، بعد ساعت** و رقم‌ها فارسی.

### ۲) چپ‌به‌راست‌سازی در متن راست‌به‌چپ
کلاس `.num-ltr` در [index.css](<frontend/src/index.css>) اضافه شد:
`direction: ltr; unicode-bidi: isolate; display: inline-block`

این کلاس روی همهٔ نقاط نمایش تاریخ اعمال شد تا ترتیب «تاریخ  سپس ساعت» در متن فارسی به‌هم نریزد (بدون این کار، مرورگر قطعه‌های عددی را جابه‌جا نمایش می‌دهد).

### ۳) پوشش صفحات
| صفحه | چه چیزی اصلاح شد |
|------|-------------------|
| [تماس‌ها](http://127.0.0.1:5174/crm/calls) | ستون «زمان تماس» با تاریخ+ساعت شمسی و LTR |
| [درخواست‌ها](http://127.0.0.1:5174/crm/requests) | زمان ثبت، اولین پاسخ، زمان حل، مهلت SLA، زمان تماس مرتبط |
| [شکایات](http://127.0.0.1:5174/crm/complaints) | تاریخ ثبت شکایت و مهلت SLA |
| [مشتریان](http://127.0.0.1:5174/crm/customers) | ستون تاریخ درخواست/تماس/نظرسنجی و «تاریخ ثبت» در پرونده |
| [لاگ ممیزی](http://127.0.0.1:5174/crm/audit) | ستون زمان |
| [کاربران](http://127.0.0.1:5174/crm/users) | آخرین ورود |
| [تلفن گویا](http://127.0.0.1:5174/crm/ivr) | آخرین بروزرسانی |
| [منابع انسانی](http://127.0.0.1:5174/crm/workforce) | آخرین بروزرسانی شغل، تاریخ برگزاری دوره، بازبینی بعدی |
| [برون‌سپاری](http://127.0.0.1:5174/crm/outsourcing) | آخرین نظارت، نظارت بعدی، تاریخ خودارزیابی |
| [پایگاه دانش](http://127.0.0.1:5174/crm/knowledge) | مهلت اقدامات اصلاحی |
| [انطباق](http://127.0.0.1:5174/crm/compliance) | تاریخ اعتبار سند شاهد |

پیش از این، چند صفحه تاریخ میلادی خام نمایش می‌دادند (مثلاً `2026-07-15` در برون‌سپاری و `2026-12-01` در منابع انسانی).

### ۴) تاریخ شمسی در خروجی‌ها و سمت سرور
- کلاس [Jalali.php](<backend/app/Support/Jalali.php>) برای تبدیل تاریخ در PHP اضافه شد (با ارقام فارسی).
- خروجی CSV گزارش‌ها: ستون «تاریخ ایجاد» شمسی و به ترتیب تاریخ-ساعت؛ نام فایل هم با تاریخ شمسی.
- **اعتبارسنجی تبدیل**: `2026-11-23 → ۱۴۰۵/۰۹/۰۲` و `2026-03-21 → ۱۴۰۵/۰۱/۰۱` (آغاز سال) درست است.

## نتیجهٔ اسکن خودکار
همهٔ ۱۷ صفحه برای الگوی تاریخ میلادی (`YYYY-MM-DD` و سال‌های ۲۰۲۶/۲۰۲۷) اسکن شد:

```
OK  dashboard, requests, complaints, customers, calls, surveys, knowledge,
    workforce, ivr, reports, kpi, audit, users, settings, retention, compliance
OK  outsourcing   ← پس از اصلاح (قبلاً 2026-07-15 و 2027-01-15 داشت)
```

هیچ تاریخ میلادی در رابط کاربری باقی نمانده است.

## ویدیوی تست

[task-6-jalali-dates.webm](<docs/videos/task-6-jalali-dates.webm>) — مرور تاریخ‌ها در نمای کلی، درخواست‌ها، تماس‌ها، مشتریان، شکایات، لاگ ممیزی، منابع انسانی و برون‌سپاری + ثبت یک تماس و دیدن تاریخ شمسی ردیف تازه، ۳٫۴ مگابایت.

## فایل‌های تغییر‌یافته
[jalali.ts](<frontend/src/lib/jalali.ts>) · [index.css](<frontend/src/index.css>) · [Jalali.php](<backend/app/Support/Jalali.php>) · [ReportController.php](<backend/app/Http/Controllers/Api/Crm/ReportController.php>) · صفحات: [calls](<frontend/src/pages/calls.tsx>)، [requests](<frontend/src/pages/requests.tsx>)، [complaints](<frontend/src/pages/complaints.tsx>)، [customers](<frontend/src/pages/customers.tsx>)، [audit](<frontend/src/pages/audit.tsx>)، [users](<frontend/src/pages/users.tsx>)، [ivr](<frontend/src/pages/ivr.tsx>)، [workforce](<frontend/src/pages/workforce.tsx>)، [outsourcing](<frontend/src/pages/outsourcing.tsx>)، [knowledge](<frontend/src/pages/knowledge.tsx>)، [compliance](<frontend/src/pages/compliance.tsx>)

## وضعیت
- تبدیل شمسی: تکمیل‌شده (نمایش + خروجی CSV)
- چیدمان LTR تاریخ-ساعت: تکمیل‌شده
- اسکن تاریخ میلادی: صفر مورد باقی‌مانده
- ویدیو: تکمیل‌شده
