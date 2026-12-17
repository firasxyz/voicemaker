"""Round and evidence details: item numbers reveal nothing, closed rounds take no
picks, and the guide cites the rounds behind leaning and unsure lines."""
import json

from abloop.answers import append, new_record
from abloop.learn import evidence, write_pack
from abloop.voice import create, write_json
from helpers import fill_round


def test_item_numbers_reveal_neither_feature_nor_side(cli, home, bank):
    from abloop import rounds
    first, sides, repeat_slots = set(), set(), set()
    for seed in range(1, 13):
        v = create("s%d" % seed, [], "2026-01-01")
        rounds.new(v, seed)
        data = json.loads((v / "rounds" / "1" / "items.json").read_text())
        assert data["order"] == sorted(data["order"])  # numbered in the order shown
        it = {i["id"]: i for i in data["items"]}
        first.add(it["r1-01"]["feature"])
        sides.add(it["r1-01"]["a_pole"])
        repeat_slots.add(tuple(sorted(i["id"] for i in data["items"] if i["repeat_of"])))
    assert len(first) > 1 and len(sides) > 1 and len(repeat_slots) > 1


def test_no_pick_for_a_closed_round_or_an_empty_item(cli, home, bank):
    cli("voice", "new", "v")
    rc, plan, err = cli("round", "new", "--voice", "v")
    rc, _, err = cli("round", "record", "--voice", "v", "--item", plan["slots"][0]["item"], "--pick", "a")
    assert rc != 0 and "draft" in err
    fill_round_rest(cli, bank, plan)
    order = cli("round", "show", "--voice", "v")[1]["items"]
    for x in order:
        assert cli("round", "record", "--voice", "v", "--item", x["item"], "--pick", "a")[0] == 0
    assert cli("round", "close", "--voice", "v")[0] == 0
    rc, _, err = cli("round", "record", "--voice", "v", "--round", "1", "--item", order[0]["item"], "--pick", "b")
    assert rc != 0 and "closed" in err


def fill_round_rest(cli, bank, plan):
    import os
    from pathlib import Path
    data = json.loads((Path(os.environ["ABLOOP_HOME"]) / "voices" / "v" / "rounds" / "1" / "items.json").read_text())
    by_id = {i["id"]: i for i in data["items"]}
    used = {}
    for s in plan["slots"]:
        i = used.get(s["feature"], 0)
        used[s["feature"]] = i + 1
        d = bank[s["feature"]][i % 2]
        it = by_id[s["item"]]
        rc, out, err = cli("round", "add", "--voice", "v", "--item", s["item"], "--a-file", "-",
                           stdin=json.dumps({"a": d[it["a_pole"]], "b": d[it["b_pole"]]}))
        assert rc == 0, err


def make_round(voice, n, feature, a_pole, b_pole, picks):
    its = [{"id": "r%d-%02d" % (n, i + 1), "feature": feature, "a_pole": (a_pole, b_pole)[i % 2],
            "b_pole": (b_pole, a_pole)[i % 2], "a": "x", "b": "y", "repeat_of": None} for i in range(2)]
    write_json(voice / "rounds" / str(n) / "items.json",
               {"schema": 1, "round": n, "seed": n, "closed": True, "order": [i["id"] for i in its], "items": its})
    for it, p in zip(its, picks):
        append(voice / "answers.jsonl", new_record(n, it["id"], p))


def test_lean_with_mixed_rounds(home):
    v = create("m", [], "2026-01-01")
    make_round(v, 1, "dashes", "none", "used", ["a", "b"])
    make_round(v, 2, "dashes", "none", "used", ["a", "a"])
    assert evidence(v)["features"]["dashes"]["status"] == "leaning"
    make_round(v, 3, "dashes", "none", "used", ["a", "b"])
    assert evidence(v)["features"]["dashes"]["status"] == "settled"


def test_style_lists_leaning_and_unsure_with_their_rounds(home):
    v = create("g", [], "2026-01-01")
    make_round(v, 1, "dashes", "none", "used", ["a", "b"])
    make_round(v, 1 + 1, "hedging", "direct", "hedged", ["a", "b"])
    make_round(v, 3, "hedging", "direct", "hedged", ["b", "a"])
    write_pack(v)
    style = (v / "STYLE.md").read_text()
    lean = [ln for ln in style.splitlines() if ln.startswith("- No dashes")]
    assert lean and "round 1" in lean[0] and "one more round" in lean[0]
    unsure = [ln for ln in style.splitlines() if ln.startswith("- Hedging")]
    assert unsure and "round 2" in unsure[0] and "round 3" in unsure[0]


def test_evidence_counts_picks_per_pole_as_adr_001_says(home):
    from pathlib import Path
    v = create("e", [], "2026-01-01")
    make_round(v, 1, "dashes", "none", "used", ["a", "b"])
    entry = evidence(v)["features"]["dashes"]["per_round"][0]
    assert set(entry) == {"round", "toward", "mixed", "picks_none", "picks_used"}
    adr = (Path(__file__).resolve().parents[1] / "docs" / "adr" / "001-voice-pack.md").read_text()
    assert '"picks_<pole>"' in adr
