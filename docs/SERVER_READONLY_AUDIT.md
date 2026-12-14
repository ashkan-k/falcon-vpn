# Falcon VPN — ممیزی فقط‌خواندنی (Read-Only Audit)

| فیلد | مقدار |
|------|--------|
| تاریخ | 2026-12-14T07:14Z → 07:19Z |
| هدف | `185.202.113.159` / `falconplus.ir` |
| دامنه | Ubuntu + Marzban + Xray + Apache + Docker |
| محدودیت‌ها | بدون تغییر فایل/سرویس/پکیج/فایروال؛ سکرت‌ها `[REDACTED]` |
| استثنا | فقط اسکریپت موقت collector در `/tmp` برای اجرای دستورات |

---

## 1) منابع

### خروجی خام (کوتاه)

```
Mem: 1.9Gi total, ~981Mi used, ~981Mi available; Swap: 0B (swapon empty)
nproc: 2
uptime: 7 days, load 0.13 0.10 0.09
df /: 48G, 4.8G used (11%)
docker stats marzban: CPU ~2%, MEM 172MiB / 1.9GiB (~9%)
Top RSS: marzban python ~141MB, journald ~131MB, cisia bot ~108MB, xray ~71MB, gunicorn ~65MB
dmesg OOM: (none)
```

**یافته:** سرور کم‌حافظه (۱.۹GB) بدون Swap است؛ فعلاً OOM دیده نشده ولی حاشیه امن کم است و چند پروسه Python هم‌زمان (~bot/admin/cisia/marzban) RAM را پر می‌کنند.

---

## 2) Xray

### خروجی خام (کوتاه)

```
Xray 25.12.8 (go1.25.5 linux/amd64)   |  latest upstream checked: v26.11.9
inbounds:
  VLESS_REALITY_2087 :2087 reality tcp sniffing=on dest=www.google.com:443 xver=0
  VLESS_REALITY_443  :443  reality tcp sniffing=on dest=127.0.0.1:4443 xver=1
  privateKey=[REDACTED]  publicKey=0q4r3BA0r7mJ4Sn5-Eyxrzsx_MxeHTU9ynZiFtXZ2Bc
  clients_in_file=0 (injected at runtime from DB)
outbounds: DIRECT(freedom), BLOCK(blackhole)
routing rules:
  - udp/443 -> BLOCK
  - protocol quic -> BLOCK
  - ip geoip:private -> BLOCK
has geoip:private: True
has bittorrent: False
DB active user flows: {'(empty)': 72}   # no xtls-rprx-vision
```

**یافته:** Routing برای `geoip:private` و بلاک QUIC/UDP-443 هست، ولی قانون صریح BitTorrent نیست؛ Xray حدود یک major عقب‌تر از `v26.11.9` است (نسخهٔ `v26.10.31` هم آپدیت امنیتی MPTCP داشته). flow همه کاربران خالی است.

---

## 3) Marzban / Docker

### خروجی خام (کوتاه)

```
docker-compose.yml:
  image: gozargah/marzban:latest
  restart: always
  network_mode: host
  volumes: /var/lib/marzban:/var/lib/marzban
  (no ports: mapping — host network)

.env (redacted):
  UVICORN_HOST="0.0.0.0"
  UVICORN_PORT=8000
  XRAY_JSON=...
  XRAY_SUBSCRIPTION_URL_PREFIX=https://falconplus.ir
  SQLALCHEMY_DATABASE_URL=sqlite:////var/lib/marzban/db.sqlite3
  (no SUDO_* in .env file)

docker ps: marzban-marzban-1 Up, image gozargah/marzban:latest
NetworkMode=host PortBindings={} Ulimits=null Privileged=false
LimitNOFILE soft=1024 hard=524288
iptables nat DOCKER chains present (default docker)
```

**یافته:** `network_mode: host` + تگ `:latest` + `Ulimits=null` و soft `LimitNOFILE=1024` برای پنل/Xray-host کم‌ظرفیت است؛ ادمین Marzban از طریق Apache روی اینترنت در دسترس است (بدون محدودسازی IP در لایهٔ وب).

---

## 4) Apache

### خروجی خام (کوتاه)

