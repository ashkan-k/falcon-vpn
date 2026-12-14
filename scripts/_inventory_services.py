#!/usr/bin/env python3
"""Collect Falcon systemd/services and active hosts detail."""
from __future__ import annotations

import sys
import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REMOTE = r"""
import sqlite3, subprocess
from pathlib import Path

def sh(cmd):
    try:
        return subprocess.check_output(cmd, shell=True, stderr=subprocess.STDOUT, text=True, timeout=60)
    except Exception as e:
        return str(e)

print("===== SYSTEMD FALCON =====")
print(sh("systemctl list-units --type=service --all | grep -iE 'falcon|marz|sub|bot|gunicorn|cisia' || true"))
print(sh("ls -la /etc/systemd/system/*falcon* /etc/systemd/system/*sub* /etc/systemd/system/*bot* /etc/systemd/system/*marz* 2>/dev/null"))
for f in sorted(Path('/etc/systemd/system').glob('*falcon*')):
    print('====', f, '====')
    print(f.read_text())
for f in sorted(Path('/etc/systemd/system').glob('*sub*')):
    print('====', f, '====')
    print(f.read_text()[:1500])

print("===== docker-compose =====")
print(Path('/opt/marzban/docker-compose.yml').read_text())

print("===== ACTIVE HOSTS ONLY =====")
c=sqlite3.connect('/var/lib/marzban/db.sqlite3'); c.row_factory=sqlite3.Row
print('users', list(c.execute('SELECT status,count(*) FROM users GROUP BY status')))
print('proxies', list(c.execute('SELECT type,count(*) FROM proxies GROUP BY type')))
for r in c.execute("SELECT id,remark,address,port,inbound_tag,sni,fingerprint,is_disabled FROM hosts WHERE is_disabled=0 ORDER BY id"):
    print(dict(r))

print("===== PROCESSES =====")
print(sh("ps -ef | grep -iE 'gunicorn|falcon|sub.inject|8012|bot.py|marzban' | grep -v grep"))

print("===== 8012 service =====")
print(sh("ss -lntp | grep 8012; ls -la /opt/falcon* /usr/local/bin/falcon* 2>/dev/null; head -80 /usr/local/bin/falcon-443-guard.sh 2>/dev/null"))

print("===== apache proxy map =====")
print(Path('/etc/apache2/sites-enabled/falconplus-ssl.conf').read_text())
"""


def main():
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect("185.202.113.159", username="root", password="P0ia5pf1dySH^l~x",
              timeout=30, look_for_keys=False, allow_agent=False)
    try:
        sftp = c.open_sftp()
        with sftp.file("/tmp/inventory_services.py", "w") as f:
            f.write(REMOTE)
        sftp.close()
        _, stdout, stderr = c.exec_command("python3 /tmp/inventory_services.py", timeout=90)
        stdout.channel.settimeout(90)
        print(stdout.read().decode("utf-8", "replace"))
        err = stderr.read().decode("utf-8", "replace")
        if err.strip():
            print("---STDERR---\n", err[-1500:])
    finally:
        c.close()


if __name__ == "__main__":
    main()
