"""دانلود آرشیو بکاپ با ازسرگیری (resume) روی قطع اتصال."""
from __future__ import annotations

import os
import time
from pathlib import Path

import paramiko

HOST = "76.13.146.52"
PASSWORD = os.environ.get("VPS_PASSWORD", os.environ.get("FALCON_VPS_PASSWORD", ""))
REMOTE = "/tmp/ashkanmasoumian-full-20261124_192155.tar.gz"
OUT_DIR = Path(r"E:\ashkanmasoumian-backup\20261124_192155")
OUT_DIR.mkdir(parents=True, exist_ok=True)
LOCAL = OUT_DIR / Path(REMOTE).name


def connect():
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(
        HOST,
        username="root",
        password=PASSWORD,
        timeout=40,
        banner_timeout=40,
        auth_timeout=40,
        allow_agent=False,
        look_for_keys=False,
    )
    return ssh


def main():
    ssh = connect()
    sftp = ssh.open_sftp()
    size = sftp.stat(REMOTE).st_size
    print(f"Remote size: {size}", flush=True)
    sftp.close()
    ssh.close()

    offset = LOCAL.stat().st_size if LOCAL.exists() else 0
    print(f"Local offset: {offset}", flush=True)

    while offset < size:
        try:
            ssh = connect()
            sftp = ssh.open_sftp()
            with sftp.file(REMOTE, "rb") as rf, open(LOCAL, "ab" if offset else "wb") as lf:
                rf.prefetch(size)
                rf.seek(offset)
                while offset < size:
                    chunk = rf.read(min(4 * 1024 * 1024, size - offset))
                    if not chunk:
                        break
                    lf.write(chunk)
                    offset += len(chunk)
                    if offset % (50 * 1024 * 1024) < 4 * 1024 * 1024:
                        print(f"  {offset}/{size} ({100*offset/size:.1f}%)", flush=True)
            sftp.close()
            ssh.close()
        except Exception as exc:
            print(f"Interrupted at {offset}: {exc}; retry in 3s…", flush=True)
            time.sleep(3)
            continue
        break

    print("Done:", LOCAL, LOCAL.stat().st_size, flush=True)
    (OUT_DIR / "backup_meta.json").write_text(
        f'{{"archive":"{LOCAL.as_posix()}","bytes":{LOCAL.stat().st_size}}}',
        encoding="utf-8",
    )
    Path(r"E:\ashkanmasoumian-backup\LATEST.txt").write_text(str(OUT_DIR), encoding="utf-8")


if __name__ == "__main__":
    main()
