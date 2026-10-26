"""کمیسیون رفرال — هر خرید موفق؛ موجودی فقط برای خرید VPN."""
from __future__ import annotations

import logging

from django.db import connection, transaction

from .models import BotSetting, BotUser, Order

logger = logging.getLogger(__name__)


def _setting_bool(value: str | None, default: bool = True) -> bool:
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def ensure_referral_schema() -> None:
    """ستون‌ها/جدول رفرال را در صورت نبودن می‌سازد (SQLite)."""
    with connection.cursor() as cur:
        cur.execute("PRAGMA table_info(users)")
        cols = {row[1] for row in cur.fetchall()}
        if "wallet_balance" not in cols:
            cur.execute("ALTER TABLE users ADD COLUMN wallet_balance INTEGER DEFAULT 0")
        if "referred_by" not in cols:
            cur.execute("ALTER TABLE users ADD COLUMN referred_by INTEGER")
        if "referral_percent" not in cols:
            cur.execute("ALTER TABLE users ADD COLUMN referral_percent INTEGER")
        cur.execute("PRAGMA table_info(orders)")
        order_cols = {row[1] for row in cur.fetchall()}
        if "referral_user_id" not in order_cols:
            cur.execute("ALTER TABLE orders ADD COLUMN referral_user_id INTEGER")
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS referral_rewards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL UNIQUE,
                buyer_id INTEGER NOT NULL,
                referrer_id INTEGER NOT NULL,
                amount INTEGER NOT NULL,
                percent INTEGER NOT NULL,
                created_at TEXT DEFAULT (datetime('now','localtime'))
            )
            """
        )


def get_referrer_percent(referrer_id: int) -> int:
    ensure_referral_schema()
    with connection.cursor() as cur:
        cur.execute(
            "SELECT referral_percent FROM users WHERE user_id = ?",
            [referrer_id],
        )
        row = cur.fetchone()
    if row and row[0] is not None:
        try:
            return max(0, min(100, int(row[0])))
        except (TypeError, ValueError):
            pass
    try:
        return max(0, min(100, int(str(BotSetting.get("referral_percent", "0") or "0").strip() or "0")))
    except ValueError:
        return 0


def credit_wallet(user_id: int, amount: int) -> None:
    ensure_referral_schema()
    with connection.cursor() as cur:
        cur.execute(
            """
            UPDATE users
            SET wallet_balance = COALESCE(wallet_balance, 0) + ?
            WHERE user_id = ?
            """,
            [int(amount), int(user_id)],
        )


def try_debit_wallet(user_id: int, amount: int) -> bool:
    ensure_referral_schema()
    amount = int(amount)
    if amount <= 0:
        return True
    with connection.cursor() as cur:
        cur.execute(
            """
            UPDATE users
            SET wallet_balance = wallet_balance - ?
            WHERE user_id = ? AND COALESCE(wallet_balance, 0) >= ?
            """,
            [amount, int(user_id), amount],
        )
        return cur.rowcount > 0


def apply_referral_reward(order_id: int) -> dict | None:
    ensure_referral_schema()
    order = Order.objects.filter(id=order_id).first()
    if not order or order.status != "paid":
        return None
    amount = int(order.amount or 0)
    if amount <= 0:
        return None
    buyer_id = int(order.user_id)

    with connection.cursor() as cur:
        cur.execute("SELECT id FROM referral_rewards WHERE order_id = ?", [order_id])
        if cur.fetchone():
            return None

    referrer_id = int(getattr(order, "referral_user_id", None) or 0)
    if referrer_id <= 0:
        buyer = BotUser.objects.filter(user_id=buyer_id).first()
        referrer_id = int(getattr(buyer, "referred_by", None) or 0) if buyer else 0
    if referrer_id <= 0 or referrer_id == buyer_id:
        return None
    if not BotUser.objects.filter(user_id=referrer_id).exists():
        return None

    if not _setting_bool(BotSetting.get("referral_enabled", "1"), True):
        return None
    percent = get_referrer_percent(referrer_id)
    if percent <= 0:
        return None
    commission = (amount * percent) // 100
    if commission <= 0:
        return None

    try:
        with transaction.atomic():
            with connection.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO referral_rewards (order_id, buyer_id, referrer_id, amount, percent)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    [order_id, buyer_id, referrer_id, commission, percent],
                )
                cur.execute(
                    """
                    UPDATE users
                    SET wallet_balance = COALESCE(wallet_balance, 0) + ?
                    WHERE user_id = ?
                    """,
                    [commission, referrer_id],
                )
    except Exception as exc:
        logger.warning("referral reward failed order=%s: %s", order_id, exc)
        return None

    return {
        "order_id": order_id,
        "buyer_id": buyer_id,
        "referrer_id": referrer_id,
        "amount": commission,
        "percent": percent,
    }
