"""Survey details: one bad source never stops the rest, items can be dropped, picked
items are marked, and the skills call the engine the way they are allowed to."""
import http.client
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
PAGE = ("<html><head><title>T</title></head><body><article><p>" + "word " * 150 + "</p></article></body></html>").encode()


class Web:
    def __init__(self, routes):
        self.routes, self.asked = routes, []

    def __call__(self, url):
        self.asked.append(url)
        r = self.routes.get(url)
        if isinstance(r, BaseException):
            raise r
        return r or (404, "text/html", b"")


@pytest.fixture
def voice(home):
    from abloop.voice import create
    return create("w", [], "2026-01-01")


GOOD = {"https://a.example.com/robots.txt": (200, "text/plain", b""),
        "https://a.example.com/essay": (200, "text/html", PAGE)}


@pytest.mark.parametrize("bad,routes", [
    ("http://[bad", {}),
    ("https://b.example.com/x", {"https://b.example.com/robots.txt": http.client.IncompleteRead(b"")}),
    ("https://c.example.com", {"https://c.example.com/robots.txt": (200, "text/plain", b""),
                               "https://c.example.com/api/v1/archive?sort=new&offset=0&limit=20":
                                   (200, "application/json", b'["not a post", 3]')}),
])
def test_any_failure_in_one_source_leaves_the_rest(voice, bad, routes):
    from abloop.corpus import add_sources
    web = Web(dict(GOOD, **routes))
    rep = add_sources(voice, [bad, "https://a.example.com/essay"], opener=web, delay=0)
    assert len(rep["added"]) == 1
    assert any(x["source"] == bad for x in rep["refused"] + rep["skipped"])


def _round(cli, bank):
    from helpers import fill_round
    cli("voice", "new", "v")
    plan = fill_round(cli, bank)
    return plan


def test_an_item_that_cannot_be_written_can_be_dropped(cli, bank, home):
    cli("voice", "new", "v")
    rc, plan, err = cli("round", "new", "--voice", "v")
    first = plan["slots"][0]["item"]
    items = json.loads((home / "voices" / "v" / "rounds" / "1" / "items.json").read_text())["items"]
    repeats = [i["id"] for i in items if i["repeat_of"] == first]
    rc, out, err = cli("round", "drop", "--voice", "v", "--item", first)
    assert rc == 0, err
    left = json.loads((home / "voices" / "v" / "rounds" / "1" / "items.json").read_text())
    ids = [i["id"] for i in left["items"]]
    assert first not in ids and not set(repeats) & set(ids)
    assert sorted(left["order"]) == sorted(ids)
    rc, out, err = cli("round", "slots", "--voice", "v")
    assert first not in [s["item"] for s in out["slots"]]


def test_a_picked_item_cannot_be_dropped(cli, bank, home):
    plan = _round(cli, bank)
    rc, shown, err = cli("round", "show", "--voice", "v")
    item = shown["items"][0]["item"]
    cli("round", "record", "--voice", "v", "--item", item, "--pick", "a")
    rc, out, err = cli("round", "drop", "--voice", "v", "--item", item)
    assert rc != 0 and "pick" in err


def test_show_marks_items_already_picked(cli, bank):
    _round(cli, bank)
    rc, shown, err = cli("round", "show", "--voice", "v")
    assert shown["picked"] == []
    item = shown["items"][0]["item"]
    cli("round", "record", "--voice", "v", "--item", item, "--pick", "b")
    rc, shown, err = cli("round", "show", "--voice", "v")
    assert shown["picked"] == [item]


def _skill(name):
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


def test_engine_calls_in_skills_match_the_allowed_pattern():
    for p in SKILLS.glob("*/SKILL.md"):
        body = p.read_text(encoding="utf-8").split("---\n", 2)[2]
        for line in body.splitlines():
            if "bin/abloop" in line:
                cmd = line.strip().strip("`")
                assert cmd.startswith("python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop "), (p.parent.name, line)


def test_the_survey_works_silently_and_has_a_way_out():
    text = _skill("voice-survey")
    before_asking = text.split("## 4.")[0]
    assert "silently" in before_asking.lower()
    assert "round drop" in text
    assert "picked" in text
    assert re.search(r"never .*(experience|event)s? .*(the user|they)", text, re.I | re.S)


def test_corpus_skill_can_write_a_list_and_check_skill_says_where_to_save():
    head = _skill("voice-corpus").split("---\n", 2)[1]
    assert "Write" in head
    assert "drafts/" in _skill("voice-check")
