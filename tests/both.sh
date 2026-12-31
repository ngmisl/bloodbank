#!/bin/sh
# The break-out test, as this user and, if this is root, also as an ordinary user. In parallel.
#   sh tests/both.sh PATH/TO/bloodbank
set -eu
bank=$(realpath "$1"); here=$(dirname "$(realpath "$0")"); dir=$(mktemp -d)
cd /
python3 -I "$here/cage.py" "$bank" > "$dir/me" 2>&1 & me=$!
if [ "$(id -u)" = 0 ]; then
    n=$(mktemp -d /tmp/bb-nobody.XXXXXX); cp "$bank" "$n/bloodbank"; cp -r "$here" "$n/tests"; mkdir "$n/t"; chmod -R a+rX "$n"; chown nobody "$n/t"
    env -i PATH=/usr/local/bin:/usr/bin:/bin BB_TMP="$n/t" HOME="$n/t" setpriv --reuid nobody --regid nogroup --clear-groups python3 -I "$n/tests/cage.py" "$n/bloodbank" > "$dir/nobody" 2>&1 & no=$!
fi
bad=0
wait "$me" || bad=1; echo "== as $(id -un)"; grep -E "WRONG|^programs|attempts|Error:|no cage" "$dir/me" || true
if [ -n "${no:-}" ]; then wait "$no" || bad=1; echo "== as nobody"; grep -E "WRONG|^programs|attempts|Error:|no cage" "$dir/nobody" || true; fi
echo "full tables: $dir"
exit "$bad"
