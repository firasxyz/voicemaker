"""The corpus: writing the user likes, fetched or read from disk, cleaned and stored
with its source. Public pages only, robots.txt respected, one request a second,
no cookies or logins, http and https only. Every network call goes through one
opener, so tests can replace it and ABLOOP_OFFLINE=1 refuses all fetching."""
from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
import socket
import time
from html.parser import HTMLParser
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple
from urllib import robotparser
from urllib.parse import quote, urljoin, urlsplit, urlunsplit

from . import __version__
from .voice import read_json, write_json

Opener = Callable[[str], Tuple[int, str, bytes]]
USER_AGENT = "abloop/%s" % __version__
MIN_WORDS = 100
TEXT_SUFFIXES = (".md", ".txt", ".html", ".htm")
BOILERPLATE = re.compile(
    r"^(subscribe( now)?|share|leave a comment|thanks for reading.*|type your email.*|"
    r"previous|next|discussion about this post|ready for more\?|comments|restacks?|"
    r"\d+ likes?|\d+ comments?)$", re.I)


class CorpusError(ValueError):
    pass


REDIRECT = "redirect"  # content type an opener returns for a 3xx; the body is the Location
MAX_BYTES = 5_000_000


def checked_address(host: str) -> str:
    """Resolve the host once; refuse it unless every address is public. Returns the address to dial."""
    try:
        infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    except OSError as e:
        raise CorpusError("fetch: cannot resolve %s (%s)" % (host, e))
    if not infos:
        raise CorpusError("fetch: cannot resolve %s" % host)
    for info in infos:
        ip = ipaddress.ip_address(str(info[4][0]).split("%")[0])
        if not ip.is_global or ip.is_multicast:
            raise CorpusError("address: %s is not a public address (%s); only public pages are fetched" % (host, ip))
    return str(infos[0][4][0])


def build_opener():
    """urllib with no proxies from the environment, no redirects followed, and every
    connection dialled to the address that was checked (no second DNS lookup)."""
    import http.client
    import ssl
    import urllib.request

    class _NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    class _PinnedHTTP(http.client.HTTPConnection):
        def connect(self):
            self.sock = socket.create_connection((checked_address(self.host), self.port), self.timeout)

    class _PinnedHTTPS(http.client.HTTPSConnection):
        def connect(self):
            sock = socket.create_connection((checked_address(self.host), self.port), self.timeout)
            self.sock = self._context.wrap_socket(sock, server_hostname=self.host)

    class _HTTP(urllib.request.HTTPHandler):
        def http_open(self, req):
            return self.do_open(_PinnedHTTP, req)

    class _HTTPS(urllib.request.HTTPSHandler):
        def __init__(self):
            super().__init__(context=ssl.create_default_context())

        def https_open(self, req):
            return self.do_open(_PinnedHTTPS, req, context=self._context)

    return urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect, _HTTP, _HTTPS)


def default_opener(url: str) -> Tuple[int, str, bytes]:
    """One request, no redirects followed: a 3xx comes back as (code, REDIRECT, location)."""
    if os.environ.get("ABLOOP_OFFLINE") == "1":
        raise CorpusError("offline: fetching is switched off (ABLOOP_OFFLINE=1)")
    import http.client
    import urllib.error
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/json"})
    try:
        with build_opener().open(req, timeout=20) as r:  # noqa: S310 (scheme and address checked)
            return r.status, r.headers.get("Content-Type", ""), r.read(MAX_BYTES)
    except urllib.error.HTTPError as e:
        if 300 <= e.code < 400 and e.headers and e.headers.get("Location"):
            return e.code, REDIRECT, e.headers["Location"].encode("utf-8")
        return e.code, e.headers.get("Content-Type", "") if e.headers else "", b""
    except CorpusError:
        raise
    except (urllib.error.URLError, OSError, http.client.HTTPException, ValueError) as e:
        raise CorpusError("fetch: %s: %s" % (url, getattr(e, "reason", e)))


# ---- HTML to text ---------------------------------------------------------

