#!/usr/bin/env bash
# The check to run before tagging a release. CI runs the tests; this also validates
# the plugin and installs it into a throwaway Claude Code configuration (never your
# own), which needs the `claude` command.
#   tools/release-check.sh
set -u
cd "$(dirname "$0")/.."
fail() { echo "FAIL: $*"; exit 1; }

for v in 3.9 3.13; do
  echo "-- tests on Python $v"
  uv run --quiet --frozen --isolated --python "$v" pytest -q -p no:cacheprovider || fail "tests on Python $v"
done

echo "-- demo"
python3 bin/abloop demo >/dev/null || fail "abloop demo"

echo "-- plugin"
command -v claude >/dev/null || fail "the claude command is needed to validate and install the plugin"
claude plugin validate . >/dev/null || fail "claude plugin validate ."
claude plugin validate .claude-plugin/marketplace.json >/dev/null || fail "the marketplace manifest does not validate"
CFG="$(mktemp -d)"; trap 'rm -rf "$CFG"' EXIT
export CLAUDE_CONFIG_DIR="$CFG"
claude plugin marketplace add "$PWD" >/dev/null 2>&1 || fail "marketplace add from the repo folder"
claude plugin install voicemaker@voicemaker >/dev/null 2>&1 || fail "plugin install"
claude plugin list 2>/dev/null | grep -q "voicemaker@voicemaker" || fail "the plugin is not listed after install"

echo "RELEASE CHECK: ALL PASSED"
