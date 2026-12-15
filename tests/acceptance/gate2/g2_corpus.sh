#!/usr/bin/env bash
# Gate 2: the corpus (AT06) and the fixes carried from the gate 1 review.
. "$(dirname "$0")/../lib.sh"
pytest_all tests/acceptance/gate2
# One way out to the network: only corpus.py may import urllib.request.
others="$(grep -rlE --include='*.py' 'urllib\.request|import urllib$|http\.client|socket' src | grep -v '^src/abloop/corpus.py$' || true)"
[ -z "$others" ] || fail "network code outside corpus.py: $others"
echo "gate 2: corpus OK"
