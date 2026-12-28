#!/bin/sh
# Runs every suite at once and prints each one's output when it ends. Needs blood 0.0.25 on PATH.
cd "$(dirname "$0")/.." || exit 1
logs=$(mktemp -d) || exit 1
trap 'rm -rf "$logs"' EXIT

blood test >"$logs/blood" 2>&1 & blood=$!
python3 -m unittest discover -s tests -p 'test_client.py' >"$logs/client" 2>&1 & client=$!
python3 -m unittest discover -s tests -p 'test_apps.py' -k Counter >"$logs/counter" 2>&1 & counter=$!
python3 -m unittest discover -s tests -p 'test_apps.py' -k Checklist >"$logs/checklist" 2>&1 & checklist=$!

status=0
for suite in "blood $blood" "client $client" "counter $counter" "checklist $checklist"; do
    name=${suite% *}
    wait "${suite#* }" || status=1
    echo "== $name"
    cat "$logs/$name"
done
[ $status -eq 0 ] && echo "all suites passed" || echo "some suites failed"
exit $status
