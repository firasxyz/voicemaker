#!/usr/bin/env bash
# Gate 4: lint (AT08), readiness (AT09), the demo's lint step, and the docs a stranger relies on.
. "$(dirname "$0")/../lib.sh"
pytest_all tests/acceptance/gate4
echo "gate 4: release candidate OK"
