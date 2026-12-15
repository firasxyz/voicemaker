"""AT03: a round has balanced sides, two hidden repeats, and neutral text."""
import json

from g1helpers import fill_round


def items(home, n=1):
    return json.loads((home / "voices" / "v" / "rounds" / str(n) / "items.json").read_text())


def test_round_shape(cli, home, bank):
    cli("voice", "new", "v")
    plan = fill_round(cli, bank)
    assert len(plan["slots"]) == 10
    data = items(home)
    its = data["items"]
    assert len(its) == 12
    originals = [i for i in its if not i["repeat_of"]]
    repeats = [i for i in its if i["repeat_of"]]
    assert len(repeats) == 2
    assert len({r["feature"] for r in repeats}) == 2
    by_id = {i["id"]: i for i in its}
    for r in repeats:
        o = by_id[r["repeat_of"]]
        assert (r["a"], r["b"]) == (o["b"], o["a"])
        assert (r["a_pole"], r["b_pole"]) == (o["b_pole"], o["a_pole"])
        assert data["order"].index(r["id"]) >= data["order"].index(o["id"]) + 3
    feats = {}
    for o in originals:
        feats.setdefault(o["feature"], []).append(o["a_pole"])
    assert len(feats) == 5
    for fid, a_poles in feats.items():
        assert len(set(a_poles)) == 2, fid  # each pole sits on side a once


def test_shown_text_carries_no_feature_or_side(cli, home, bank):
    cli("voice", "new", "v")
    fill_round(cli, bank)
    rc, out, err = cli("round", "show", "--voice", "v")
    assert rc == 0, err
    assert [set(x) for x in out["items"]] == [{"item", "a", "b"}] * 12
    raw = json.dumps(out)
    from abloop.features import load_features
    for f in load_features():
        assert f.id not in raw and f.name not in raw
        for p in f.poles:
            assert p["guide"] not in raw


def test_a_bad_pair_is_rejected_and_the_slot_stays_open(cli, home, bank):
    cli("voice", "new", "v")
    rc, plan, err = cli("round", "new", "--voice", "v")
    s = plan["slots"][0]
    rc, out, err = cli("round", "add", "--voice", "v", "--item", s["item"], "--a-file", "-",
                       stdin=json.dumps({"a": "Bread.", "b": "A long walk by the sea with nothing to do on a Sunday."}))
    assert rc == 1 and out["ok"] is False and out["problems"]
    assert [x for x in items(home)["items"] if x["id"] == s["item"]][0]["a"] is None
    rc, _, err = cli("round", "show", "--voice", "v")
    assert rc != 0 and s["item"] in err


def test_a_new_round_waits_for_the_last_to_close(cli, home, bank):
    cli("voice", "new", "v")
    fill_round(cli, bank)
    rc, _, err = cli("round", "new", "--voice", "v")
    assert rc != 0 and "still open" in err


def test_same_seed_same_round(cli, home, bank, tmp_path, monkeypatch):
    cli("voice", "new", "v")
    cli("round", "new", "--voice", "v", "--seed", "7")
    first = items(home)
    (home / "voices" / "v" / "rounds" / "1" / "items.json").unlink()
    cli("round", "new", "--voice", "v", "--seed", "7")
    assert items(home) == first
