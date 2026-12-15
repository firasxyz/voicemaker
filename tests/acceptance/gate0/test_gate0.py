"""Gate 0: the skeleton exists and the test harness is safe (no network, no keys)."""
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


def run(*args):
    return subprocess.run([sys.executable, str(ROOT / "bin" / "abloop"), *args],
                          capture_output=True, text=True, timeout=60)


def manifest():
    return json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())


def test_version_matches_manifest():
    r = run("--version")
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == manifest()["version"]


def test_help_exits_zero():
    r = run("--help")
    assert r.returncode == 0, r.stderr
    assert "usage" in r.stdout.lower()


def test_manifest_names_the_plugin():
    m = manifest()
    assert m["name"] == "voicemaker"
    assert m.get("license") == "MIT"


def test_marketplace_lists_the_plugin_at_the_repo_root():
    mk = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
    entries = [p for p in mk["plugins"] if p["name"] == "voicemaker"]
    assert len(entries) == 1
    assert entries[0]["source"] == "./"


def test_network_is_blocked_in_tests():
    with pytest.raises(RuntimeError, match="network blocked"):
        socket.create_connection(("127.0.0.1", 9), timeout=1)
    s = socket.socket()
    try:
        with pytest.raises(RuntimeError, match="network blocked"):
            s.connect(("127.0.0.1", 9))
    finally:
        s.close()


def test_no_api_keys_in_test_environment():
    for k in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY"):
        assert k not in os.environ


def test_ci_covers_two_systems_and_two_pythons():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text()
    for needle in ("ubuntu-latest", "macos-latest", '"3.9"', '"3.13"'):
        assert needle in ci, needle
