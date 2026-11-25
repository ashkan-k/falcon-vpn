"""Run a shell script/command on the Falcon VPS and print stdout/stderr.

Usage:
    python scripts/ssh_run.py "<one line command>"
    python scripts/ssh_run.py --file scripts/_remote_script.sh

The --file mode pipes the file into `bash -s` on the server, which avoids all
PowerShell/SSH quoting problems for multi-line inspection scripts.
"""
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


def connect() -> paramiko.SSHClient:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(
        HOST,
        username=USER,
        password=PASSWORD,
        timeout=25,
        look_for_keys=False,
        allow_agent=False,
    )
    return client


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit('usage: python scripts/ssh_run.py "<command>" | --file <script>')

    client = connect()
    try:
        if sys.argv[1] == "--file":
            script = Path(sys.argv[2]).read_text(encoding="utf-8").replace("\r\n", "\n")
            stdin, stdout, stderr = client.exec_command("bash -s", timeout=900)
            stdin.write(script)
            stdin.flush()
            stdin.channel.shutdown_write()
        else:
            stdin, stdout, stderr = client.exec_command(sys.argv[1], timeout=600)
        out = stdout.read().decode("utf-8", "replace")
        err = stderr.read().decode("utf-8", "replace")
        code = stdout.channel.recv_exit_status()
        print(out)
        if err.strip():
            print("--- STDERR ---")
            print(err)
        print(f"--- EXIT {code} ---")
    finally:
        client.close()


if __name__ == "__main__":
    main()
