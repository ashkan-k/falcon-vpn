#!/usr/bin/env python3
"""Deploy gift-claim bot code, then create personalized 5GB gift links and send to all customers."""
from __future__ import annotations

import io
import secrets
import tarfile
import time
from pathlib import Path

import paramiko

HOST = "185.202.113.159"
pw_file = Path(r"E:\ashkanmasoumian-backup\_tmp_falcon_pw_ok.txt")
PASSWORD = pw_file.read_text(encoding="utf-8").strip() if pw_file.exists() else "P0ia5pf1dySH^l~x"
ROOT = Path(__file__).resolve().parent
BOT_ROOT = ROOT / "falconvpn_bot"
ADMIN_ROOT = ROOT / "falconvpn_admin"

CAMPAIGN = "apology_5gb_20261208"
BOT_USERNAME = "FalconVPNs_bot"

MESSAGE_TEMPLATE = """🎁 یه هدیه کوچیک از طرف FalconVPN ❤️

همراه عزیز،
در ادامه عذرخواهی بابت قطعی اخیر سرویس‌ها، تصمیم گرفتیم به پاس صبوری و همراهی شما، ۵ گیگابایت حجم رایگان به عنوان هدیه براتون در نظر بگیریم. 🎉

برای دریافت هدیه‌تون، روی لینک زیر بزنید:

🎁 دریافت ۵ گیگابایت رایگان:
🔗 {gift_link}

امیدواریم این هدیه کوچیک جبران بخشی از مشکلی باشه که براتون پیش اومد.
ممنون که FalconVPN رو انتخاب کردید و کنارمون هستید. ❤️
🦅 تیم FalconVPN"""


