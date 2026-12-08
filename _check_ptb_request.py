#!/usr/bin/env python3
import paramiko
from pathlib import Path

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"

REMOTE = r'''
/root/falcon-bot/venv/bin/python - <<'PY'
import inspect
from telegram.request import HTTPXRequest
print('ptb HTTPXRequest sig:', inspect.signature(HTTPXRequest.__init__))
import telegram, httpx
print('telegram', telegram.__version__)
print('httpx', httpx.__version__)
PY
'''

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username="root", password=PASSWORD, timeout=25, allow_agent=False, look_for_keys=False)
stdin, stdout, stderr = c.exec_command(REMOTE, timeout=30)
print(stdout.read().decode("utf-8", "replace"))
print(stderr.read().decode("utf-8", "replace")[:1000])
c.close()
