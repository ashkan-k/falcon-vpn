import paramiko
from pathlib import Path

OUT = Path(r"E:\ashkanmasoumian-backup\RESTORE_FACTS")
OUT.mkdir(parents=True, exist_ok=True)
ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(
    "76.13.146.52",
    username="root",
    password=os.environ.get("FALCON_VPS_PASSWORD", ""),
    timeout=30,
    allow_agent=False,
    look_for_keys=False,
)
cmds = {
    "apache-sites": "ls -la /etc/apache2/sites-enabled; echo ----; for f in /etc/apache2/sites-enabled/*; do echo ===== $f; cat \"$f\"; done",
    "apache-ports": "cat /etc/apache2/ports.conf; apache2ctl -S 2>&1 | head -100",
    "falcon-admin-env": "find /opt/falcon-admin -maxdepth 3 -name .env -print -exec cat {} \\;",
    "falcon-bot-env": "find /root/falcon-bot -maxdepth 3 -name .env -print -exec cat {} \\;",
    "xray-config": "cat /var/lib/marzban/xray_config.json",
    "core-json": "cat /var/lib/marzban/core.json",
    "gost-backpack": "systemctl list-units --all | grep -Ei 'gost|backpack'; ls /etc/systemd/system/*gost* /etc/systemd/system/*backpack* 2>/dev/null; ps aux | grep -E 'gost|backpack' | grep -v grep",
    "deploy-scripts-heads": "head -n 80 /root/ashkan-deploy.sh; echo ====; head -n 40 /root/promote-stage-to-production.sh",
}
for name, cmd in cmds.items():
    print("collect", name, flush=True)
    _i, o, e = ssh.exec_command(cmd, timeout=180)
    text = o.read().decode("utf-8", "replace")
    err = e.read().decode("utf-8", "replace")
    (OUT / f"{name}.txt").write_text(text + ("\nSTDERR\n" + err if err.strip() else ""), encoding="utf-8")
ssh.close()
print("done")
