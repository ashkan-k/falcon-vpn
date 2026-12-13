# رفع باگ: پینگ v2rayNG مقدار `-1 ms` می‌داد در حالی که کانفیگ‌ها وصل بودند

**تاریخ:** 2026-12-13 (UTC) · **سرور:** `185.202.113.159` · **سرویس:** Marzban + Xray 25.12.8 + Apache 2.4.66

---

## ۱. علامت مشکل

- همه‌ی کانفیگ‌ها در v2rayNG «وصل» بودند و ترافیک بعضی کاربران رد می‌شد،
- ولی تست **real delay** برای همه `-1 ms` برمی‌گرداند،
- بدون هیچ خطای مشخصی در پنل یا لاگ Xray.

## ۲. ریشه‌ی مشکل

اینباند `VLESS_REALITY_443` (همان اینباندی که همه‌ی فروش روی آن است) این‌طور تنظیم شده:

```json
"realitySettings": { "dest": "127.0.0.1:4443", "xver": 1 }
```

یعنی برای **هر** تلاش TLS روی `:443`، Xray باید یک اتصال به `apache2` روی `127.0.0.1:4443` باز کند
(Reality از handshake واقعی همان مقصد برای استتار استفاده می‌کند). پس سلامت `:443` کاملاً وابسته به Apache است.

تنظیمات Apache روی این سرور (۲ هسته / ۲GB رم):

| پارامتر | مقدار |
|---|---|
| `ThreadsPerChild` | 25 |
| `MaxRequestWorkers` | 150 → حداکثر ۶ پروسه × ۲۵ ترد |
| `Timeout` | **300 ثانیه** |

هر اتصالِ نیمه‌کاره (کلاینت قطع‌شده، اسکنر، پروب ISP) یک ترد را تا **۳۰۰ ثانیه** نگه می‌داشت.
ظرفیت واقعی می‌شد حدود **۰٫۴ handshake در ثانیه**. بعد از هر ری‌استارت (مثل ۱۱:۵۹ امروز) موج
reconnect همه‌ی کاربران شروع می‌شد و ۱۰–۲۰ دقیقه بعد Apache به سقف می‌رسید و دیگر `accept` نمی‌کرد:

```
12:27:47 [mpm_event:error] AH00484: server reached MaxRequestWorkers setting
LISTEN  Recv-Q 512  Send-Q 511  127.0.0.1:4443      ← صف accept پر و قفل‌شده
established به :4443 = 621 اتصال بی‌مصرف
```

از آن لحظه به بعد:

- تونل‌هایی که **از قبل** برقرار بودند، کار می‌کردند (مسیر داده به Apache کاری ندارد) → «وصله»؛
- ولی **هر اتصال جدید** باید یک Reality handshake تازه انجام دهد → روی Apache قفل می‌شد →
  TCP وصل می‌شد اما هیچ داده‌ای رد نمی‌شد → v2rayNG نتیجه‌ی تست را `-1 ms` نشان می‌داد.

همین رفتار دقیقاً «وصل است ولی پینگ `-1`» را توضیح می‌دهد؛ چون تست real delay همیشه یک اتصال **جدید** می‌سازد.

سابقه: همین قفل‌شدن روز قبل (2026-12-12 ساعت 07:17) هم رخ داده بود.

## ۳. چه چیزی مشکل نبود (بررسی و رد شد)

- **کلیدهای Reality / shortId**: آرایه‌ی `shortIds` هم `aabbccddeeff0011` و هم `d6dca68da11bd51e` را دارد؛ لینک‌های قدیمی و جدید هر دو معتبرند.
- **تنظیمات sysctl امروز** (`99-falcon-upload.conf`: `tcp_notsent_lowat`, `tcp_adv_win_scale`, `netdev_budget` + MSS clamp):بی‌اثر روی این باگ.
- **DNS و خروجی سرور**: `gstatic`, `cloudflare`, `google` مستقیم از سرور در ۲۰–۳۵ms با کد ۲۰۴ پاسخ می‌دهند.
- **اینباند ۲۰۸۷**: سالم بود (dest آن `www.google.com:443` است و به Apache وابسته نیست) → ۲۰۴ در ۴۹ms.
- **لینک اشتراک**: `/sub/<token>` از هر سه مسیر (۸۰۰۰، ۸۰۱۲، ۴۴۳) کد ۲۰۰ می‌دهد.

