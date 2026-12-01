#!/usr/bin/env bash
set -uo pipefail
echo "== stylesheet links on login page =="
curl -s -H 'Host: ashkanmasoumian.com' http://127.0.0.1/falcon/login/ | grep -oE '(href|src)="[^"]+"' | head -12
echo
echo "== staticfiles dir =="
ls /opt/falcon-admin/staticfiles | head
echo
echo "== check a couple of assets =="
for p in /falcon-static/css/panel.css /falcon-static/theme/css/style.css /falcon-static/panel/css/panel.css; do
  printf '%s -> ' "$p"
  curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: ashkanmasoumian.com' "http://127.0.0.1$p"
done
