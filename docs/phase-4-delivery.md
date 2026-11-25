# فاز ۴ — صفحات اصلی CRM (داشبورد، درخواستها، شکایات، مشتریان)

## هدف
پیادهسازی رابط کاربری RTL و الهامگرفته از FinoTi برای چهار ماژول اصلی ارتباط با مشتری.

## صفحات

### داشبورد
[dashboard.tsx](../frontend/src/pages/dashboard.tsx) — شاخصهای زنده، نمودار روند، دونات وضعیت درخواستها، تراکم ساعتی تماسها، کارشناسان برتر، آخرین درخواستها، دسترسی سریع و وضعیت انطباق.

### درخواستها
[requests.tsx](../frontend/src/pages/requests.tsx) — لیست با فیلتر متن/وضعیت/نوع/SLA، جزئیات درخواست، رشته مکالمات، تاریخچه، تغییر وضعیت، پاسخ و لینک به مشتری ۳۶۰.

### شکایات
[complaints.tsx](../frontend/src/pages/complaints.tsx) — چرخه ثبت تا کسب رضایت، شدت، SLA، پیگیریها و ثبت نتیجه.

### مشتریان
[customers.tsx](../frontend/src/pages/customers.tsx) — لیست مشتریان، ایجاد مشتری و نمای ۳۶۰ با تبهای timeline / درخواستها / تماسها / نظرسنجیها.

## لینک مستقیم صفحات
- [داشبورد](http://127.0.0.1:5174/crm/dashboard)
- [درخواستها](http://127.0.0.1:5174/crm/requests)
- [شکایات](http://127.0.0.1:5174/crm/complaints)
- [مشتریان](http://127.0.0.1:5174/crm/customers)
- [جزئیات درخواست](http://127.0.0.1:5174/crm/requests/1)
- [جزئیات مشتری](http://127.0.0.1:5174/crm/customers/1)

## جزئیات فنی
- همگامسازی مسیر URL با وضعیت منو از طریق `CrmBridge` در [App.tsx](../frontend/src/App.tsx).
- تاریخها و اعداد با [jalali.ts](../frontend/src/lib/jalali.ts) و [labels.ts](../frontend/src/lib/labels.ts) به فارسی نمایش داده میشوند.
- تمامی جداول از `DataTable` مشترک در [ui.tsx](../frontend/src/components/ui.tsx) استفاده میکنند (مرتبسازی، صفحهبندی، expand و حالت خالی).
- ردیفها با `Fragment` معتبر HTML رندر میشوند تا خطای تودرتو در `tbody` رخ ندهد.

## نتایج بررسی توسعهدهنده
- ۴ صفحه اصلی با داده زنده API بارگذاری شدند.
- فیلتر جستجو در لیست درخواستها کار کرد.
- تغییر تم و پالپت فرمان (`Ctrl+K`) بدون خطا.
- دونات و نمودارها با ۴۸ پرونده و ۶۴ تماس پر شدند.
- خطای مربوط به `<div>` داخل `<tbody>` برطرف و Consol بدون خطا شد.

## مستندات تست
- ویدیو: [phase-4-frontend-core.webm](videos/phase-4-frontend-core.webm)
- اسکرین: [dashboard](screenshots/dashboard.png) · [requests](screenshots/requests.png) · [complaints](screenshots/complaints.png) · [customers](screenshots/customers.png)
- چکلیست دستی: [phase-4-manual-visual-test.md](phase-4-manual-visual-test.md)
