# تست ویژوال دستی — Falcon VPN

این فایل را باز کن و صفحه‌ها را یکی‌یکی چک کن. هر ردیف، لینک مستقیم همان صفحه است.
برای همهٔ صفحه‌ها باید با `ashkanamir` لاگین باشی (پنل پروداکشن).

**لاگین:** https://ashkanmasoumian.com/falcon/login/
**کاربر:** `ashkanamir` — **رمز:** `<رمز پنل>`

---

## ۱) ترتیب QR و متن کانفیگ

این مورد صفحهٔ وب ندارد و باید در تلگرام دیده شود.

| قدم | کار | نتیجهٔ درست |
|---|---|---|
| ۱ | در ربات یک سفارش با پرداخت کارت‌به‌کارت ثبت کن | اعلان رسید برای ادمین‌ها |
| ۲ | در پنل، سفارش را تایید کن — [سفارش‌ها](https://ashkanmasoumian.com/falcon/orders/) | کاربر پیام فعال‌سازی می‌گیرد |
| ۳ | چت کاربر را در تلگرام نگاه کن | **اول عکس QR** با کپشن «📱 QR کد کانفیگ»، **بعد** متن کامل کانفیگ همراه دکمه‌های منو |
| ۴ | اگر QR خطا بدهد (اینترنت قطع) | متن کانفیگ باید همچنان برسد |

معیار قبولی: در چت، حباب عکس بالاتر از حباب متن باشد.

## ۲) ورود و صفحه‌های پنل

| صفحه | لینک مستقیم | چه چیزی را چک کن |
|---|---|---|
| ورود | https://ashkanmasoumian.com/falcon/login/ | با `ashkanamir` وارد شو؛ نباید «اطلاعات اشتباه» بدهد |
| داشبورد | https://ashkanmasoumian.com/falcon/dashboard/ | آمار کاربران/سفارش‌ها/درآمد بالا بیاید، بدون خطای ۵۰۰ |
| کاربران | https://ashkanmasoumian.com/falcon/users/ | لیست پر شود، جستجو کار کند |
| سفارش‌ها | https://ashkanmasoumian.com/falcon/orders/ | فیلتر وضعیت کار کند، جزئیات سفارش باز شود |
| رسیدها | https://ashkanmasoumian.com/falcon/receipts/ | تصویر رسیدها لود شود |
| پرداخت‌ها | https://ashkanmasoumian.com/falcon/payments/ | لیست و وضعیت‌ها درست باشد |
| حسابداری | https://ashkanmasoumian.com/falcon/accounting/ | بازهٔ تاریخ و اعداد جمع درست باشد |
| تیکت‌ها | https://ashkanmasoumian.com/falcon/tickets/ | لیست و باز کردن تیکت |
| پلن‌ها | https://ashkanmasoumian.com/falcon/plans/ | حجم پلن‌ها درست نمایش داده شود (پلن تست: «۵۰۰ مگابایت») |
| کد تخفیف | https://ashkanmasoumian.com/falcon/discounts/ | ساخت و لیست کد |
| سرورها | https://ashkanmasoumian.com/falcon/servers/ | سرور فعال، تست اتصال |
| نمایندگان | https://ashkanmasoumian.com/falcon/resellers/ | لیست نمایندگان |
| مدیران | https://ashkanmasoumian.com/falcon/staff/ | `ashkanamir` باید در لیست باشد |
| گزارش فعالیت | https://ashkanmasoumian.com/falcon/audit/ | لاگ عملیات (تایید/رد سفارش) |
| ارسال همگانی | https://ashkanmasoumian.com/falcon/broadcast/ | فقط فرم را ببین (پیام واقعی نفرست) |
| تنظیمات ربات | https://ashkanmasoumian.com/falcon/settings/ | کارت‌ها، متن پشتیبانی، پلن‌های پیش‌فرض |

## ۳) اعلان دو نفره

| قدم | کار | نتیجهٔ درست |
|---|---|---|
| ۱ | از اکانت `@ashkan_k81` یک سفارش تستی ثبت کن | اعلان «رسید جدید» باید به **هر دو** `@amir9258` و `@ashkan_k81` برسد |
| ۲ | در چت هر دو اکانت نگاه کن | هر دو پیام یکسان با زمان نزدیک |
| ۳ | اگر خطایی در ربات رخ دهد | اعلان خطا هم برای هر دو |

معیار قبولی: هیچ اعلانی فقط برای یک نفر نیاید.

## ۴) نسخهٔ لوکال (اختیاری)

| صفحه | لینک | توضیح |
|---|---|---|
| پنل لوکال | http://127.0.0.1:8000/falcon/login/ | کاربران `admin` / `ashkan` / `ashkanamir` |
| Marzban (تونل) | http://127.0.0.1:18000/dashboard/ | فقط وقتی `start_local.ps1` در حال اجراست |

---

## چک سریع سلامت (اگر پنل بالا نیامد)

```bash
systemctl is-active falcon-admin falcon-bot
journalctl -u falcon-admin -n 30 --no-pager
journalctl -u falcon-bot -n 30 --no-pager
```