```
VHosts: *:80 falconplus.ir ; 127.0.0.1:4443 falconplus.ir
modules loaded: headers, proxy, proxy_http, proxy_wstunnel, remoteip, rewrite, ssl
http2 module NOT loaded
SSLProtocol all -SSLv2 -SSLv3 -TLSv1 -TLSv1.1   # => TLS1.2+ (TLS1.3 مجاز)
Options Indexes: False
Alias /falcon-media/receipts/ -> /var/lib/falcon/media/receipts/  (HTTP+HTTPS)
Alias /falcon-static/ -> /opt/falcon-admin/staticfiles/
Directory both: Require all granted
No AuthType / Require ip on /dashboard/ /api/ /falcon/
RemoteIPProxyProtocol On (4443)
Receipts names pattern: order_<N>_<TELEGRAM_OR_USERID>_<YYYYMMDD_HHMMSS>.jpg
  perms: -rw-r--r-- root:www-data ; dir drwxrwsr-x
```

**یافته:** `Indexes` خاموش است، ولی رسیدها با Alias عمومی و نام‌های حدس‌پذیر (شماره سفارش ترتیبی + شناسه کاربر + timestamp) مستقیماً از وب سرو می‌شوند؛ روی HTTP با Host=IP هم redirect دامنه اعمال نمی‌شود. HTTP/2 عملاً غیرفعال است؛ TLS1.3 از نظر پروتکل مجاز است.

---

## 5) شبکه و فایروال

### خروجی خام (کوتاه)

```
ss listen (public): :22 :80 :443 :2087
ss listen (local): 127.0.0.1:8000 :8011 :8012 :4443
ufw: active, default deny in; allow 22,80,443/tcp,2087/tcp,8443/tcp,443/udp
mangle:
  INPUT  dports 443,2087 SYN -> TCPMSS --set-mss 1400
  OUTPUT SYN -> TCPMSS --clamp-mss-to-pmtu
falcon-mss-upload.sh: removes global 1200/1400; sets VPN-only 1400 + egress clamp-pmtu
sysctl: bbr, fq, tcp_ecn=0, tcp_fastopen=0 (runtime), mtu_probing=1,
        somaxconn=8192, rmem/wmem max 64MB, slow_start_after_idle=0
sysctl.d conflict: 99-falcon-speed.conf has tcp_fastopen=3 & smaller buffers;
                    99-falcon-vpn-perf.conf / falcon-fq-bbr force fastopen=0 & larger buffers
tc eth0: fq root (limit 20000p)
ethtool: tso/gso/gro on
```

**یافته:** فایروال پایه خوب است ولی پورت‌های مرده (`8443/tcp`, `443/udp`) هنوز بازند؛ MSS clamp روی 443/2087 مقدار ۱۴۰۰ است؛ چند فایل sysctl با هم هم‌پوشانی/تناقض دارند (به‌خصوص `tcp_fastopen`).

---

## 6) SSH و امنیت

### خروجی خام (کوتاه)

```
sshd -T:
  port 22
  permitrootlogin yes
  passwordauthentication yes
  pubkeyauthentication yes
  x11forwarding yes
  maxauthtries 6
fail2ban: unit not found
crowdsec: unit not found
last / lastb: not found (exit 127)
falcon-* User=:
  falcon-bot / falcon-admin: User empty => runs as root
  falcon-sub-inject: User=root
```

**یافته:** Root login با پسورد فعال، بدون fail2ban/crowdsec، و سرویس‌های Falcon عمدتاً با root اجرا می‌شوند — سطح حمله SSH و سرویس‌ها بالاست.

---

## 7) سرویس‌ها و گارد

### خروجی خام (کوتاه)

```
falcon-admin: active (gunicorn :8011)
falcon-bot: active
falcon-sub-inject: active (:8012)
falcon-fq-bbr / falcon-mss-upload: enabled oneshot, success
apache2 / docker: active
falcon-hysteria2: disabled (stopped)
guard: /etc/cron.d/falcon-443-guard -> every 2m; reloads apache if :4443 accept-queue >= 40
crontab root: only @reboot cisia_monitor via screen
journalctl -p warning (3d, falcon-*): No entries
docker logs: heavy /api/system polling from 216.147.121.74; probe GET /api/.env -> 404
cisia_monitor: screen session Detached, python bot.py running, world-writable /opt/cisia_monitor (drwxrwxrwx)
```

**یافته:** سرویس‌های اصلی سالم‌اند؛ گارد 443 منطقی است. پنل Marzban از اینترنت زیاد poll می‌شود و اسکنر هم دیده شده. `cisia_monitor` خارج از systemd و با پرمیشن خیلی باز اجرا می‌شود.

---

## 8) Django admin (`/opt/falcon-admin`)

### خروجی خام (کوتاه)

