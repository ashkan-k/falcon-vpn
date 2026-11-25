"""Live notification test against production: both recipients must receive it.

Reads NOTIFY_IDS from the server, sends a real message to each, prints the
Telegram message_id so the run itself is the evidence.
"""
from __future__ import annotations

import json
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

REMOTE = r"""
cd /root/falcon-bot
/root/falcon-bot/venv/bin/python - <<'PY'
import json, os, urllib.request
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path('/root/falcon-bot/.env'), override=True)
token = os.getenv('BOT_TOKEN')

import sys
sys.path.insert(0, '/root/falcon-bot')
import config
print('NOTIFY_IDS =', config.NOTIFY_IDS)
print('ADMIN_IDS  =', config.ADMIN_IDS)

names = {121248151: '@amir9258', 380721617: '@ashkan_k81'}
ok_count = 0
for chat_id in config.NOTIFY_IDS:
    payload = json.dumps({
        'chat_id': chat_id,
        'text': '\U0001f9ea <b>\u0627\u0639\u0644\u0627\u0646 \u062f\u0648\u200c\u0646\u0641\u0631\u0647</b>\n'
                '\u0647\u0631 \u0627\u0639\u0644\u0627\u0646 \u0628\u0627\u06cc\u062f \u0628\u0647 \u0647\u0631 \u062f\u0648 \u0627\u06a9\u0627\u0646\u062a \u0628\u0631\u0633\u062f.',
        'parse_mode': 'HTML',
    }).encode()
    req = urllib.request.Request(f'https://api.telegram.org/bot{token}/sendMessage',
                                 data=payload, headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read().decode())
        res = data.get('result', {})
        ok_count += 1 if data.get('ok') else 0
        print(f"  {names.get(chat_id, chat_id):<12} chat_id={chat_id} -> ok={data.get('ok')} message_id={res.get('message_id')}")
    except Exception as exc:
        print(f"  {names.get(chat_id, chat_id):<12} chat_id={chat_id} -> FAILED: {exc}")

print(f'RESULT: {ok_count}/{len(config.NOTIFY_IDS)} recipients received the notification')
PY
"""


def main() -> None:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(HOST, username=USER, password=PASSWORD, timeout=25,
                   look_for_keys=False, allow_agent=False)
    try:
        stdin, stdout, stderr = client.exec_command("bash -s", timeout=120)
        stdin.write(REMOTE.replace("\r\n", "\n"))
        stdin.flush()
        stdin.channel.shutdown_write()
        out = stdout.read().decode("utf-8", "replace")
        err = stderr.read().decode("utf-8", "replace")
        code = stdout.channel.recv_exit_status()
        print(out)
        if err.strip():
            print("STDERR:", err[-800:])
        print("exit:", code)
    finally:
        client.close()


if __name__ == "__main__":
    main()
