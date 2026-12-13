#!/usr/bin/env python3
"""Sizing info for the apache 4443 fix."""
from __future__ import annotations

import sys
from pathlib import Path

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"

REMOTE = r'''
ps -o rss= -C apache2 | awk '{s+=$1} END {print "apache2 total RSS MB:", s/1024}'
echo "--- top RSS ---"
ps -eo rss,comm --sort=-rss | head -8
echo "--- mpm_event enabled ---"
grep -vE "^#|^$" /etc/apache2/mods-enabled/mpm_event.conf
echo "--- threads per apache proc ---"
for p in $(pgrep -x apache2); do echo "$p $(ls /proc/$p/task | wc -l) threads"; done
echo "--- apache memory now ---"
free -m | head -2
echo "--- ports.conf ---"
grep -vE "^#|^$" /etc/apache2/ports.conf
'''

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username="root", password=PASSWORD, timeout=30, look_for_keys=False, allow_agent=False)
stdin, stdout, stderr = c.exec_command("bash -s", timeout=120)
stdin.write(REMOTE)
stdin.channel.shutdown_write()
print(stdout.read().decode("utf-8", "replace"))
err = stderr.read().decode("utf-8", "replace")
if err.strip():
    print("--- STDERR ---")
    print(err[-1500:])
c.close()
