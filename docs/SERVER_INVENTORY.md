# Falcon VPN — Server & Marzban Inventory

> Snapshot از وضعیت زنده سرور — تاریخ برداشت: **2026-12-14**  
> Host: `185.202.113.159` / Domain: `falconplus.ir`

---

## 1. مشخصات سرور

| مورد | مقدار |
|------|--------|
| Hostname | `srv7938188929` |
| Public IP | `185.202.113.159` |
| OS | Ubuntu **26.04.1 LTS** (Resolute) |
| Kernel | `7.0.0-48-generic` x86_64 |
| CPU | 2 هسته |
| RAM | ~1.9 GB (بدون Swap) |
| Disk | 48 GB (`/` ≈ 11% استفاده) |
| Gateway | `185.202.113.254` |
| DNS | systemd-resolved (`127.0.0.53`) |
| دامنه | `falconplus.ir` → `185.202.113.159` |

---

## 2. پشته VPN (Marzban + Xray)

| لایه | جزئیات |
|------|--------|
| پنل | **Marzban 0.8.4** |
| Image | `gozargah/marzban:latest` |
| اجرای پنل | Docker Compose v5.8.1 — کانتینر `marzban-marzban-1` |
| مسیر نصب | `/opt/marzban` (`.env`, `docker-compose.yml`) |
| مسیر دیتا | `/var/lib/marzban` |
| دیتابیس | SQLite — `sqlite:////var/lib/marzban/db.sqlite3` |
| Core | **Xray 25.12.8** (`go1.25.5 linux/amd64`) |
| باینری Xray | `/var/lib/marzban/xray-core/xray` |
| Assets | `geoip.dat`, `geosite.dat` در همان پوشه |
| کانفیگ پایه | `/var/lib/marzban/xray_config.json` |
| Subscription prefix | `https://falconplus.ir` |
| API/UI داخلی | `127.0.0.1:8000` |

### متغیرهای مهم `.env` (بدون سکرت)

```
UVICORN_HOST="0.0.0.0"
UVICORN_PORT=8000
XRAY_JSON="/var/lib/marzban/xray_config.json"
XRAY_SUBSCRIPTION_URL_PREFIX="https://falconplus.ir"
XRAY_EXECUTABLE_PATH="/var/lib/marzban/xray-core/xray"
XRAY_ASSETS_PATH="/var/lib/marzban/xray-core"
SQLALCHEMY_DATABASE_URL = "sqlite:////var/lib/marzban/db.sqlite3"
```

> کلاینت‌ها داخل فایل JSON خالی‌اند؛ Marzban موقع استارت از DB با `include_db_users()` تزریق می‌کند.

### DNS / Outbound داخل Xray

- DNS: `1.1.1.1`, `8.8.8.8`, `localhost` — `queryStrategy: UseIPv4`
- Outbounds: `DIRECT`, `BLOCK`
- Log level: `warning`

---

## 3. Inboundهای فعال (listen واقعی)

الان فقط **دو inbound** روی پورت عمومی listen دارند.

### 3.1 `VLESS_REALITY_443` — مسیر اصلی مشتری

| فیلد | مقدار |
|------|--------|
| Protocol | VLESS |
| Port | **443/TCP** (`0.0.0.0`) |
| Network | TCP |
| Security | Reality |
| dest | `127.0.0.1:4443` (Apache سایت) |
| xver | `1` (PROXY protocol به Apache) |
| serverNames | `falconplus.ir`, `www.falconplus.ir` |
| publicKey (pbk) | `0q4r3BA0r7mJ4Sn5-Eyxrzsx_MxeHTU9ynZiFtXZ2Bc` |
| privateKey | `wEC7F3SplFqn6iReijMliskpgFqVKsudDEyfkX7CnFs` |
| shortIds | `aabbccddeeff0011`, `''`, `d6dca68da11bd51e`, `1234567890abcdef`, `1122334455667788` |
| flow کاربران | خالی (بدون XTLS vision) |

