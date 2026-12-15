"""Shared fixtures for the engine acceptance tests."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
PERSONA = ROOT / "examples" / "persona"


@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / "home"
    h.mkdir()
    monkeypatch.setenv("ABLOOP_HOME", str(h))
    return h


@pytest.fixture
def cli(home):
    def run(*args, stdin=None):
        env = dict(os.environ, ABLOOP_HOME=str(home))
        r = subprocess.run([sys.executable, str(ROOT / "bin" / "abloop"), *map(str, args)],
                           input=stdin, capture_output=True, text=True, env=env, timeout=60)
        try:
            out = json.loads(r.stdout) if r.stdout.strip().startswith(("{", "[")) else r.stdout
        except ValueError:
            out = r.stdout
        return r.returncode, out, r.stderr
    return run


@pytest.fixture
def bank():
    pairs = json.loads((PERSONA / "pairs.json").read_text(encoding="utf-8"))["pairs"]
    out = {}
    for p in pairs:
        out.setdefault(p["feature"], []).append(p["drafts"])
    return out


@pytest.fixture
def persona(home):
    """The persona's recorded voice, copied into the test home."""
    dst = home / "voices" / "mara"
    shutil.copytree(PERSONA / "voice", dst)
    return dst
