from pathlib import Path
import paramiko
import time

HOST = "76.13.146.52"
PASSWORD = os.environ.get("FALCON_VPS_PASSWORD", "")
MYSQL_PWD = "Ashk@n123456789"
OUT = Path(r"E:\ashkanmasoumian-backup\critical_extra")
OUT.mkdir(parents=True, exist_ok=True)

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username="root", password=PASSWORD, timeout=30, allow_agent=False, look_for_keys=False)
cmd = (
    f"MYSQL_PWD='{MYSQL_PWD}' mysqldump -uroot --all-databases --single-transaction "
    f"--routines --triggers --events > /tmp/all-databases.sql && ls -lh /tmp/all-databases.sql"
)
print("dumping…", flush=True)
_i, o, e = ssh.exec_command(cmd, timeout=1800)
print(o.read().decode(), flush=True)
print(e.read().decode(), flush=True)

sftp = ssh.open_sftp()
remote = "/tmp/all-databases.sql"
local = OUT / "all-databases.sql"
size = sftp.stat(remote).st_size
offset = 0
print("download", size, flush=True)
with sftp.file(remote, "rb") as rf, open(local, "wb") as lf:
    while offset < size:
        chunk = rf.read(min(4 * 1024 * 1024, size - offset))
        if not chunk:
            break
        lf.write(chunk)
        offset += len(chunk)
sftp.close()
ssh.close()
print("OK", local, local.stat().st_size)
