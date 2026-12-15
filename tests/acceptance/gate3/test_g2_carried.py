"""Fixes carried from the gate 2 review: the fetcher connects only to the address it
checked, ignores proxies from the environment, and cannot be stalled by a page."""
import time

import pytest


def test_non_public_addresses_are_refused(monkeypatch):
    import socket
    from abloop import corpus
    for ip in ("127.0.0.1", "10.0.0.5", "169.254.169.254", "192.168.1.2", "::1"):
        fam = socket.AF_INET6 if ":" in ip else socket.AF_INET
        monkeypatch.setattr(corpus.socket, "getaddrinfo",
                            lambda *a, _ip=ip, _f=fam, **k: [(_f, socket.SOCK_STREAM, 6, "", (_ip, 0))])
        with pytest.raises(corpus.CorpusError, match="not a public address"):
            corpus.checked_address("internal.example.com")


def test_the_connection_uses_the_checked_address(monkeypatch):
    import socket
    from abloop import corpus
    monkeypatch.setattr(corpus.socket, "getaddrinfo",
                        lambda *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0))])
    dialled = []

    def fake_connect(addr, timeout=None, *a, **k):
        dialled.append(addr)
        raise OSError("stop here")
    monkeypatch.setattr(corpus.socket, "create_connection", fake_connect)
    monkeypatch.delenv("ABLOOP_OFFLINE", raising=False)
    with pytest.raises(corpus.CorpusError):
        corpus.default_opener("https://www.example.com/essay")
    assert dialled and dialled[0][0] == "93.184.216.34"


def test_environment_proxies_are_ignored(monkeypatch):
    from abloop import corpus
    monkeypatch.setenv("https_proxy", "http://10.0.0.1:3128")
    monkeypatch.setenv("HTTPS_PROXY", "http://10.0.0.1:3128")
    opener = corpus.build_opener()
    proxies = [h for h in opener.handlers if type(h).__name__ == "ProxyHandler"]
    assert all(not getattr(h, "proxies", {}) for h in proxies)


def test_a_hostile_page_does_not_stall_the_parser():
    import subprocess
    import sys
    from pathlib import Path
    src = str(Path(__file__).resolve().parents[3] / "src")
    code = ("import sys; sys.path.insert(0, %r); from abloop.corpus import html_to_text; "
            "html_to_text('<html><body>' + '<article>' * 200000 + 'text</body></html>')" % src)
    try:
        r = subprocess.run([sys.executable, "-c", code], timeout=10, capture_output=True)
    except subprocess.TimeoutExpired:
        raise AssertionError("parsing a hostile page took over 10 seconds")
    assert r.returncode == 0, r.stderr


class Web:
    """A tiny fake web: url -> (status, content type, body)."""

    def __init__(self, routes):
        self.routes = routes
        self.asked = []

    def __call__(self, url):
        self.asked.append(url)
        r = self.routes.get(url)
        if isinstance(r, Exception):
            raise r
        return r or (404, "text/html", b"")


PAGE = ("<html><head><title>T</title></head><body><article><p>" + "word " * 150 + "</p></article></body></html>").encode()


@pytest.fixture
def voice(home):
    from abloop.voice import create
    return create("w", [], "2026-01-01")


def add(voice, web, sources):
    from abloop.corpus import add_sources
    return add_sources(voice, sources, opener=web, delay=0)


@pytest.mark.parametrize("code,fetched", [(403, False), (401, False), (503, False), (404, True)])
def test_robots_answers_other_than_200(voice, code, fetched):
    web = Web({"https://a.example.com/robots.txt": (code, "text/plain", b""),
               "https://a.example.com/essay": (200, "text/html", PAGE)})
    rep = add(voice, web, ["https://a.example.com/essay"])
    assert ("https://a.example.com/essay" in web.asked) == fetched
    assert bool(rep["added"]) == fetched


def test_robots_behind_a_redirect_is_followed(voice):
    web = Web({"http://a.example.com/robots.txt": (301, "redirect", b"https://a.example.com/robots.txt"),
               "https://a.example.com/robots.txt": (200, "text/plain", b"User-agent: *\nDisallow: /\n"),
               "http://a.example.com/essay": (200, "text/html", PAGE)})
    rep = add(voice, web, ["http://a.example.com/essay"])
    assert rep["added"] == [] and rep["refused"]


def test_a_redirect_into_a_disallowed_path_is_refused(voice):
    from abloop.corpus import REDIRECT
    web = Web({"https://a.example.com/robots.txt": (200, "text/plain", b"User-agent: *\nDisallow: /private/\n"),
               "https://a.example.com/essay": (302, REDIRECT, b"/private/essay"),
               "https://a.example.com/private/essay": (200, "text/html", PAGE)})
    rep = add(voice, web, ["https://a.example.com/essay"])
    assert "https://a.example.com/private/essay" not in web.asked
    assert rep["refused"] and rep["added"] == []


def test_one_bad_link_does_not_stop_the_rest(voice):
    from abloop.corpus import CorpusError
    web = Web({"https://bad.example.com/robots.txt": CorpusError("address: bad.example.com is not a public address"),
               "https://a.example.com/robots.txt": (200, "text/plain", b""),
               "https://a.example.com/essay": (200, "text/html", PAGE)})
    rep = add(voice, web, ["https://bad.example.com/x", "https://a.example.com/essay"])
    assert len(rep["added"]) == 1
    assert any("not a public address" in x["reason"] for x in rep["refused"])


def test_a_p_link_on_a_plain_site_is_reported_once(voice):
    web = Web({"https://a.example.com/robots.txt": (200, "text/plain", b""),
               "https://a.example.com/p/essay": (200, "text/html", PAGE)})
    rep = add(voice, web, ["https://a.example.com/p/essay"])
    assert len(rep["added"]) == 1 and rep["skipped"] == []


def test_archive_slugs_are_escaped(voice):
    import json
    web = Web({"https://a.example.com/robots.txt": (200, "text/plain", b""),
               "https://a.example.com/api/v1/archive?sort=new&offset=0&limit=20":
                   (200, "application/json", json.dumps([{"slug": "../../admin"}]).encode())})
    add(voice, web, ["https://a.example.com"])
    assert not any("/api/v1/posts/../" in u for u in web.asked)


def test_user_agent_names_the_tool_only():
    from abloop import __version__
    from abloop.corpus import USER_AGENT
    assert USER_AGENT == "abloop/" + __version__


def test_no_pick_for_an_item_with_one_draft(home):
    from abloop import answers, rounds
    from abloop.voice import create, write_json
    v = create("o", [], "2026-01-01")
    write_json(v / "rounds" / "1" / "items.json",
               {"schema": 1, "round": 1, "seed": 1, "closed": False, "order": ["r1-01"],
                "items": [{"id": "r1-01", "feature": "dashes", "a_pole": "none", "b_pole": "used",
                           "a": "text", "b": None, "repeat_of": None}]})
    with pytest.raises(answers.AnswerError, match="draft"):
        rounds.record(v, 1, "r1-01", "a")
