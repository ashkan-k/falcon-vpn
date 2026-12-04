"""شبیه‌سازی نمایش تاریخ شمسی LTR در پنل روی سرور."""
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
import sys, os
sys.path.insert(0, '/opt/falcon-admin')
os.chdir('/opt/falcon-admin')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from datetime import datetime
from zoneinfo import ZoneInfo
from django.contrib.auth import get_user_model
from django.test import RequestFactory
from panel.jalali import LRI, PDI, format_jalali, format_jalali_html, to_jalali
from panel.templatetags.jalali_tags import jdate
from panel.models import Order
from panel.views import order_detail, orders_list

results = []

def ok(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS' if cond else 'FAIL'), name, detail)

# conversion
ok('2026-12-03 -> 1405/09/12', to_jalali(2026,12,3)==(1405,9,12))

# naive local not UTC-shifted
naive = datetime(2026,12,3,15,12,39)
text = format_jalali(naive, isolate=False)
ok('naive local time 15:12', text=='۱۴۰۵/۰۹/۱۲ ۱۵:۱۲', text)

# isolate marks
iso = format_jalali(naive)
ok('LRI/PDI wrap', iso.startswith(LRI) and iso.endswith(PDI), repr(iso[:5]))

# jdate html
html = str(jdate(naive))
ok('jdate has date-ltr', 'date-ltr' in html and 'dir="ltr"' in html, html)
ok('jdate date before time', html.index('۱۴۰۵') < html.index('۱۵:۱۲'), html)

# real order 163
order = Order.objects.filter(id=163).first()
ok('order 163 exists', order is not None)
if order:
    shown = format_jalali(order.created_at, isolate=False)
    ok('order 163 shamsi format', shown=='۱۴۰۵/۰۹/۱۲ ۱۵:۱۲', shown)
    raw = str(order.created_at)
    ok('order 163 not utc-shifted', '۱۵:۱۲' in shown and '۱۸:۴۲' not in shown, f'raw={raw} shown={shown}')
    h = str(jdate(order.created_at))
    ok('order 163 jdate ltr', 'dir="ltr"' in h and '۱۵:۱۲' in h, h)

# render order_detail
User = get_user_model()
admin = User.objects.filter(is_staff=True).first() or User.objects.filter(is_superuser=True).first()
rf = RequestFactory()
fn = order_detail
while hasattr(fn, '__wrapped__'):
    fn = fn.__wrapped__
req = rf.get('/falcon/orders/163/')
req.user = admin
resp = fn(req, 163)
body = resp.content.decode('utf-8', 'replace')
ok('order_detail 200', getattr(resp,'status_code',0)==200)
ok('order_detail has date-ltr', 'date-ltr' in body)
ok('order_detail has shamsi year', '۱۴۰۵' in body)
# نباید الگوی میلادی ۲۰۲۶/۱۲ در باکس ایجاد باشد (ممکن است در جاهای دیگر باشد؛ چک نرم)
created_idx = body.find('ایجاد')
snippet = body[created_idx:created_idx+400] if created_idx>=0 else ''
ok('created row uses jdate span', 'date-ltr' in snippet, snippet[:180].replace('\n',' '))

fn2 = orders_list
while hasattr(fn2, '__wrapped__'):
    fn2 = fn2.__wrapped__
req2 = rf.get('/falcon/orders/', {'q':'FV-000163'})
req2.user = admin
resp2 = fn2(req2)
body2 = resp2.content.decode('utf-8','replace')
ok('orders_list 200', getattr(resp2,'status_code',0)==200)
ok('orders_list date-ltr', 'date-ltr' in body2)

failed = [r for r in results if not r[1]]
print('SUMMARY', f'{len(results)-len(failed)}/{len(results)}')
if failed:
    print('FAILED', failed)
    sys.exit(1)
print('SIM_OK')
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
    sftp = client.open_sftp()
    with sftp.file("/tmp/_sim_jalali_panel.py", "w") as fh:
        fh.write(REMOTE)
    sftp.close()
    _, stdout, stderr = client.exec_command(
        "/opt/falcon-admin/.venv/bin/python /tmp/_sim_jalali_panel.py", timeout=120
    )
    out = stdout.read().decode("utf-8", "replace")
    err = stderr.read().decode("utf-8", "replace")
    sys.stdout.write(out)
    if err.strip():
        sys.stdout.write("\nSTDERR:\n" + err[:3000] + "\n")
    code = stdout.channel.recv_exit_status()
    client.close()
    if code != 0 or "SIM_OK" not in out:
        raise SystemExit(f"sim failed exit={code}")


if __name__ == "__main__":
    main()
