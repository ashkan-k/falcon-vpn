set -u
echo "=== services ==="
systemctl is-active falcon-admin falcon-bot
systemctl show -p NRestarts --value falcon-admin falcon-bot
echo
echo "=== env (the two ids) ==="
grep -n '^\(ADMIN_IDS\|NOTIFY_IDS\)=' /root/falcon-bot/.env
echo
echo "=== bot log: startup lines ==="
journalctl -u falcon-bot -n 40 --no-pager | grep -E "ادمین‌ها|آماده است|Application started|ERROR|Traceback" | tail -6
echo
echo "=== admin log: warnings/errors since last restart ==="
journalctl -u falcon-admin --since "-20 min" --no-pager | grep -iE "error|traceback|warning" | tail -8 || echo "none"
echo
echo "=== http checks ==="
code() { curl -s -o /dev/null -w "%{http_code}" -m 15 "$1"; }
echo "panel login: $(code https://ashkanmasoumian.com/falcon/login/)"
echo "receipts (auth wall, expect 302): $(code https://ashkanmasoumian.com/falcon/receipts/)"
echo "marzban dashboard: $(code https://ashkanmasoumian.com/dashboard/)"
echo
echo "=== static css served ==="
curl -s -o /dev/null -w "falcon-ui.css?v=14 -> %{http_code}\n" -m 15 "https://ashkanmasoumian.com/falcon-static/panel/css/falcon-ui.css?v=14"
curl -s -m 15 "https://ashkanmasoumian.com/falcon-static/panel/css/falcon-ui.css" | grep -c "receipt-thumb-grid\|receipt-scope__item"
