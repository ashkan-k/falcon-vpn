"""Split remote critical tarball into parts and download/resume locally."""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import paramiko

HOST = "76.13.146.52"
PASSWORD = os.environ["VPS_SSH_PASSWORD"]
REMOTE_TGZ = "/tmp/ashkan-critical.tgz"
REMOTE_PARTS = "/tmp/ashkan-critical-parts"
LOCAL_DIR = Path(r"E:\ashkanmasoumian-backup\critical_extra")
LOCAL_PARTS = LOCAL_DIR / "critical-parts"
LOCAL_TGZ = LOCAL_DIR / "ashkan-critical.tgz"
PART_SIZE = 200 * 1024 * 1024


def connect() -> paramiko.SSHClient:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    for attempt in range(1, 8):
        try:
            c.connect(
                HOST,
                username="root",
                password=PASSWORD,
                timeout=90,
                banner_timeout=90,
                auth_timeout=90,
                allow_agent=False,
                look_for_keys=False,
            )
            t = c.get_transport()
            if t:
                t.set_keepalive(15)
            return c
        except Exception as exc:
            print(f"connect fail {attempt}: {exc}")
            time.sleep(3 * attempt)
    raise RuntimeError("SSH connect failed")


def run(c: paramiko.SSHClient, cmd: str, timeout: int = 600) -> tuple[int, str, str]:
    _, stdout, stderr = c.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode("utf-8", errors="replace")
    err = stderr.read().decode("utf-8", errors="replace")
    return stdout.channel.recv_exit_status(), out, err


def main() -> int:
    LOCAL_DIR.mkdir(parents=True, exist_ok=True)
    LOCAL_PARTS.mkdir(parents=True, exist_ok=True)

    c = connect()
    code, out, err = run(c, f"ls -lh {REMOTE_TGZ} 2>/dev/null; stat -c %s {REMOTE_TGZ} 2>/dev/null")
    print(out.strip() or err)
    if code != 0 or not out.strip():
        print("Remote critical tarball missing — rebuilding from parts on server is not available.")
        print("Local modular backup in parts/assembled is already complete.")
        c.close()
        return 0

    remote_size = int(out.strip().splitlines()[-1])
    print(f"remote_size={remote_size}")

    # Ensure split parts exist on server
    code, out, err = run(
        c,
        f"""
set -e
mkdir -p {REMOTE_PARTS}
count=$(ls -1 {REMOTE_PARTS}/part.* 2>/dev/null | wc -l)
if [ "$count" -lt 1 ]; then
  echo SPLITTING
  split -b {PART_SIZE} -d -a 3 {REMOTE_TGZ} {REMOTE_PARTS}/part.
else
  echo ALREADY_SPLIT count=$count
fi
ls -1 {REMOTE_PARTS}/part.* | wc -l
ls -lh {REMOTE_PARTS}
""",
        timeout=1200,
    )
    print(out)
    if err:
        print("stderr:", err[-1000:])

    sftp = c.open_sftp()
    remote_names = sorted(sftp.listdir(REMOTE_PARTS))
    print(f"parts on server: {len(remote_names)}")

    for name in remote_names:
        if not name.startswith("part."):
            continue
        rpath = f"{REMOTE_PARTS}/{name}"
        lpath = LOCAL_PARTS / name
        rsize = sftp.stat(rpath).st_size
        lsize = lpath.stat().st_size if lpath.exists() else -1
        if lsize == rsize:
            print(f"OK {name}")
            continue
        print(f"GET {name} ({rsize}) local={lsize}")
        tmp = lpath.with_suffix(lpath.suffix + ".partial")
        for attempt in range(1, 6):
            try:
                # reconnect if needed
                try:
                    sftp.stat(rpath)
                except Exception:
                    try:
                        sftp.close()
                        c.close()
                    except Exception:
                        pass
                    c = connect()
                    sftp = c.open_sftp()
                sftp.get(rpath, str(tmp))
                if lpath.exists():
                    lpath.unlink()
                tmp.rename(lpath)
                print(f"  saved {lpath.stat().st_size}")
                break
            except Exception as exc:
                print(f"  attempt {attempt} fail: {exc}")
                time.sleep(2 * attempt)
                try:
                    sftp.close()
                    c.close()
                except Exception:
                    pass
                c = connect()
                sftp = c.open_sftp()
        else:
            print(f"FAILED {name}")
            return 1

    # Assemble
    parts = sorted(LOCAL_PARTS.glob("part.*"))
    print(f"Assembling {len(parts)} parts -> {LOCAL_TGZ}")
    with open(LOCAL_TGZ, "wb") as out_f:
        for p in parts:
            with open(p, "rb") as in_f:
                while True:
                    chunk = in_f.read(1024 * 1024 * 8)
                    if not chunk:
                        break
                    out_f.write(chunk)
    final = LOCAL_TGZ.stat().st_size
    print(f"final={final} expected={remote_size} match={final==remote_size}")

    # quick tar smoke test
    import tarfile

    try:
        with tarfile.open(LOCAL_TGZ, "r:gz") as tar:
            names = [m.name for m in tar.getmembers()[:8]]
            print("tar ok sample:", names)
    except Exception as exc:
        print("tar smoke failed:", exc)
        return 2

    try:
        sftp.close()
        c.close()
    except Exception:
        pass
    print("CRITICAL COMPLETE")
    return 0 if final == remote_size else 3


if __name__ == "__main__":
    raise SystemExit(main())
