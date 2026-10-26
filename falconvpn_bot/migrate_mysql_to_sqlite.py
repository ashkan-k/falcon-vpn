"""انتقال داده از MySQL به SQLite"""
from __future__ import annotations

import sqlite3
from pathlib import Path

try:
    import pymysql
except ImportError:
    raise SystemExit("PyMySQL نصب نیست: pip install PyMySQL")

BOT_DIR = Path(__file__).resolve().parent
SQLITE_PATH = BOT_DIR / "data" / "bot.db"

MYSQL = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "",
    "database": "falconvpn_bot",
    "charset": "utf8mb4",
}

SCHEMA = """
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
"""


def _fmt(v):
    if v is None:
        return None
    return str(v)


def main() -> None:
    SQLITE_PATH.parent.mkdir(parents=True, exist_ok=True)
    if SQLITE_PATH.exists():
        SQLITE_PATH.unlink()

    print("Connecting to MySQL...")
    try:
        mysql = pymysql.connect(**MYSQL, cursorclass=pymysql.cursors.DictCursor)
    except Exception as exc:
        raise SystemExit(f"MySQL connection failed: {exc}")

    sq = sqlite3.connect(SQLITE_PATH)
    sq.executescript(SCHEMA)

    with mysql.cursor() as cur:
        cur.execute("SELECT * FROM users")
        users = cur.fetchall()
        cur.execute("SELECT * FROM orders")
        orders = cur.fetchall()
        cur.execute("SELECT * FROM payments")
        payments = cur.fetchall()

    print(f"users={len(users)} orders={len(orders)} payments={len(payments)}")

    for u in users:
        sq.execute(
            """
            INSERT INTO users
            (user_id, username, first_name, marzban_username, created_at, is_admin, is_banned)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                u["user_id"],
                u.get("username"),
                u.get("first_name"),
                u.get("marzban_username"),
                _fmt(u.get("created_at")),
                int(u.get("is_admin") or 0),
                int(u.get("is_banned") or 0),
            ),
        )

    for o in orders:
        sq.execute(
            """
            INSERT INTO orders
            (id, user_id, plan_name, amount, payment_method, status, created_at,
             receipt_file, receipt_note, admin_note, reviewed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                o["id"],
                o["user_id"],
                o["plan_name"],
                o["amount"],
                o.get("payment_method"),
                o.get("status") or "pending",
                _fmt(o.get("created_at")),
                o.get("receipt_file"),
                o.get("receipt_note"),
                o.get("admin_note"),
                _fmt(o.get("reviewed_at")),
            ),
        )

    for p in payments:
        sq.execute(
            """
            INSERT INTO payments
            (id, order_id, payment_type, reference_id, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                p["id"],
                p["order_id"],
                p["payment_type"],
                p.get("reference_id"),
                p.get("status") or "pending",
                _fmt(p.get("created_at")),
            ),
        )

    # همگام‌سازی AUTOINCREMENT
    if orders:
        max_oid = max(o["id"] for o in orders)
        sq.execute(
            "INSERT OR REPLACE INTO sqlite_sequence(name, seq) VALUES ('orders', ?)",
            (max_oid,),
        )
    if payments:
        max_pid = max(p["id"] for p in payments)
        sq.execute(
            "INSERT OR REPLACE INTO sqlite_sequence(name, seq) VALUES ('payments', ?)",
            (max_pid,),
        )

    sq.commit()
    sq.close()
    mysql.close()
    print(f"Migration done -> {SQLITE_PATH}")


if __name__ == "__main__":
    main()
