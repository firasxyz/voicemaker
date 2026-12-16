#!/usr/bin/env bash
# Gate 5: profiles (AT12).
. "$(dirname "$0")/../lib.sh"
pytest_all tests/acceptance/gate5
echo "gate 5: profiles OK"
