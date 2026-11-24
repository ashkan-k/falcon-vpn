"""Resume downloading /tmp/ashkan-parts missing local files."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import paramiko

HOST = "76.13.146.52"
PASSWORD = os.environ["VPS_SSH_PASSWORD"]
REMOTE = "/tmp/ashkan-parts"
LOCAL = Path(r"E:\ashkanmasoumian-backup\parts")
CRITICAL_REMOTE_CANDIDATES = [
    "/tmp/ashkan-critical.tgz",
    "/root/ashkan-critical.tgz",
    "/tmp/ashkanmasoumian-backup-work.tar.gz",
]


def connect() -> paramiko.SSHClient:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(
        HOST,
        username="root",
        password=PASSWORD,
        timeout=60,
        banner_timeout=60,
        auth_timeout=60,
        allow_agent=False,
        look_for_keys=False,
    )
    t = c.get_transport()
    if t:
        t.set_keepalive(30)
    return c


def main() -> int:
    LOCAL.mkdir(parents=True, exist_ok=True)
    client = connect()
    sftp = client.open_sftp()
    remote_files = sftp.listdir_attr(REMOTE)
    print(f"Remote files: {len(remote_files)}")
    for attr in sorted(remote_files, key=lambda a: a.filename):
        name = attr.filename
        rpath = f"{REMOTE}/{name}"
        lpath = LOCAL / name
        rsize = attr.st_size or 0
        lsize = lpath.stat().st_size if lpath.exists() else -1
        if lsize == rsize and rsize > 0:
            print(f"OK  {name} ({rsize})")
            continue
        if lsize == 0 or lsize != rsize:
            print(f"GET {name} remote={rsize} local={lsize} ...")
            tmp = lpath.with_suffix(lpath.suffix + ".partial")
            try:
                sftp.get(rpath, str(tmp))
                if tmp.exists():
                    if lpath.exists():
                        lpath.unlink()
                    tmp.rename(lpath)
                got = lpath.stat().st_size if lpath.exists() else 0
                print(f"    -> {got}")
            except Exception as exc:
                print(f"    FAIL {exc}")
                # reconnect and retry once
                try:
                    sftp.close()
                    client.close()
                except Exception:
                    pass
                client = connect()
                sftp = client.open_sftp()
                try:
                    sftp.get(rpath, str(tmp))
                    if tmp.exists():
                        if lpath.exists():
                            lpath.unlink()
                        tmp.rename(lpath)
                    print(f"    retry -> {lpath.stat().st_size}")
                except Exception as exc2:
                    print(f"    RETRY FAIL {exc2}")

    # critical bundle if present
    crit_dir = Path(r"E:\ashkanmasoumian-backup\critical_extra")
    crit_dir.mkdir(parents=True, exist_ok=True)
    for rp in CRITICAL_REMOTE_CANDIDATES:
        try:
            st = sftp.stat(rp)
        except IOError:
            continue
        name = Path(rp).name
        lp = crit_dir / name
        if lp.exists() and lp.stat().st_size == st.st_size:
            print(f"OK critical {name}")
            continue
        print(f"GET critical {name} ({st.st_size})")
        try:
            sftp.get(rp, str(lp))
        except Exception as exc:
            print(f" critical fail {exc}")

    # also dump fresh SQL if missing uncompressed
    sql_gz = LOCAL / "04-all-databases.sql.gz"
    sql_out = crit_dir / "all-databases.sql"
    if sql_gz.exists() and not sql_out.exists():
        import gzip
        print("Decompressing SQL...")
        with gzip.open(sql_gz, "rb") as src, open(sql_out, "wb") as dst:
            while True:
                chunk = src.read(1024 * 1024)
                if not chunk:
                    break
                dst.write(chunk)
        print(f"SQL -> {sql_out} ({sql_out.stat().st_size})")

    sftp.close()
    client.close()
    print("Done resume.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
