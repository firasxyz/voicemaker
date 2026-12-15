"""Rebuild the persona's recorded voice (examples/persona/voice/) and the expected
pack (examples/persona/expected/) by running four rounds through the engine with a
planted taste. Run from the repo root: python3 tools/make_persona.py

The taste is made up. Round 2 holds one change of mind (first person) and one
inconsistent repeat, so the fixtures exercise the 'unsure' path and the
consistency number.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from abloop import rounds  # noqa: E402
from abloop.voice import create, read_json  # noqa: E402

PERSONA = ROOT / "examples" / "persona"
NOTES = ("## My notes\n\n"
         "I write for regulars, not food critics. Name the bread, the hour and the street.\n")
# Per round: feature -> pole the persona picks, or "mixed".
TASTE = {
    1: {"sentence_length": "short", "dashes": "none", "first_person": "personal", "questions": "mixed", "hedging": "direct"},
    2: {"sentence_length": "short", "dashes": "none", "first_person": "impersonal", "questions": "mixed", "hedging": "direct"},
    3: {"first_person": "personal", "contractions": "casual", "openings": "scene", "endings": "mixed", "analogies": "personal"},
    4: {"first_person": "personal", "contractions": "casual", "openings": "scene", "endings": "mixed", "analogies": "personal"},
}
INCONSISTENT_REPEAT_ROUND = 2


def main() -> int:
    bank = json.loads((PERSONA / "pairs.json").read_text(encoding="utf-8"))["pairs"]
    drafts = {}
    for p in bank:
        drafts.setdefault(p["feature"], []).append(p["drafts"])
    tmp = Path(tempfile.mkdtemp())
    os.environ["ABLOOP_HOME"] = str(tmp)
    try:
        os.environ["ABLOOP_NOW"] = "2026-01-05T08:00:00Z"
        voice = create("mara", ["the early bake", "the first hire"], "2026-01-05")
        (voice / "STYLE.md").write_text((voice / "STYLE.md").read_text(encoding="utf-8").split("## My notes")[0] + NOTES,
                                        encoding="utf-8")
        seed_style = (voice / "STYLE.md").read_text(encoding="utf-8")
        for n in sorted(TASTE):
            plan = rounds.new(voice)
            wanted = sorted(TASTE[n])
            got = sorted({s["feature"] for s in plan["slots"]})
            if got != wanted:
                raise SystemExit("round %d planned %s, taste expects %s" % (n, got, wanted))
            seen = {}
            for s in plan["slots"]:
                i = seen.get(s["feature"], 0)
                seen[s["feature"]] = i + 1
                d = drafts[s["feature"]][i % 2]
                it = [x for x in rounds.load(voice, n)["items"] if x["id"] == s["item"]][0]
                rounds.add(voice, n, s["item"], d[it["a_pole"]], d[it["b_pole"]])
            data = rounds.load(voice, n)
            flipped = False
            for k, item_id in enumerate(data["order"]):
                it = [x for x in data["items"] if x["id"] == item_id][0]
                want = TASTE[n][it["feature"]]
                if want == "mixed":
                    pick = "a"  # the two items of a feature put opposite poles on side a
                else:
                    pick = "a" if it["a_pole"] == want else "b"
                if it["repeat_of"] and n == INCONSISTENT_REPEAT_ROUND and not flipped:
                    pick = {"a": "b", "b": "a"}[pick]
                    flipped = True
                os.environ["ABLOOP_NOW"] = "2026-01-%02dT08:%02d:00Z" % (4 + 2 * n, k)
                rounds.record(voice, n, item_id, pick)
            rounds.close(voice, n)
        out_voice, expected = PERSONA / "voice", PERSONA / "expected"
        for d in (out_voice, expected):
            if d.exists():
                shutil.rmtree(d)
        expected.mkdir(parents=True)
        for f in ("STYLE.md", "rules.json", "evidence.json"):
            shutil.copy(voice / f, expected / f)
        shutil.copytree(voice, out_voice)
        for f in ("rules.json", "evidence.json"):
            (out_voice / f).unlink()
        (out_voice / "STYLE.md").write_text(seed_style, encoding="utf-8")
        for p in out_voice.rglob("*.lock"):
            p.unlink()
        st = read_json(expected / "evidence.json")
        print("persona rebuilt:", {k: v["status"] for k, v in st["features"].items() if v["status"] != "untested"})
    finally:
        shutil.rmtree(tmp)
    return 0


if __name__ == "__main__":
    sys.exit(main())
