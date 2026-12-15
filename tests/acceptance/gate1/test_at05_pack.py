"""AT05: the persona's four rounds give exactly the expected voice pack."""
import json

from g1helpers import PERSONA


def test_learn_writes_the_expected_pack(cli, persona):
    rc, out, err = cli("learn", "--voice", "mara")
    assert rc == 0, err
    for f in ("STYLE.md", "rules.json", "evidence.json"):
        assert (persona / f).read_text() == (PERSONA / "expected" / f).read_text(), f
    assert out["state"] == "ready" and out["settled"] == 9


def test_hand_written_notes_survive_and_learn_is_stable(cli, persona):
    notes = (persona / "STYLE.md").read_text().split("<!-- abloop:generated:end -->")[1]
    cli("learn", "--voice", "mara")
    first = {f: (persona / f).read_bytes() for f in ("STYLE.md", "rules.json", "evidence.json")}
    assert (persona / "STYLE.md").read_text().split("<!-- abloop:generated:end -->")[1] == notes
    cli("learn", "--voice", "mara")
    assert {f: (persona / f).read_bytes() for f in first} == first


def test_missing_markers_refuse_without_writing(cli, persona):
    style = persona / "STYLE.md"
    style.write_text("# Voice: mara\n\nMy own guide, no markers.\n")
    rc, _, err = cli("learn", "--voice", "mara")
    assert rc != 0 and "markers" in err
    assert style.read_text() == "# Voice: mara\n\nMy own guide, no markers.\n"


def test_pack_files_follow_adr_001(cli, persona):
    cli("learn", "--voice", "mara")
    ev = json.loads((persona / "evidence.json").read_text())
    rules = json.loads((persona / "rules.json").read_text())
    assert ev["schema"] == 1 and rules["schema"] == 1
    allowed = {"settled", "no-preference", "leaning", "unsure", "open", "untested"}
    assert {v["status"] for v in ev["features"].values()} <= allowed
    checks = {"max_count", "banned_phrases", "max_sentence_words", "max_paragraph_sentences",
              "requires_first_person", "forbids_first_person"}
    assert {r["check"] for r in rules["rules"]} <= checks
    for r in rules["rules"]:
        assert ev["features"][r["feature"]]["check"] == r["id"]
