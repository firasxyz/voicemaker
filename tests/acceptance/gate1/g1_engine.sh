#!/usr/bin/env bash
# Gate 1: the engine core (AT01 to AT05, AT11) on every supported Python.
. "$(dirname "$0")/../lib.sh"
pytest_all tests/acceptance/gate1
echo "gate 1: engine core OK"
