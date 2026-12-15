"""`abloop demo`: the whole flow on the made-up persona, offline, in a throwaway
folder. It builds the corpus from local files, replays the four recorded rounds
through the engine, and checks the result against the recorded voice pack."""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import List

from . import rounds
from .answers import latest, read_all
from .corpus import add_sources
from .features import by_id, load_features
from .lint import lint_file
from .status import status
from .voice import create

ROOT = Path(__file__).resolve().parents[2]
PERSONA = ROOT / "examples" / "persona"
PACK = ("STYLE.md", "rules.json", "evidence.json")


def run(say=print) -> int:
    feats = by_id(load_features())
    tmp = Path(tempfile.mkdtemp(prefix="abloop-demo-"))
    old_home, old_now = os.environ.get("ABLOOP_HOME"), os.environ.get("ABLOOP_NOW")
    os.environ["ABLOOP_HOME"] = str(tmp)
    try:
        say("Demo: a made-up baker, Mara Fenn, teaches Claude her voice.")
        say("(Everything runs in a throwaway folder; your own voices are not touched.)")
        say("")
        recorded = PERSONA / "voice"
        meta = json.loads((recorded / "voice.json").read_text(encoding="utf-8"))
        os.environ["ABLOOP_NOW"] = meta["created"] + "T08:00:00Z"
        voice = create(meta["name"], meta["topics"], meta["created"])
        shutil.copy(recorded / "STYLE.md", voice / "STYLE.md")
        rep = add_sources(voice, [str(PERSONA / "corpus")], delay=0)
        say("Corpus: %d texts from examples/persona/corpus (%s)" % (
            rep["total"], ", ".join(x["title"] for x in rep["added"])))
        picks = latest(read_all(recorded / "answers.jsonl"))
        n = 1
        while (recorded / "rounds" / str(n) / "items.json").exists():
            want = json.loads((recorded / "rounds" / str(n) / "items.json").read_text(encoding="utf-8"))
            rounds.new(voice)
            got = rounds.load(voice, n)
            plan = [(i["id"], i["feature"], i["a_pole"], i["repeat_of"]) for i in got["items"]]
            if plan != [(i["id"], i["feature"], i["a_pole"], i["repeat_of"]) for i in want["items"]]:
                say("Round %d was planned differently from the recording." % n)
                return 1
            for it in want["items"]:
                if not it["repeat_of"]:
                    rounds.add(voice, n, it["id"], it["a"], it["b"])
            for item_id in want["order"]:
                rec = picks[(n, item_id)]
                os.environ["ABLOOP_NOW"] = rec["ts"]
                rounds.record(voice, n, item_id, rec["pick"], rec["note"])
            rounds.close(voice, n)
            st = status(voice)
            names: List[str] = []
            for i in want["items"]:
                name = feats[i["feature"]].name.lower()
                if name not in names:
                    names.append(name)
            say("Round %d: %d items on %s -> %s (%d features settled, %d needed)" % (
                n, len(want["items"]), ", ".join(names), st["state"], st["settled"], st["ready_at"]))
            n += 1
        same = all((voice / f).read_bytes() == (PERSONA / "expected" / f).read_bytes() for f in PACK)
        say("")
        say("The voice pack %s the recorded voice (examples/persona/expected)." % (
            "matches" if same else "does NOT match"))
        say("")
        say("Settled in STYLE.md:")
        style = (voice / "STYLE.md").read_text(encoding="utf-8")
        settled = style.split("## Settled\n", 1)[1].split("\n## ", 1)[0].strip()
        say(settled)
        say("")
        checks_ok = True
        for name, want_ok in (("breaks-rules.md", False), ("clean.md", True)):
            out = lint_file(voice, PERSONA / "drafts" / name)
            rules = sorted({f["rule"] for f in out["findings"]})
            say("Check %s: %s%s" % (name, "passes" if out["ok"] else "fails",
                                     " (%s)" % ", ".join(rules) if rules else ""))
            checks_ok = checks_ok and out["ok"] == want_ok
        return 0 if same and checks_ok else 1
    finally:
        for k, v in (("ABLOOP_HOME", old_home), ("ABLOOP_NOW", old_now)):
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)
