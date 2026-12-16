"""Ready-made profiles: voice packs built from a writer's own work (profiles/<id>/)."""
from __future__ import annotations

import json
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from .voice import END, START, VoiceError, create, read_json, write_json

PROFILES = Path(__file__).resolve().parents[2] / "profiles"


def _meta(pid: str) -> dict:
    path = PROFILES / pid / "profile.json"
    if not re.match(r"^[a-z0-9-]+$", pid) or not path.exists():
        names = ", ".join(p["id"] for p in list_profiles())
        raise VoiceError("profile: no profile called %r (choose from %s)" % (pid, names))
    return json.loads(path.read_text(encoding="utf-8"))


def list_profiles() -> List[dict]:
    out = []
    for d in sorted(PROFILES.iterdir()) if PROFILES.exists() else []:
        f = d / "profile.json"
        if f.exists():
            m = json.loads(f.read_text(encoding="utf-8"))
            out.append({"id": m["id"], "name": m["name"], "kind": m["kind"], "tagline": m["tagline"],
                        "words_analysed": m["words_analysed"], "path": str(d)})
    return out


def use(pid: str, as_name: Optional[str] = None) -> dict:
    meta = _meta(pid)
    name = as_name or pid
    today = os.environ.get("ABLOOP_NOW", datetime.now(timezone.utc).isoformat())[:10]
    try:
        voice = create(name, [], today)
    except VoiceError as e:
        if "already exists" in str(e):
            raise VoiceError("voice: %r already exists; pick another name with --as" % name)
        raise
    v = read_json(voice / "voice.json")
    v["profile"] = pid
    write_json(voice / "voice.json", v)
    body = (PROFILES / pid / "STYLE.md").read_text(encoding="utf-8")
    body = re.sub(r"\A# .*\n+", "", body)
    (voice / "STYLE.md").write_text(
        "# Voice: %s (from the %s profile)\n\n%s\n%s\n\n%s\n## My notes\n\n"
        "Anything you write outside the generated block is kept as it is. Picks from survey rounds "
        "go in the generated block and override the profile, feature by feature.\n"
        % (name, meta["name"], START, END, body.rstrip() + "\n"), encoding="utf-8")
    shutil.copy(PROFILES / pid / "rules.json", voice / "profile_rules.json")
    return {"voice": name, "profile": pid, "name": meta["name"], "path": str(voice)}


def profile_of(voice: Path) -> Optional[str]:
    return read_json(voice / "voice.json").get("profile")