class _Text(HTMLParser):
    SKIP = {"script", "style", "nav", "header", "footer", "aside", "form", "button", "svg", "figure", "noscript"}
    BLOCK = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "section", "article", "tr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out: List[str] = []
        self.skip = 0
        self.meta: Dict[str, str] = {}
        self.title = ""
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            key = (a.get("property") or a.get("name") or "").lower()
            if key and a.get("content"):
                self.meta.setdefault(key, a["content"])
        if tag == "title":
            self._in_title = True
        if tag in self.SKIP:
            self.skip += 1
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self.skip:
            self.out.append(data)


def html_to_text(html: str) -> Tuple[str, Dict[str, str], str]:
    p = _Text()
    p.feed(html or "")
    body = p.out
    low = (html or "").lower()
    i, j = low.find("<article"), low.rfind("</article>")
    if 0 <= i < j:
        q = _Text()
        q.feed(html[i:j + len("</article>")])
        body = q.out
    return clean("".join(body)), p.meta, p.title.strip()


def clean(text: str, title: str = "", author: str = "") -> str:
    lines = [re.sub(r"[ \t\u00a0]+", " ", ln).strip() for ln in text.replace("\r", "").split("\n")]
    lines = [ln for ln in lines if not BOILERPLATE.match(ln)]
    while lines and (not lines[0] or lines[0] == title or (author and lines[0] == author)):
        lines.pop(0)
    out = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    return out


