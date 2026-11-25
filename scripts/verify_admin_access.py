"""Verify on the production server that both accounts have full admin rights.

Runs remotely with the real /root/falcon-bot/.env, the real handlers and the real
config, but with a fake Telegram update and a stub activation, so no live order,
subscription or database row is touched.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import paramiko

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "76.13.146.52"
USER = "root"
PASSWORD = os.getenv("FALCON_VPS_PASSWORD", "")
if not PASSWORD:
    _secret = ROOT / "scripts" / ".vps_password"
    if _secret.exists():
        PASSWORD = _secret.read_text(encoding="utf-8").strip()
if not PASSWORD:
    raise SystemExit("set FALCON_VPS_PASSWORD or create scripts/.vps_password")

REMOTE = r'''
cd /root/falcon-bot
/root/falcon-bot/venv/bin/python - <<'PY'
import asyncio, sys, types
sys.path.insert(0, "/root/falcon-bot")

import config

AMIR, ASHKAN, STRANGER = 121248151, 380721617, 999999999
print("config.ADMIN_IDS  =", config.ADMIN_IDS)
print("config.NOTIFY_IDS =", config.NOTIFY_IDS)
print()
print("--- is_admin() with the production .env ---")
for uid, name in ((AMIR, "@amir9258"), (ASHKAN, "@ashkan_k81"), (STRANGER, "stranger")):
    print(f"  is_admin({uid}) [{name}] = {config.is_admin(uid)}")
print()

# استاب: فعال‌سازی واقعی انجام نشود
activated = []
shop = types.ModuleType("handlers.shop")
async def activate_subscription(context, user_id, order_id):
    activated.append((user_id, order_id))
    return True
shop.activate_subscription = activate_subscription
sys.modules["handlers.shop"] = shop

import handlers.admin as admin

class Query:
    def __init__(self, data):
        self.data = data
        self.answers, self.edits = [], []
    async def answer(self, text=None, show_alert=False):
        if self.answers:
            raise RuntimeError("callback answered twice")
        self.answers.append((text, show_alert))
    async def edit_message_text(self, text, **kw):
        self.edits.append(text)

class User:
    def __init__(self, uid): self.id = uid

class Update:
    def __init__(self, uid, data):
        self.callback_query = Query(data)
        self.effective_user = User(uid)

class DB:
    async def get_order(self, oid):
        return {"id": oid, "user_id": 555, "plan_name": "plan_10g", "amount": 85000}

class Context:
    bot_data = {"db": DB()}

async def press(uid, name, order_id):
    activated.clear()
    upd = Update(uid, f"approve:{order_id}")
    await admin.approve_order(upd, Context())
    q = upd.callback_query
    alert = q.answers[0] if q.answers else None
    print(f"  {name:<12} press تایید on #{order_id}")
    print(f"      answer(): {alert}")
    print(f"      activated: {activated}")
    print(f"      result message: {q.edits[0] if q.edits else '(none)'}")
    print()

print("--- pressing the تایید button on a real approval message ---")
asyncio.run(press(AMIR, "@amir9258", 901))
asyncio.run(press(ASHKAN, "@ashkan_k81", 902))
asyncio.run(press(STRANGER, "stranger", 903))

print("EXPECTED: the two admins activate the order, the stranger sees a visible alert.")
PY
'''


def main() -> None:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(HOST, username=USER, password=PASSWORD, timeout=25,
                   look_for_keys=False, allow_agent=False)
    try:
        stdin, stdout, stderr = client.exec_command("bash -s", timeout=180)
        stdin.write(REMOTE.replace("\r\n", "\n"))
        stdin.flush()
        stdin.channel.shutdown_write()
        out = stdout.read().decode("utf-8", "replace")
        err = stderr.read().decode("utf-8", "replace")
        code = stdout.channel.recv_exit_status()
        print(out)
        if err.strip():
            print("STDERR:", err[-1200:])
        print("exit:", code)
    finally:
        client.close()


if __name__ == "__main__":
    main()
