"""بازرسی سریع دیتابیس شبیه‌ساز."""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "scripts" / "sim" / "state" / "bot_sim.db"

conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row


def show(sql: str) -> None:
    print("\n>", sql.strip())
    for row in conn.execute(sql):
        print("  ", dict(row))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "cards":
        show("SELECT id, bank, number, holder, is_active FROM payment_cards")
        show("SELECT key, value FROM bot_settings WHERE key LIKE '%payment%' OR key LIKE '%wp_site%'")
        show("SELECT id, name, location, api_url FROM panel_vpnserver")
    else:
        show("SELECT id, user_id, plan_name, amount, status, kind, quantity FROM orders ORDER BY id DESC LIMIT 8")
        show("SELECT id, amount, kind, description FROM wallet_transactions ORDER BY id DESC LIMIT 8")
        show("SELECT user_id, trial_used, trial_credit, wallet_balance, marzban_username FROM users")
