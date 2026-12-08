#!/usr/bin/env python3
import paramiko
from pathlib import Path

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"

REMOTE = r"""
set -e
echo '=== DNS/Telegram reachability ==='
getent hosts api.telegram.org || true
curl -sS -o /dev/null -w 'api_tg:%{http_code} time:%{time_total}\n' --max-time 15 https://api.telegram.org/ || true
curl -sS -o /dev/null -w 'api_tg_getMe_path:%{http_code}\n' --max-time 15 https://api.telegram.org/ || true
TOKEN=$(grep -E '^BOT_TOKEN=' /root/falcon-bot/.env | cut -d= -f2-)
curl -sS --max-time 20 "https://api.telegram.org/bot${TOKEN}/getMe" | head -c 300; echo
# try getFile for a recent photo if any - skip
echo '=== proxy env ==='
env | grep -i proxy || true
grep -iE 'proxy|PROXY' /root/falcon-bot/.env /etc/systemd/system/falcon-bot.service || true
ls /opt/gost /root/gost /usr/local/bin/gost 2>/dev/null || true
ss -tlnp | egrep ':1080|:7890|:9050|:8118|:2080' || true
"""

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username="root", password=PASSWORD, timeout=25, allow_agent=False, look_for_keys=False)
stdin, stdout, stderr = c.exec_command(REMOTE, timeout=90)
print(stdout.read().decode("utf-8", "replace"))
err = stderr.read().decode("utf-8", "replace")
if err.strip():
    print("STDERR:", err[:2000])
c.close()
