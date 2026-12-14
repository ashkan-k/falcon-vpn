#!/usr/bin/env python3
"""Upload and run read-only audit body on server; save raw output locally."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent


def redact_local(t: str) -> str:
    t = re.sub(r'(?i)("privateKey"\s*:\s*")[^"]+"', r'\1[REDACTED]"', t)
    t = re.sub(
        r"(?i)(PASSWORD|SECRET|TOKEN|API_KEY|BOT_TOKEN|SECRET_KEY|SUDO_PASSWORD)\s*=\s*.+",
        r"\1=[REDACTED]",
        t,
    )
    t = re.sub(
        r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b",
        "[REDACTED-UUID]",
        t,
    )
    t = re.sub(r"(?i)(vless|vmess|trojan|ss)://\S+", r"\1://[REDACTED]", t)
    t = t.replace("P0ia5pf1dySH^l~x", "[REDACTED]")
    return t


def main() -> None:
    body = (HERE / "_remote_audit_body.py").read_text(encoding="utf-8")
    out_path = HERE / "_readonly_audit_raw.txt"
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(
        "185.202.113.159",
        username="root",
        password="P0ia5pf1dySH^l~x",
        timeout=30,
        look_for_keys=False,
        allow_agent=False,
    )
    try:
        sftp = c.open_sftp()
        with sftp.file("/tmp/readonly_audit_collect.py", "w") as f:
            f.write(body)
        sftp.close()
        _, stdout, stderr = c.exec_command("python3 /tmp/readonly_audit_collect.py", timeout=480)
        stdout.channel.settimeout(480)
        out = redact_local(stdout.read().decode("utf-8", "replace"))
        err = redact_local(stderr.read().decode("utf-8", "replace"))
        out_path.write_text(out + (("\n---STDERR---\n" + err) if err.strip() else ""), encoding="utf-8")
        print("SAVED", out_path, "bytes", out_path.stat().st_size)
        print("END_MARK", "AUDIT_END" in out)
        if err.strip():
            print("STDERR_TAIL", err[-2000:])
    finally:
        c.close()


if __name__ == "__main__":
    main()
