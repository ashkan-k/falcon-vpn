# 🦅 Falcon VPN Bot

ربات تلگرام فروش اشتراک VPN متصل به پنل **Marzban**

## امکانات

- 🛒 خرید اشتراک با سه پلن مختلف
- 💳 پرداخت آنلاین (زرین‌پال) و کارت به کارت
- 📊 داشبورد کاربر با اطلاعات مصرف از Marzban
- 🔗 ارسال خودکار لینک اتصال (vless) پس از تایید پرداخت
- 🛠 پنل ادمین: آمار، جستجوی کاربر، تایید/رد پرداخت، ارسال همگانی، مسدودسازی
- 📅 تاریخ شمسی

## پیش‌نیازها

- Python 3.10+
- دسترسی به پنل Marzban
- توکن ربات تلگرام از [@BotFather](https://t.me/BotFather)

## نصب و راه‌اندازی

```bash
# 1. نصب وابستگی‌ها
pip install -r requirements.txt

# 2. تنظیم فایل .env
#   BOT_TOKEN         — توکن ربات تلگرام
#   ADMIN_IDS          — آیدی عددی ادمین‌ها (با کاما جدا کنید)
#   MARZBAN_URL        — آدرس پنل Marzban
#   MARZBAN_USERNAME   — نام کاربری ادمین Marzban
#   MARZBAN_PASSWORD   — رمز عبور ادمین Marzban
#   DB_PATH            — مسیر فایل SQLite (اختیاری، پیش‌فرض: data/bot.db)
#   CARD_NUMBER        — شماره کارت برای پرداخت کارت به کارت
#   CARD_HOLDER        — نام صاحب کارت

# 3. اجرای ربات (جداول SQLite خودکار ساخته می‌شوند)
python main.py
```

دیتابیس در مسیر `data/bot.db` ذخیره می‌شود و با پنل ادمین Django مشترک است.

## ساختار پروژه

```
├── main.py              # نقطه ورود ربات
├── config.py            # تنظیمات و پلن‌ها
├── database.py          # لایه دیتابیس (SQLite / aiosqlite)
├── data/bot.db          # فایل دیتابیس SQLite
├── marzban_api.py       # ارتباط با API پنل Marzban
├── payment.py           # ماژول پرداخت زرین‌پال
├── handlers/
│   ├── start.py
│   ├── shop.py
│   ├── dashboard.py
│   ├── admin.py
│   └── support.py
├── utils/
│   ├── helpers.py
│   └── keyboard.py
├── requirements.txt
└── .env
```

## پلن‌ها

| پلن | حجم | مدت | قیمت |
|-----|------|------|------|
| 🌱 پلن ۱ | ۵ GB | ۱ ماه | ۳۵,۰۰۰ تومان |
| ⚡ پلن ۲ | ۱۰ GB | ۱ ماه | ۷۰,۰۰۰ تومان |
| 🔥 پلن ۳ | ۲۰ GB | ۱ ماه | ۱۴۰,۰۰۰ تومان |
| 💎 پلن ۴ | ۳۰ GB | ۱ ماه | ۲۱۰,۰۰۰ تومان |

## دستورات ربات

- `/start` — شروع و منوی اصلی
- `/admin` — پنل ادمین (فقط ادمین‌ها)
