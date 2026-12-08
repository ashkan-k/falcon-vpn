#!/usr/bin/env python3
import paramiko
from pathlib import Path

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"

REMOTE = r'''
echo '=== resolve ==='
getent ahostsv4 api.telegram.org | head -5
getent ahostsv6 api.telegram.org | head -5
echo '=== curl ipv4 ==='
curl -4 -sS -o /dev/null -w 'v4:%{http_code} time:%{time_total}\n' --max-time 20 https://api.telegram.org/ || echo v4_fail
echo '=== curl ipv6 ==='
curl -6 -sS -o /dev/null -w 'v6:%{http_code} time:%{time_total}\n' --max-time 20 https://api.telegram.org/ || echo v6_fail
TOKEN=$(grep -E '^BOT_TOKEN=' /root/falcon-bot/.env | cut -d= -f2-)
echo '=== getMe via python httpx ==='
/root/falcon-bot/venv/bin/python - <<PY
import asyncio, httpx, os
token=open('/root/falcon-bot/.env').read().split('BOT_TOKEN=')[1].splitlines()[0].strip()
async def main():
    async with httpx.AsyncClient(timeout=20) as c:
        try:
            r=await c.get(f'https://api.telegram.org/bot{token}/getMe')
            print('getMe', r.status_code, r.text[:120])
        except Exception as e:
            print('getMe_fail', type(e), e)
    # force ipv4
    transport = httpx.AsyncHTTPTransport(local_address='0.0.0.0')
    async with httpx.AsyncClient(timeout=20, transport=transport) as c:
        try:
            r=await c.get(f'https://api.telegram.org/bot{token}/getMe')
            print('getMe_v4', r.status_code)
        except Exception as e:
            print('getMe_v4_fail', type(e), e)
asyncio.run(main())
PY
ls -la /var/lib/falcon/media/receipts 2>/dev/null | head -10 || echo 'receipts dir missing'
'''

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username="root", password=PASSWORD, timeout=25, allow_agent=False, look_for_keys=False)
stdin, stdout, stderr = c.exec_command(REMOTE, timeout=90)
print(stdout.read().decode("utf-8", "replace"))
err = stderr.read().decode("utf-8", "replace")
if err.strip():
    print("STDERR:", err[:2500])
c.close()