### 3.2 `VLESS_REALITY_2087` — مسیر جایگزین

| فیلد | مقدار |
|------|--------|
| Protocol | VLESS |
| Port | **2087/TCP** (`0.0.0.0`) |
| Network | TCP |
| Security | Reality |
| dest | `www.google.com:443` |
| xver | `0` |
| serverNames | `www.google.com`, `google.com`, `falconplus.ir`, `www.falconplus.ir` |
| pbk / shortIds | همان 443 |

### Tagهای موجود در DB ولی بدون listen فعلی

این‌ها در جدول `inbounds` / `hosts` هستند ولی در `xray_config.json` فعلی نیستند:

- `VLESS TCP REALITY` (قدیمی)
- `VMESS TCP REALITY`
- `TROJAN TCP REALITY`
- `SHADOWSOCKS TCP` / `Shadowsocks TCP`
- `VLESS_REALITY_2096`
- `VLESS_XHTTP_2088`
- `VLESS_REALITY_XHTTP_8443`

---

## 4. Hostهای سابسکریپشن (لینک مشتری)

### فعال و منطبق با inbound واقعی

| ID | Remark | Address | Port | Inbound | SNI | FP |
|----|--------|---------|------|---------|-----|-----|
| 37 | Falcon iOS/Android | `falconplus.ir` | 443 | `VLESS_REALITY_443` | `falconplus.ir` | chrome |
| 38 | Falcon IP | `{SERVER_IP}` | 443 | `VLESS_REALITY_443` | `falconplus.ir` | chrome |
| 36 | Falcon Alt 2087 | `falconplus.ir` | 2087 | `VLESS_REALITY_2087` | `www.google.com` | chrome |

### Hostهای دیگر در DB (inboundشان الان listen ندارد)

| ID | Remark | Inbound | Disabled |
|----|--------|---------|----------|
| 34 | Falcon Fast Upload | `VLESS_REALITY_XHTTP_8443` | خیر |
| 35 | Falcon Fast Upload IP | `VLESS_REALITY_XHTTP_8443` | خیر |
| 10 | Marz … | `VLESS_REALITY_2096` | خیر |
| 12 | Marz … | `VLESS_XHTTP_2088` | خیر |
| 2–7 | قالب‌های Marz قدیمی (VMESS/Trojan/SS/VLESS) | مربوط به tagهای قدیمی | یکی (`ws-main`) disabled |

---

## 5. وب، Apache و SSL

| مورد | مقدار |
|------|--------|
| Apache | **2.4.66** (Ubuntu) |
| HTTP | `*:80` — ACME + redirect دامنه به HTTPS |
| HTTPS داخلی | `127.0.0.1:4443` |
| ProxyProtocol | روشن (`RemoteIPProxyProtocol On`) — هماهنگ با Reality `xver=1` |
| Certificate | Let's Encrypt — `CN=falconplus.ir` |
| اعتبار Cert | 2026-12-07 → **2027-03-07** |
| مسیر Cert | `/etc/letsencrypt/live/falconplus.ir/` |
| VHost SSL | `/etc/apache2/sites-enabled/falconplus-ssl.conf` |
| VHost HTTP | `/etc/apache2/sites-enabled/falconplus.conf` |

### جریان ترافیک سایت

```
Browser → falconplus.ir:443
       → Xray Reality (fallback غیر-VPN)
       → Apache 127.0.0.1:4443 (TLS + PROXY protocol)
       → backendهای داخلی
```

### نقشه پروکسی Apache

| Path | Backend |
|------|---------|
| `/falcon/`, `/s/` | Falcon Admin → `127.0.0.1:8011` |
| `/dashboard/`, `/api/`, `/statics/`, `/assets/` | Marzban → `127.0.0.1:8000` |
| `/sub/` | falcon-sub-inject → `127.0.0.1:8012` |
| `/falcon-static/` | `/opt/falcon-admin/staticfiles/` |
| `/falcon-media/` | `/var/lib/falcon/media/receipts/` |
| `/.well-known/acme-challenge/` | Certbot (روی HTTP) |

