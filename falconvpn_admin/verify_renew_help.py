import sys

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(
    "76.13.146.52",
    username="root",
    password=os.environ.get("FALCON_VPS_PASSWORD", ""),
    timeout=25,
    look_for_keys=False,
    allow_agent=False,
)
cmd = (
    "grep -nE 'تمدید همان کانفیگ|خرید کانفیگ جدید نیست|HELP_PARTS|آموزش اتصال' "
    "/root/falcon-bot/handlers/shop.py /root/falcon-bot/handlers/support.py | head -20; "
    "systemctl is-active falcon-bot falcon-admin"
)
_, o, e = c.exec_command(cmd)
print(o.read().decode("utf-8", "replace"))
err = e.read().decode("utf-8", "replace")
if err.strip():
    print(err)
c.close()
