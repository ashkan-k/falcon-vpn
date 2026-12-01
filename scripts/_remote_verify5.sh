#!/bin/bash
set -u
cd /root/falcon-bot
venv/bin/python - <<'PY'
import asyncio, sys
sys.path.insert(0, "/root/falcon-bot")

from database import Database
from config import DB_PATH
import handlers.services as svc

class Ctx:
    def __init__(self, db):
        self.bot_data = {"db": db}

async def main():
    db = Database(str(DB_PATH))
    await db.connect()
    ctx = Ctx(db)
    for name in ("falcon_380721617_trial", "falcon_1018883853_trial",
                 "falcon_380721617_dfgdgfdg", "falcon_1018883853_gelare"):
        print(name, "-> trial?", await svc._is_trial_service(ctx, name))
    await db.close()

asyncio.run(main())
PY