Timeoutهای مهم روی 4443: `Timeout 20`, `KeepAliveTimeout 2`, `RequestReadTimeout header=10 body=20`.

---

## 6. سرویس‌های Falcon و سیستم

| Unit | وضعیت | نقش |
|------|--------|-----|
| `falcon-admin.service` | enabled / running | پنل Django — gunicorn روی `127.0.0.1:8011` |
| `falcon-bot.service` | enabled / running | ربات تلگرام — `/root/falcon-bot` |
| `falcon-sub-inject.service` | enabled / running | پردازش/تزریق ساب روی `127.0.0.1:8012` |
| `falcon-fq-bbr.service` | enabled | BBR + fq روی eth0؛ ECN/TFO خاموش |
| `falcon-mss-upload.service` | enabled | clampهای TCPMSS برای آپلود |
| `falcon-hysteria2.service` | **disabled** | Hysteria2 — نصب شده ولی خاموش |
| `apache2.service` | running | وب / Reality dest |
| `docker.service` | running | کانتینر Marzban |
| cron `falcon-443-guard` | هر ۲ دقیقه | گارد پورت 443 — `/usr/local/bin/falcon-443-guard.sh` |
| `cisia_monitor` | screen @reboot | مانیتور جدا — `/opt/cisia_monitor` |

### ExecStartهای مهم

```
# Admin
/opt/falcon-admin/.venv/bin/gunicorn config.wsgi:application \
  --bind 127.0.0.1:8011 --workers 1 --threads 4 --timeout 60

# Bot
/root/falcon-bot/venv/bin/python main.py

# Sub inject
/usr/bin/python3 /opt/falcon-sub-inject/app.py

# Hysteria2 (غیرفعال)
/opt/hysteria/hysteria server -c /opt/hysteria/config.yaml
```

---

## 7. پورت‌ها و فایروال (UFW)

### Listen واقعی

| پورت | Bind | سرویس |
|------|------|--------|
| 22 | public | SSH |
| 80 | public | Apache HTTP |
| 443/tcp | public | Xray VLESS Reality (+ fallback سایت) |
| 2087/tcp | public | Xray VLESS Reality alt |
| 4443 | `127.0.0.1` | Apache SSL (پشت Reality) |
| 8000 | `127.0.0.1` | Marzban |
| 8011 | `127.0.0.1` | Falcon Admin |
| 8012 | `127.0.0.1` | Sub-inject |

### قوانین UFW (incoming default: deny)

| Rule | توضیح |
|------|--------|
| 22/tcp | SSH |
| 80/tcp | HTTP |
| 443/tcp | Reality / سایت |
| 2087/tcp | Reality alt |
| 8443/tcp | مانده از XHTTP upload — الان سرویس listen ندارد |
| 443/udp | مانده از Hysteria2 — سرویس disabled |

---

## 8. پکیج‌ها و باینری‌های مرتبط

| پکیج / باینری | نسخه / مسیر |
|---------------|-------------|
| Docker CE | 29.10.1 |
| Docker Compose plugin | 5.8.1 |
| Apache2 | 2.4.66 |
| Certbot | 4.0.0 (+ `python3-certbot-apache`) |
| Xray | 25.12.8 — `/var/lib/marzban/xray-core/xray` |
| Hysteria | `/opt/hysteria/hysteria` (سرویس خاموش) |
| Python venv Admin | `/opt/falcon-admin/.venv` |
| Python venv Bot | `/root/falcon-bot/venv` |

---

## 9. مسیرهای مهم دیسک