def pack(root: Path, exclude_dirs: set[str], exclude_files: set[str]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            if any(p in exclude_dirs for p in Path(rel).parts):
                continue
            if path.name in exclude_files or path.suffix == ".pyc" or path.name.endswith(".sqlite3"):
                continue
            tar.add(path, arcname=rel)
    return buf.getvalue()


REMOTE_CAMPAIGN = r'''
set -e
cd /root/falcon-bot
# ensure schema via short python boot of Database
./venv/bin/python - <<'PY'
import asyncio, secrets, json, time, urllib.request, urllib.error, sqlite3, os
from pathlib import Path

CAMPAIGN = "apology_5gb_20261208"
BOT_USERNAME = "FalconVPNs_bot"
GB = 5

MESSAGE_TEMPLATE = """🎁 یه هدیه کوچیک از طرف FalconVPN ❤️

همراه عزیز،
در ادامه عذرخواهی بابت قطعی اخیر سرویس‌ها، تصمیم گرفتیم به پاس صبوری و همراهی شما، ۵ گیگابایت حجم رایگان به عنوان هدیه براتون در نظر بگیریم. 🎉

برای دریافت هدیه‌تون، روی لینک زیر بزنید:

🎁 دریافت ۵ گیگابایت رایگان:
🔗 {gift_link}

امیدواریم این هدیه کوچیک جبران بخشی از مشکلی باشه که براتون پیش اومد.
ممنون که FalconVPN رو انتخاب کردید و کنارمون هستید. ❤️
🦅 تیم FalconVPN"""

# load token
env = Path('/root/falcon-bot/.env').read_text(encoding='utf-8', errors='replace')
token = ''
for line in env.splitlines():
    if line.startswith('BOT_TOKEN='):
        token = line.split('=',1)[1].strip()
        break
if not token:
    raise SystemExit('no BOT_TOKEN')

from database import Database
from config import DB_PATH

async def prepare():
    db = Database(DB_PATH)
    await db.connect()
    user_ids = await db.list_customer_user_ids()
    print('CUSTOMERS', len(user_ids))
    gifts = []
    for uid in user_ids:
        tok = secrets.token_urlsafe(12).replace('-', 'x').replace('_', 'y')[:18]
        row = await db.ensure_volume_gift(campaign=CAMPAIGN, user_id=uid, token=tok, gb=GB)
        # if already existed, use its token
        gifts.append((uid, row['token'], row.get('status') or 'pending'))
    await db.close()
    return gifts

gifts = asyncio.run(prepare())
print('GIFTS_READY', len(gifts))

# create outbound batch
con = sqlite3.connect('/root/data/bot.db')
con.row_factory = sqlite3.Row
cur = con.cursor()
cur.execute(
    """
    CREATE TABLE IF NOT EXISTS panel_outbound_batch (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kind VARCHAR(32) NOT NULL,
        audience VARCHAR(64) NOT NULL DEFAULT '',
        actor VARCHAR(64) NOT NULL DEFAULT '',
        text TEXT NOT NULL DEFAULT '',
        total INTEGER NOT NULL DEFAULT 0,
        sent INTEGER NOT NULL DEFAULT 0,
        failed INTEGER NOT NULL DEFAULT 0,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """
)
cur.execute(
    """
    CREATE TABLE IF NOT EXISTS panel_outbound_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        batch_id INTEGER NULL,
        user_id BIGINT NOT NULL,
        kind VARCHAR(32) NOT NULL DEFAULT 'direct',
        actor VARCHAR(64) NOT NULL DEFAULT '',
        status VARCHAR(16) NOT NULL DEFAULT 'ok',
        error VARCHAR(512) NOT NULL DEFAULT '',
        text_preview VARCHAR(240) NOT NULL DEFAULT '',
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """
)
preview = MESSAGE_TEMPLATE.format(gift_link='https://t.me/%s?start=gift5_TOKEN' % BOT_USERNAME)[:500]
cur.execute(
    "INSERT INTO panel_outbound_batch (kind, audience, actor, text, total, sent, failed, created_at) VALUES (?,?,?,?,?,?,?,CURRENT_TIMESTAMP)",
    ('broadcast', 'customers_gift5', 'campaign_script', preview, len(gifts), 0, 0),
)
batch_id = cur.lastrowid
con.commit()
print('BATCH', batch_id)

def send_one(uid, text):
    payload = json.dumps({
        'chat_id': int(uid),
        'text': text,
        'disable_web_page_preview': False,
    }, ensure_ascii=False).encode('utf-8')
    req = urllib.request.Request(
        f'https://api.telegram.org/bot{token}/sendMessage',
        data=payload,
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode('utf-8', 'replace')
            data = json.loads(raw) if raw else {}
            if resp.status == 200 and data.get('ok', True):
                return True, ''
            return False, (data.get('description') or raw)[:400]
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode('utf-8', 'replace')
            data = json.loads(body)
            return False, f"{data.get('error_code')}: {data.get('description')}"[:400]
        except Exception:
            return False, f'HTTP {e.code}'
    except Exception as e:
        return False, f'{type(e).__name__}: {e}'[:400]

sent = failed = 0
for i, (uid, tok, status) in enumerate(gifts, 1):
    link = f'https://t.me/{BOT_USERNAME}?start=gift5_{tok}'
    text = MESSAGE_TEMPLATE.format(gift_link=link)
    ok, err = send_one(uid, text)
    cur.execute(
        "INSERT INTO panel_outbound_log (batch_id, user_id, kind, actor, status, error, text_preview, created_at) VALUES (?,?,?,?,?,?,?,CURRENT_TIMESTAMP)",
        (batch_id, int(uid), 'broadcast', 'campaign_script', 'ok' if ok else 'fail', err or '', text.replace('\n',' ')[:220]),
    )
    if ok:
        sent += 1
    else:
        failed += 1
        print(f'FAIL {uid}: {err}')
    if i % 25 == 0:
        con.commit()
        print(f'PROGRESS {i}/{len(gifts)} sent={sent} failed={failed}')
    time.sleep(0.07)

cur.execute('UPDATE panel_outbound_batch SET sent=?, failed=?, total=? WHERE id=?', (sent, failed, sent+failed, batch_id))
con.commit()
# summary of gifts
pending = cur.execute("SELECT COUNT(*) FROM panel_volume_gift WHERE campaign=? AND status='pending'", (CAMPAIGN,)).fetchone()[0]
claimed = cur.execute("SELECT COUNT(*) FROM panel_volume_gift WHERE campaign=? AND status='claimed'", (CAMPAIGN,)).fetchone()[0]
con.close()
print('DONE sent=%s failed=%s batch=%s gifts_pending=%s gifts_claimed=%s' % (sent, failed, batch_id, pending, claimed))
PY
'''


def main() -> None:
    bot = pack(
        BOT_ROOT,
        {".venv", "__pycache__", ".git", "data", "tests", "media"},
        {".env", ".bot.lock", "README.md", "migrate_mysql_to_sqlite.py"},
    )
    print("bot_bytes", len(bot))

    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=PASSWORD, timeout=25, allow_agent=False, look_for_keys=False)
    sftp = c.open_sftp()
    with sftp.file("/tmp/falcon-bot-update.tgz", "wb") as f:
        f.write(bot)
    with sftp.file("/tmp/run_gift_campaign.sh", "w") as f:
        f.write(
            "set -e\n"
            "cp /root/falcon-bot/.env /tmp/falcon-bot-env.bak\n"
            "tar -xzf /tmp/falcon-bot-update.tgz -C /root/falcon-bot\n"
            "cp /tmp/falcon-bot-env.bak /root/falcon-bot/.env\n"
            "rm -f /root/falcon-bot/.bot.lock\n"
            "systemctl restart falcon-bot\n"
            "sleep 3\n"
            "systemctl is-active falcon-bot\n"
            "test -f /root/falcon-bot/handlers/gift_claim.py\n"
            "grep -n gift5_ /root/falcon-bot/handlers/start.py | head -5\n"
            "bash /tmp/run_gift_campaign_body.sh\n"
        )
    with sftp.file("/tmp/run_gift_campaign_body.sh", "w") as f:
        f.write(REMOTE_CAMPAIGN)
    sftp.chmod("/tmp/run_gift_campaign.sh", 0o755)
    sftp.chmod("/tmp/run_gift_campaign_body.sh", 0o755)
    sftp.close()

    print("Deploying bot + running campaign (this may take a few minutes)...")
    stdin, stdout, stderr = c.exec_command("bash /tmp/run_gift_campaign.sh", timeout=1200, get_pty=True)
    # stream-ish
    out = stdout.read().decode("utf-8", "replace")
    err = stderr.read().decode("utf-8", "replace")
    print(out)
    if err.strip():
        print("STDERR:", err[-3000:])
    c.close()


if __name__ == "__main__":
    main()
