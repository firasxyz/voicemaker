#!/usr/bin/env bash
# Gate 0: the skeleton. Tests run on every supported Python with sockets
# blocked; the plugin manifest and marketplace validate.
. "$(dirname "$0")/../lib.sh"
pytest_all tests/acceptance/gate0
command -v claude >/dev/null || fail "the claude command is needed to validate the plugin"
claude plugin validate . || fail "claude plugin validate ."
echo "gate 0: skeleton OK"
