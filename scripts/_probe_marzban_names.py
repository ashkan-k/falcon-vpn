"""Check Marzban usernames for multi-config orders and bot error logs."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import paramiko

HOST = "76.13.146.52"
PASSWORD = os.getenv("FALCON_VPS_PASSWORD") or (
    Path(__file__).resolve().parent / ".vps_password"
).read_text(encoding="utf-8").strip()

REMOTE = r"""
import os, re, json, sqlite3, urllib.request, urllib.error

# load bot env for marzban
env={}
for line in open('/root/falcon-bot/.env', encoding='utf-8', errors='replace'):
    line=line.strip()
    if not line or line.startswith('#') or '=' not in line: continue
    k,v=line.split('=',1); env[k]=v.strip().strip('"').strip("'")

# also admin env
for line in open('/opt/falcon-admin/.env', encoding='utf-8', errors='replace'):
    line=line.strip()
    if not line or line.startswith('#') or '=' not in line: continue
    k,v=line.split('=',1)
    env.setdefault(k, v.strip().strip('"').strip("'"))

base = (env.get('MARZBAN_URL') or env.get('MARZBAN_BASE_URL') or '').rstrip('/')
user = env.get('MARZBAN_USERNAME') or ''
# password redacted in print
pwd = env.get('MARZBAN_PASSWORD') or ''
print('marzban base', base, 'user', user, 'pwd_len', len(pwd))

# token
req=urllib.request.Request(base + '/api/admin/token', data=f'username={user}&password={pwd}'.encode(), method='POST')
req.add_header('Content-Type', 'application/x-www-form-urlencoded')
try:
    with urllib.request.urlopen(req, timeout=20) as resp:
        token=json.loads(resp.read().decode())['access_token']
        print('token ok')
except Exception as e:
    print('token fail', e)
    token=None

names=[
 'falcon_380721617_qwhwqewqewqe',
 'falcon_380721617_uhjkdsfhgjkfhdkgdg',
 'falcon_380721617_ashkandddd',
 'falcon_380721617_ashkanwww',
 'falcon_380721617_ooooigdfgdgdf',
 'falcon_380721617_kkkkfdhgjkfdgjkfdg',
 'falcon_380721617_cometeaglew',
 'falcon_380721617_cometeaglew2',
 'falcon_380721617_cometeaglew3',
]
for n in names:
    print(f'len({n})={len(n)}')
    if not token: continue
    req=urllib.request.Request(base + f'/api/user/{n}')
    req.add_header('Authorization', f'Bearer {token}')
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data=json.loads(resp.read().decode())
            print(' EXISTS', n, 'status', data.get('status'))
    except urllib.error.HTTPError as e:
        print(' MISSING', n, e.code)
    except Exception as e:
        print(' ERR', n, e)

print('\n=== bot logs mentioning ساخت کانفیگ / create ===')
import subprocess
print(subprocess.getoutput("journalctl -u falcon-bot -n 200 --no-pager 2>/dev/null | grep -E 'ساخت کانفیگ|create_user|166|165|168|username' | tail -60"))
print(subprocess.getoutput("ls -lt /root/falcon-bot/*.log /var/log/falcon* 2>/dev/null | head"))
print(subprocess.getoutput("grep -E 'ساخت کانفیگ|166|uhjkdsfhgjkfhdkgdg|kkkkfdhgjkfdgjkfdg' /root/falcon-bot/bot.log 2>/dev/null | tail -40"))
print(subprocess.getoutput("find /root/falcon-bot -name '*.log' 2>/dev/null | head"))
"""


def main() -> None:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=PASSWORD, timeout=25,
              look_for_keys=False, allow_agent=False)
    stdin, stdout, stderr = c.exec_command("python3 -", timeout=120)
    stdin.write(REMOTE)
    stdin.channel.shutdown_write()
    sys.stdout.write(stdout.read().decode("utf-8", "replace"))
    err = stderr.read().decode("utf-8", "replace")
    if err:
        sys.stdout.write("STDERR:\n" + err[:2500] + "\n")
    c.close()


if __name__ == "__main__":
    main()
