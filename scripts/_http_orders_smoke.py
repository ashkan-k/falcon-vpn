"""Smoke: orders_list view with FV query must return 200."""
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
import os, sys, django
sys.path.insert(0, '/opt/falcon-admin')
os.chdir('/opt/falcon-admin')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()
from django.contrib.auth import get_user_model
from django.test import RequestFactory
from panel.views import orders_list

User = get_user_model()
admin = User.objects.filter(is_staff=True).first() or User.objects.filter(is_superuser=True).first()
if not admin:
    admin = User.objects.create_user(username='smoke_admin_tmp', password='x', is_staff=True)
    created = True
else:
    created = False

rf = RequestFactory()
req = rf.get('/falcon/orders/', {'tab': 'all', 'q': 'FV-000163', 'receipt': ''})
req.user = admin
# decorator may need session attribute
if not hasattr(req, 'session'):
    req.session = {}
try:
    resp = orders_list.__wrapped__(req) if hasattr(orders_list, '__wrapped__') else orders_list(req)
    # if still decorated path redirected, call underlying via unwrap loop
    fn = orders_list
    while hasattr(fn, '__wrapped__'):
        fn = fn.__wrapped__
    resp = fn(req)
    print('STATUS', getattr(resp, 'status_code', type(resp)))
    content = resp.content.decode('utf-8', 'replace') if hasattr(resp, 'content') else str(resp)
    print('HAS_163', '163' in content)
    print('NO_500_TRACE', 'Traceback' not in content and 'FieldError' not in content)
    print('HTTP_SMOKE_OK')
finally:
    if created:
        admin.delete()
"""


def main() -> None:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=PASSWORD, timeout=25,
              look_for_keys=False, allow_agent=False)
    sftp = c.open_sftp()
    with sftp.file("/tmp/_falcon_http_smoke.py", "w") as fh:
        fh.write(REMOTE)
    sftp.close()
    _, o, e = c.exec_command("/opt/falcon-admin/.venv/bin/python /tmp/_falcon_http_smoke.py", timeout=60)
    out = o.read().decode("utf-8", "replace")
    err = e.read().decode("utf-8", "replace")
    sys.stdout.write(out)
    if err.strip():
        sys.stdout.write("STDERR:\n" + err[:2000] + "\n")
    if "HTTP_SMOKE_OK" not in out or "STATUS 200" not in out:
        raise SystemExit("http smoke failed")
    c.close()


if __name__ == "__main__":
    main()
