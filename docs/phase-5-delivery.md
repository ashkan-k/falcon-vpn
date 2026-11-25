# فاز ۵ — مرکز تماس، گزارشها، مدیریت و انطباق

## هدف
تکمیل ماژولهای تخصصی مرکز تماس و بخش حاکمیت/انطباق موردنیاز پذیرش شاپرک.

## ماژولهای تحویلشده

| ماژول | فایل | لینک |
|---|---|---|
| تماسها | [calls.tsx](../frontend/src/pages/calls.tsx) | http://127.0.0.1:5174/crm/calls |
| تلفن گویا | [ivr.tsx](../frontend/src/pages/ivr.tsx) | http://127.0.0.1:5174/crm/ivr |
| نظرسنجی و رضایت | [surveys.tsx](../frontend/src/pages/surveys.tsx) | http://127.0.0.1:5174/crm/surveys |
| گزارشها | [reports.tsx](../frontend/src/pages/reports.tsx) | http://127.0.0.1:5174/crm/reports |
| شاخصهای عملیاتی | [kpi.tsx](../frontend/src/pages/kpi.tsx) | http://127.0.0.1:5174/crm/kpi |
| کاربران و RBAC | [users.tsx](../frontend/src/pages/users.tsx) | http://127.0.0.1:5174/crm/users |
| لاگ ممیزی | [audit.tsx](../frontend/src/pages/audit.tsx) | http://127.0.0.1:5174/crm/audit |
| نگهداری سوابق | [retention.tsx](../frontend/src/pages/retention.tsx) | http://127.0.0.1:5174/crm/retention |
| تنظیمات | [settings.tsx](../frontend/src/pages/settings.tsx) | http://127.0.0.1:5174/crm/settings |
| نقشه انطباق | [compliance.tsx](../frontend/src/pages/compliance.tsx) | http://127.0.0.1:5174/crm/compliance |

## قابلیتها
- **تماسها:** لاگ ورودی/خروجی، وضعیت تماس، مسیر IVR، زمان انتظار و پاسخ، وصل شدن به پرونده درخواست، امتیاز CSAT.
- **IVR:** منوی ۷ گزینهای، کلید ۳ اختصاصی ثبت شکایت، آمار hits و میانگین زمان پردازش، فعال/غیرفعالسازی گزینهها.
- **نظرسنجی:** توزیع امتیاز ۱ تا ۵، میانگین بر حسب اپراتور، پیگیری نارضایتیها.
- **گزارشها:** تفکیک سال/ماه/هفته/روز/ساعت، فیلتر نوع، نمودارها، جدول تفصیلی و خروجی CSV.
- **KPI:** ۱۰ شاخص عملیاتی با هدف و روند، جدول شاخصها بر حسب نوع درخواست، اقدامات اصلاحی.
- **مدیریت:** ایجاد/ویرایش کاربر، تغییر نقش و وضعیت، ماتریس دسترسی ۱۴ ماژول، فیلتر و خروجی لاگ ممیزی.
- **نگهداری سوابق:** ۶ سیاست نگهداری با بند شاپرک، تعداد رکوردها و جزئیات سیاست.
- **تنظیمات:** ویرایش مهلت SLA، IVR، نظرسنجی و ایمیل ارجاع، همراه با پانل وضعیت انطباق پیکربندی.
- **نقشه انطباق:** ۱۶ بند مرتبط، فیلتر گروهی، جستجو، پیوند مستقیم به ماژول مربوطه و نمایش شاهد پیادهسازی.

## پوشش بندهای شاپرک
`۱-۵-۱-۴`، `۱-۵-۱-۵`، `۱-۵-۱-۶`، `۱-۵-۱-۷`، `۱-۵-۱-۸`، `۵-۲-۳`، `۵-۳-۱`، `۵-۳-۲`، `۵-۳-۳`، `۶-۱`، `۶-۲`، `۶-۳`، `۶-۴`، `۶-۵`، `۶-۷`، `۷-۴`.

## نتایج بررسی توسعهدهنده
- ۱۰ صفحه جدید با داده زنده API بارگذاری شدند.
- جدول تماسها ۱۰ ردیف، نظرسنجیها ۱۰ ردیف،کاربران ۸ ردیف، لاگ ممیزی ۱۰ ردیف، سیاستها ۶ ردیف و انطباق ۱۰ ردیف نمایش داد.
- ماتریس دسترسی، modal جزئیات انطباق و تنظیمات انطباقی ۵/۵ تأیید شدند.
- خطاهای برچسب باقیمانده (`پاسخ_data`، `دانلودreport`) پاکسازی شدند.

## مستندات تست
- ویدیو: [phase-5-callcenter-admin.webm](videos/phase-5-callcenter-admin.webm)
- اسکرین: [calls](screenshots/calls.png) · [ivr](screenshots/ivr.png) · [surveys](screenshots/surveys.png) · [reports](screenshots/reports.png) · [kpi](screenshots/kpi.png) · [compliance](screenshots/compliance.png)
- چکلیست دستی: [phase-5-manual-visual-test.md](phase-5-manual-visual-test.md)
