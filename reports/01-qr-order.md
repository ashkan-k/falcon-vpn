# تسک ۱ — ترتیب ارسال: اول QR کد، بعد متن کانفیگ

**وضعیت:** انجام شد و روی سرور دیپلوی شد ✅

---

## مشکل

هنگام فعال‌سازی اشتراک (تایید پرداخت)، ابتدا **متن کانفیگ** ارسال می‌شد و بعد **عکس QR**.
کاربر باید اول QR را می‌دید و بعد متن.

## تغییر

ترتیب دو فراخوانی جابه‌جا شد. برای اینکه رفتار قابل تست باشد، ارسال در ربات به یک تابع مستقل منتقل شد:

| فایل | تغییر |
|---|---|
| `falconvpn_bot/handlers/shop.py` | تابع جدید `send_activation_messages()` — اول `send_photo` (QR)، بعد `send_message` (متن + منو) |
| `falconvpn_bot/handlers/shop.py` | `activate_subscription()` حالا فقط این تابع را صدا می‌زند |
| `falconvpn_admin/panel/views.py` | `_telegram_send_config()` — اول عکس QR، بعد متن (این تابع همهٔ مسیرهای پنل را پوشش می‌دهد: تایید سفارش، sync وردپرس، عملیات) |

ترتیب جدید در هر دو مسیر:

1. `sendPhoto` — QR کد با کپشن «📱 QR کد کانفیگ / با اسکنر برنامه VPN اسکن کنید.»
2. `sendMessage` — متن کامل کانفیگ + دکمه‌های منو

اگر ارسال QR خطا بدهد، متن کانفیگ **همچنان** ارسال می‌شود (دو `try/except` مستقل).

## تست

```
falconvpn_bot/tests/test_activation_order.py    3/3 PASS
falconvpn_admin/panel/test_qr_order.py          3/3 PASS
کل تست‌های ربات (pytest)                        16 passed
کل تست‌های پنل (manage.py test panel)           15 passed
```

سه تست جدید ربات:

- `test_qr_photo_is_sent_before_the_config_text` — ترتیب `["photo", "text"]` و اینکه منو همراه پیام دوم می‌رود
- `test_text_still_sent_when_there_is_no_link` — بدون لینک، فقط متن
- `test_text_is_still_delivered_if_the_qr_fails` — خرابی QR مانع متن نمی‌شود

## ویدیو

[task1-qr-order.mp4](reports/videos/task1-qr-order.mp4) — خروجی زندهٔ تست + پیش‌نمایش پیام‌های ارسالی از روی همان خروجی تابع.

## دیپلوی

```
falconvpn_bot/handlers/shop.py     → /root/falcon-bot/handlers/shop.py
falconvpn_admin/panel/views.py     → /opt/falcon-admin/panel/views.py
```

سرویس‌ها ری‌استارت شدند؛ ربات به Marzban وصل شد و در حالت Polling است.
