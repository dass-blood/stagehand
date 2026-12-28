#!/bin/sh
# Runs every suite, side by side where that is safe, and prints each one's output. Needs blood 0.0.25 on PATH.
cd "$(dirname "$0")/.." || exit 1
logs=$(mktemp -d) || exit 1
trap 'rm -rf "$logs"' EXIT

python3 -m unittest discover -s tests -p 'test_client.py' >"$logs/client" 2>&1 & client=$!

# One at a time: a second blood command in the same tree cancels the first.
{
    mkdir -p build && blood test && blood build counter.main -o build/counter &&
        blood build checklist.main -o build/checklist
} >"$logs/blood" 2>&1 & blood=$!
wait $blood; built=$?

python3 -m unittest discover -s tests -p 'test_apps.py' -k Counter >"$logs/counter" 2>&1 & counter=$!
python3 -m unittest discover -s tests -p 'test_apps.py' -k Checklist >"$logs/checklist" 2>&1 & checklist=$!

status=$built
echo "== blood"
cat "$logs/blood"
for suite in "client $client" "counter $counter" "checklist $checklist"; do
    name=${suite% *}
    wait "${suite#* }" || status=1
    echo "== $name"
    cat "$logs/$name"
done
[ $status -eq 0 ] && echo "all suites passed" || echo "some suites failed"
exit $status
