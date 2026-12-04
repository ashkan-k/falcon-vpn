"""Probe the real shared bot.db and reproduce Django search 500."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import paramiko

HOST = "76.13.146.52"
PASSWORD = os.getenv("FALCON_VPS_PASSWORD") or (
    Path(__file__).resolve().parent / ".vps_password"
).read_text(encoding="utf-8").strip()

REMOTE_PY = r"""
import os, sys, sqlite3, re, glob

DB='/root/data/bot.db'
print('exists', os.path.exists(DB), 'size', os.path.getsize(DB) if os.path.exists(DB) else None)
con=sqlite3.connect(DB)
tables=[r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY 1")]
print('tables', tables)
cols=[r[1] for r in con.execute('PRAGMA table_info(orders)')]
print('orders cols', cols)
wanted=[c for c in ['id','quantity','config_name','config_names','status','amount','plan_name','payment_method','kind','unit_price'] if c in cols]
print('recent orders:')
for r in con.execute(f"SELECT {','.join(wanted)} FROM orders ORDER BY id DESC LIMIT 12"):
    print(r)
for oid in (163,166):
    row=con.execute('SELECT * FROM orders WHERE id=?', (oid,)).fetchone()
    if row:
        print('FULL', oid, dict(zip(cols,row)))
if 'panel_invoice' in tables:
    print('invoices:')
    for r in con.execute('SELECT order_id, number, created_at FROM panel_invoice ORDER BY rowid DESC LIMIT 12'):
        print(r)
else:
    print('NO panel_invoice table')
print('volume settings:')
for r in con.execute("SELECT key,value FROM bot_settings WHERE key LIKE '%volume%' OR key LIKE '%pricing%' OR key IN ('referral_percent','shop_enabled','welcome_message')"):
    val=r[1]
    if r[0]=='welcome_message':
        val=val[:40]+'...'
    print(r[0], repr(val))
# check how many configs created around order 166
print('users with falcon_380721617:')
try:
    for r in con.execute("SELECT user_id, marzban_username FROM users WHERE marzban_username LIKE '%380721617%' OR user_id=380721617"):
        print(r)
except Exception as e:
    print('users query', e)
con.close()

print('\n=== django via venv ===')
venvs=glob.glob('/opt/falcon-admin/.venv*/bin/python') + glob.glob('/opt/falcon-admin/venv/bin/python')
print('venvs', venvs)
py = venvs[0] if venvs else None
# also check systemd WorkingDirectory / ExecStart
import subprocess
print(subprocess.getoutput('systemctl cat falcon-admin | sed -n "1,60p"'))
print(subprocess.getoutput('ls -la /opt/falcon-admin | head'))
print(subprocess.getoutput('ls /opt/falcon-admin/.venv/bin/python 2>/dev/null; ls /root/falcon-admin-venv/bin/python 2>/dev/null; readlink -f /proc/$(pgrep -f "gunicorn.*falcon"|head -1)/exe 2>/dev/null'))
"""


def main() -> None:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(
        HOST,
        username="root",
        password=PASSWORD,
        timeout=25,
        look_for_keys=False,
        allow_agent=False,
    )
    stdin, stdout, stderr = client.exec_command("python3 -", timeout=120)
    stdin.write(REMOTE_PY)
    stdin.channel.shutdown_write()
    sys.stdout.write(stdout.read().decode("utf-8", "replace"))
    err = stderr.read().decode("utf-8", "replace")
    if err:
        sys.stdout.write("STDERR:\n" + err[:3000] + "\n")

    # second command: use gunicorn's python for django
    cmd2 = r'''
GUNICORN_PID=$(pgrep -f 'gunicorn.*8011' | head -1)
echo PID=$GUNICORN_PID
if [ -n "$GUNICORN_PID" ]; then
  PY=$(readlink -f /proc/$GUNICORN_PID/exe)
  echo EXE=$PY
  # environ PYTHONPATH
  tr '\0' '\n' < /proc/$GUNICORN_PID/environ | grep -E 'VIRTUAL|PATH|DJANGO|DB_' | sed 's/\(PASSWORD\|SECRET\|TOKEN\|KEY\)=.*/\1=***/'
fi
# find venv near gunicorn
find /opt /root -path '*bin/gunicorn' 2>/dev/null | head
'''
    _, o, e = client.exec_command(cmd2, timeout=60)
    sys.stdout.write(o.read().decode("utf-8", "replace"))
    err = e.read().decode("utf-8", "replace")
    if err:
        sys.stdout.write("STDERR2:\n" + err[:1500] + "\n")

    django_py = r'''
import os, sys, re
# discover python from gunicorn cmdline
import subprocess
out=subprocess.getoutput("ps aux | grep gunicorn | grep -v grep")
print(out)
# try common venv
candidates=[
 '/opt/falcon-admin/.venv/bin/python',
 '/opt/falcon-admin/.venv_old_broken/bin/python',
 '/root/.venv-falcon/bin/python',
 '/usr/bin/python3',
]
for c in candidates:
    print('cand', c, os.path.exists(c))
'''
    stdin, stdout, stderr = client.exec_command("python3 -", timeout=60)
    stdin.write(django_py)
    stdin.channel.shutdown_write()
    sys.stdout.write(stdout.read().decode("utf-8", "replace"))
    client.close()


if __name__ == "__main__":
    main()