## ۴. تغییرات اعمال‌شده

فایل‌ها با بکاپ: `/root/falconplus-ssl.conf.bak-20261213_143651` و `/root/mpm_event.conf.bak-20261213_143651`

**`/etc/apache2/sites-available/falconplus-ssl.conf`** (وی‌هاست ۴۴۴۳):

```apache
    Timeout 20
    KeepAlive On
    KeepAliveTimeout 2
    MaxKeepAliveRequests 50
    RequestReadTimeout header=10 body=20
```

**`/etc/apache2/mods-available/mpm_event.conf`**:

```apache
ServerLimit             12
MaxRequestWorkers       300
MaxConnectionsPerChild  1000
```

**سگ‌نگهبان (خودترمیم):** `/usr/local/bin/falcon-443-guard.sh` + `/etc/cron.d/falcon-443-guard` هر ۲ دقیقه
صف `accept` پورت ۴۴۴۳ را می‌خواند؛ اگر ≥ ۴۰ باشد `systemctl reload apache2` می‌زند و در
`/var/log/falcon-443-guard.log` ثبت می‌کند. در حالت عادی هیچ کاری نمی‌کند.

## ۵. نتیجه‌ی تست بعد از رفع (از خود سرور، روی IP عمومی)

| مسیر | قبل | بعد |
|---|---|---|
| `443` → `http://www.gstatic.com/generate_204` | timeout ۱۰ ثانیه (`code=000`) | **۲۰۴ در ۱۸ms** |
| `443` → `https://www.gstatic.com/generate_204` | timeout ۱۰ ثانیه | **۲۰۴ در ۳۴ms** |
| `443` → `https://www.wikipedia.org` | timeout | **۲۰۰ در ۱۸۵ms** |
| `2087` → همان تست‌ها | ۲۰۴ در ۴۹ms | بدون تغییر، ۲۰۴ در ۳۹ms |
| `https://falconplus.ir/` از طریق ۴۴۳ | timeout | **۲۰۰ در ۴ms** |
| `/dashboard/` از طریق ۴۴۳ | timeout | **۲۰۰ در ۶ms** |
| صف `accept` پورت ۴۴۴۳ (پایش ۹۰ ثانیه) | ۵۱۲ (پر) | **۰** |

## ۶. تست دستی از گوشی

1. در v2rayNG یک بار **Update subscription** بزنید (تا لینک‌ها تازه شوند).
2. روی همان کانفیگ، آیکن تست سرعت (real delay) را بزنید → باید عددی مثل ۵۰–۱۵۰ms بدهد، نه `-1`.
3. یک سایت باز کنید تا مطمئن شوید ترافیک رد می‌شود.
4. اگر روی گوشی همچنان `-1` دیدید، یک بار اپ را ببندید و دوباره باز کنید (اتصال‌های قدیمی cache می‌شوند).

## ۷. بازگشت به عقب (در صورت نیاز)

```bash
cp /root/falconplus-ssl.conf.bak-20261213_143651 /etc/apache2/sites-available/falconplus-ssl.conf
cp /root/mpm_event.conf.bak-20261213_143651 /etc/apache2/mods-available/mpm_event.conf
systemctl restart apache2
rm -f /etc/cron.d/falcon-443-guard
```

## ۸. پیشنهاد بعدی (انجام نشده)

- `dest` اینباند ۴۴۳ به Apache محلی وابسته است؛ اگر ترافیک بیشتر شد، بهترین راه سبک‌کردن همین
  نقطه است (مثلاً nginx به‌جای Apache برای همین وی‌هاست، یا مسیر fallback سبک‌تر).
- اسکریپت‌های تشخیص/تست این باگ در `scripts/_diag_*.py` و `scripts/_repro_real_delay*.py` مانده‌اند.
