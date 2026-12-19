"""لایه دیتابیس با SQLite (aiosqlite)"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import aiosqlite

logger = logging.getLogger(__name__)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT NULL,
    first_name TEXT NULL,
    marzban_username TEXT NULL,
    created_at TEXT DEFAULT (datetime('now','localtime')),
    is_admin INTEGER DEFAULT 0,
    is_banned INTEGER DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_users_marzban ON users(marzban_username);
CREATE INDEX IF NOT EXISTS idx_users_banned ON users(is_banned);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    plan_name TEXT NOT NULL,
    amount INTEGER NOT NULL,
    payment_method TEXT NULL,
    status TEXT DEFAULT 'pending',
    created_at TEXT DEFAULT (datetime('now','localtime')),
    receipt_file TEXT NULL,
    receipt_note TEXT NULL,
    admin_note TEXT NULL,
    reviewed_at TEXT NULL,
    reviewed_by INTEGER NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_orders_user_id ON orders(user_id);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);

CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    payment_type TEXT NOT NULL,
    reference_id TEXT NULL,
    status TEXT DEFAULT 'pending',
    created_at TEXT DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_payments_order_id ON payments(order_id);

CREATE TABLE IF NOT EXISTS plans (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    data_limit_gb INTEGER NOT NULL,
    days INTEGER NOT NULL DEFAULT 30,
    price INTEGER NOT NULL,
    emoji TEXT DEFAULT '⚡',
    is_active INTEGER DEFAULT 1,
    sort_order INTEGER DEFAULT 0,
    category TEXT DEFAULT 'volume',
    months INTEGER DEFAULT 1,
    bot_only INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS bot_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL DEFAULT '',
    updated_at TEXT DEFAULT (datetime('now','localtime'))
);
"""

