"""AT12: nine ready-made profiles, built from the writers' own work."""
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
P = ROOT / "profiles"
CLASSIC = ["shakespeare", "marcus-aurelius", "dostoevsky", "nietzsche", "montaigne", "tolstoy"]
MODERN = ["elon-musk", "paul-graham", "warren-buffett"]
ALL = CLASSIC + MODERN
SECTIONS = ["In one line", "Measured", "Patterns", "Signature moves", "Vocabulary", "Structure", "Never", "Example"]
CHECKS = {"max_count", "banned_phrases", "max_sentence_words", "max_paragraph_sentences",
          "requires_first_person", "forbids_first_person"}


def abloop(*args, home=None):
    env = dict(os.environ)
    if home:
        env["ABLOOP_HOME"] = str(home)
    r = subprocess.run([sys.executable, str(ROOT / "bin" / "abloop"), *map(str, args)],
                       capture_output=True, text=True, env=env, timeout=120)
    return r.returncode, r.stdout, r.stderr


def sections(pid):
    text = (P / pid / "STYLE.md").read_text(encoding="utf-8")
    parts = re.split(r"^## (.+)$", text, flags=re.M)
    return {parts[i].strip(): parts[i + 1] for i in range(1, len(parts), 2)}, text


def bullets(body):
    return [l for l in body.splitlines() if re.match(r"\s*[-*] \S", l)]


def example_of(pid):
    sec, _ = sections(pid)
    key = [k for k in sec if k.startswith("Example")][0]
    return sec[key].strip()


def test_exactly_the_nine_profiles():
    assert sorted(p.name for p in P.iterdir() if p.is_dir()) == sorted(ALL)


@pytest.mark.parametrize("pid", ALL)
def test_files_sections_and_depth(pid):
    for f in ("profile.json", "STYLE.md", "rules.json", "icon.svg"):
        assert (P / pid / f).exists(), f
    meta = json.loads((P / pid / "profile.json").read_text())
    assert meta["id"] == pid and meta["kind"] == ("classic" if pid in CLASSIC else "modern")
    for k in ("name", "tagline", "sources", "measured", "words_analysed"):
        assert meta.get(k), k
    sec, _ = sections(pid)
    heads = [h if not h.startswith("Example") else "Example" for h in sec]
    assert heads == SECTIONS, heads
    assert len(bullets(sec["Patterns"])) >= 10
    assert len(bullets(sec["Signature moves"])) >= 6
    assert len(bullets(sec["Never"])) >= 6
    assert len(bullets(sec["Structure"])) >= 4
    assert len(bullets(sec["Vocabulary"])) >= 4
    assert 120 <= len(example_of(pid).split()) <= 400
    m = meta["measured"]
    assert str(m["sentence_words_mean"]) in sec["Measured"]
    for s in meta["sources"]:
        assert s["url"].startswith("https://") and s["title"]


@pytest.mark.parametrize("pid", CLASSIC)
def test_classics_ship_their_corpus_and_their_numbers_are_real(pid):
    meta = json.loads((P / pid / "profile.json").read_text())
    files = sorted((P / pid / "corpus").glob("*.md"))
    assert len(files) >= 3
    for f in files:
        head = f.read_text(encoding="utf-8").split("---\n")[1]
        assert "licence: public domain" in head and "source: https://" in head and "work:" in head
        if pid != "shakespeare":
            assert "translator:" in head
    rc, out, err = abloop("stats", P / pid / "corpus")
    assert rc == 0, err
    got = json.loads(out)
    assert got == meta["measured"]
    assert meta["words_analysed"] == got["words"] >= 20000
    assert len(meta["sources"]) >= 3


@pytest.mark.parametrize("pid", MODERN)
def test_modern_profiles_ship_no_text(pid):
    meta = json.loads((P / pid / "profile.json").read_text())
    assert not (P / pid / "corpus").exists()
    assert sorted(f.name for f in (P / pid).iterdir()) == ["STYLE.md", "icon.svg", "profile.json", "rules.json"]
    assert len(meta["sources"]) >= 10 and meta["words_analysed"] >= 15000
    _, text = sections(pid)
    for q in re.findall(r"[\"“]([^\"”]+)[\"”]", text):
        assert len(q.split()) <= 12, q
    low = text.lower()
    assert "not endorsed" in low and "style study" in low


@pytest.mark.parametrize("pid", ALL)
def test_rules_are_lintable_and_the_example_passes_them(pid, tmp_path):
    rules = json.loads((P / pid / "rules.json").read_text())
    assert rules["schema"] == 1 and len(rules["rules"]) >= 3
    for r in rules["rules"]:
        assert r["check"] in CHECKS and r["status"] == "settled" and r["message"]
    sys.path.insert(0, str(ROOT / "src"))
    from abloop.lint import check
    out = check(example_of(pid), rules)
    assert out["ok"], out["findings"]


