"""شماره کارت‌های کارت‌به‌کارت — چند کارت فعال/غیرفعال."""
from __future__ import annotations

import re

from django.db import connection


def ensure_payment_cards_table() -> None:
    with connection.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS payment_cards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                number TEXT NOT NULL,
                holder TEXT NOT NULL DEFAULT '',
                bank TEXT NOT NULL DEFAULT '',
                is_active INTEGER NOT NULL DEFAULT 1,
                sort_order INTEGER NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now','localtime'))
            )
            """
        )
        cur.execute("PRAGMA table_info(payment_cards)")
        cols = {row[1] for row in cur.fetchall()}
        if "bank" not in cols:
            cur.execute(
                "ALTER TABLE payment_cards ADD COLUMN bank TEXT NOT NULL DEFAULT ''"
            )


def normalize_card_number(raw: str) -> str:
    digits = re.sub(r"\D+", "", raw or "")
    return digits


def format_card_number(digits: str) -> str:
    digits = normalize_card_number(digits)
    if len(digits) == 16:
        return "-".join(digits[i : i + 4] for i in range(0, 16, 4))
    return digits


def migrate_legacy_single_card() -> None:
    """اگر فقط کارت قدیمی در تنظیمات باشد، یک‌بار به جدول منتقل می‌شود."""
    from .models import BotSetting, PaymentCard

    ensure_payment_cards_table()
    if PaymentCard.objects.exists():
        return
    number = normalize_card_number(BotSetting.get("card_number", ""))
    holder = (BotSetting.get("card_holder", "") or "").strip()
    if not number:
        return
    PaymentCard.objects.create(
        number=number,
        holder=holder,
        is_active=True,
        sort_order=1,
    )
