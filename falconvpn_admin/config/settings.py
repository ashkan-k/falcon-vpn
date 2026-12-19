"""
Django settings — پنل ادمین Falcon VPN
"""
from pathlib import Path
import os

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

SECRET_KEY = os.getenv(
    "DJANGO_SECRET_KEY",
    "django-insecure-change-me-in-production-falconvpn-admin",
)
DEBUG = os.getenv("DJANGO_DEBUG", "0") == "1"
ALLOWED_HOSTS = [
    h.strip()
    for h in os.getenv(
        "DJANGO_ALLOWED_HOSTS",
        "76.13.146.52,ashkanmasoumian.com,localhost,127.0.0.1",
    ).split(",")
    if h.strip()
]

CSRF_TRUSTED_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "DJANGO_CSRF_TRUSTED_ORIGINS",
        "https://ashkanmasoumian.com,http://ashkanmasoumian.com,http://76.13.146.52:8001,https://76.13.146.52:8001,http://localhost:8001,http://127.0.0.1:8001,http://localhost:8000,http://127.0.0.1:8000",
    ).split(",")
    if o.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "panel",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "panel.request_context.CurrentRequestMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "panel.context.panel_flags",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# همان فایل SQLite مشترک با ربات
_default_db = BASE_DIR.parent / "data" / "bot.db"
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": Path(os.getenv("DB_PATH", str(_default_db))),
        "OPTIONS": {
            "timeout": 30,
        },
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "fa-ir"
TIME_ZONE = "Asia/Tehran"
USE_I18N = True
USE_TZ = True

STATIC_URL = os.getenv("STATIC_URL", "/falcon-static/")
STATIC_ROOT = BASE_DIR / "staticfiles"
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
STATICFILES_DIRS = [BASE_DIR / "static"]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "panel:login"
LOGIN_REDIRECT_URL = "panel:dashboard"
LOGOUT_REDIRECT_URL = "panel:login"

# رسانه مشترک با ربات (رسیدها)
MEDIA_URL = "/media/"
MEDIA_ROOT = Path(
    os.getenv(
        "MEDIA_ROOT",
        str(BASE_DIR.parent / "media"),
    )
)

# توکن ربات برای ارسال همگانی از پنل
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
# برای ساخت لینک‌های ردیابی کمپین (باید با BOT_USERNAME ربات یکی باشد)
BOT_USERNAME = (os.getenv("BOT_USERNAME") or "FalconVPNs_bot").lstrip("@").strip()


def _telegram_id_list(name: str) -> list[int]:
    raw = (os.getenv(name) or "").replace(";", ",")
    result: list[int] = []
    for part in raw.split(","):
        value = part.strip()
        if value.isdigit():
            result.append(int(value))
    return result


# ادمین‌های تلگرام برای اطلاع‌رسانی «سفارش توسط ادمین دیگر بررسی شد»
ADMIN_IDS = _telegram_id_list("ADMIN_IDS") or _telegram_id_list("ALERT_ADMIN_IDS")
NOTIFY_IDS = (
    _telegram_id_list("NOTIFY_IDS")
    or _telegram_id_list("ALERT_ADMIN_IDS")
    or ADMIN_IDS
)

# کلید امضای لینک صفحه راهنمای اتصال (باید با GUIDE_SECRET ربات یکی باشد)
GUIDE_SECRET = os.getenv("GUIDE_SECRET", "falcon-guide-dev-secret")

# Marzban (فعال‌سازی از پنل)
MARZBAN_URL = os.getenv("MARZBAN_URL", "")
MARZBAN_USERNAME = os.getenv("MARZBAN_USERNAME", "")
MARZBAN_PASSWORD = os.getenv("MARZBAN_PASSWORD", "")
# فقط خواندن لاگ عملیاتی؛ مسیر خالی یعنی جستجوی پیش‌فرض روی سرور
MARZBAN_DB_PATH = os.getenv("MARZBAN_DB_PATH", "/var/lib/marzban/db.sqlite3")
XRAY_ACCESS_LOG = os.getenv("XRAY_ACCESS_LOG", "/var/log/xray/access.log")

# عنوان پنل ادمین Django (مسیر /falcon/admin/)
ADMIN_SITE_HEADER = "Falcon VPN"
ADMIN_SITE_TITLE = "Falcon VPN Admin"
ADMIN_INDEX_TITLE = "داشبورد"
