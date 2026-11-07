"""تنظیمات تست: جداول از مدل‌ها ساخته می‌شوند تا مهاجرت‌های میراثی (جداول unmanaged) لازم نباشند."""
from config.settings import *  # noqa: F403

MIGRATION_MODULES = {"panel": None}
