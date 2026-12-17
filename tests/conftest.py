"""Every test runs with the network blocked and no API keys set. Shared fixtures
live here too: a throwaway data folder, the engine as a command, and the persona."""
import json
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PERSONA = ROOT / "examples" / "persona"
sys.path.insert(0, str(ROOT / "src"))


class NetworkBlocked(RuntimeError):
    pass


def _blocked(*args, **kwargs):
    raise NetworkBlocked("network blocked in tests")


socket.socket.connect = _blocked
socket.socket.connect_ex = _blocked
socket.create_connection = _blocked
socket.getaddrinfo = _blocked
socket.socket.sendto = _blocked
socket.socket.sendmsg = _blocked

# Child processes (the engine run as a command) see this and refuse any fetch.
os.environ["ABLOOP_OFFLINE"] = "1"


@pytest.fixture(autouse=True)
def _no_keys(monkeypatch):
    for k in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.delenv(k, raising=False)


@pytest.fixture
def home(tmp_path, monkeypatch):
    """A throwaway data folder, so no test touches the user's own voices."""
    h = tmp_path / "home"
    h.mkdir()
    monkeypatch.setenv("ABLOOP_HOME", str(h))
    return h


@pytest.fixture
def cli(home):
    """Run the engine as a command: returns (exit code, parsed JSON or text, stderr)."""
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
    """The persona's pair bank: feature id -> list of {pole: draft}."""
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
