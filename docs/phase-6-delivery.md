# فاز ۶ — تست نهایی، رفع نقایص و بسته تحویل

## هدف
اعتبارسنجی انتها به انتها، رفع مشکلات یافتشده و آمادهسازی مدارک تحویل مطابق روال درخواستی.

## تستهای انجامشده

### ۱. باندل و تایپ
```bash
npm --prefix ".../finopal-crm/frontend" run build
```
نتیجه: `tsc --noEmit` موفق، Vite ۶ module را تبدیل کرد، باندل نهایی حدود ۴۶۸ KB JS و ۵۰ KB CSS (gzip: ۱۳۷ KB / ۹٫۷ KB).

### ۲. بکاند و API
- `migrate:fresh --seed` موفق.
- ۴۱ روت ثبتشده.
- ورود آزمایشی موفق و ۱۴ اندپوینت اصلی `200`.
- پاسخها دارای `meta.request_id` و `error: null`.

### ۳. مرورگر و رابط
- ۱۴ صفحه `/crm/*` بارگذاری و عنوان صفحه تأیید شد.
- Consol و PageError بدون خطا (پس از رفع favicon 404 و مشکل ساختار `tbody`).
- داده زنده در تمام جداول اصلی مشاهده شد.
- تم روشن/تیره، RTL/LTR، پالپت فرمان و منوی موبایل تست شد.
- Escape در modalها و بستن drawerها کار کرد.

### ۴. رفع نقایص یافتشده
| مشکل | رفع |
|---|---|
| `<div className="contents">` داخل `<tbody>` و خطای hydration | جایگزینی با `Fragment` در `DataTable` |
| favicon 404 در Consol | اضافهشدن inline SVG favicon در `index.html` |
| Import نشدن `Icon` در ۶ صفحه | اضافهشدن importها و موفقیت build |
| برچسبهای باقیمانده انگلیسی/ژاپنی | پاکسازی در `kpi`, `reports`, `ivr`, `mock` |
| تداخل پورت ۸۰۰۰ با پروژه دیگر | انتقال بکاند به پورت ۸۰۱۰ و بروزرسانی پروکسی Vite |

## بسته تحویل
- [شاخص مدارک](DELIVERY.md)
- ۶ گزارش تحویل فاز: [۱](phase-1-delivery.md) · [۲](phase-2-delivery.md) · [۳](phase-3-delivery.md) · [۴](phase-4-delivery.md) · [۵](phase-5-delivery.md) · [۶](phase-6-delivery.md)
- ۶ چکلیست تست ویژوال دستی: [۱](phase-1-manual-visual-test.md) · [۲](phase-2-manual-visual-test.md) · [۳](phase-3-manual-visual-test.md) · [۴](phase-4-manual-visual-test.md) · [۵](phase-5-manual-visual-test.md) · [۶](phase-6-manual-visual-test.md)
- ۶ ویدیو در [videos](videos)
- ۱۶ اسکرین در [screenshots](screenshots)

## ویدیو تست نهایی
[phase-6-acceptance.webm](videos/phase-6-acceptance.webm)

## محدودیتهای شناختهشده
- احراز هویت دو مرحلهای و ارسال پیامک در سمت بکاند بهعنوان فیلد/قابلیت پیکربندی پیادهمشدهاند و اتصال به سرویس خارجی SMS/OTP outside of scope است.
- ضبط صوت واقعی تماس نیاز به سانتریک PBX/CLI دارد؛ در سامانه فقط لاگ تماس، مسیر IVR و لینک فایل ضبطشده مدلشدهاند.
- سیاست نگهداری بهصورت سیاست ثبتشده و قابل مشاهده است؛ حذف خودکار رکوردها نیاز به Cronjob در محیط تولید دارد.

## نتیجه
سامانه برای بررسیهای اولیه مجوز پرداخت یاری / شاپرک از نظر ماژولهای CRM و مرکز تماس آماده است. تمامی بندهای عدم انطباق مرتبط در [نقشه انطباق](http://127.0.0.1:5174/crm/compliance) پیادهمشده علامت خوردهاند.
