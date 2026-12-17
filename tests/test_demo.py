"""`abloop demo` runs the whole flow on the made-up persona, offline, in under 10 s."""
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_demo_runs_end_to_end(tmp_path):
    env = dict(os.environ, ABLOOP_HOME=str(tmp_path / "home"))
    t = time.time()
    r = subprocess.run([sys.executable, str(ROOT / "bin" / "abloop"), "demo"],
                       capture_output=True, text=True, env=env, timeout=60)
    took = time.time() - t
    assert r.returncode == 0, r.stderr
    out = r.stdout
    for step in ("Corpus:", "Round 1", "Round 2", "Round 3", "Round 4", "ready", "matches the recorded voice"):
        assert step in out, step
    assert took < 10
    assert "texts" in out.split("Corpus:")[1].splitlines()[0]


def test_demo_leaves_the_users_voices_alone(tmp_path):
    home = tmp_path / "home"
    (home / "voices" / "mine").mkdir(parents=True)
    (home / "voices" / "mine" / "voice.json").write_text('{"schema": 1, "name": "mine", "created": "2026-01-01", "topics": []}')
    env = dict(os.environ, ABLOOP_HOME=str(home))
    r = subprocess.run([sys.executable, str(ROOT / "bin" / "abloop"), "demo"], capture_output=True, text=True, env=env, timeout=60)
    assert r.returncode == 0, r.stderr
    assert sorted(p.name for p in (home / "voices").iterdir()) == ["mine"]


def test_demo_checks_two_drafts(tmp_path):
    r = subprocess.run([sys.executable, str(ROOT / "bin" / "abloop"), "demo"], capture_output=True, text=True,
                       env=dict(os.environ, ABLOOP_HOME=str(tmp_path)), timeout=60)
    assert r.returncode == 0, r.stderr
    out = r.stdout
    assert "Check breaks-rules.md: fails" in out
    assert "Check clean.md: passes" in out
