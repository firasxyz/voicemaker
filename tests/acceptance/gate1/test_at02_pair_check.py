"""AT02: a pair may differ in one feature only."""
from abloop.pairs import check_pair


def test_every_persona_pair_passes_both_ways(bank):
    from abloop.features import by_id, load_features
    feats = by_id(load_features())
    n = 0
    for fid, pairs in bank.items():
        a, b = feats[fid].pole_ids
        for d in pairs:
            assert check_pair(fid, d[a], d[b], a) == [], (fid, a)
            assert check_pair(fid, d[b], d[a], b) == [], (fid, b)
            n += 1
    assert n >= 18


def test_a_second_change_is_named(bank):
    d = bank["sentence_length"][0]
    long_with_dash = d["long"].replace(", and", " — and", 1)
    assert long_with_dash != d["long"]
    problems = check_pair("sentence_length", d["short"], long_with_dash, "short")
    assert any(p.startswith("dashes:") for p in problems), problems


def test_a_different_topic_is_named(bank):
    early = bank["sentence_length"][0]["short"]
    hire = bank["sentence_length"][1]["long"]
    problems = check_pair("sentence_length", early, hire, "short")
    assert any(p.startswith("topic:") for p in problems), problems


def test_a_much_longer_draft_is_named(bank):
    d = bank["openings"][0]
    longer = d["claim"] + " The street wakes slowly. A bus passes. The first customer knocks at seven, and I let her in early because it is cold out."
    problems = check_pair("openings", d["scene"], longer, "scene")
    assert any(p.startswith("length:") for p in problems), problems


def test_a_measured_feature_that_does_not_move_is_named(bank):
    d = bank["dashes"][0]
    problems = check_pair("dashes", d["none"], d["none"], "none")
    assert any(p.startswith("dashes:") for p in problems), problems
