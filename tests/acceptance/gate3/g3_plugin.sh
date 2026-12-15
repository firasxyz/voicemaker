#!/usr/bin/env bash
# Gate 3: the plugin (AT07) and the demo (AT10), plus fixes carried from the gate 2 review.
. "$(dirname "$0")/../lib.sh"
pytest_all tests/acceptance/gate3
command -v claude >/dev/null || fail "the claude command is needed to validate and install the plugin"
claude plugin validate . >/dev/null || fail "claude plugin validate ."
claude plugin validate .claude-plugin/marketplace.json >/dev/null || fail "marketplace manifest does not validate"
# Install into a throwaway Claude config: never the user's own.
CFG="$(mktemp -d)"; trap 'rm -rf "$CFG"' EXIT
export CLAUDE_CONFIG_DIR="$CFG"
claude plugin marketplace add "$ROOT" >/dev/null 2>&1 || fail "marketplace add from the repo folder"
claude plugin install voicemaker@voicemaker >/dev/null 2>&1 || fail "plugin install"
claude plugin list 2>/dev/null | grep -q "voicemaker@voicemaker" || fail "the plugin is not listed after install"
echo "gate 3: plugin OK"