# منبع ورود کاربران — پنل (panel/acquisition.py) همین DDL را دارد
ACQUISITION_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS user_acquisition (
    user_id INTEGER PRIMARY KEY,
    source_kind TEXT NOT NULL,
    campaign_code TEXT NULL,
    referrer_id INTEGER NULL,
    start_payload TEXT NULL,
    created_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE INDEX IF NOT EXISTS idx_acq_kind ON user_acquisition(source_kind);
CREATE INDEX IF NOT EXISTS idx_acq_campaign ON user_acquisition(campaign_code);

CREATE TABLE IF NOT EXISTS start_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    source_kind TEXT NOT NULL,
    campaign_code TEXT NULL,
    start_payload TEXT NULL,
    is_new_user INTEGER NOT NULL DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE INDEX IF NOT EXISTS idx_start_events_campaign ON start_events(campaign_code, created_at);
CREATE INDEX IF NOT EXISTS idx_start_events_created ON start_events(created_at);
"""

DEFAULT_PLANS = [
    # data_limit_gb=0 برای آزمایشی؛ حجم واقعی ۵۰۰MB در utils.plans_meta اعمال می‌شود
    ("plan_trial_500m", "تست رایگان ۵۰۰ مگابایت", 0, 3, 0, "🎁", 0),
    ("plan_5g", "۵ گیگابایت — ۱ ماهه", 5, 30, 15_000, "🌱", 1),
    ("plan_10g", "۱۰ گیگابایت — ۱ ماهه", 10, 30, 30_000, "⚡", 2),
    ("plan_15g", "۱۵ گیگابایت — ۱ ماهه", 15, 30, 45_000, "🚀", 3),
    ("plan_20g", "۲۰ گیگابایت — ۱ ماهه", 20, 30, 60_000, "🔥", 4),
    ("plan_30g", "۳۰ گیگابایت — ۱ ماهه", 30, 30, 90_000, "💎", 5),
    ("plan_40g", "۴۰ گیگابایت — ۱ ماهه", 40, 30, 120_000, "🎯", 6),
    ("plan_50g", "۵۰ گیگابایت — ۱ ماهه", 50, 30, 150_000, "⭐", 7),
    ("plan_75g", "۷۵ گیگابایت — ۱ ماهه", 75, 30, 225_000, "🚀", 8),
    ("plan_100g", "۱۰۰ گیگابایت — ۱ ماهه", 100, 30, 300_000, "👑", 9),
    ("plan_150g", "۱۵۰ گیگابایت — ۱ ماهه", 150, 30, 450_000, "💠", 10),
    ("plan_200g", "۲۰۰ گیگابایت — ۱ ماهه", 200, 30, 600_000, "🏆", 11),
]

# کلیدها و مقادیر پیش‌فرض تنظیمات ربات
DEFAULT_SETTINGS: dict[str, str] = {
    "shop_enabled": "1",
    "online_payment_enabled": "1",
    "card_payment_enabled": "1",
    "card_number": "",
    "card_holder": "",
    "support_username": "@FalconVPN_Support",
    "support_email": "support@falconvpn.com",
    "support_text": "",
    "welcome_message": (
        "🦅 <b>به Falcon VPN خوش آمدید!</b>\n\n"
        "سلام {name} عزیز 👋\n\n"
        "با ما اینترنت آزاد، سریع و امن رو تجربه کنید.\n\n"
        "🎁 <b>هدیه خوش‌آمدگویی:</b> یک‌بار می‌توانید "
        "<b>۵۰۰ مگابایت تست رایگان</b> بگیرید و کیفیت سرویس را امتحان کنید "
        "— از دکمه «تست رایگان ۵۰۰ مگ» در منو استفاده کنید.\n\n"
        "از منوی پایین گزینه مورد نظرتون رو انتخاب کنید:"
    ),
    "help_message": "",
    "maintenance_mode": "0",
    "maintenance_message": "🛠 ربات موقتاً در حال به‌روزرسانی است. لطفاً کمی بعد دوباره تلاش کنید.",
    "zarinpal_merchant": "",
    "wp_site_url": "",
    "wp_sync_secret": "",
    "referral_enabled": "1",
    "referral_percent": "10",
    "guide_button_enabled": "0",
    "volume_price_per_gb": "3000",
}


class Database:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self._conn: Optional[aiosqlite.Connection] = None

    async def connect(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(self.db_path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute("PRAGMA foreign_keys = ON")
        await self._conn.execute("PRAGMA journal_mode = WAL")
        await self._ensure_schema()
        logger.info("دیتابیس SQLite متصل شد: %s", self.db_path)

    async def _ensure_schema(self) -> None:
        assert self._conn is not None
        await self._conn.executescript(SCHEMA_SQL)
        await self._conn.commit()

        # ستون‌های اختیاری (اگر دیتابیس قدیمی بود)
        cur = await self._conn.execute("PRAGMA table_info(orders)")
        cols = {row[1] for row in await cur.fetchall()}
        alters = {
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
        for col, ddl in alters.items():
            if col not in cols:
                await self._conn.execute(ddl)
                logger.info("ستون orders.%s اضافه شد", col)

        cur = await self._conn.execute("PRAGMA table_info(plans)")
        plan_cols = {row[1] for row in await cur.fetchall()}
        plan_alters = {
            "category": "ALTER TABLE plans ADD COLUMN category TEXT DEFAULT 'volume'",
            "months": "ALTER TABLE plans ADD COLUMN months INTEGER DEFAULT 1",
            "bot_only": "ALTER TABLE plans ADD COLUMN bot_only INTEGER DEFAULT 0",
        }
        for col, ddl in plan_alters.items():
            if col not in plan_cols:
                await self._conn.execute(ddl)
                logger.info("ستون plans.%s اضافه شد", col)

        cur = await self._conn.execute("PRAGMA table_info(users)")
        user_cols = {row[1] for row in await cur.fetchall()}
        user_alters = {
            "wallet_balance": "ALTER TABLE users ADD COLUMN wallet_balance INTEGER DEFAULT 0",
            "referred_by": "ALTER TABLE users ADD COLUMN referred_by INTEGER",
            "referral_percent": "ALTER TABLE users ADD COLUMN referral_percent INTEGER",
            "trial_used": "ALTER TABLE users ADD COLUMN trial_used INTEGER DEFAULT 0",
            "trial_credit": "ALTER TABLE users ADD COLUMN trial_credit INTEGER DEFAULT 0",
            "invite_rewarded": "ALTER TABLE users ADD COLUMN invite_rewarded INTEGER DEFAULT 0",
        }
        for col, ddl in user_alters.items():
            if col not in user_cols:
                await self._conn.execute(ddl)
                logger.info("ستون users.%s اضافه شد", col)

        await self._conn.execute(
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
        await self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS panel_volume_gift (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                campaign TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                token TEXT NOT NULL UNIQUE,
                gb INTEGER NOT NULL DEFAULT 5,
                status TEXT NOT NULL DEFAULT 'pending',
                applied_usernames TEXT NOT NULL DEFAULT '',
                created_at TEXT DEFAULT (datetime('now','localtime')),
                claimed_at TEXT,
                UNIQUE(campaign, user_id)
            )
            """
        )
        await self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_volume_gift_token ON panel_volume_gift(token)"
        )
        await self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_volume_gift_user ON panel_volume_gift(user_id, campaign)"
        )
        await self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_referral_referrer ON referral_rewards(referrer_id)"
        )
        await self._conn.execute(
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
        cur = await self._conn.execute("PRAGMA table_info(payment_cards)")
        card_cols = {row[1] for row in await cur.fetchall()}
        if "bank" not in card_cols:
            await self._conn.execute(
                "ALTER TABLE payment_cards ADD COLUMN bank TEXT NOT NULL DEFAULT ''"
            )
        await self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS wallet_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount INTEGER NOT NULL,
                kind TEXT NOT NULL DEFAULT 'other',
                description TEXT NOT NULL DEFAULT '',
                created_at TEXT DEFAULT (datetime('now','localtime'))
            )
            """
        )
        await self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_wallet_tx_user ON wallet_transactions(user_id)"
        )
        await self._conn.executescript(ACQUISITION_SCHEMA_SQL)
        await self._conn.commit()
        await self._seed_default_plans()
        await self._seed_catalog_plans()
        await self._seed_default_settings()
        await self._migrate_legacy_payment_card()

    async def _seed_default_plans(self) -> None:
        """فقط پلن‌هایی که هنوز نیستند اضافه می‌شوند؛ قیمت فعلی دست نمی‌خورد."""
        inserted = False
        for plan_id, name, gb, days, price, emoji, sort_order in DEFAULT_PLANS:
            row = await self._fetchone("SELECT id FROM plans WHERE id = ?", (plan_id,))
            if row:
                continue
            if plan_id == "plan_15g":
                await self._execute(
                    "UPDATE plans SET sort_order = 5 WHERE id = 'plan_30g' AND sort_order = 4"
                )
                await self._execute(
                    "UPDATE plans SET sort_order = sort_order + 1 WHERE id = 'plan_20g' AND sort_order = 3"
                )
            try:
                await self._execute(
                    """
                    INSERT OR IGNORE INTO plans (id, name, data_limit_gb, days, price, emoji, is_active, sort_order)
                    VALUES (?, ?, ?, ?, ?, ?, 1, ?)
                    """,
                    (plan_id, name, gb, days, price, emoji, sort_order),
                )
            except Exception:
                logger.exception("ثبت پلن پیش‌فرض %s ناموفق بود", plan_id)
                continue
            inserted = True
        if inserted:
            logger.info("پلن‌های پیش‌فرضِ جاافتاده در دیتابیس ثبت شدند")

    async def _seed_catalog_plans(self) -> None:
        """کاتالوگ خرید سرویس (حجمی/نامحدود) — فقط یک‌بار درج می‌شود."""
        from utils.catalog import (
            CATALOG_SEED,
            CATEGORY_UNLIMITED,
            CATEGORY_VOLUME,
            TRIAL_5G_DAYS,
            TRIAL_5G_GB,
            TRIAL_5G_PLAN_ID,
            catalog_plan_name,
        )

        for index, (plan_id, gb, months, days, price, emoji) in enumerate(CATALOG_SEED):
            category = CATEGORY_UNLIMITED if plan_id.startswith("unl_") else CATEGORY_VOLUME
            name = catalog_plan_name(category, months, gb)
            await self._execute(
                """
                INSERT INTO plans (
                    id, name, data_limit_gb, days, price, emoji,
                    is_active, sort_order, category, months, bot_only
                )
                VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, ?, 1)
                ON CONFLICT(id) DO UPDATE SET
                    category = excluded.category,
                    months = excluded.months,
                    bot_only = 1
                """,
                (plan_id, name, gb, days, price, emoji, 100 + index, category, months),
            )

        await self._execute(
            """
            INSERT INTO plans (
                id, name, data_limit_gb, days, price, emoji,
                is_active, sort_order, category, months, bot_only
            )
            VALUES (?, ?, ?, ?, 0, ?, 0, 0, 'trial', 0, 1)
            ON CONFLICT(id) DO UPDATE SET bot_only = 1, category = 'trial'
            """,
            (TRIAL_5G_PLAN_ID, "تست هدیه ۵ گیگابایت", TRIAL_5G_GB, TRIAL_5G_DAYS, "🎁"),
        )
        await self._execute(
            "UPDATE plans SET bot_only = 1, category = 'trial' WHERE id = 'plan_trial_500m'"
        )
        await self._apply_volume_pricing_once()

    async def _apply_volume_pricing_once(self) -> None:
        """یک‌بار همهٔ پلن‌های حجمی را روی قیمت تنظیم‌شده (پیش‌فرض ۳٬۰۰۰ تومان/گیگ) تنظیم می‌کند.

        قیمت از تنظیم volume_price_per_gb خوانده می‌شود؛ اگر پرچم روی این قیمت اعمال شده باشد، دوباره اعمال نمی‌شود.
        """
        try:
            per_gb = int(await self.get_setting("volume_price_per_gb", "") or 3000)
        except Exception:
            per_gb = 3000
        flag = f"volume_pricing_applied_{per_gb}"
        try:
            applied = await self.get_setting(flag, "")
        except Exception:
            applied = ""
        if str(applied).strip() == "1":
            return
        try:
            await self._execute(
                """
                UPDATE plans
                   SET price = data_limit_gb * ?
                 WHERE category = 'volume' AND data_limit_gb > 0
                """,
                (per_gb,),
            )
            await self.set_setting(flag, "1")
        except Exception:
            logger.warning("اعمال قیمت حجمی %s تومان/گیگ ناموفق بود", per_gb, exc_info=True)

    async def _seed_default_settings(self) -> None:
        """فقط کلیدهای گم‌شده را از پیش‌فرض پر می‌کند (مقادیر موجود را عوض نمی‌کند)."""
        from config import CARD_HOLDER, CARD_NUMBER, SUPPORT_EMAIL, SUPPORT_USERNAME

        defaults = dict(DEFAULT_SETTINGS)
        if CARD_NUMBER:
            defaults["card_number"] = CARD_NUMBER
        if CARD_HOLDER:
            defaults["card_holder"] = CARD_HOLDER
        if SUPPORT_USERNAME:
            defaults["support_username"] = SUPPORT_USERNAME
        if SUPPORT_EMAIL:
            defaults["support_email"] = SUPPORT_EMAIL

        for key, value in defaults.items():
            existing = await self._fetchone(
                "SELECT key FROM bot_settings WHERE key = ?", (key,)
            )
            if existing:
                continue
            await self._execute(
                "INSERT INTO bot_settings (key, value) VALUES (?, ?)",
                (key, value),
            )
        logger.info("تنظیمات پیش‌فرض ربات آماده شد")

    async def _migrate_legacy_payment_card(self) -> None:
        """کارت تکی قدیمی را یک‌بار به جدول چندکارته منتقل می‌کند."""
        existing = await self._fetchone("SELECT id FROM payment_cards LIMIT 1")
        if existing:
            return
        number = await self.get_setting("card_number", "")
        holder = await self.get_setting("card_holder", "")
        digits = "".join(ch for ch in number if ch.isdigit())
        if len(digits) < 16:
            return
        await self._execute(
            """
            INSERT INTO payment_cards (number, holder, is_active, sort_order)
            VALUES (?, ?, 1, 1)
            """,
            (digits, (holder or "").strip()),
        )
        logger.info("کارت قدیمی به جدول payment_cards منتقل شد")

    @staticmethod
    def format_card_number(digits: str) -> str:
        raw = "".join(ch for ch in (digits or "") if ch.isdigit())
        if len(raw) == 16:
            return "-".join(raw[i : i + 4] for i in range(0, 16, 4))
        return raw or (digits or "")

    async def get_active_payment_cards(self) -> list[dict]:
        rows = await self._fetchall(
            """
            SELECT id, number, holder, bank FROM payment_cards
            WHERE is_active = 1
            ORDER BY sort_order ASC, id ASC
            """
        )
        return [
            {
                "id": int(r["id"]),
                "number": self.format_card_number(r["number"]),
                "holder": (r.get("holder") or "").strip(),
                "bank": (r.get("bank") or "").strip(),
            }
            for r in rows
        ]

    async def pick_random_payment_card(self) -> dict | None:
        import random

        cards = await self.get_active_payment_cards()
        if not cards:
            return None
        return random.choice(cards)

    async def close(self) -> None:
        if self._conn:
            await self._conn.close()
            self._conn = None

    async def _fetchone(self, query: str, params: tuple = ()) -> Optional[dict]:
        assert self._conn is not None
        async with self._conn.execute(query, params) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None

    async def _fetchall(self, query: str, params: tuple = ()) -> list[dict]:
        assert self._conn is not None
        async with self._conn.execute(query, params) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    async def _execute(self, query: str, params: tuple = ()) -> int:
        assert self._conn is not None
        cur = await self._conn.execute(query, params)
        await self._conn.commit()
        return cur.lastrowid or cur.rowcount

    # ───── users ─────

    async def get_user(self, user_id: int) -> Optional[dict]:
        return await self._fetchone(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        )

    async def create_user(
        self, user_id: int, username: str | None, first_name: str | None
    ) -> None:
        await self._execute(
            """
            INSERT INTO users (user_id, username, first_name, wallet_balance, trial_used)
            VALUES (?, ?, ?, 0, 0)
            ON CONFLICT(user_id) DO UPDATE SET
                username = COALESCE(excluded.username, users.username),
                first_name = COALESCE(excluded.first_name, users.first_name)
            """,
            (user_id, username, first_name),
        )

    async def has_used_trial(self, user_id: int) -> bool:
        user = await self.get_user(user_id)
        if user and int(user.get("trial_used") or 0):
            return True
        from utils.plans_meta import TRIAL_PLAN_ID

        row = await self._fetchone(
            """
            SELECT COUNT(*) AS c FROM orders
            WHERE user_id = ? AND plan_name = ? AND status = 'paid'
            """,
            (user_id, TRIAL_PLAN_ID),
        )
        return bool(row and int(row["c"] or 0) > 0)

    async def mark_trial_used(self, user_id: int) -> None:
        await self._execute(
            "UPDATE users SET trial_used = 1 WHERE user_id = ?",
            (user_id,),
        )

    async def get_trial_credit(self, user_id: int) -> int:
        user = await self.get_user(user_id)
        return max(0, int((user or {}).get("trial_credit") or 0))

    async def add_trial_credit(self, user_id: int, delta: int = 1) -> int:
        await self._execute(
            "UPDATE users SET trial_credit = COALESCE(trial_credit, 0) + ? WHERE user_id = ?",
            (int(delta), user_id),
        )
        return await self.get_trial_credit(user_id)

    async def consume_trial_credit(self, user_id: int) -> bool:
        """یک تست هدیه را مصرف می‌کند (اتمیک)."""
        assert self._conn is not None
        cur = await self._conn.execute(
            """
            UPDATE users SET trial_credit = trial_credit - 1
            WHERE user_id = ? AND COALESCE(trial_credit, 0) > 0
            """,
            (user_id,),
        )
        await self._conn.commit()
        return cur.rowcount > 0

    async def credit_inviter_once(self, invitee_id: int) -> int | None:
        """برای هر کاربر دعوت‌شده فقط یک‌بار به دعوت‌کننده تست هدیه می‌دهد."""
        invitee = await self.get_user(invitee_id)
        if not invitee:
            return None
        referrer_id = int(invitee.get("referred_by") or 0)
        if referrer_id <= 0 or referrer_id == invitee_id:
            return None
        if int(invitee.get("invite_rewarded") or 0):
            return None
        if not await self.get_user(referrer_id):
            return None
        updated = await self._execute(
            """
            UPDATE users SET invite_rewarded = 1
            WHERE user_id = ? AND COALESCE(invite_rewarded, 0) = 0
            """,
            (invitee_id,),
        )
        if not updated:
            return None
        await self.add_trial_credit(referrer_id, 1)
        return referrer_id

    async def set_referred_by(self, user_id: int, referrer_id: int) -> bool:
        """آخرین معرف را روی کاربر ذخیره می‌کند (پاداش از روی هر سفارش جدا حساب می‌شود)."""
        if user_id == referrer_id or referrer_id <= 0:
            return False
        user = await self.get_user(user_id)
        if not user:
            return False
        referrer = await self.get_user(referrer_id)
        if not referrer:
            return False
        await self._execute(
            "UPDATE users SET referred_by = ? WHERE user_id = ?",
            (referrer_id, user_id),
        )
        refreshed = await self.get_user(user_id)
        return bool(refreshed and int(refreshed.get("referred_by") or 0) == referrer_id)

    async def record_start_source(self, user_id: int, source: dict) -> bool:
        """قبل از ثبت‌نام صدا زده می‌شود؛ منبع فقط برای کاربر جدید ثبت می‌شود (اولین ورود).

        خروجی True یعنی کاربر جدید بود. ورود دوبارهٔ کاربر قدیمی با لینک فقط در start_events می‌آید.
        """
        is_new = await self.get_user(user_id) is None
        kind = source.get("kind") or "direct"
        code = source.get("code")
        payload = source.get("payload")
        if is_new:
            await self._execute(
                """
                INSERT OR IGNORE INTO user_acquisition
                    (user_id, source_kind, campaign_code, referrer_id, start_payload)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, kind, code, source.get("referrer_id"), payload),
            )
        if is_new or payload:
            await self._execute(
                """
                INSERT INTO start_events
                    (user_id, source_kind, campaign_code, start_payload, is_new_user)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, kind, code, payload, 1 if is_new else 0),
            )
        return is_new

    async def get_user_acquisition(self, user_id: int) -> Optional[dict]:
        return await self._fetchone(
            "SELECT * FROM user_acquisition WHERE user_id = ?", (user_id,)
        )

    async def count_services(self, user_id: int) -> int:
        """تعداد سرویس‌های خریداری‌شده (با احتساب تعداد هر سفارش)."""
        row = await self._fetchone(
            """
            SELECT COALESCE(SUM(MAX(COALESCE(quantity, 1), 1)), 0) AS c
            FROM orders
            WHERE user_id = ? AND status = 'paid' AND amount > 0
              AND COALESCE(kind, 'service') = 'service'
            """,
            (user_id,),
        )
        return int(row["c"]) if row else 0

    async def count_paid_orders(self, user_id: int, exclude_order_id: int | None = None) -> int:
        if exclude_order_id:
            row = await self._fetchone(
                """
                SELECT COUNT(*) AS c FROM orders
                WHERE user_id = ? AND status = 'paid' AND amount > 0 AND id != ?
                """,
                (user_id, exclude_order_id),
            )
        else:
            row = await self._fetchone(
                """
                SELECT COUNT(*) AS c FROM orders
                WHERE user_id = ? AND status = 'paid' AND amount > 0
                """,
                (user_id,),
            )
        return int(row["c"]) if row else 0

    async def get_wallet(self, user_id: int) -> int:
        user = await self.get_user(user_id)
        return int((user or {}).get("wallet_balance") or 0)

    async def add_wallet(
        self,
        user_id: int,
        delta: int,
        *,
        kind: str = "other",
        description: str = "",
    ) -> int:
        delta = int(delta)
        if delta:
            await self._execute(
                "UPDATE users SET wallet_balance = COALESCE(wallet_balance, 0) + ? WHERE user_id = ?",
                (delta, user_id),
            )
            await self.record_wallet_tx(user_id, delta, kind, description)
        return await self.get_wallet(user_id)

    async def record_wallet_tx(
        self, user_id: int, amount: int, kind: str = "other", description: str = ""
    ) -> int:
        return await self._execute(
            """
            INSERT INTO wallet_transactions (user_id, amount, kind, description)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, int(amount), kind, (description or "")[:200]),
        )

    async def list_wallet_tx(self, user_id: int, limit: int = 10) -> list[dict]:
        return await self._fetchall(
            """
            SELECT amount, kind, description, created_at
            FROM wallet_transactions
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, int(limit)),
        )

    async def try_debit_wallet(
        self,
        user_id: int,
        amount: int,
        *,
        kind: str = "purchase",
        description: str = "",
    ) -> bool:
        """کسر اتمیک اگر موجودی کافی باشد."""
        amount = int(amount)
        if amount <= 0:
            return True
        assert self._conn is not None
        cur = await self._conn.execute(
            """
            UPDATE users
            SET wallet_balance = wallet_balance - ?
            WHERE user_id = ? AND COALESCE(wallet_balance, 0) >= ?
            """,
            (amount, user_id, amount),
        )
        await self._conn.commit()
        if cur.rowcount > 0:
            await self.record_wallet_tx(user_id, -amount, kind, description)
            return True
        return False

    async def count_referral_buyers(self, referrer_id: int) -> int:
        row = await self._fetchone(
            "SELECT COUNT(*) AS c FROM users WHERE referred_by = ?",
            (referrer_id,),
        )
        return int(row["c"]) if row else 0

    async def sum_referral_earnings(self, referrer_id: int) -> int:
        row = await self._fetchone(
            "SELECT COALESCE(SUM(amount), 0) AS s FROM referral_rewards WHERE referrer_id = ?",
            (referrer_id,),
        )
        return int(row["s"]) if row else 0

    async def apply_referral_reward(self, order_id: int) -> dict | None:
        """کمیسیون برای همان خرید، بر اساس کد دعوت همان سفارش. قابل برداشت نیست."""
        order = await self.get_order(order_id)
        if not order or order.get("status") != "paid":
            return None
        amount = int(order.get("amount") or 0)
        if amount <= 0:
            return None
        buyer_id = int(order["user_id"])
        existing = await self._fetchone(
            "SELECT id FROM referral_rewards WHERE order_id = ?", (order_id,)
        )
        if existing:
            return None

        # اولویت: کد دعوت همین سفارش؛ برای سفارش‌های قدیمی: referred_by کاربر
        referrer_id = int(order.get("referral_user_id") or 0)
        if referrer_id <= 0:
            buyer = await self.get_user(buyer_id)
            referrer_id = int((buyer or {}).get("referred_by") or 0)
        if referrer_id <= 0 or referrer_id == buyer_id:
            return None
        if not await self.get_user(referrer_id):
            return None

        settings = await self.get_settings(["referral_enabled", "referral_percent"])
        if not self.setting_bool(settings.get("referral_enabled"), True):
            return None
        percent = await self.get_referrer_percent(referrer_id)
        if percent <= 0:
            return None
        commission = (amount * percent) // 100
        if commission <= 0:
            return None

        try:
            await self._execute(
                """
                INSERT INTO referral_rewards (order_id, buyer_id, referrer_id, amount, percent)
                VALUES (?, ?, ?, ?, ?)
                """,
                (order_id, buyer_id, referrer_id, commission, percent),
            )
        except Exception:
            # UNIQUE order_id — قبلاً ثبت شده
            return None
        await self.add_wallet(
            referrer_id,
            commission,
            kind="referral",
            description=f"پاداش دعوت — سفارش {order_id}",
        )
        return {
            "order_id": order_id,
            "buyer_id": buyer_id,
            "referrer_id": referrer_id,
            "amount": commission,
            "percent": percent,
        }

    async def get_referrer_percent(self, referrer_id: int) -> int:
        """درصد اختصاصی معرف، در غیر این صورت درصد عمومی."""
        referrer = await self.get_user(referrer_id)
        if referrer is not None and referrer.get("referral_percent") is not None:
            try:
                custom = int(referrer["referral_percent"])
                return max(0, min(100, custom))
            except (TypeError, ValueError):
                pass
        settings = await self.get_settings(["referral_percent"])
        try:
            return max(0, min(100, int(str(settings.get("referral_percent") or "0").strip() or "0")))
        except ValueError:
            return 0

    async def set_user_referral_percent(self, user_id: int, percent: int | None) -> None:
        await self._execute(
            "UPDATE users SET referral_percent = ? WHERE user_id = ?",
            (percent, user_id),
        )

    async def credit_wallet_and_pay_order(self, user_id: int, amount: int) -> bool:
        """شارژ کیف پول سپس کسر همان مبلغ برای خرید (مسیر پرداخت آنلاین)."""
        amount = int(amount)
        if amount <= 0:
            return False
        await self.add_wallet(user_id, amount)
        return await self.try_debit_wallet(user_id, amount)

    async def set_marzban_username(self, user_id: int, marzban_username: str) -> None:
        await self._execute(
            "UPDATE users SET marzban_username = ? WHERE user_id = ?",
            (marzban_username, user_id),
        )

    async def is_banned(self, user_id: int) -> bool:
        user = await self.get_user(user_id)
        return bool(user and user["is_banned"])

    async def ban_user(self, user_id: int) -> None:
        await self._execute(
            "UPDATE users SET is_banned = 1 WHERE user_id = ?", (user_id,)
        )

    async def unban_user(self, user_id: int) -> None:
        await self._execute(
            "UPDATE users SET is_banned = 0 WHERE user_id = ?", (user_id,)
        )

    async def get_all_user_ids(self) -> list[int]:
        rows = await self._fetchall("SELECT user_id FROM users")
        return [int(r["user_id"]) for r in rows]

    async def count_users(self) -> int:
        row = await self._fetchone("SELECT COUNT(*) AS c FROM users")
        return int(row["c"]) if row else 0

    async def count_active_users(self) -> int:
        row = await self._fetchone(
            """
            SELECT COUNT(*) AS c FROM users
            WHERE marzban_username IS NOT NULL AND marzban_username != '' AND is_banned = 0
            """
        )
        return int(row["c"]) if row else 0

    async def search_users(self, query: str) -> list[dict]:
        pattern = f"%{query}%"
        return await self._fetchall(
            """
            SELECT * FROM users
            WHERE CAST(user_id AS TEXT) LIKE ?
               OR username LIKE ?
               OR first_name LIKE ?
            LIMIT 20
            """,
            (pattern, pattern, pattern),
        )

    # ───── orders ─────

    async def create_order(
        self,
        user_id: int,
        plan_name: str,
        amount: int,
        payment_method: str,
        discount_code: str | None = None,
        server_id: int | None = None,
        reseller_user_id: int | None = None,
        config_name: str | None = None,
        referral_user_id: int | None = None,
        renew_username: str | None = None,
        quantity: int = 1,
        unit_price: int | None = None,
        kind: str = "service",
        extra_gb: int = 0,
        config_names: str | None = None,
    ) -> int:
        return await self._execute(
            """
            INSERT INTO orders (
                user_id, plan_name, amount, payment_method, status,
                discount_code, server_id, reseller_user_id, config_name,
                referral_user_id, renew_username, quantity, unit_price, kind,
                extra_gb, config_names
            )
            VALUES (?, ?, ?, ?, 'pending', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                plan_name,
                amount,
                payment_method,
                discount_code,
                server_id,
                reseller_user_id,
                config_name,
                referral_user_id,
                renew_username,
                max(1, int(quantity or 1)),
                int(unit_price if unit_price is not None else amount),
                kind or "service",
                max(0, int(extra_gb or 0)),
                config_names,
            ),
        )

    async def get_order(self, order_id: int) -> Optional[dict]:
        return await self._fetchone(
            "SELECT * FROM orders WHERE id = ?", (order_id,)
        )

    async def update_order_status(self, order_id: int, status: str) -> None:
        await self._execute(
            "UPDATE orders SET status = ? WHERE id = ?", (status, order_id)
        )

    async def claim_order_for_review(self, order_id: int, admin_id: int) -> bool:
        """قفل اتمیک سفارش برای یک ادمین؛ از تایید/رد دوباره جلوگیری می‌کند."""
        assert self._conn is not None
        cur = await self._conn.execute(
            """
            UPDATE orders
            SET reviewed_by = ?, reviewed_at = datetime('now','localtime')
            WHERE id = ?
              AND status IN ('pending', 'awaiting_review')
              AND (reviewed_by IS NULL OR reviewed_by = 0 OR reviewed_by = ?)
            """,
            (int(admin_id), int(order_id), int(admin_id)),
        )
        await self._conn.commit()
        return cur.rowcount > 0

    async def release_order_claim(self, order_id: int, admin_id: int) -> None:
        """اگر عملیات شکست خورد، قفل را آزاد می‌کند تا ادمین دیگری بتواند اقدام کند."""
        await self._execute(
            """
            UPDATE orders
            SET reviewed_by = NULL, reviewed_at = NULL
            WHERE id = ? AND reviewed_by = ? AND status IN ('pending', 'awaiting_review')
            """,
            (int(order_id), int(admin_id)),
        )

    async def update_order_amount(self, order_id: int, amount: int) -> None:
        await self._execute(
            "UPDATE orders SET amount = ? WHERE id = ?", (int(amount), order_id)
        )

    async def cancel_open_checkouts(
        self, user_id: int, exclude_order_id: int | None = None
    ) -> int:
        """سفارش‌های باز بدون رسید را لغو می‌کند تا رسید به سفارش قدیمی نچسبد."""
        if exclude_order_id:
            return await self._execute(
                """
                UPDATE orders
                SET status = 'cancelled'
                WHERE user_id = ?
                  AND id != ?
                  AND status IN ('pending', 'awaiting_review')
                  AND (receipt_file IS NULL OR receipt_file = '')
                """,
                (user_id, exclude_order_id),
            )
        return await self._execute(
            """
            UPDATE orders
            SET status = 'cancelled'
            WHERE user_id = ?
              AND status IN ('pending', 'awaiting_review')
              AND (receipt_file IS NULL OR receipt_file = '')
            """,
            (user_id,),
        )

    async def set_order_receipt(
        self,
        order_id: int,
        receipt_file: str | None,
        receipt_note: str | None = None,
    ) -> None:
        await self._execute(
            """
            UPDATE orders
            SET receipt_file = COALESCE(?, receipt_file),
                receipt_note = COALESCE(?, receipt_note),
                status = 'awaiting_review',
                payment_method = CASE
                    WHEN payment_method IS NULL OR payment_method = '' OR payment_method = 'pending'
                    THEN 'card'
                    ELSE payment_method
                END
            WHERE id = ?
            """,
            (receipt_file, receipt_note, order_id),
        )

    async def get_pending_orders(self) -> list[dict]:
        return await self._fetchall(
            """
            SELECT * FROM orders
            WHERE status IN ('pending', 'awaiting_review')
            ORDER BY created_at DESC
            """
        )

    async def total_revenue(self) -> int:
        row = await self._fetchone(
            "SELECT COALESCE(SUM(amount), 0) AS total FROM orders WHERE status = 'paid'"
        )
        return int(row["total"]) if row else 0

    async def today_users_count(self) -> int:
        row = await self._fetchone(
            """
            SELECT COUNT(*) AS c FROM users
            WHERE date(created_at) = date('now','localtime')
            """
        )
        return int(row["c"]) if row else 0

    # ───── payments ─────

    async def set_order_payment_method(self, order_id: int, payment_method: str) -> None:
        await self._execute(
            "UPDATE orders SET payment_method = ? WHERE id = ?",
            (payment_method, order_id),
        )

    async def create_payment(
        self, order_id: int, payment_type: str, reference_id: str | None = None
    ) -> int:
        payment_id = await self._execute(
            """
            INSERT INTO payments (order_id, payment_type, reference_id, status)
            VALUES (?, ?, ?, 'pending')
            """,
            (order_id, payment_type, reference_id),
        )
        # هم‌تراز کردن روش سفارش با نوع پرداخت انتخاب‌شده
        method_map = {
            "card": "card",
            "card_to_card": "card",
            "online": "online",
            "zarinpal": "online",
            "finopal": "online",
            "wallet": "wallet",
            "online_wallet": "wallet",
        }
        method = method_map.get((payment_type or "").strip().lower(), payment_type)
        if method:
            await self.set_order_payment_method(order_id, method)
        return payment_id

    async def get_pending_gateway_token(self, order_id: int) -> str | None:
        row = await self._fetchone(
            """
            SELECT reference_id FROM payments
            WHERE order_id = ? AND payment_type = 'finopal' AND status = 'pending'
              AND reference_id IS NOT NULL AND reference_id != ''
              AND datetime(created_at) >= datetime('now', 'localtime', '-12 hours')
            ORDER BY id DESC LIMIT 1
            """,
            (order_id,),
        )
        if not row:
            return None
        token = str(row["reference_id"] or "").strip()
        return token or None


    async def update_payment_status(
        self, payment_id: int, status: str, reference_id: str | None = None
    ) -> None:
        if reference_id:
            await self._execute(
                "UPDATE payments SET status = ?, reference_id = ? WHERE id = ?",
                (status, reference_id, payment_id),
            )
        else:
            await self._execute(
                "UPDATE payments SET status = ? WHERE id = ?",
                (status, payment_id),
            )

    async def update_order_payments_status(self, order_id: int, status: str) -> None:
        """به‌روزرسانی وضعیت تمام پرداخت‌های مرتبط با یک سفارش."""
        await self._execute(
            "UPDATE payments SET status = ? WHERE order_id = ?",
            (status, order_id),
        )

    # ───── plans ─────

    async def get_all_plans(self, active_only: bool = False) -> list[dict]:
        if active_only:
            return await self._fetchall(
                """
                SELECT * FROM plans WHERE is_active = 1
                ORDER BY sort_order ASC, price ASC
                """
            )
        return await self._fetchall(
            "SELECT * FROM plans ORDER BY sort_order ASC, price ASC"
        )

    async def get_catalog_plans(
        self,
        category: str,
        months: int | None = None,
    ) -> list[dict]:
        """پلن‌های کاتالوگ ربات (حجمی/نامحدود) — مرتب بر اساس حجم."""
        if months is None:
            rows = await self._fetchall(
                """
                SELECT * FROM plans
                WHERE is_active = 1 AND bot_only = 1 AND category = ?
                ORDER BY months ASC, data_limit_gb ASC
                """,
                (category,),
            )
        else:
            rows = await self._fetchall(
                """
                SELECT * FROM plans
                WHERE is_active = 1 AND bot_only = 1 AND category = ? AND months = ?
                ORDER BY data_limit_gb ASC
                """,
                (category, int(months)),
            )
        return [self._plan_row_to_dict(r) for r in rows]

    async def get_catalog_plan(self, plan_id: str) -> Optional[dict]:
        row = await self._fetchone(
            "SELECT * FROM plans WHERE id = ? AND bot_only = 1", (plan_id,)
        )
        return self._plan_row_to_dict(row) if row else None

    async def get_plans_dict(self, active_only: bool = True) -> dict:
        rows = await self.get_all_plans(active_only=active_only)
        return {r["id"]: self._plan_row_to_dict(r) for r in rows}

    async def get_plan(self, plan_id: str) -> Optional[dict]:
        row = await self._fetchone("SELECT * FROM plans WHERE id = ?", (plan_id,))
        return self._plan_row_to_dict(row) if row else None

    @staticmethod
    def _plan_row_to_dict(row: dict) -> dict:
        return {
            "id": row["id"],
            "name": row["name"],
            "data_limit_gb": int(row["data_limit_gb"]),
            "days": int(row["days"]),
            "price": int(row["price"]),
            "emoji": row.get("emoji") or "⚡",
            "is_active": bool(row.get("is_active", 1)),
            "sort_order": int(row.get("sort_order") or 0),
            "category": row.get("category") or "volume",
            "months": int(row.get("months") or 1),
            "bot_only": bool(row.get("bot_only") or 0),
        }

    async def create_plan(
        self,
        plan_id: str,
        name: str,
        data_limit_gb: int,
        days: int,
        price: int,
        emoji: str = "⚡",
        sort_order: int = 0,
    ) -> None:
        await self._execute(
            """
            INSERT INTO plans (id, name, data_limit_gb, days, price, emoji, is_active, sort_order)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (plan_id, name, data_limit_gb, days, price, emoji, sort_order),
        )

    async def update_plan(
        self,
        plan_id: str,
        name: str,
        data_limit_gb: int,
        days: int,
        price: int,
        emoji: str,
        sort_order: int,
        is_active: bool,
    ) -> None:
        await self._execute(
            """
            UPDATE plans
            SET name = ?, data_limit_gb = ?, days = ?, price = ?,
                emoji = ?, sort_order = ?, is_active = ?
            WHERE id = ?
            """,
            (name, data_limit_gb, days, price, emoji, sort_order, int(is_active), plan_id),
        )

    async def set_plan_active(self, plan_id: str, active: bool) -> None:
        await self._execute(
            "UPDATE plans SET is_active = ? WHERE id = ?",
            (int(active), plan_id),
        )

    async def delete_plan(self, plan_id: str) -> None:
        await self._execute("DELETE FROM plans WHERE id = ?", (plan_id,))

    # ───── bot_settings ─────

    async def get_setting(self, key: str, default: str = "") -> str:
        row = await self._fetchone(
            "SELECT value FROM bot_settings WHERE key = ?", (key,)
        )
        if row is None:
            return default
        return str(row["value"])

    async def get_settings(self, keys: list[str] | None = None) -> dict[str, str]:
        if keys:
            placeholders = ",".join("?" for _ in keys)
            rows = await self._fetchall(
                f"SELECT key, value FROM bot_settings WHERE key IN ({placeholders})",
                tuple(keys),
            )
        else:
            rows = await self._fetchall("SELECT key, value FROM bot_settings")
        result = {k: DEFAULT_SETTINGS.get(k, "") for k in (keys or DEFAULT_SETTINGS)}
        for r in rows:
            result[r["key"]] = str(r["value"])
        return result

    async def set_setting(self, key: str, value: str) -> None:
        await self._execute(
            """
            INSERT INTO bot_settings (key, value, updated_at)
            VALUES (?, ?, datetime('now','localtime'))
            ON CONFLICT(key) DO UPDATE SET
                value = excluded.value,
                updated_at = excluded.updated_at
            """,
            (key, value),
        )

    async def set_settings(self, data: dict[str, str]) -> None:
        for key, value in data.items():
            await self.set_setting(key, str(value))

    async def ensure_invoice(self, order_id: int) -> str:
        number = f"FV-{int(order_id):06d}"
        await self._execute(
            """
            INSERT INTO panel_invoice (order_id, number, created_at)
            VALUES (?, ?, datetime('now','localtime'))
            ON CONFLICT(order_id) DO NOTHING
            """,
            (order_id, number),
        )
        return number

    async def get_discount(self, code: str) -> dict | None:
        row = await self._fetchone(
            """
            SELECT * FROM panel_discountcode
            WHERE upper(code) = upper(?) AND active = 1
              AND (expires_at IS NULL OR expires_at > datetime('now'))
              AND (max_uses = 0 OR used_count < max_uses)
            """,
            (code.strip(),),
        )
        return dict(row) if row else None

    async def use_discount(self, code: str) -> None:
        await self._execute(
            "UPDATE panel_discountcode SET used_count = used_count + 1 WHERE upper(code) = upper(?)",
            (code.strip(),),
        )

    async def list_servers(self) -> list[dict]:
        try:
            rows = await self._fetchall(
                "SELECT * FROM panel_vpnserver WHERE is_active = 1 ORDER BY is_default DESC, id"
            )
        except Exception:
            return []
        return [dict(r) for r in rows]

    async def get_reseller(self, user_id: int) -> dict | None:
        try:
            row = await self._fetchone(
                "SELECT * FROM panel_reseller WHERE user_id = ? AND active = 1",
                (user_id,),
            )
        except Exception:
            return None
        return dict(row) if row else None

    async def reseller_price(self, reseller_id: int, plan_id: str) -> int | None:
        row = await self._fetchone(
            "SELECT price FROM panel_resellerprice WHERE reseller_id = ? AND plan_id = ?",
            (reseller_id, plan_id),
        )
        return int(row["price"]) if row else None

    async def add_balance(self, user_id: int, delta: int) -> None:
        await self._execute(
            "UPDATE panel_reseller SET balance = balance + ? WHERE user_id = ?",
            (delta, user_id),
        )

    async def open_ticket(self, user_id: int, subject: str, body: str) -> int:
        existing = await self._fetchone(
            """
            SELECT id FROM panel_ticket
            WHERE user_id = ? AND status IN ('open', 'answered')
            ORDER BY id DESC LIMIT 1
            """,
            (user_id,),
        )
        if existing:
            ticket_id = int(existing["id"])
            await self._execute(
                """
                UPDATE panel_ticket
                SET status = 'open', updated_at = datetime('now','localtime')
                WHERE id = ?
                """,
                (ticket_id,),
            )
        else:
            ticket_id = await self._execute(
                """
                INSERT INTO panel_ticket (user_id, subject, status, created_at, updated_at)
                VALUES (?, ?, 'open', datetime('now','localtime'), datetime('now','localtime'))
                """,
                (user_id, subject[:200]),
            )
        await self._execute(
            """
            INSERT INTO panel_ticketmessage (ticket_id, sender, admin_name, body, created_at)
            VALUES (?, 'user', '', ?, datetime('now','localtime'))
            """,
            (ticket_id, body),
        )
        return ticket_id

    async def list_customer_user_ids(self) -> list[int]:
        """مشتریان: غیرمسدود + (VPN ثبت‌شده یا حداقل یک سفارش پرداخت‌شده)."""
        rows = await self._fetchall(
            """
            SELECT DISTINCT u.user_id
            FROM users u
            WHERE COALESCE(u.is_banned, 0) = 0
              AND (
                (u.marzban_username IS NOT NULL AND u.marzban_username != '')
                OR EXISTS (
                    SELECT 1 FROM orders o
                    WHERE o.user_id = u.user_id AND o.status = 'paid'
                )
              )
            ORDER BY u.user_id
            """
        )
        return [int(r["user_id"]) for r in rows]

    async def ensure_volume_gift(
        self, *, campaign: str, user_id: int, token: str, gb: int = 5
    ) -> dict:
        existing = await self._fetchone(
            "SELECT * FROM panel_volume_gift WHERE campaign = ? AND user_id = ?",
            (campaign, int(user_id)),
        )
        if existing:
            return dict(existing)
        await self._execute(
            """
            INSERT INTO panel_volume_gift (campaign, user_id, token, gb, status)
            VALUES (?, ?, ?, ?, 'pending')
            """,
            (campaign, int(user_id), token, int(gb)),
        )
        row = await self._fetchone(
            "SELECT * FROM panel_volume_gift WHERE campaign = ? AND user_id = ?",
            (campaign, int(user_id)),
        )
        return dict(row) if row else {"user_id": user_id, "token": token, "status": "pending", "gb": gb}

    async def get_volume_gift_by_token(self, token: str) -> dict | None:
        row = await self._fetchone(
            "SELECT * FROM panel_volume_gift WHERE token = ?",
            ((token or "").strip(),),
        )
        return dict(row) if row else None

    async def mark_volume_gift_claimed(
        self, gift_id: int, applied_usernames: list[str]
    ) -> None:
        await self._execute(
            """
            UPDATE panel_volume_gift
            SET status = 'claimed',
                claimed_at = datetime('now','localtime'),
                applied_usernames = ?
            WHERE id = ? AND status = 'pending'
            """,
            (",".join(applied_usernames), int(gift_id)),
        )

    def setting_bool(self, value: str | None, default: bool = False) -> bool:
        if value is None:
            return default
        return str(value).strip().lower() in {"1", "true", "yes", "on"}
