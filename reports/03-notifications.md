# تسک ۳ — ارسال اعلان‌ها به هر دو اکانت

**وضعیت:** انجام شد و روی سرور فعال است ✅ (پیام تست واقعی برای هر دو ارسال شد)

---

## وضعیت قبلی

اعلان‌های ربات (خطا، رسید/سفارش جدید) فقط به `ADMIN_IDS` می‌رفت که فقط `121248151` (`@amir9258`) بود.

## تغییر

برای اینکه دادن دسترسی اعلان، دسترسی ادمینی هم به دنبال نداشته باشد، لیست گیرندگان از لیست ادمین‌ها جدا شد:

| فایل | تغییر |
|---|---|
| `falconvpn_bot/config.py` | `NOTIFY_IDS` اضافه شد؛ اگر در `.env` تنظیم نشده باشد، خودکار برابر `ADMIN_IDS` می‌شود (بدون شکستن رفتار قبلی) |
| `falconvpn_bot/main.py` | اعلان خطاها (`on_error`) → `NOTIFY_IDS` |
| `falconvpn_bot/handlers/shop.py` | اعلان رسید/سفارش جدید → `NOTIFY_IDS` |
| `/root/falcon-bot/.env` (سرور) | `NOTIFY_IDS=121248151,380721617` |

`ADMIN_IDS` دست‌نخورده ماند (`121248151`)، پس دسترسی ادمینی ربات فقط برای `@amir9258` است؛
ولی **اعلان‌ها** به هر دو نفر می‌رود.

## آیدی عددی @ashkan_k81

تلگرام اجازه نمی‌دهد با یوزرنیم پیام بفرستد، فقط با آیدی عددی. آیدی از دیتابیس ربات پیدا شد:

```
user_id     username      first_name   created_at
380721617   ashkan_k81    ashkan       2026-10-28 05:28:37
```

(همان کاربری که در نمونهٔ پیام خودت هم بود: `falcon_380721617_...`)

## تایید روی سرور

```
ADMIN_IDS  = [121248151]
NOTIFY_IDS = [121248151, 380721617]

@amir9258    chat_id=121248151 -> ok=True message_id=4778
@ashkan_k81  chat_id=380721617 -> ok=True message_id=4779
RESULT: 2/2 recipients received the notification
```

هر دو اکانت باید پیام «🧪 تست اعلان دو‌نفره» را در تلگرام دریافت کرده باشند.

## ویدیو

[task3-notifications.mp4](reports/videos/task3-notifications.mp4) — اجرای واقعی تست روی سرور از همین سیستم؛
خروجی، آیدی هر دو گیرنده و `message_id` هر پیام را نشان می‌دهد.

## دستور تکرار تست

```powershell
cd "C:\Users\ashkan\Desktop\My Desktop\Projects\Falcon Vpn\vpn_bot\vpn_bot"
.\falconvpn_admin\.venv\Scripts\python.exe scripts\live_notify_test.py
```

اگر بعداً خواستی گیرندهٔ سوم اضافه کنی، فقط آیدی عددی‌اش را به همان خط `NOTIFY_IDS` در
`/root/falcon-bot/.env` اضافه کن و `systemctl restart falcon-bot` بزن.