```
/opt/marzban                 # compose + .env Marzban
/var/lib/marzban             # DB، xray_config، xray-core، بکاپ‌ها
/opt/falcon-admin            # پنل ادمین Django
/opt/falcon-admin-backups    # بکاپ tarball پنل
/opt/falcon-sub-inject       # ساب اینجکتور
/root/falcon-bot             # ربات تلگرام
/opt/hysteria                # HY2 (غیرفعال)
/opt/cisia_monitor           # مانیتور جدا
/var/lib/falcon/media        # رسانه‌ها / رسیدها
/var/www/html                # DocumentRoot ساده
/etc/letsencrypt/live/falconplus.ir/
/etc/apache2/sites-enabled/falconplus.conf
/etc/apache2/sites-enabled/falconplus-ssl.conf
/etc/systemd/system/falcon-*.service
/usr/local/bin/falcon-443-guard.sh
/usr/local/sbin/falcon-mss-upload.sh
```

حجم تقریبی:

| مسیر | حجم |
|------|-----|
| `/var/lib/marzban` | ~68 MB |
| `/opt/falcon-admin` | ~131 MB |
| `/var/lib/falcon` | ~12 MB |
| `/opt/marzban` | ~16 KB |

---

## 10. معماری کلی

```
┌─────────────────────────────────────────────────────────────┐
│                     Internet / Clients                      │
└───────────────┬─────────────────────────────┬───────────────┘
                │                             │
         VLESS Reality                 Browser HTTPS
         :443 / :2087                  falconplus.ir:443
                │                             │
                ▼                             ▼
        ┌───────────────┐            (همان پورت 443)
        │  Xray 25.12.8 │◄───────────────────┘
        │  (Marzban)    │     Reality auth → تونل VPN
        └───────┬───────┘     غیر-Reality → fallback
                │
                ├─ VPN traffic ──► DIRECT / اینترنت
                │
                └─ fallback ──► Apache 127.0.0.1:4443
                                      │
                    ┌─────────────────┼─────────────────┐
                    ▼                 ▼                 ▼
              :8011 Admin        :8000 Marzban      :8012 Sub
              (gunicorn)         (Docker)           (inject)

Telegram users ──► falcon-bot ──► Marzban API + Falcon Admin
```

---

## 11. نکات عملیاتی مهم

1. **فقط VLESS Reality روی 443 و 2087** مسیر واقعی مشتری است؛ HY2 و XHTTP فعلاً غیرفعال/بدون listen.
2. **Private key Reality** باید دقیقاً `…CnFs` بماند تا با `pbk` لینک‌های مشتری جور باشد.
3. **Apache 4443** باید `ProxyProtocol` روشن داشته باشد چون Reality با `xver=1` حرف می‌زند.
4. لینک‌های Host مربوط به inboundهای حذف‌شده از Xray (مثل 8443/XHTTP) تا بازگردانی inbound کار نمی‌کنند.
5. گارد `falcon-443-guard` هر ۲ دقیقه چک می‌کند که 443 سالم بماند.
6. بهینه‌سازی شبکه: BBR + fq + MSS clampهای آپلود از طریق سرویس‌های `falcon-fq-bbr` و `falcon-mss-upload`.

---

## 12. دستورات سریع چک سلامت

```bash
# سرویس‌ها
systemctl status falcon-admin falcon-bot falcon-sub-inject apache2
docker ps | grep marzban

# پورت‌ها
ss -lntp | grep -E ':(80|443|2087|4443|8000|8011|8012)\s'

# سایت از بیرونِ Xray (از خود سرور)
curl -skI https://falconplus.ir/ -o /dev/null -w '%{http_code}\n'

# Reality dest محلی (با PROXY protocol از Xray؛ مستقیم openssl ممکن است fail شود)
curl -skI https://127.0.0.1:4443/ -H 'Host: falconplus.ir' || true

# نسخه Xray
/var/lib/marzban/xray-core/xray version
```

---

*این فایل فقط مستند وضعیت است؛ برای تغییر کانفیگ، اول از `/var/lib/marzban` بکاپ بگیر.*
