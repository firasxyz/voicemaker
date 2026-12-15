"""Where a voice lives and how it is created (ADR 001)."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import List, Optional

DEFAULT_SETTINGS = {"schema": 1, "ready_at": 8, "features_per_round": 5, "items_per_feature": 2,
                    "repeats_per_round": 2, "fetch_delay_s": 1.0}
START = "<!-- abloop:generated:start -->"
END = "<!-- abloop:generated:end -->"
NAME_OK = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")


class VoiceError(ValueError):
    pass


def home() -> Path:
    return Path(os.environ.get("ABLOOP_HOME") or Path.home() / ".voicemaker")


def voices_dir() -> Path:
    return home() / "voices"


def list_voices() -> List[str]:
    d = voices_dir()
    return sorted(p.name for p in d.iterdir() if (p / "voice.json").exists()) if d.exists() else []


def resolve(name: Optional[str]) -> Path:
    """The folder of the named voice; with no name, the only voice there is."""
    if not name:
        names = list_voices()
        if len(names) != 1:
            raise VoiceError("voice: name one with --voice (found %s)" % (", ".join(names) or "none"))
        name = names[0]
    path = voices_dir() / name
    if not (path / "voice.json").exists():
        raise VoiceError("voice: no voice called %r in %s" % (name, voices_dir()))
    return path


def settings(path: Path) -> dict:
    s = dict(DEFAULT_SETTINGS)
    f = path / "settings.json"
    if f.exists():
        s.update(json.loads(f.read_text(encoding="utf-8")))
    return s


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(str(tmp), str(path))


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def style_skeleton(name: str) -> str:
    return ("# Voice: %s\n\n%s\n%s\n\n## My notes\n\n"
            "Anything you write outside the generated block is kept as it is.\n" % (name, START, END))


def create(name: str, topics: List[str], created: str) -> Path:
    if not NAME_OK.match(name):
        raise VoiceError("name: use lower-case letters, digits and dashes (up to 41 characters)")
    path = voices_dir() / name
    if (path / "voice.json").exists():
        raise VoiceError("name: a voice called %r already exists" % name)
    path.mkdir(parents=True, exist_ok=True)
    write_json(path / "voice.json", {"schema": 1, "name": name, "created": created, "topics": topics})
    write_json(path / "settings.json", DEFAULT_SETTINGS)
    (path / "STYLE.md").write_text(style_skeleton(name), encoding="utf-8")
    (path / "rounds").mkdir(exist_ok=True)
    return path
