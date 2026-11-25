"""Upload a local script to the VPS and run it there (read-only smoke checks)."""
from __future__ import annotations

import os

import sys
from pathlib import Path

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "76.13.146.52"
USER = "root"
PASSWORD = os.getenv("FALCON_VPS_PASSWORD", "")
if not PASSWORD:
    _secret = Path(__file__).resolve().parent / ".vps_password"
    if _secret.exists():
        PASSWORD = _secret.read_text(encoding="utf-8").strip()
if not PASSWORD:
    raise SystemExit("set FALCON_VPS_PASSWORD or create scripts/.vps_password")

local_script = Path(sys.argv[1]).resolve()
remote_path = f"/tmp/{local_script.name}"
remote_command = sys.argv[2] if len(sys.argv) > 2 else f"cd /opt/falcon-admin && /opt/falcon-admin/.venv/bin/python {remote_path}"

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(HOST, username=USER, password=PASSWORD, timeout=25,
               look_for_keys=False, allow_agent=False)
try:
    sftp = client.open_sftp()
    sftp.put(str(local_script), remote_path)
    sftp.close()
    stdin, stdout, stderr = client.exec_command(remote_command, timeout=300)
    out = stdout.read().decode("utf-8", "replace")
    err = stderr.read().decode("utf-8", "replace")
    code = stdout.channel.recv_exit_status()
    print(out)
    if err.strip():
        print("--- STDERR ---")
        print(err[-3000:])
    print(f"--- EXIT {code} ---")
finally:
    client.close()