def word_count(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9']+", text))


# ---- sources ----------------------------------------------------------------

def _id(url: str) -> str:
    parts = urlsplit(url)
    slug = re.sub(r"[^a-z0-9]+", "-", (parts.netloc + parts.path).lower()).strip("-")[-50:]
    return "%s-%s" % (slug, hashlib.sha256(url.encode()).hexdigest()[:8])


def _norm_hash(text: str) -> str:
    return hashlib.sha256(" ".join(re.findall(r"[a-z0-9]+", text.lower())).encode()).hexdigest()


class Corpus:
    def __init__(self, voice: Path, opener: Optional[Opener] = None, delay: float = 1.0):
        self.dir = voice / "corpus"
        self.index_path = self.dir / "sources.json"
        self.index = read_json(self.index_path) if self.index_path.exists() else {"schema": 1, "sources": []}
        self.opener = opener or default_opener
        self.delay = delay
        self._last = 0.0
        self._robots: Dict[str, robotparser.RobotFileParser] = {}
        self.report: Dict[str, list] = {"added": [], "partial": [], "skipped": [], "refused": []}

    # bookkeeping
    def _known_urls(self) -> set:
        return {s["url"] for s in self.index["sources"] if s["status"] == "ok"}

    def _known_hashes(self) -> set:
        return {s.get("hash") for s in self.index["sources"] if s["status"] == "ok"}

    def _note(self, status: str, url: str, reason: str) -> None:
        self.report["skipped" if status == "skipped" else "refused"].append({"source": url, "reason": reason})

    def _store(self, url: str, kind: str, text: str, title: str, author: str, date: str, partial: bool) -> None:
        if url in self._known_urls():
            self._note("skipped", url, "duplicate: already in the corpus")
            return
        h = _norm_hash(text)
        if h in self._known_hashes():
            self._note("skipped", url, "duplicate: same text as another source")
            return
        if word_count(text) < MIN_WORDS and not partial:
            self._note("skipped", url, "too short: under %d words" % MIN_WORDS)
            return
        sid = _id(url)
        header = "---\ntitle: %s\nauthor: %s\ndate: %s\nsource: %s\npartial: %s\n---\n\n" % (
            title, author, date, url, "true" if partial else "false")
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / (sid + ".md")).write_text(header + text.strip() + "\n", encoding="utf-8")
        self.index["sources"].append({"id": sid, "url": url, "kind": kind, "title": title, "author": author,
                                      "date": date, "partial": partial, "status": "ok", "hash": h,
                                      "words": word_count(text)})
        self.report["partial" if partial else "added"].append({"id": sid, "title": title, "source": url})

    def save(self) -> None:
        write_json(self.index_path, self.index)

    # network
    def _get(self, url: str) -> Tuple[int, str, bytes]:
        wait = self.delay - (time.time() - self._last)
        if wait > 0:
            time.sleep(wait)
        self._last = time.time()
        return self.opener(url)

    def _allowed(self, url: str) -> bool:
        """robots.txt for the page's site: 200 is read; 401 or 403 means stay out; other 4xx
        means no rules; a redirect is followed (up to 5); 5xx or no answer means stay out."""
        parts = urlsplit(url)
        base = "%s://%s" % (parts.scheme, parts.netloc)
        if base not in self._robots:
            rp = robotparser.RobotFileParser()
            target, lines = base + "/robots.txt", ["User-agent: *", "Disallow: /"]
            for _ in range(6):
                status, ctype, body = self._get(target)  # an error here is reported against the source
                if ctype == REDIRECT and 300 <= status < 400:
                    target = urljoin(target, body.decode("utf-8", "replace"))
                    if urlsplit(target).scheme not in ("http", "https"):
                        break
                    continue
                if status == 200:
                    lines = body.decode("utf-8", "replace").splitlines()
                elif 400 <= status < 500 and status not in (401, 403):
                    lines = []
                break
            rp.parse(lines)
            self._robots[base] = rp
        return self._robots[base].can_fetch(USER_AGENT, url)

    def _fetch(self, url: str, quiet: bool = False) -> Optional[Tuple[str, bytes]]:
        """GET with redirects followed by hand (at most 5), each hop re-checked:
        http or https only, robots.txt, and (in the real opener) a public address."""
        first = url
        for _ in range(6):
            if urlsplit(url).scheme not in ("http", "https"):
                self._note("refused", first, "scheme: a redirect led to %s" % url)
                return None
            if not self._allowed(url):
                if not quiet:
                    self._note("refused", first, "robots.txt: the site asks tools not to fetch this page")
                return None
            status, ctype, body = self._get(url)
            if ctype == REDIRECT and 300 <= status < 400:
                url = urljoin(url, body.decode("utf-8", "replace"))
                continue
            if status != 200:
                if not quiet:
                    self._note("skipped", first, "http %d" % status)
                return None
            return ctype, body
        self._note("skipped", first, "too many redirects")
        return None

    # inputs
    def add(self, source: str, limit: int = 20) -> None:
        """Add one source. A failure is reported against that source and never stops the others."""
        try:
            self._add(source, limit)
        except CorpusError as e:
            self._note("refused", source, str(e))
        except Exception as e:  # noqa: BLE001 (a bad page or link must not stop the other sources)
            self._note("refused", source, "error: %s: %s" % (type(e).__name__, e))

    def _add(self, source: str, limit: int) -> None:
        if re.match(r"^[a-z][a-z0-9+.-]*://", source, re.I):
            scheme = source.split(":", 1)[0].lower()
            if scheme not in ("http", "https"):
                self._note("refused", source, "scheme: only http and https links are fetched")
                return
            self._add_url(source, limit)
        else:
            p = Path(source).expanduser()
            if p.is_dir():
                for f in sorted(p.rglob("*")):
                    if f.is_file() and f.suffix.lower() in TEXT_SUFFIXES:
                        self._add_file(f)
            elif p.is_file() and p.suffix.lower() in TEXT_SUFFIXES:
                self._add_file(p)
            else:
                self._note("refused", source, "not found: give a link, a folder or a .md, .txt or .html file")

    def _add_file(self, f: Path) -> None:
        raw = f.read_text(encoding="utf-8", errors="replace")
        if f.suffix.lower() in (".html", ".htm"):
            text, meta, title = html_to_text(raw)
            title = meta.get("og:title") or title or f.stem
            author = meta.get("author", "")
        else:
            lines = raw.strip().splitlines()
            title = lines[0].lstrip("# ").strip() if lines else f.stem
            text, author = clean("\n".join(lines[1:]), title), ""
        self._store(f.resolve().as_uri(), "file", text, title, author, "", False)

    def _add_url(self, url: str, limit: int) -> None:
        parts = urlsplit(url)
        base = "%s://%s" % (parts.scheme, parts.netloc)
        path = parts.path.rstrip("/")
        m = re.match(r"^/p/([^/]+)$", path)
        if m:
            if self._substack_post(base, m.group(1), url):
                return
        elif path == "":
            if self._substack_archive(base, limit):
                return
        self._html_page(url)

    def _json(self, url: str, quiet: bool = False):
        got = self._fetch(url, quiet=quiet)
        if not got:
            return None
        ctype, body = got
        try:
            return json.loads(body.decode("utf-8"))
        except ValueError:
            return None

    def _substack_archive(self, base: str, limit: int) -> bool:
        url = "%s/api/v1/archive?sort=new&offset=0&limit=%d" % (base, limit)
        got = self._fetch(url, quiet=True)
        if not got:
            return False
        body = got[1]
        try:
            posts = json.loads(body.decode("utf-8"))
        except ValueError:
            return False
        if not isinstance(posts, list):
            return False
        posts = [p for p in posts if isinstance(p, dict) and isinstance(p.get("slug"), str) and p["slug"]]
        if not posts:
            return False
        for p in posts[:limit]:
            slug = p["slug"]
            canonical = p.get("canonical_url")
            if not (isinstance(canonical, str) and canonical.startswith(base + "/")):
                canonical = "%s/p/%s" % (base, quote(slug, safe=""))
            self._substack_post(base, slug, canonical)
        return True

    def _substack_post(self, base: str, slug: str, url: str) -> bool:
        data = self._json("%s/api/v1/posts/%s" % (base, quote(slug, safe="")), quiet=True)
        if not isinstance(data, dict) or "body_html" not in data and "truncated_body_text" not in data:
            return False
        canonical = data.get("canonical_url") or url
        partial = data.get("audience") not in (None, "everyone")
        html = data.get("body_html") or ""
        text = html_to_text(html)[0] if html else (data.get("truncated_body_text") or "")
        bylines = data.get("publishedBylines") or []
        author = bylines[0].get("name", "") if bylines else ""
        date = (data.get("post_date") or "")[:10]
        self._store(canonical, "substack", text, data.get("title", slug), author, date, partial)
        return True

    def _html_page(self, url: str) -> None:
        got = self._fetch(url)
        if not got:
            return
        ctype, body = got
        if "html" not in ctype and "text" not in ctype:
            self._note("skipped", url, "not a page of text (%s)" % (ctype or "unknown type"))
            return
        text, meta, title = html_to_text(body.decode("utf-8", "replace"))
        title = meta.get("og:title") or title
        author = meta.get("author") or meta.get("article:author", "")
        date = (meta.get("article:published_time") or "")[:10]
        self._store(urlunsplit(urlsplit(url)._replace(fragment="")), "html", text, title, author, date, False)


def add_sources(voice: Path, sources: List[str], opener: Optional[Opener] = None,
                delay: Optional[float] = None, limit: int = 20) -> dict:
    from .voice import settings
    c = Corpus(voice, opener, settings(voice)["fetch_delay_s"] if delay is None else delay)
    try:
        for s in sources:
            c.add(s, limit)
    finally:
        c.save()
    out = dict(c.report)
    out["total"] = len([s for s in c.index["sources"] if s["status"] == "ok"])
    return out


def list_sources(voice: Path) -> List[dict]:
    p = voice / "corpus" / "sources.json"
    return [s for s in read_json(p)["sources"] if s["status"] == "ok"] if p.exists() else []


def remove(voice: Path, sid: str) -> bool:
    p = voice / "corpus" / "sources.json"
    if not p.exists():
        return False
    idx = read_json(p)
    keep = [s for s in idx["sources"] if s["id"] != sid]
    if len(keep) == len(idx["sources"]):
        return False
    idx["sources"] = keep
    write_json(p, idx)
    f = voice / "corpus" / (sid + ".md")
    if f.exists():
        f.unlink()
    return True
