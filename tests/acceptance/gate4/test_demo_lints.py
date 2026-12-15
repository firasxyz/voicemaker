"""The demo ends by checking two drafts against the persona's voice (SPEC AT10)."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def test_demo_checks_two_drafts(tmp_path):
    r = subprocess.run([sys.executable, str(ROOT / "bin" / "abloop"), "demo"], capture_output=True, text=True,
                       env=dict(os.environ, ABLOOP_HOME=str(tmp_path)), timeout=60)
    assert r.returncode == 0, r.stderr
    out = r.stdout
    assert "Check breaks-rules.md: fails" in out
    assert "Check clean.md: passes" in out
