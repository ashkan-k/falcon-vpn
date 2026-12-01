"""چاپ ماتریس پلن‌ها از دیتابیس شبیه‌ساز."""
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
conn = sqlite3.connect(ROOT / "scripts" / "sim" / "state" / "bot_sim.db")
conn.row_factory = sqlite3.Row
rows = conn.execute(
    "SELECT id, name, category, months, data_limit_gb, days, price, is_active, bot_only "
    "FROM plans WHERE bot_only = 1 ORDER BY category, months, data_limit_gb"
).fetchall()
for r in rows:
    print(f"{r['id']:<14} {r['category']:<9} m={r['months']} gb={r['data_limit_gb']:<4} "
          f"days={r['days']:<3} price={r['price']:<9,} active={r['is_active']}")
