# Falcon VPN — راهنمای دیپلوی و اجرای لوکال

این فایل خلاصهٔ کارهایی است که روی سرور و روی سیستم لوکال انجام می‌شود.

---

## ۱) ساختار پروژه

```
vpn_bot/vpn_bot/
├── falconvpn_admin/    ← پنل جنگو  (مسیر سرور: /opt/falcon-admin)
├── falconvpn_bot/      ← ربات تلگرام (مسیر سرور: /root/falcon-bot)
├── data/bot.db         ← دیتابیس SQLite مشترک (مسیر سرور: /root/data/bot.db)
└── scripts/            ← ابزارهای دیپلوی و اجرا
```

روی سرور سه سرویس systemd فعال است:

| سرویس | کار | پورت |
|---|---|---|
| `falcon-admin` | پنل جنگو زیر gunicorn | `127.0.0.1:8011` |
| `falcon-bot` | ربات تلگرام (Polling) | — |
| `falcon-watch.timer` | هشدار انقضا/حجم، هر ۱۰ دقیقه | — |

آپاچی مسیرها را وصل می‌کند: `/falcon/` → ۸۰۱۱ و `/dashboard/` و `/api/` → ۸۰۰۰ (Marzban).

---

## ۲) دیپلوی روی سرور

```powershell
cd "C:\Users\ashkan\Desktop\My Desktop\Projects\Falcon Vpn\vpn_bot\vpn_bot"

# فقط گزارش تغییرات، بدون دست‌زدن به سرور
python scripts\deploy_prod.py

# دیپلوی واقعی
python scripts\deploy_prod.py --apply
```

مراحلی که `--apply` انجام می‌دهد:

1. بکاپ دیتابیس (`/root/db-backups/bot_<timestamp>.db`) و بکاپ کد (دو فایل `.tgz`).
2. باز کردن کد جدید در پوشهٔ موقت `root/.falcon-stage-*` و تست ایمپورت **قبل** از دست‌زدن به پروداکشن.
3. نصب پکیج‌های پایتون از `requirements.txt` جدید.
4. توقف سرویس‌ها، جایگزینی کد، `migrate`، `collectstatic`، `check`، استارت مجدد.
5. چک سلامت (پورت ۸۰۱۱ + لاگ سرویس‌ها).

اگر هر مرحله خطا بدهد، کد قبلی از بکاپ برگردانده می‌شود و سرویس‌ها دوباره بالا می‌آیند (rollback خودکار).

> `.env` سرور هیچ‌وقت بازنویسی نمی‌شود.

فایل‌هایی که در دیپلوی فرستاده نمی‌شوند: `.env`، `.venv`، `qa_shots`، `tests`، `db`، `__pycache__`.

---

## ۳) اجرای لوکال

```powershell
cd "C:\Users\ashkan\Desktop\My Desktop\Projects\Falcon Vpn\vpn_bot\vpn_bot"
powershell -ExecutionPolicy Bypass -File scripts\start_local.ps1
```

این اسکریپت سه چیز را بالا می‌آورد:

| بخش | آدرس | توضیح |
|---|---|---|
| تونل Marzban | `127.0.0.1:18000` | `scripts/marzban_tunnel.py` — لازم است چون API مرزبان فقط روی loopback سرور باز است |
| پنل | http://127.0.0.1:8000/falcon/login/ | کاربران: `admin` / `ashkan` / `ashkanamir` |
| ربات | — | با توکن **تست** (`@test_falcon_amir_bot`)، نه ربات اصلی |

خاموش کردن:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\stop_local.ps1
```

لاگ‌ها در پوشهٔ `logs/` است: `panel.log`، `bot.log`، `tunnel.log`.

اگر تونل لازم نیست: `start_local.ps1 -NoTunnel`.

### نکته‌های مهم اجرای لوکال

- `.env` لوکال ربات توکن تست دارد؛ اگر روزی این توکن را با توکن ربات اصلی عوض کردی، **هم‌زمان با سرور Polling نکن**، وگرنه پیام‌های کاربران بین دو نمونه گم می‌شود.
- `MARZBAN_URL` در هر دو `.env` لوکال روی `http://127.0.0.1:18000` است (مقدار قبلی به‌صورت کامنت بالای همان خط نگه داشته شده).
- تونل به اعتبار SSH سرور وابسته است؛ اگر قطع شد، ساخت کانفیگ در لوکال خطا می‌دهد و باید `start_local.ps1` را دوباره اجرا کنی.

---

## ۴) بازسازی محیط پایتون (اگر لازم شد)

```powershell
py -3.10 -m venv falconvpn_admin\.venv
py -3.10 -m venv falconvpn_bot\.venv
$env:PIP_USER="0"     # لازم است، وگرنه pip داخل venv خطای --user می‌دهد
falconvpn_admin\.venv\Scripts\python.exe -m pip install -r falconvpn_admin\requirements.txt
falconvpn_bot\.venv\Scripts\python.exe   -m pip install -r falconvpn_bot\requirements.txt
```

نسخهٔ پایتون سرور ۳.۱۰.۱۲ است؛ لوکال هم عمداً ۳.۱۰ انتخاب شده تا رفتار یکسان باشد.

---

## ۵) چک‌های سلامت

```powershell
# پنل لوکال
python scripts\panel_smoke.py    # از داخل پوشهٔ falconvpn_admin اجرا شود

# پنل پروداکشن (فقط GET، از روی سرور)
python scripts\remote_exec.py scripts\panel_smoke.py
```

روی سرور:

```bash
systemctl is-active falcon-admin falcon-bot
journalctl -u falcon-bot -n 30 --no-pager
journalctl -u falcon-watch --since "1 hour ago" --no-pager
```
