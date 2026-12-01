#!/usr/bin/env bash
# Idempotent .env setup for the guide page (backup first).
set -euo pipefail

STAMP=$(date +%Y%m%d_%H%M%S)
SECRET='epbDek9e9LOrwb2YSNaU7_pk6bSS71Gh65fcb2xY57cH7iVs'
ADMIN_ENV=/opt/falcon-admin/.env
BOT_ENV=/root/falcon-bot/.env

mkdir -p /root/db-backups
cp "$ADMIN_ENV" "/root/db-backups/admin.env.$STAMP"
cp "$BOT_ENV"   "/root/db-backups/bot.env.$STAMP"
echo "env backups: /root/db-backups/*.env.$STAMP"

upsert() {
  local file=$1 key=$2 val=$3
  if grep -q "^${key}=" "$file"; then
    sed -i "s|^${key}=.*|${key}=${val}|" "$file"
  else
    # keep exactly one trailing newline before appending
    [ -n "$(tail -c 1 "$file")" ] && printf '\n' >> "$file"
    printf '%s=%s\n' "$key" "$val" >> "$file"
  fi
}

upsert "$ADMIN_ENV" GUIDE_SECRET "$SECRET"
upsert "$BOT_ENV"   GUIDE_SECRET "$SECRET"
upsert "$BOT_ENV"   PUBLIC_GUIDE_BASE "https://ashkanmasoumian.com"

echo "== admin keys =="
grep -E '^(GUIDE_SECRET)=' "$ADMIN_ENV" | sed 's/=.*/=<set>/'
echo "== bot keys =="
grep -E '^(GUIDE_SECRET|PUBLIC_GUIDE_BASE)=' "$BOT_ENV" | sed 's/GUIDE_SECRET=.*/GUIDE_SECRET=<set>/'
