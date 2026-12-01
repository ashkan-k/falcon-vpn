#!/usr/bin/env bash
set -uo pipefail
echo "== backups =="
ls -lh /root/db-backups/ | tail -6
ls -lh /opt/falcon-admin-backups/ | tail -3
ls -lh /root/falcon-bot-backups/ | tail -3

echo
echo "== services =="
systemctl is-active falcon-admin falcon-bot apache2
systemctl is-enabled falcon-admin falcon-bot

echo
echo "== bot journal since deploy =="
journalctl -u falcon-bot --since "-15 min" --no-pager | tail -20

echo
echo "== panel journal errors =="
journalctl -u falcon-admin --since "-15 min" --no-pager | grep -iE "error|traceback" | tail -5 || echo "no errors"

echo
echo "== guide secret wired in panel? =="
cd /opt/falcon-admin
.venv/bin/python -c "import os;os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings');import django;django.setup();from django.conf import settings;print('GUIDE_SECRET len', len(settings.GUIDE_SECRET))"

echo
echo "== guide secret wired in bot? =="
cd /root/falcon-bot
venv/bin/python -c "import config;print('bot GUIDE_SECRET len', len(config.GUIDE_SECRET));print('PUBLIC_GUIDE_BASE', config.PUBLIC_GUIDE_BASE)"

echo
echo "== db integrity =="
sqlite3 /root/data/bot.db "pragma integrity_check;"
sqlite3 /root/data/bot.db "select count(*) as plans from plans; select count(*) from users; select count(*) from orders;"