@pytest.mark.parametrize("pid", ALL)
def test_each_profile_tells_others_apart(pid):
    sys.path.insert(0, str(ROOT / "src"))
    from abloop.lint import check
    rules = json.loads((P / pid / "rules.json").read_text())
    rejected = [o for o in ALL if o != pid and not check(example_of(o), rules)["ok"]]
    assert len(rejected) >= 2, rejected


@pytest.mark.parametrize("pid", ALL)
def test_icons_are_plain_pictograms(pid):
    raw = (P / pid / "icon.svg").read_text(encoding="utf-8")
    assert len(raw.encode()) < 8000
    root = ET.fromstring(raw)
    assert root.tag.endswith("svg") and root.get("viewBox")
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        assert tag not in ("image", "script", "foreignObject"), tag
        for k, v in el.attrib.items():
            assert not (k.endswith("href") and not v.startswith("#")), (k, v)


def test_profile_list(tmp_path):
    rc, out, err = abloop("profile", "list", home=tmp_path)
    assert rc == 0, err
    got = json.loads(out)["profiles"]
    assert sorted(p["id"] for p in got) == sorted(ALL)
    assert all(p["name"] and p["tagline"] and p["kind"] for p in got)


def test_profile_use_gives_a_ready_voice(tmp_path):
    rc, out, err = abloop("profile", "use", "paul-graham", "--as", "pg", home=tmp_path)
    assert rc == 0, err
    v = tmp_path / "voices" / "pg"
    rc, out, err = abloop("status", "--voice", "pg", "--json", home=tmp_path)
    st = json.loads(out)
    assert st["state"] == "ready" and st["profile"] == "paul-graham"
    style = (v / "STYLE.md").read_text()
    assert "<!-- abloop:generated:start -->" in style and "## Signature moves" in style
    draft = tmp_path / "d.md"
    draft.write_text(example_of("paul-graham"))
    rc, out, err = abloop("lint", "--voice", "pg", draft, home=tmp_path)
    assert rc == 0 and json.loads(out)["rules_checked"] >= 3
    draft.write_text(example_of("shakespeare"))
    rc, out, err = abloop("lint", "--voice", "pg", draft, home=tmp_path)
    assert rc in (0, 1)


def test_unknown_profile_and_existing_voice_are_refused(tmp_path):
    rc, out, err = abloop("profile", "use", "nobody", home=tmp_path)
    assert rc == 2 and "profile" in err
    abloop("profile", "use", "shakespeare", home=tmp_path)
    rc, out, err = abloop("profile", "use", "shakespeare", home=tmp_path)
    assert rc == 2 and "exists" in err


def test_picks_override_the_profile_feature_by_feature(tmp_path):
    sys.path.insert(0, str(ROOT / "src"))
    from abloop.lint import merged_rules
    base = {"schema": 1, "rules": [{"id": "dashes-none", "feature": "dashes", "check": "max_count",
                                    "params": {"pattern": "—", "max": 0}, "status": "settled", "message": "Dash"},
                                   {"id": "x", "feature": "sentence_length", "check": "max_sentence_words",
                                    "params": {"max": 30}, "status": "settled", "message": "Long"}],
            "not_checkable": []}
    picked = {"schema": 1, "rules": [{"id": "sentence_length-short", "feature": "sentence_length",
                                      "check": "max_sentence_words", "params": {"max": 12},
                                      "status": "settled", "message": "Long"}], "not_checkable": []}
    m = merged_rules(base, picked)
    assert {r["id"] for r in m["rules"]} == {"dashes-none", "sentence_length-short"}


def test_stats_is_deterministic_and_measures_what_it_says(tmp_path):
    f = tmp_path / "t.md"
    f.write_text("I think so. Do you? We can't — not now; maybe later: fine!\n\nYou go.\n")
    rc, out, err = abloop("stats", f)
    s = json.loads(out)
    assert s["words"] == 14 and s["sentences"] == 4 and s["paragraphs"] == 2
    assert s["dashes_per_1k"] > 0 and s["semicolons_per_1k"] > 0 and s["colons_per_1k"] > 0
    assert s["questions_per_100_sentences"] == 25.0 and s["exclamations_per_100_sentences"] == 25.0
    assert abloop("stats", f)[1] == out


def test_readme_lists_the_profiles_and_the_description():
    text = (ROOT / "README.md").read_text()
    assert "Imitate any writing style, or build your own." in text
    assert "## Profiles" in text
    for pid in ALL:
        assert "profiles/%s/icon.svg" % pid in text
    plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
    assert plugin["description"].startswith("Imitate any writing style, or build your own.")


def test_write_skill_never_passes_drafts_off_as_the_real_person():
    text = (ROOT / "skills" / "voice-write" / "SKILL.md").read_text()
    assert "profile use" in text
    assert re.search(r"never present .* as written by", text, re.I)
