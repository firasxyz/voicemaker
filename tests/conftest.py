"""Every test runs with the network blocked and no API keys set."""
import os
import socket
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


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
