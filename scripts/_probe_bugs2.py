"""Deeper production probe for DB path, schema, settings, and order 166."""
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
import os, sys, sqlite3, re

print('=== env snippets ===')
for p in ['/opt/falcon-admin/.env', '/root/falcon-bot/.env']:
    if not os.path.exists(p):
        print('missing', p)
        continue
    print('ENV', p)
    for line in open(p, encoding='utf-8', errors='replace'):
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        k, v = line.split('=', 1)
        ku = k.upper()
        if any(x in ku for x in ['DB', 'SQL', 'DATABASE', 'MYSQL', 'HOST', 'NAME', 'ENGINE']):
            if 'PASS' in ku or 'SECRET' in ku or 'TOKEN' in ku:
                print(f'  {k}=***')
            else:
                print(f'  {k}={v}')

print('=== db candidates ===')
cands = []
for root in ['/opt/falcon-admin', '/root/falcon-bot', '/var/lib', '/srv']:
    if not os.path.isdir(root):
        continue
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in {'.git','node_modules','__pycache__','.venv','venv'}]
        for f in files:
            if f.endswith(('.db', '.sqlite3')):
                cands.append(os.path.join(dirpath, f))
print('count', len(cands))
for path in cands:
    try:
        size = os.path.getsize(path)
        con = sqlite3.connect(path)
        tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY 1")]
        interesting = {'orders','bot_settings','panel_invoice','plans','users'} & set(tables)
        if not interesting:
            con.close()
            continue
        print(f'\n## {path} size={size} interesting={sorted(interesting)}')
        if 'orders' in tables:
            cols = [r[1] for r in con.execute('PRAGMA table_info(orders)')]
            print('orders cols:', cols)
            wanted = [c for c in ['id','quantity','config_name','config_names','status','amount','plan_name','payment_method'] if c in cols]
            print('recent:')
            for r in con.execute(f"SELECT {','.join(wanted)} FROM orders ORDER BY id DESC LIMIT 10"):
                print(r)
            for oid in (163, 166):
                row = con.execute('SELECT * FROM orders WHERE id=?', (oid,)).fetchone()
                if row:
                    print('FULL', oid, dict(zip(cols, row)))
        if 'panel_invoice' in tables:
            print('invoices:')
            for r in con.execute('SELECT order_id, number, created_at FROM panel_invoice ORDER BY rowid DESC LIMIT 10'):
                print(r)
        if 'bot_settings' in tables:
            for r in con.execute("SELECT key, value FROM bot_settings WHERE key LIKE '%volume%' OR key LIKE '%pricing%' OR key IN ('referral_percent','shop_enabled')"):
                print('setting', tuple(r))
        con.close()
    except Exception as ex:
        print('fail', path, ex)

print('\n=== django invoice lookup ===')
sys.path.insert(0, '/opt/falcon-admin')
os.chdir('/opt/falcon-admin')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.db.models import Q
from panel.models import Order, Invoice, BotSetting
from panel.plan_defaults import SETTING_KEYS, DEFAULT_SETTINGS
print('Invoice fields', [f.name for f in Invoice._meta.get_fields()])
q = 'FV-000163'
try:
    list(Order.objects.filter(Q(invoice__model_number__icontains=q))[:1])
    print('BAD lookup unexpectedly worked')
except Exception as e:
    print('BAD lookup:', type(e).__name__, str(e)[:300])
ids = list(Invoice.objects.filter(number__icontains=q).values_list('order_id', flat=True))
print('invoice match ids', ids)
m = re.fullmatch(r'FV-0*(\d+)', q, re.I)
print('parsed order id', int(m.group(1)) if m else None)
cfg = BotSetting.get_many(SETTING_KEYS, DEFAULT_SETTINGS)
print('cfg.volume_price_per_gb', repr(cfg.get('volume_price_per_gb')))
print('raw BotSetting', repr(BotSetting.get('volume_price_per_gb', '<missing>')))
print('SETTING_KEYS has volume?', 'volume_price_per_gb' in SETTING_KEYS)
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
    # upload remote script via stdin to avoid quoting hell
    cmd = "python3 -"
    stdin, stdout, stderr = client.exec_command(cmd, timeout=120)
    stdin.write(REMOTE_PY)
    stdin.channel.shutdown_write()
    sys.stdout.write(stdout.read().decode("utf-8", "replace"))
    err = stderr.read().decode("utf-8", "replace")
    if err:
        sys.stdout.write("STDERR:\n" + err[:4000] + "\n")
    client.close()


if __name__ == "__main__":
    main()
