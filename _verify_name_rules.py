import paramiko
from pathlib import Path

HOST = "185.202.113.159"
pw = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw.read_text(encoding="utf-8").strip() if pw.exists() else "P0ia5pf1dySH^l~x"

REMOTE = r"""
cd /root/falcon-bot
./venv/bin/python - <<'PY'
from utils.helpers import sanitize_config_name as s
for x in ["ashkan", "ashkan_01", "ali123", "علی", "ali-reza", "__", "trialx"]:
    print(x, "=>", s(x))
PY
"""

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username="root", password=PASSWORD, timeout=25, allow_agent=False, look_for_keys=False)
stdin, stdout, stderr = c.exec_command(REMOTE, timeout=30)
print(stdout.read().decode("utf-8", "replace"))
print(stderr.read().decode("utf-8", "replace")[:500])
c.close()
