# تسک ۲ — نمایش کامل تصاویر رسید در صفحهٔ رسیدها

**وضعیت:** انجام شد و روی سرور فعال است ✅

---

## علت

تصویر از کلاس `.receipt-thumb` استفاده می‌کرد که در CSS **عرض و ارتفاع ثابت ۴۸×۴۸ پیکسل** دارد.
در تمپلیت هم فقط ارتفاع با استایل درون‌خطی به ۱۸۰ پیکسل تغییر کرده بود:

```html
<div class="receipt-thumb" style="height:180px"><img …></div>
```

نتیجه: عرض ۴۸px، ارتفاع ۱۸۰px → همان نوار باریک عمودی که در تصویر فرستادی.
مشکل از سرور/CDN یا فایل تصویر نبود؛ فقط CSS.

## تغییرات

| فایل | تغییر |
|---|---|
| `falconvpn_admin/templates/panel/receipts.html` | کلاس جدید `receipt-thumb-grid` (تمام‌عرض) + لینک باز کردن تصویر در اندازهٔ کامل |
| `falconvpn_admin/static/panel/css/falcon-ui.css` | `.receipt-thumb-grid` عرض ۱۰۰٪، ارتفاع ۲۱۰px، `object-fit: contain` (کل رسید دیده می‌شود، نه برش آن) |
| `falconvpn_admin/panel/views.py` | `receipts_list` حالا `?scope=all` را هم می‌پذیرد (پیش‌فرض همان صف بررسی) |
| `falconvpn_admin/templates/panel/receipts.html` | تب‌های «در انتظار بررسی / همهٔ رسیدها» + بج وضعیت واقعی هر سفارش |
| `falconvpn_admin/templates/panel/base.html` | نسخهٔ CSS به `v=14` (کش مرورگر تازه شود) |

قبل و بعد:

| | عرض | ارتفاع | نتیجه |
|---|---|---|---|
| قبل | 48px | 180px | نوار باریک، فقط تکه‌ای از رسید |
| بعد | 216px | 210px | تمام عرض کارت، کل رسید با `contain` |

## چرا تب «همهٔ رسیدها» اضافه شد

صفحهٔ رسیدها فقط سفارش‌های `awaiting_review` را نشان می‌دهد. الان همهٔ ۶۰ رسید روی سرور
`paid` هستند، پس صف خالی بود و امکان دیدن نتیجهٔ فیکس با دادهٔ واقعی وجود نداشت.
پیش‌فرض دست‌نخورده ماند (صف بررسی) و «همهٔ رسیدها» فقط یک انتخاب اضافه است.

## تست

**تست زندهٔ صفحهٔ پروداکشن** (لاگین واقعی، اندازه‌گیری با مرورگر):

```
CSS served: https://ashkanmasoumian.com/falcon-static/panel/css/falcon-ui.css?v=14
receipt cards with an image: 12
computed style of the first receipt thumbnail:
  {'thumbWidth': '216.391px', 'thumbHeight': '210px', 'display': 'block',
   'objectFit': 'contain', 'imgWidth': '216.391px', 'imgHeight': '209px'}
  card 0: 216 x 210 px
  card 1: 216 x 210 px
  card 2: 216 x 210 px
tabs: ['در انتظار بررسی ۰', 'همهٔ رسیدها ۶۰']
pending queue empty state: ['رسید در انتظار بررسی نیست. برای دیدن رسیدهای قبلی «همهٔ رسیدها» را بزنید.']
```

**تست واحد** (`falconvpn_admin/panel/test_receipts_view.py`) — پاس، شامل:

- عرض کامل بودن تصویر و حذف استایل قدیمی `height:180px`
- لینک بودن تصویر به فایل اندازهٔ کامل (`target="_blank"`)
- رندر نشدن تگ `<img>` برای سفارش بدون رسید
- وجود قاعدهٔ CSS با `object-fit: contain`
- تب پیش‌فرض «در انتظار بررسی» و رفتار `scope=all`
- بج «پرداخت‌شده» برای سفارش‌های پرداخت‌شده

کل تست‌های پنل: **۲۶ تست، همه پاس**.

## ویدیو

[task2-receipts-display.mp4](reports/videos/task2-receipts-display.mp4)

## عکس‌های زنده

- [صفحهٔ همهٔ رسیدها](reports/shots/receipts-all.png)
- [صف بررسی (خالی)](reports/shots/receipts-pending.png)
