# Shared helpers for the gate scripts. Source it; do not run it.
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
PYTHONS="3.9 3.13"
fail() { echo "FAIL: $*"; exit 1; }
# pytest_on <python version> <pytest args...>: runs pytest from the lockfile on that Python.
pytest_on() {
  local v="$1"; shift
  uv run --quiet --frozen --isolated --python "$v" pytest -q -p no:cacheprovider "$@"
}
# pytest_all <pytest args...>: runs on every supported Python.
pytest_all() {
  local v
  for v in $PYTHONS; do
    echo "-- Python $v"
    pytest_on "$v" "$@" || fail "tests failed on Python $v: $*"
  done
}