```
DEBUG = os.getenv("DJANGO_DEBUG","0") == "1"
SECRET_KEY from env (DJANGO_SECRET_KEY set); analyzer also saw a quoted fallback literal line
when not DEBUG: CSRF_COOKIE_SECURE=True, SESSION_COOKIE_SECURE=True
MEDIA_URL=/media/ ; receipts also exposed via Apache Alias /falcon-media/
No django-axes / otp / 2fa / throttling hits in project code (only pip vendor noise)
views use login_required + is_staff for panel; but file URLs are Apache-static
Django 4.2.30 ; requirements Django>=4.2,<5
pip outdated: Django 4.2.30 -> 6.1.4 (major), idna, pip
.env keys present: DJANGO_*, BOT_TOKEN, MARZBAN_*, GUIDE_SECRET (values redacted)
```

**یافته:** احراز هویت پنل برای viewها هست، ولی فایل رسید از مسیر Apache بدون auth سرو می‌شود (بازنویسی یافتهٔ بخش ۴). 2FA/rate-limit لاگین دیده نشد. SECRET_KEY از env خوانده می‌شود (خوب) ولی وجود fallback هاردکد در سورس ریسک باقی می‌گذارد اگر env خالی شود.

---

## 9) سابسکریپشن و hostها

### خروجی خام (کوتاه)

```
users: active=72, expired=11, limited=10, total=93
listening now: :443, :2087 only

hosts enabled (is_disabled=0) including DEAD inbounds:
  id 10 -> VLESS_REALITY_2096
  id 12 -> VLESS_XHTTP_2088
  id 34/35 -> VLESS_REALITY_XHTTP_8443 :8443
  id 5 -> VLESS TCP REALITY (legacy)
  id 2/3/4/7 -> VMESS/Trojan/SS (no matching proxy type for typical VLESS-only users)
live hosts: 36 (2087), 37/38 (443)

API link dump: skipped — SUDO credentials not present in /opt/marzban/.env
(admin_user=False, admin_pass=False); sample user existed.
```

**یافته:** تعداد قابل‌توجهی host فعال به inboundهایی اشاره می‌کنند که Xray الان listen ندارد (۱۰، ۱۲، ۳۴، ۳۵، و احتمالاً ۵). این‌ها معمولاً وارد ساب می‌شوند و برای مشتری لینک مرده/گیج‌کننده می‌سازند. استخراج لینک زنده از API به‌خاطر نبودن `SUDO_*` در `.env` ممکن نشد.

---

## 10) SSL

### خروجی خام (کوتاه)

```
certbot certificates:
  falconplus.ir (+ www) ECDSA, VALID ~83 days, expiry 2027-03-07
certbot.timer: active (next run listed)
certbot renew --dry-run: TIMEOUT after 180s (not completed)
```

**یافته:** گواهی معتبر و timer فعال است؛ dry-run به دلیل timeout تأیید نشد (احتمالاً کندی challenge/شبکه) — نتیجهٔ نهایی renew تأیید نشده.

---

## 11) بکاپ

### خروجی خام (کوتاه)

```
/opt/falcon-admin-backups: 4x .tgz, newest 2026-12-09 (~7MB each) — local only
/var/lib/marzban: live db.sqlite3 + several .bak-* on same disk
cron/rsync/rclone off-server backup: not found (only dpkg-db-backup + cisia @reboot)
sqlite3 mode=ro PRAGMA integrity_check: ok
(note: used readonly URI instead of file copy to honor no-write rule)
```

**یافته:** بکاپ‌ها فقط روی همان دیسک‌اند، قدیمی‌تر از یک هفته برای admin، و هیچ روال off-server (rsync/rclone) دیده نشد. integrity DB فعلاً `ok` است.

---

## 12) تست سرعت (بی‌خطر)

### خروجی خام (کوتاه)

```
speedtest-cli: not found
iperf3: not found
ping 1.1.1.1: 20/20, 0% loss, avg ~6.9ms (min 6.5 / max 7.7)
mtr -rwzc 50 8.8.8.8: path via datapacket/cdn77 to dns.google, avg ~6.6ms last hop, 0% loss on visible hops
```

**یافته:** تأخیر خروجی سرور به اینترنت عالی است؛ ابزار speedtest نصب نیست پس throughput اندازه‌گیری نشد.

---

## جدول یافته‌ها

