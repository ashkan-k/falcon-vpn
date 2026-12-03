"""همگام‌سازی ستون‌های اختیاری جداول مشترک با ربات (managed=False)."""
from __future__ import annotations

import logging

from django.db import connection

logger = logging.getLogger(__name__)

# همان ALTERهایی که ربات در database._ensure_schema می‌زند
ORDERS_OPTIONAL_COLUMNS: dict[str, str] = {
    "receipt_file": "ALTER TABLE orders ADD COLUMN receipt_file TEXT",
    "receipt_note": "ALTER TABLE orders ADD COLUMN receipt_note TEXT",
    "admin_note": "ALTER TABLE orders ADD COLUMN admin_note TEXT",
    "reviewed_at": "ALTER TABLE orders ADD COLUMN reviewed_at TEXT",
    "discount_code": "ALTER TABLE orders ADD COLUMN discount_code TEXT",
    "config_name": "ALTER TABLE orders ADD COLUMN config_name TEXT",
    "server_id": "ALTER TABLE orders ADD COLUMN server_id INTEGER",
    "reseller_user_id": "ALTER TABLE orders ADD COLUMN reseller_user_id INTEGER",
    "referral_user_id": "ALTER TABLE orders ADD COLUMN referral_user_id INTEGER",
    "refunded": "ALTER TABLE orders ADD COLUMN refunded INTEGER DEFAULT 0",
    "renew_username": "ALTER TABLE orders ADD COLUMN renew_username TEXT",
    "quantity": "ALTER TABLE orders ADD COLUMN quantity INTEGER DEFAULT 1",
    "unit_price": "ALTER TABLE orders ADD COLUMN unit_price INTEGER",
    "kind": "ALTER TABLE orders ADD COLUMN kind TEXT DEFAULT 'service'",
    "reviewed_by": "ALTER TABLE orders ADD COLUMN reviewed_by INTEGER",
    "extra_gb": "ALTER TABLE orders ADD COLUMN extra_gb INTEGER DEFAULT 0",
    "config_names": "ALTER TABLE orders ADD COLUMN config_names TEXT",
}


USERS_OPTIONAL_COLUMNS: dict[str, str] = {
    "trial_used": "ALTER TABLE users ADD COLUMN trial_used INTEGER DEFAULT 0",
}


def ensure_shared_schema() -> None:
    """ستون‌های گم‌شدهٔ SQLite مشترک را اضافه می‌کند تا پنل لوکال مثل سرور بالا بیاید."""
    try:
        with connection.cursor() as cur:
            cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='orders'"
            )
            if not cur.fetchone():
                return
            cur.execute("PRAGMA table_info(orders)")
            cols = {row[1] for row in cur.fetchall()}
            for col, ddl in ORDERS_OPTIONAL_COLUMNS.items():
                if col not in cols:
                    cur.execute(ddl)
                    logger.info("ستون orders.%s اضافه شد", col)

            cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='users'"
            )
            if cur.fetchone():
                cur.execute("PRAGMA table_info(users)")
                user_cols = {row[1] for row in cur.fetchall()}
                for col, ddl in USERS_OPTIONAL_COLUMNS.items():
                    if col not in user_cols:
                        cur.execute(ddl)
                        logger.info("ستون users.%s اضافه شد", col)
    except Exception:
        logger.exception("همگام‌سازی اسکیمای مشترک ناموفق بود")
