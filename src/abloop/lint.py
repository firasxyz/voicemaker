"""Check a draft against a voice's rules (rules.json) and for unfinished parts.

Settled rules fail a draft; leaning rules are reported as hints. Features with no
deterministic check are listed so the writer knows to read for them by hand.
Code blocks are skipped. Nothing here is specific to any one writer."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Tuple

from .pairs import FIRST, sentences, words
from .voice import VoiceError, read_json

PLACEHOLDER = re.compile(r"\[needs:[^\]]*\]|\[(?:TODO|TBD|PLACEHOLDER|NAME|DATE)\]|\bTODO\b|\bXXX\b|\{\{[^}]*\}\}", re.I)


def _strip_code(text: str) -> List[Tuple[int, str]]:
    """(line number, line) for every line outside fenced code blocks."""
    out, fenced = [], False
    for n, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            out.append((n, line))
    return out


def _paragraphs(lines: List[Tuple[int, str]]) -> List[Tuple[int, str]]:
    paras, cur, start = [], [], 0
    for n, line in lines + [(0, "")]:
        if line.strip() and not line.lstrip().startswith("#"):
            if not cur:
                start = n
            cur.append(line)
        elif cur:
            paras.append((start, " ".join(cur)))
            cur = []
    return paras


def _finding(rule: dict, line: int, text: str) -> dict:
    return {"line": line, "rule": rule["id"], "status": rule["status"], "message": rule["message"],
            "text": text.strip()[:120]}


def check(text: str, rules: dict) -> dict:
    lines = _strip_code(text)
    body = "\n".join(l for _, l in lines)
    findings: List[dict] = []
    for rule in rules.get("rules", []):
        kind, params = rule["check"], rule.get("params", {})
        if kind == "max_count":
            pat = re.compile(params["pattern"])
            hits = [(n, l) for n, l in lines for _ in pat.finditer(l)]
            if len(hits) > params.get("max", 0):
                findings += [_finding(rule, n, l) for n, l in hits]
        elif kind == "banned_phrases":
            for n, l in lines:
                low = " " + " ".join(w.lower() for w in words(l)) + " "
                for ph in params["phrases"]:
                    if " " + ph.lower() + " " in low:
                        findings.append(_finding(rule, n, "%s: %s" % (ph, l)))
        elif kind == "max_sentence_words":
            for n, para in _paragraphs(lines):
                for s in sentences(para):
                    if len(words(s)) > params["max"]:
                        findings.append(_finding(rule, n, "%d words: %s" % (len(words(s)), s)))
        elif kind == "max_paragraph_sentences":
            for n, para in _paragraphs(lines):
                k = len(sentences(para))
                if k > params["max"]:
                    findings.append(_finding(rule, n, "%d sentences: %s" % (k, para)))
        elif kind == "requires_first_person":
            if body.strip() and not FIRST.search(body):
                findings.append(_finding(rule, 1, "no I, me, my, we or our anywhere"))
        elif kind == "forbids_first_person":
            findings += [_finding(rule, n, l) for n, l in lines if FIRST.search(l)]
        else:
            findings.append({"line": 0, "rule": rule["id"], "status": "error",
                             "message": "unknown check %r" % kind, "text": ""})
    placeholders = [{"line": n, "rule": "placeholder", "status": "placeholder", "message": "Unfinished part",
                     "text": m.group(0)} for n, l in lines for m in PLACEHOLDER.finditer(l)]
    if not body.strip():
        placeholders.append({"line": 0, "rule": "empty", "status": "placeholder", "message": "The draft is empty", "text": ""})
    allf = sorted(findings + placeholders, key=lambda f: (f["line"], f["rule"]))
    errors = [f for f in allf if f["status"] in ("settled", "placeholder", "error")]
    counts: Dict[str, int] = {}
    for f in allf:
        counts[f["status"]] = counts.get(f["status"], 0) + 1
    return {"ok": not errors, "findings": allf, "counts": counts,
            "rules_checked": len(rules.get("rules", [])), "not_checkable": rules.get("not_checkable", [])}


def merged_rules(base: dict, picked: dict) -> dict:
    """A profile's rules (base) with the voice's own picked rules laid over them, feature by feature."""
    mine = {r["feature"] for r in picked.get("rules", [])}
    rules = [r for r in base.get("rules", []) if r.get("feature") not in mine] + list(picked.get("rules", []))
    nc = sorted(set(base.get("not_checkable", [])) - mine | set(picked.get("not_checkable", [])))
    return {"schema": 1, "rules": rules, "not_checkable": nc}


def lint_file(voice: Path, path: Path) -> dict:
    rules_path = voice / "rules.json"
    base_path = voice / "profile_rules.json"
    if base_path.exists():
        picked = read_json(rules_path) if rules_path.exists() else {"rules": [], "not_checkable": []}
        rules, warning = merged_rules(read_json(base_path), picked), ""
    elif rules_path.exists():
        rules, warning = read_json(rules_path), ""
    elif any((d / "items.json").exists() and read_json(d / "items.json").get("closed")
             for d in (voice / "rounds").glob("*") if d.is_dir()):
        raise VoiceError("voice: %s has closed rounds but no rules.json; run `abloop learn` first" % voice.name)
    else:
        rules = {"schema": 1, "rules": [], "not_checkable": []}
        warning = "no rules yet: finish a survey round first; only unfinished parts were checked"
    out = check(path.read_text(encoding="utf-8"), rules)
    out["file"] = str(path)
    if warning:
        out["warning"] = warning
    return out
