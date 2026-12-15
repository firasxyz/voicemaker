"""AT08: the linter fails settled rules, only reports leaning ones, flags unfinished
parts, and lists what it cannot check."""
import json

from abloop.lint import check

PACK = {"schema": 1,
        "rules": [{"id": "dashes-none", "feature": "dashes", "check": "max_count",
                   "params": {"pattern": "—|–| - |--", "max": 0}, "status": "settled", "message": "Dash"},
                  {"id": "hedging-direct", "feature": "hedging", "check": "banned_phrases",
                   "params": {"phrases": ["perhaps", "maybe"]}, "status": "leaning", "message": "Hedge"},
                  {"id": "sentence_length-short", "feature": "sentence_length", "check": "max_sentence_words",
                   "params": {"max": 12}, "status": "settled", "message": "Sentence over 12 words"},
                  {"id": "first_person-personal", "feature": "first_person", "check": "requires_first_person",
                   "params": {}, "status": "settled", "message": "No first person"}],
        "not_checkable": ["openings", "analogies"]}


def test_a_settled_rule_fails_with_its_line():
    out = check("I bake at four.\nThe bread — still warm — sells first.\n", PACK)
    assert out["ok"] is False
    hits = [f for f in out["findings"] if f["rule"] == "dashes-none"]
    assert hits and all(f["line"] == 2 for f in hits)


def test_the_fixed_draft_passes():
    out = check("I bake at four.\nThe bread, still warm, sells first.\n", PACK)
    assert out["ok"] is True, out["findings"]


def test_leaning_is_reported_but_never_fails():
    out = check("I bake at four. Perhaps the bread sells first.\n", PACK)
    assert out["ok"] is True
    assert [f["status"] for f in out["findings"]] == ["leaning"]


def test_sentence_length_and_first_person():
    out = check("The oven is lit long before the street wakes and the first customers knock.\n", PACK)
    rules = {f["rule"] for f in out["findings"]}
    assert rules == {"sentence_length-short", "first_person-personal"}


def test_unfinished_parts_fail():
    out = check("I bake at four. Send it to [needs: the client's name] by Friday.\n", PACK)
    assert out["ok"] is False and out["findings"][0]["rule"] == "placeholder"
    assert check("", PACK)["ok"] is False


def test_code_blocks_are_skipped_and_not_checkable_is_listed():
    out = check("I bake.\n```\nx -- y\n```\n", PACK)
    assert out["ok"] is True
    assert out["not_checkable"] == ["openings", "analogies"]
    assert out["rules_checked"] == 4


def test_cli_exit_codes_on_the_persona(cli, persona):
    from g4helpers import PERSONA
    cli("learn", "--voice", "mara")
    rc, out, err = cli("lint", "--voice", "mara", str(PERSONA / "drafts" / "breaks-rules.md"))
    assert rc == 1 and not out["ok"]
    assert {"dashes-none", "hedging-direct"} <= {f["rule"] for f in out["findings"]}
    rc, out, err = cli("lint", "--voice", "mara", str(PERSONA / "drafts" / "clean.md"))
    assert rc == 0 and out["ok"], out["findings"]
