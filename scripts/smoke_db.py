import asyncio
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "falconvpn_bot"))
os.environ.setdefault("BOT_TOKEN", "123:TEST")
os.environ.setdefault("DB_PATH", str(ROOT / "data" / "bot.db"))

from database import Database  # noqa: E402


async def main():
    tmp = ROOT / "data" / "_smoke.db"
    if tmp.exists():
        tmp.unlink()
    shutil.copy(ROOT / "data" / "bot.db", tmp)
    db = Database(tmp)
    await db.connect()
    rows = await db.get_catalog_plans("volume", 1)
    print("volume/1:", [(r["id"], r["data_limit_gb"], r["price"]) for r in rows])
    print("volume/3:", len(await db.get_catalog_plans("volume", 3)))
    print("volume/6:", len(await db.get_catalog_plans("volume", 6)))
    print("unlimited:", [(r["id"], r["months"], r["price"]) for r in await db.get_catalog_plans("unlimited")])
    print("trial:", await db.get_plan("plan_trial_500m"))
    print("trial5:", await db.get_plan("plan_trial_5g"))
    await db.create_user(555, "tester", "Tester")
    print("credit:", await db.add_trial_credit(555, 1), await db.get_trial_credit(555))
    await db.add_wallet(555, 100000, kind="topup", description="تست")
    print("tx:", await db.list_wallet_tx(555))
    await db.close()
    print("OK")


asyncio.run(main())
