#!/usr/bin/env python3
"""Redeploy fixed main.py, restart correct marzban container, audit UUID changes."""
from __future__ import annotations

import io
import tarfile
import time
from pathlib import Path

import paramiko

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"
BOT_ROOT = Path(__file__).resolve().parent / "falconvpn_bot"
EXCLUDE_DIRS = {".venv", "__pycache__", ".git", "data", "tests", "media"}
EXCLUDE_FILES = {".env", ".bot.lock", "README.md", "migrate_mysql_to_sqlite.py"}


def pack_bot() -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for path in BOT_ROOT.rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(BOT_ROOT).as_posix()
            if any(p in EXCLUDE_DIRS for p in Path(rel).parts):
                continue
            if path.name in EXCLUDE_FILES or path.suffix == ".pyc":
                continue
            tar.add(path, arcname=rel)
    return buf.getvalue()


def connect(retries: int = 6) -> paramiko.SSHClient:
    last = None
    for i in range(retries):
        try:
            c = paramiko.SSHClient()
            c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            c.connect(
                HOST,
                username="root",
                password=PASSWORD,
                timeout=30,
                banner_timeout=60,
                auth_timeout=30,
                allow_agent=False,
                look_for_keys=False,
            )
            return c
        except Exception as exc:
            last = exc
            print("connect fail", i + 1, exc)
            time.sleep(2 + i)
    raise last  # type: ignore[misc]


def run(c: paramiko.SSHClient, cmd: str, timeout: int = 180) -> str:
    stdin, stdout, stderr = c.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode("utf-8", "replace")
    err = stderr.read().decode("utf-8", "replace")
    if err.strip():
        out += "\nSTDERR:\n" + err[-2500:]
    return out


def main() -> None:
    data = pack_bot()
    c = connect()
    sftp = c.open_sftp()
    with sftp.file("/tmp/falcon-bot-update.tgz", "wb") as f:
        f.write(data)
    sftp.close()

    print("=== DEPLOY BOT ===")
    print(run(c, r'''
set -u
cp /root/falcon-bot/.env /tmp/falcon-bot-env.bak
tar -xzf /tmp/falcon-bot-update.tgz -C /root/falcon-bot
cp /tmp/falcon-bot-env.bak /root/falcon-bot/.env
rm -f /root/falcon-bot/.bot.lock
systemctl reset-failed falcon-bot || true
systemctl restart falcon-bot
sleep 5
systemctl is-active falcon-bot || true
journalctl -u falcon-bot --no-pager -n 25
'''))

    print("=== CODE SMOKE ===")
    print(run(c, r'''
cd /root/falcon-bot && ./venv/bin/python - <<'PY'
from marzban_api import SALE_FLOW, SALE_INBOUND_TAGS
from utils.helpers import sanitize_config_name, build_marzban_username
print('SALE_FLOW', repr(SALE_FLOW))
print('TAGS', SALE_INBOUND_TAGS)
print('name', sanitize_config_name('ashkan_test13'), build_marzban_username(380721617, 'ashkan_test13'))
import inspect
from main import on_error
print('on_error_ok', callable(on_error))
# ensure main does not set builder timeouts after request
src = open('main.py', encoding='utf-8').read()
assert 'builder = method(value)' not in src
assert 'get_updates_connect_timeout' not in src
print('main_builder_ok')
PY
'''))

    print("=== UUID AUDIT / BACKUP LOOKUP ===")
    print(run(c, r'''
# find marzban db / backups that might have old uuids
docker ps --format '{{.Names}}'
ls -la /var/lib/marzban/ 2>/dev/null | head -40
ls -la /opt/marzban 2>/dev/null | head -20
find /var/lib/marzban /root /opt -name '*.db' 2>/dev/null | head -30
find /root/falcon-bot-backups -name '*xray*' 2>/dev/null | tail -10
# compare current ashkantest uuid vs known old
cd /root/falcon-bot && ./venv/bin/python - <<'PY'
import asyncio, os, sys, re
from dotenv import load_dotenv
load_dotenv('/root/falcon-bot/.env')
sys.path.insert(0,'/root/falcon-bot')
from marzban_api import MarzbanAPI
OLD='5b9cdcf5-3671-497c-832a-ed0db4dfbf37'
async def main():
    api=MarzbanAPI(os.getenv('MARZBAN_URL','http://127.0.0.1:8000'), os.getenv('MARZBAN_USERNAME','admin'), os.getenv('MARZBAN_PASSWORD',''))
    await api.login()
    u=await api.get_user('falcon_380721617_ashkantest')
    cur=((u or {}).get('proxies') or {}).get('vless') or {}
    print('ashkantest_id', cur.get('id'), 'matches_old', cur.get('id')==OLD)
    # search if old uuid still exists on any user
    users=await api.search_users('falcon_', limit=300)
    hit=[]
    for x in users:
        vid=(((x.get('proxies') or {}).get('vless') or {}).get('id'))
        if vid==OLD:
            hit.append(x.get('username'))
    print('old_uuid_owners', hit)
    await api.close()
asyncio.run(main())
PY
''', timeout=120))

    print("=== RESTART MARZBAN CONTAINER FOR XRAY ===")
    print(run(c, r'''
# correct container name
NAME=$(docker ps --format '{{.Names}}' | grep -i marzban | head -1)
echo container=$NAME
if [ -n "$NAME" ]; then
  docker restart "$NAME"
  sleep 6
fi
curl -sS -o /dev/null -w 'marzban:%{http_code}\n' --max-time 12 http://127.0.0.1:8000/dashboard/ || true
sysctl -n net.ipv4.tcp_congestion_control
systemctl is-active falcon-bot
echo DONE
''', timeout=120))
    c.close()


if __name__ == "__main__":
    main()
