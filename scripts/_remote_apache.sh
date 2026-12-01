#!/usr/bin/env bash
# Read-only: apache vhost config for the domain.
set -uo pipefail

echo "== sites-enabled =="
ls -l /etc/apache2/sites-enabled/ 2>/dev/null

echo
echo "== enabled modules (proxy subset) =="
apache2ctl -M 2>/dev/null | grep -E 'proxy|rewrite|headers|ssl' || true

echo
echo "== vhost files containing ashkanmasoumian =="
grep -rln "ashkanmasoumian" /etc/apache2/ 2>/dev/null

echo
for f in $(grep -rln "ashkanmasoumian" /etc/apache2/ 2>/dev/null); do
  echo "===== $f ====="
  cat "$f"
done
