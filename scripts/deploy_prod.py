"""Deploy the Falcon admin panel + Telegram bot to production.

Two phases:
    python scripts/deploy_prod.py            # report only (no changes on the server)
    python scripts/deploy_prod.py --apply    # upload, migrate, restart, verify

The remote side is handled with plain shell over one SSH channel, and every
change is preceded by a backup tarball.
"""
from __future__ import annotations

import os

import argparse
import hashlib
import io
import sys
import tarfile
from pathlib import Path

import paramiko

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOST = "185.202.113.159"
USER = "root"
PASSWORD = os.getenv("FALCON_VPS_PASSWORD", "")
if not PASSWORD:
    _secret = Path(__file__).resolve().parent / ".vps_password"
    if _secret.exists():
        PASSWORD = _secret.read_text(encoding="utf-8").strip()
if not PASSWORD:
    raise SystemExit("set FALCON_VPS_PASSWORD or create scripts/.vps_password")

LOCAL_ROOT = Path(__file__).resolve().parent.parent
ADMIN_LOCAL = LOCAL_ROOT / "falconvpn_admin"
BOT_LOCAL = LOCAL_ROOT / "falconvpn_bot"
ADMIN_REMOTE = "/opt/falcon-admin"
BOT_REMOTE = "/root/falcon-bot"

ADMIN_EXCLUDE_DIRS = {
    ".venv", ".venv_old_broken", ".venv_broken_ashkan", "qa_shots",
    "__pycache__", "staticfiles", ".git", "media", ".pytest_cache",
}
ADMIN_EXCLUDE_FILES = {
    "qa_panel_playwright.py", "qa_prod_playwright.py", "check_prod_nginx.py",
    "check_refund_prod.py", "deploy_remote.py", ".env", "db.sqlite3",
    "qa_server_out.txt", "qa_server_err.txt", "README.md", "run.bat", ".gitignore",
    "send_volume_test.py", "verify_prod_features.py", "verify_renew_help.py",
    "qa_features_playwright.py", "qa_full_features_playwright.py", "qa_volume_alert_live.py",
}
BOT_EXCLUDE_DIRS = {".venv", "venv", "__pycache__", ".git", "data", "tests", ".pytest_cache"}
BOT_EXCLUDE_FILES = {
    ".env", ".bot.lock", "README.md", "migrate_mysql_to_sqlite.py",
    "falconvpn_bot.rar", "bot.db", "schema.sql", ".gitignore",
}


def collect(root: Path, exclude_dirs: set[str], exclude_files: set[str]) -> dict[str, Path]:
    files: dict[str, Path] = {}
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if any(part in exclude_dirs for part in Path(rel).parts):
            continue
        if path.name in exclude_files or path.suffix in {".pyc", ".pyo"}:
            continue
        if path.name.endswith((".sqlite3", ".bak", ".bak-direct", ".rar", ".tgz")):
            continue
        files[rel] = path
    return files


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pack(files: dict[str, Path], root: Path) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for rel, path in sorted(files.items()):
            tar.add(path, arcname=rel)
    return buf.getvalue()


def connect() -> paramiko.SSHClient:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(HOST, username=USER, password=PASSWORD, timeout=25,
                   look_for_keys=False, allow_agent=False)
    return client


def remote_hashes(client: paramiko.SSHClient, base: str, rels: list[str]) -> dict[str, str]:
    """sha256 of the given relative paths under base (missing ones omitted)."""
    if not rels:
        return {}
    stdin, stdout, stderr = client.exec_command(
        f"cd {base} && sha256sum -z -- {' '.join(sh_quote(r) for r in rels)} | tr '\\0' '\\n'",
        timeout=180,
    )
    out = stdout.read().decode("utf-8", "replace")
    result: dict[str, str] = {}
    for line in out.splitlines():
        line = line.strip()
        if not line or "  " not in line:
            continue
        digest, rel = line.split("  ", 1)
        result[rel.lstrip("./")] = digest
    return result


def sh_quote(value: str) -> str:
    return "'" + value.replace("'", "'\\''") + "'"


def diff_report(label: str, client: paramiko.SSHClient, base: str,
                files: dict[str, Path]) -> list[str]:
    rels = sorted(files)
    remote = remote_hashes(client, base, rels)
    changed, added, same = [], [], []
    for rel in rels:
        local_digest = sha256_file(files[rel])
        remote_digest = remote.get(rel)
        if remote_digest is None:
            added.append(rel)
        elif remote_digest != local_digest:
            changed.append(rel)
        else:
            same.append(rel)
    print(f"\n=== {label} ({base}) ===")
    print(f"files: {len(rels)}  |  unchanged: {len(same)}  |  changed: {len(changed)}  |  new: {len(added)}")
    for rel in added:
        print(f"  + NEW      {rel}")
    for rel in changed:
        print(f"  ~ CHANGED  {rel}")
    return added + changed


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="actually deploy")
    args = parser.parse_args()

    admin_files = collect(ADMIN_LOCAL, ADMIN_EXCLUDE_DIRS, ADMIN_EXCLUDE_FILES)
    bot_files = collect(BOT_LOCAL, BOT_EXCLUDE_DIRS, BOT_EXCLUDE_FILES)
    print(f"local admin files: {len(admin_files)}   local bot files: {len(bot_files)}")

    client = connect()
    try:
        admin_delta = diff_report("ADMIN", client, ADMIN_REMOTE, admin_files)
        bot_delta = diff_report("BOT", client, BOT_REMOTE, bot_files)

        if not args.apply:
            print("\n(report only — rerun with --apply to deploy)")
            return

        print("\n=== UPLOAD ===")
        admin_tar = pack(admin_files, ADMIN_LOCAL)
        bot_tar = pack(bot_files, BOT_LOCAL)
        print(f"admin tar: {len(admin_tar)} bytes   bot tar: {len(bot_tar)} bytes")
        sftp = client.open_sftp()
        for blob, remote in ((admin_tar, "/tmp/falcon-admin-update.tgz"),
                             (bot_tar, "/tmp/falcon-bot-update.tgz")):
            with sftp.file(remote, "wb") as fh:
                fh.write(blob)
        sftp.close()
        print("uploaded")

        print("\n=== REMOTE PHASE ===")
        script = (Path(__file__).resolve().parent / "remote_deploy.sh").read_text(encoding="utf-8")
        script = script.replace("\r\n", "\n")
        stdin, stdout, stderr = client.exec_command("bash -s", timeout=600)
        stdin.write(script)
        stdin.flush()
        stdin.channel.shutdown_write()
        out = stdout.read().decode("utf-8", "replace")
        err = stderr.read().decode("utf-8", "replace")
        code = stdout.channel.recv_exit_status()
        print(out)
        if err.strip():
            print("--- STDERR ---")
            print(err)
        print(f"--- EXIT {code} ---")
        if "DEPLOY_OK" not in out:
            raise SystemExit("DEPLOY FAILED — see output above")
        print(f"\nadmin_delta={len(admin_delta)} bot_delta={len(bot_delta)}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
