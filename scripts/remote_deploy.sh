#!/usr/bin/env bash
# Remote phase of the Falcon deploy. Runs on the VPS as root via `bash -s`.
#
# Order matters: dependencies install and the staging import gate happen while
# production is still up. Only after both pass do we stop the services, swap the
# code, migrate, restart. On any failure the previous code is restored.
set -euo pipefail

STAMP=$(date +%Y%m%d_%H%M%S)
ADMIN=/opt/falcon-admin
BOT=/root/falcon-bot
PY_ADMIN=$ADMIN/.venv/bin/python
PY_BOT=$BOT/venv/bin/python
STAGE_BOT=/root/.falcon-stage-bot
STAGE_ADMIN=/root/.falcon-stage-admin
SWAPPED=0
DONE=0

rollback() {
  local rc=$?
  if [ "$DONE" = "1" ]; then return; fi
  echo "!! FAILURE (line $1, rc=$rc)"
  if [ "$SWAPPED" = "1" ]; then
    echo "!! rolling back code from backup tarballs"
    tar -xzf "/opt/falcon-admin-backups/pre_${STAMP}.tgz" -C "$ADMIN" || true
    tar -xzf "/root/falcon-bot-backups/pre_${STAMP}.tgz" -C "$BOT" || true
    rm -f "$BOT/.bot.lock"
    systemctl start falcon-admin falcon-bot || true
    sleep 4
    systemctl is-active falcon-admin falcon-bot || true
    echo "!! ROLLED_BACK"
  else
    echo "!! nothing was swapped yet; production untouched"
  fi
}
trap 'rollback $LINENO' ERR

echo "== 1/8 unpack new code into staging (production untouched) =="
rm -rf "$STAGE_BOT" "$STAGE_ADMIN"
mkdir -p "$STAGE_BOT" "$STAGE_ADMIN"
tar -xzf /tmp/falcon-bot-update.tgz   -C "$STAGE_BOT"
tar -xzf /tmp/falcon-admin-update.tgz -C "$STAGE_ADMIN"
cp "$BOT/.env" "$STAGE_BOT/.env"
cp "$ADMIN/.env" "$STAGE_ADMIN/.env"

echo "== 2/8 install python dependencies from the NEW requirements (additive) =="
"$PY_BOT"   -m pip install --quiet -r "$STAGE_BOT/requirements.txt"
"$PY_ADMIN" -m pip install --quiet -r "$STAGE_ADMIN/requirements.txt"
"$PY_BOT" -c "import qrcode, PIL, importlib.metadata as m; print('bot deps ok: qrcode', m.version('qrcode'), '| pillow', PIL.__version__)"

echo "== 3/8 staging import gate (new code must import before we touch prod) =="
cd "$STAGE_BOT"
DB_PATH=/root/.falcon-stage-bot/dryrun.db \
RECEIPTS_DIR=/root/.falcon-stage-bot/receipts \
  "$PY_BOT" -c "import main; print('bot import gate OK')"

cd "$STAGE_ADMIN"
"$PY_ADMIN" manage.py check 2>&1 | tail -3
echo "staging gate passed"

echo "== 4/8 backup live database and current code =="
mkdir -p /root/db-backups /root/falcon-bot-backups /opt/falcon-admin-backups
sqlite3 /root/data/bot.db ".backup '/root/db-backups/bot_${STAMP}.db'"
ls -lh "/root/db-backups/bot_${STAMP}.db"
tar -czf "/opt/falcon-admin-backups/pre_${STAMP}.tgz" -C "$ADMIN" \
  panel templates static config manage.py requirements.txt
tar -czf "/root/falcon-bot-backups/pre_${STAMP}.tgz" -C "$BOT" \
  --exclude=venv --exclude=__pycache__ --exclude=.bot.lock --exclude=.pytest_cache .
cp "$ADMIN/.env" /tmp/falcon-admin.env.keep
cp "$BOT/.env"   /tmp/falcon-bot.env.keep
echo "backups: pre_${STAMP}.tgz + bot_${STAMP}.db"

echo "== 5/8 stop services and swap code =="
systemctl stop falcon-bot falcon-admin
SWAPPED=1
tar -xzf /tmp/falcon-admin-update.tgz -C "$ADMIN"
tar -xzf /tmp/falcon-bot-update.tgz   -C "$BOT"
cp /tmp/falcon-admin.env.keep "$ADMIN/.env"
cp /tmp/falcon-bot.env.keep   "$BOT/.env"
rm -f "$BOT/.bot.lock"
rm -rf "$BOT"/__pycache__ "$ADMIN"/panel/__pycache__ "$BOT"/handlers/__pycache__ \
       "$BOT"/utils/__pycache__ "$BOT"/data/__pycache__ 2>/dev/null || true
chown -R www-data:www-data "$ADMIN/panel" "$ADMIN/templates" "$ADMIN/static" "$ADMIN/config" 2>/dev/null || true

echo "== 6/8 django migrate + collectstatic + check =="
cd "$ADMIN"
"$PY_ADMIN" manage.py migrate --noinput
"$PY_ADMIN" manage.py collectstatic --noinput -v 0
"$PY_ADMIN" manage.py check

echo "== 7/8 start services =="
systemctl start falcon-admin falcon-bot
sleep 7

echo "== 8/8 health checks and verification =="
systemctl is-active falcon-admin falcon-bot
curl -s -o /dev/null -w 'panel_login_http=%{http_code}\n'     http://127.0.0.1:8011/falcon/login/
curl -s -o /dev/null -w 'panel_dashboard_http=%{http_code}\n' http://127.0.0.1:8011/falcon/dashboard/

cd "$ADMIN"
"$PY_ADMIN" manage.py showmigrations panel | tail -3
test -f "$ADMIN/panel/plan_volume.py"  && echo "OK panel/plan_volume.py"
test -f "$BOT/utils/plans_meta.py"     && echo "OK bot utils/plans_meta.py"
test -f "$BOT/utils/qrcode_png.py"     && echo "OK bot utils/qrcode_png.py"
grep -q "qrcode" "$BOT/requirements.txt" && echo "OK bot requirements has qrcode"

echo "--- bot log (last 15 lines) ---"
journalctl -u falcon-bot -n 15 --no-pager || true
echo "--- admin log (last 8 lines) ---"
journalctl -u falcon-admin -n 8 --no-pager || true

DONE=1
rm -rf "$STAGE_BOT" "$STAGE_ADMIN"
echo DEPLOY_OK
