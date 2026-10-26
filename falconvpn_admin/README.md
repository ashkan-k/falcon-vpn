# 🦅 Falcon VPN — پنل ادمین Django

پنل وب مدیریت برای ربات تلگرام Falcon VPN  
(دیتابیس مشترک MySQL با ربات)

## مسیر

```
Desktop/vpn_bot/
├── falconvpn_bot/      ← ربات تلگرام
└── falconvpn_admin/    ← این پنل
```

## راه‌اندازی

```powershell
cd C:\Users\Lenovo T570\Desktop\vpn_bot\falconvpn_admin
.\.venv\Scripts\Activate.ps1
python manage.py runserver
```

سپس برو به:

- پنل اصلی (قالب قشم): http://127.0.0.1:8000/login/
- Django Admin خام: http://127.0.0.1:8000/django-admin/

ورود پیش‌فرض: `admin` / `admin1234`

## امکانات پنل

- داشبورد آماری (کاربران / سفارش‌ها / درآمد)
- لیست کاربران + مسدود/رفع مسدودی
- لیست سفارش‌ها + تایید/رد پرداخت
- لیست پرداخت‌ها

قالب UI از پوشه `qeshm-panel` کپی شده و در `static/theme/` قرار دارد.

## تنظیمات `.env`

| متغیر | توضیح |
|--------|--------|
| `DB_HOST` / `DB_USER` / `DB_PASSWORD` / `DB_NAME` | اتصال MySQL (همان ربات) |
| `DJANGO_SECRET_KEY` | کلید امنیتی Django |
| `DJANGO_DEBUG` | `1` برای توسعه |

پیش‌فرض دیتابیس: `falconvpn_bot`

## امکانات ادمین

- 👥 کاربران: جستجو، مسدود/رفع مسدودی
- 🧾 سفارش‌ها: فیلتر وضعیت، تایید/رد گروهی
- 💳 پرداخت‌ها: مشاهده رسیدها و وضعیت

> نکته: جداول `users` / `orders` / `payments` توسط ربات ساخته شده‌اند  
> و در Django با `managed=False` مدیریت می‌شوند (مهاجرت Django روی آن‌ها اجرا نمی‌شود).
