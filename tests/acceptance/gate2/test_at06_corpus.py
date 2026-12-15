"""AT06: building a corpus from a publication, single posts, a web page and a folder,
through a fake opener; robots.txt, duplicates, paywalls and bad links handled."""
import json
import time
from pathlib import Path

import pytest

FIX = Path(__file__).resolve().parents[2] / "fixtures" / "corpus"


class FakeWeb:
    def __init__(self):
        self.routes = json.loads((FIX / "routes.json").read_text())
        self.asked = []

    def __call__(self, url):
        self.asked.append(url)
        if url not in self.routes:
            return 404, "text/html", b""
        status, ctype, name = self.routes[url]
        return status, ctype, (FIX / name).read_bytes()


@pytest.fixture
def voice(home):
    from abloop.voice import create
    return create("c", [], "2026-01-01")


def run(voice, web, sources):
    from abloop.corpus import add_sources
    return add_sources(voice, sources, opener=web, delay=0)


SOURCES = ["https://pub.example.com", "https://pub.example.com/p/the-ledger",
           "https://blog.example.org/essays/rain", "https://blog.example.org/private/notes",
           "ftp://example.org/essay", "file:///etc/hosts", str(FIX / "folder")]


def test_corpus_from_every_kind_of_source(voice):
    web = FakeWeb()
    rep = run(voice, web, SOURCES)
    titles = sorted(x["title"] for x in rep["added"])
    assert titles == ["On walking to work", "The kitchen scale", "The ledger on the kitchen table",
                      "What the rain does to a market"]
    assert [x["title"] for x in rep["partial"]] == ["How I set prices"]
    skipped = {x["source"]: x["reason"] for x in rep["skipped"]}
    assert skipped["https://pub.example.com/p/the-ledger"].startswith("duplicate")
    assert any(k.endswith("walking-copy.md") and v.startswith("duplicate") for k, v in skipped.items())
    refused = {x["source"]: x["reason"] for x in rep["refused"]}
    assert refused["https://blog.example.org/private/notes"].startswith("robots.txt")
    assert refused["ftp://example.org/essay"].startswith("scheme")
    assert refused["file:///etc/hosts"].startswith("scheme")
    assert "https://blog.example.org/private/notes" not in web.asked
    assert rep["total"] == 5


def test_stored_texts_carry_their_source_and_are_clean(voice):
    run(voice, FakeWeb(), SOURCES)
    idx = json.loads((voice / "corpus" / "sources.json").read_text())
    assert idx["schema"] == 1
    by_title = {s["title"]: s for s in idx["sources"]}
    walk = by_title["On walking to work"]
    assert walk["author"] == "Iris Calder" and walk["date"].startswith("2025-03")
    assert walk["url"] == "https://pub.example.com/p/on-walking-to-work" and walk["partial"] is False
    rain = by_title["What the rain does to a market"]
    assert rain["author"] == "Owen Marsh" and rain["date"] == "2024-10-12"
    assert by_title["How I set prices"]["partial"] is True
    text = (voice / "corpus" / (walk["id"] + ".md")).read_text()
    assert text.startswith("---\ntitle: On walking to work\n")
    body = text.split("---\n", 2)[2]
    assert "Subscribe" not in body and "Share" not in body
    assert "forty minutes" in body
    rain_text = (voice / "corpus" / (rain["id"] + ".md")).read_text()
    assert "Made-up footer" not in rain_text and "Home About" not in rain_text


def test_adding_again_changes_nothing(voice):
    run(voice, FakeWeb(), SOURCES)
    before = (voice / "corpus" / "sources.json").read_text()
    rep = run(voice, FakeWeb(), SOURCES)
    assert rep["added"] == [] and rep["partial"] == []
    assert (voice / "corpus" / "sources.json").read_text() == before


def test_requests_are_spaced(voice):
    from abloop.corpus import add_sources
    t = time.time()
    add_sources(voice, ["https://blog.example.org/essays/rain"], opener=FakeWeb(), delay=0.3)
    assert time.time() - t >= 0.3  # robots.txt, then the page


def test_offline_refuses_without_touching_the_network(voice, monkeypatch):
    from abloop.corpus import CorpusError, default_opener
    monkeypatch.setenv("ABLOOP_OFFLINE", "1")
    with pytest.raises(CorpusError, match="offline"):
        default_opener("https://blog.example.org/essays/rain")


def test_cli_adds_a_folder_and_lists_it(cli):
    cli("voice", "new", "c")
    rc, out, err = cli("corpus", "add", "--voice", "c", str(FIX / "folder"))
    assert rc == 0, err
    assert len(out["added"]) == 2 and out["skipped"] == [] and out["refused"] == []
    rc, out, err = cli("corpus", "list", "--voice", "c")
    assert rc == 0 and len(out["sources"]) >= 1
    sid = out["sources"][0]["id"]
    rc, out, err = cli("corpus", "remove", "--voice", "c", sid)
    assert rc == 0 and out["removed"] == sid


def test_cli_link_while_offline_is_reported_not_fetched(cli):
    cli("voice", "new", "c")
    rc, out, err = cli("corpus", "add", "--voice", "c", "https://blog.example.org/essays/rain")
    assert rc != 0 and "offline" in err
