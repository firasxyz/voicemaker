"""The evidence rule (docs/how-it-works.md), on small hand-made rounds."""
import json

from abloop.answers import append, new_record
from abloop.features import load_features
from abloop.learn import evidence, plan_features
from abloop.voice import create, write_json


def make_round(voice, n, feature, a_pole, b_pole, picks, repeat_pick=None):
    its = [{"id": "r%d-%02d" % (n, i + 1), "feature": feature, "a_pole": (a_pole, b_pole)[i % 2],
            "b_pole": (b_pole, a_pole)[i % 2], "a": "x", "b": "y", "repeat_of": None} for i in range(2)]
    if repeat_pick:
        its.append({"id": "r%d-03" % n, "feature": feature, "a_pole": b_pole, "b_pole": a_pole,
                    "a": "y", "b": "x", "repeat_of": "r%d-01" % n})
    write_json(voice / "rounds" / str(n) / "items.json",
               {"schema": 1, "round": n, "seed": n, "closed": True, "order": [i["id"] for i in its], "items": its})
    for it, p in zip(its, list(picks) + ([repeat_pick] if repeat_pick else [])):
        append(voice / "answers.jsonl", new_record(n, it["id"], p))


def status(voice, fid="dashes"):
    e = evidence(voice)["features"][fid]
    return e["status"], e["pole"]


def test_lean_then_settle_then_unsure(home):
    v = create("t", [], "2026-01-01")
    # item 1 has 'none' on side a, item 2 has it on side b: picking a then b is two picks for 'none'
    make_round(v, 1, "dashes", "none", "used", ["a", "b"])
    assert status(v) == ("leaning", "none")
    make_round(v, 2, "dashes", "none", "used", ["a", "b"])
    assert status(v) == ("settled", "none")
    e = evidence(v)["features"]["dashes"]
    assert [x["round"] for x in e["per_round"]] == [1, 2]
    make_round(v, 3, "dashes", "none", "used", ["b", "a"])
    assert status(v) == ("unsure", None)
    make_round(v, 4, "dashes", "none", "used", ["a", "b"])
    assert status(v) == ("settled", "none")  # outvoted by a margin of two


def test_mixed_rounds(home):
    v = create("t", [], "2026-01-01")
    make_round(v, 1, "dashes", "none", "used", ["a", "a"])
    assert status(v) == ("open", None)
    make_round(v, 2, "dashes", "none", "used", ["either", "neither"])
    assert status(v) == ("no-preference", None)


def test_repeats_do_not_count_and_corrections_do(home):
    v = create("t", [], "2026-01-01")
    make_round(v, 1, "dashes", "none", "used", ["a", "a"], repeat_pick="a")
    assert status(v) == ("open", None)
    append(v / "answers.jsonl", new_record(1, "r1-02", "b"))
    assert status(v) == ("leaning", "none")


def test_open_rounds_do_not_count(home):
    v = create("t", [], "2026-01-01")
    make_round(v, 1, "dashes", "none", "used", ["a", "b"])
    p = v / "rounds" / "1" / "items.json"
    d = json.loads(p.read_text())
    d["closed"] = False
    p.write_text(json.dumps(d))
    assert status(v) == ("untested", None)


def test_next_round_priority(home):
    feats = load_features()
    ids = [f.id for f in feats]
    ev = {"features": {f: {"status": "untested"} for f in ids}}
    ev["features"]["lists"]["status"] = "unsure"
    ev["features"]["humour"]["status"] = "leaning"
    ev["features"]["jargon"]["status"] = "open"
    ev["features"]["dashes"]["status"] = "settled"
    assert plan_features(ev, feats, 5) == ["lists", "humour", "jargon", "sentence_length", "first_person"]