| شدت | مورد | توضیح کوتاه | پیشنهاد اصلاح (اجرا نشده) |
|-----|------|-------------|---------------------------|
| بحرانی | رسیدهای عمومی | Alias `/falcon-media/receipts/` با `Require all granted`؛ نام فایل حدس‌پذیر | حذف Alias عمومی؛ سرو فقط از view لاگین‌شده با URL امضاشده/تصادفی |
| بحرانی | SSH root+password | `permitrootlogin yes` + `passwordauthentication yes`؛ بدون fail2ban | فقط کلید؛ disable password/root؛ fail2ban/crowdsec؛ ideally non-root sudo |
| مهم | Hostهای مرده در ساب | hostهای 10/12/34/35(+legacy) فعال‌اند ولی listen نیست | disable/حذف hostهای بدون inbound زنده |
| مهم | Marzban از اینترنت | `/dashboard/` و `/api/` بدون محدودیت IP در Apache؛ اسکن `/api/.env` دیده شد | محدود کردن به IP ادمین یا VPN مدیریتی + reverse-auth |
| مهم | بکاپ فقط محلی | tgz/admin و bakهای marzban روی همان VPS؛ بدون off-site | بکاپ رمزشده روزانه به فضای خارجی + تست restore |
| مهم | Xray قدیمی | 25.12.8 در برابر latest 26.11.9؛ میانهٔ 26.10.31 امنیتی MPTCP | ارتقای کنترل‌شده Xray پس از استیج/بکاپ |
| مهم | بدون Swap + RAM کم | 1.9Gi بدون swap؛ چند سرویس Python | افزودن swap 1–2G و/یا ارتقای RAM؛ جدا کردن cisia در صورت امکان |
| مهم | سرویس‌ها با root | bot/admin/sub-inject به‌عنوان root | User/Group جدا + پرمیشن حداقل |
| مهم | BitTorrent بلاک نشده | routing فقط private/quic/udp443 | افزودن rule `protocol: ["bittorrent"] -> BLOCK` |
| مهم | LimitNOFILE نرم ۱۰۲۴ | ulimit کانتینر/پروسس Marzban پایین | `ulimits: nofile: 65535` در compose / systemd |
| جزئی | تگ Docker `:latest` | غیرقابل‌بازتولید؛ آپدیت ناگهانی | پین کردن digest/نسخه مشخص Marzban |
| جزئی | پورت UFW مرده | 8443/tcp و 443/udp باز بدون سرویس | بستن قوانین بلااستفاده |
| جزئی | HTTP/2 غیرفعال | `http2` module لود نشده | در صورت نیاز `a2enmod http2` (پس از تست Reality/ProxyProtocol) |
| جزئی | تناقض sysctl | `99-falcon-speed.conf` vs perf/bbr (fastopen/buffers) | یک فایل واحد و واضح نگه‌داشتن |
| جزئی | cisia خارج از systemd | screen@reboot + پوشه `777` | systemd unit + پرمیشن سخت‌گیرانه‌تر |
| جزئی | Hysteria disabled ولی UFW باز | سرویس خاموش، udp/443 allow | بستن udp/443 تا وقتی HY2 لازم نیست |
| جزئی | dry-run certbot | timeout؛ اطمینان از renew کامل نشد | تکرار dry-run در پنجرهٔ نگهداری |

---

## چیزهایی که چک نشد / ناقص ماند

| مورد | دلیل |
|------|------|
| لینک‌های واقعی `/sub/` یک کاربر | `SUDO_USERNAME/PASSWORD` داخل `/opt/marzban/.env` نبود؛ لاگین API ممکن نشد |
| `certbot renew --dry-run` کامل | Timeout بعد از ۱۸۰ ثانیه |
| `speedtest-cli` / `iperf3` | نصب نبود |
| `last` / `lastb` | باینری در PATH نبود |
| `PRAGMA` روی کپی فایل | برای رعایت قانون «هیچ فایلی ننویس» از `mode=ro` روی DB زنده استفاده شد (نتیجه: `ok`) |
| محتوای رسیدها | عمداً خوانده/نمایش داده نشد |
| مقدار سکرت‌ها | redact شدند |
| تأیید نهایی HTTP/2 روی کلاینت بیرونی | فقط وضعیت ماژول Apache بررسی شد |
| تأیید دسترسی ناشناس به یک URL رسید از اینترنت | تست مخرب/exploit انجام نشد؛ از روی کانفیگ Alias+Require نتیجه‌گیری شد |

---

## سوالات برای ادامه

1. آیا می‌خواهی در فاز بعد (با تأیید صریح) اول **بستن دسترسی عمومی رسیدها** را انجام دهیم؟
2. برای دسترسی Marzban/Admin، لیست IPهای مجاز ادمین را داری؟
3. بکاپ off-server مقصد مشخصی دارد (S3/Backblaze/سرور دیگر/rclone)؟
4. hostهای Fast Upload / XHTTP / 2096 را برای همیشه حذف کنیم یا بعداً برمی‌گردند؟
5. ارتقای Xray به `26.x` را در یک پنجرهٔ نگهداری کوتاه تأیید می‌کنی؟
6. سرویس `cisia_monitor` باید روی همین سرور بماند یا قابل انتقال است؟
