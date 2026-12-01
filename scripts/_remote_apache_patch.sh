#!/usr/bin/env bash
# Add the public guide route (/s/) to the HTTPS vhost, test, reload.
set -euo pipefail

CONF=/etc/apache2/sites-available/site-le-ssl.conf
STAMP=$(date +%Y%m%d_%H%M%S)
cp "$CONF" "/root/db-backups/site-le-ssl.conf.$STAMP"

if grep -q '^[[:space:]]*ProxyPass /s/ ' "$CONF"; then
  echo "already present"
else
  python3 - "$CONF" <<'PY'
import io, sys
path = sys.argv[1]
text = io.open(path, encoding="utf-8").read()
anchor = "    ProxyPassReverse /falcon/ http://127.0.0.1:8011/falcon/"
block = (
    anchor
    + "\n\n    # falcon-guide: صفحه عمومی راهنمای اتصال\n"
    + "    ProxyPass /s/ http://127.0.0.1:8011/s/\n"
    + "    ProxyPassReverse /s/ http://127.0.0.1:8011/s/"
)
if anchor not in text:
    raise SystemExit("anchor not found")
text = text.replace(anchor, block, 1)
io.open(path, "w", encoding="utf-8").write(text)
print("patched")
PY
fi

apache2ctl configtest
systemctl reload apache2
sleep 2
systemctl is-active apache2

echo "== local check through apache (Host header) =="
curl -s -o /dev/null -w 'guide_local=%{http_code}\n' \
  -H 'Host: ashkanmasoumian.com' http://127.0.0.1/s/INVALID.TOKEN/ || true
grep -n "falcon/\|/s/" "$CONF" | tail -6
