"""Compare local admin/bot trees with production ignoring CRLF differences.

Prints files whose CONTENT really differs (after normalizing line endings).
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
    raise SystemExit("no password")

ROOT = Path(__file__).resolve().parent.parent
TREES = [
    ("admin", ROOT / "falconvpn_admin", "/opt/falcon-admin"),
    ("bot", ROOT / "falconvpn_bot", "/root/falcon-bot"),
]
SKIP_DIRS = {
    ".venv", ".venv_old_broken", ".venv_broken_ashkan", "qa_shots", "__pycache__",
    "staticfiles", ".git", "media", ".pytest_cache", "venv", "data", "tests",
}
SKIP_FILES = {".env", "db.sqlite3", "bot.db", "migrate_mysql_to_sqlite.py"}
CODE_ONLY_SUFFIX = {".py", ".html", ".txt", ".css"}
SKIP_TOP = {"static", "staticfiles"}


def collect(root: Path) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if any(part in SKIP_DIRS for part in Path(rel).parts):
            continue
        if Path(rel).parts[0] in SKIP_TOP:
            continue
        if path.suffix not in CODE_ONLY_SUFFIX:
            continue
        if path.name in SKIP_FILES or path.suffix in {".pyc", ".pyo", ".bak", ".rar", ".tgz"}:
            continue
        out[rel] = path
    return out


def norm(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(HOST, username=USER, password=PASSWORD, timeout=25, look_for_keys=False, allow_agent=False)
sftp = client.open_sftp()

for label, local_root, remote_root in TREES:
    files = collect(local_root)
    real = []
    eol_only = []
    missing = []
    for rel, path in sorted(files.items()):
        try:
            with sftp.file(f"{remote_root}/{rel}", "rb") as fh:
                remote = fh.read()
        except IOError:
            missing.append(rel)
            continue
        local = path.read_bytes()
        if local == remote:
            continue
        if norm(local) == norm(remote):
            eol_only.append(rel)
        else:
            real.append(rel)
    print(f"\n=== {label}: {len(files)} files | real-diff {len(real)} | eol-only {len(eol_only)} | new {len(missing)}")
    for rel in real:
        print("  REAL  ", rel)
    for rel in missing:
        print("  NEW   ", rel)

sftp.close()
client.close()
