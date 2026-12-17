"""From picks to a voice pack: the evidence rule (docs/how-it-works.md) and the pack writer (ADR 001)."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .answers import latest, read_all
from .features import Feature, by_id, load_features
from .voice import END, START, VoiceError, read_json, settings, write_json

SETTLED = ("settled", "no-preference")
PRIORITY = ("unsure", "leaning", "open", "untested")


def round_dirs(voice: Path) -> List[Tuple[int, Path]]:
    rd = voice / "rounds"
    out = []
    if rd.exists():
        for p in rd.iterdir():
            if p.name.isdigit() and (p / "items.json").exists():
                out.append((int(p.name), p))
    return sorted(out)


def closed_rounds(voice: Path) -> List[Tuple[int, dict]]:
    out = []
    for n, p in round_dirs(voice):
        data = read_json(p / "items.json")
        if data.get("closed"):
            out.append((n, data))
    return out


def pole_of(item: dict, pick: str) -> Optional[str]:
    if pick == "a":
        return item["a_pole"]
    if pick == "b":
        return item["b_pole"]
    return None


def per_round(rounds: List[Tuple[int, dict]], picks: Dict[Tuple[int, str], dict],
              features: Dict[str, Feature]) -> Dict[str, List[dict]]:
    """For each feature, one entry per round that tested it: lean pole or mixed."""
    out: Dict[str, List[dict]] = {}
    for n, data in rounds:
        by_feature: Dict[str, List[Optional[str]]] = {}
        for it in data["items"]:
            if it.get("repeat_of"):
                continue
            rec = picks.get((n, it["id"]))
            if rec is None:
                continue
            by_feature.setdefault(it["feature"], []).append(pole_of(it, rec["pick"]))
        for fid, poles in sorted(by_feature.items()):
            f = features[fid]
            counts = {p: poles.count(p) for p in f.pole_ids}
            mixed = poles.count(None)
            toward = None
            for p in f.pole_ids:
                if counts[p] == len(poles) and len(poles) >= 2:
                    toward = p
            entry = {"round": n, "toward": toward, "mixed": mixed}
            entry.update({"picks_" + p: counts[p] for p in f.pole_ids})
            out.setdefault(fid, []).append(entry)
    return out


def status_of(f: Feature, entries: List[dict]) -> Tuple[str, Optional[str]]:
    if not entries:
        return "untested", None
    leans = [e["toward"] for e in entries if e["toward"]]
    a, b = f.pole_ids
    na, nb = leans.count(a), leans.count(b)
    if na - nb >= 2:
        return "settled", a
    if nb - na >= 2:
        return "settled", b
    if na and nb:
        return "unsure", None
    if na or nb:
        return "leaning", a if na else b
    if len(entries) >= 2:
        return "no-preference", None
    return "open", None


def evidence(voice: Path, features: Optional[List[Feature]] = None) -> dict:
    feats = by_id(features or load_features())
    rounds = closed_rounds(voice)
    picks = latest(read_all(voice / "answers.jsonl"))
    pr = per_round(rounds, picks, feats)
    out = {}
    for fid, f in feats.items():
        st, pole = status_of(f, pr.get(fid, []))
        out[fid] = {"status": st, "pole": pole, "per_round": pr.get(fid, []), "check": None}
    return {"schema": 1, "voice": read_json(voice / "voice.json")["name"],
            "rounds": [n for n, _ in rounds], "features": out}


def plan_features(ev: dict, features: List[Feature], k: int) -> List[str]:
    """Next round's features: unsure, then leaning, then open, then untested (starter order)."""
    order = [f.id for f in features]
    chosen: List[str] = []
    for st in PRIORITY:
        for fid in order:
            if ev["features"][fid]["status"] == st and fid not in chosen and len(chosen) < k:
                chosen.append(fid)
    return chosen


def settled_count(ev: dict) -> int:
    return sum(1 for v in ev["features"].values() if v["status"] in SETTLED)


# ---- the pack -------------------------------------------------------------

def _cite(entries: List[dict], pole: Optional[str]) -> str:
    rounds = ", ".join(str(e["round"]) for e in entries)
    if pole:
        hits = sum(e.get("picks_" + pole, 0) for e in entries)
        total = sum(sum(v for k, v in e.items() if k.startswith("picks_")) + e["mixed"] for e in entries)
        return "(round%s %s: %d of %d picks)" % ("s" if len(entries) > 1 else "", rounds, hits, total)
    return "(round%s %s: mixed)" % ("s" if len(entries) > 1 else "", rounds)


def style_block(ev: dict, features: List[Feature], ready_at: int) -> str:
    feats = by_id(features)
    groups: Dict[str, List[str]] = {"settled": [], "no-preference": [], "leaning": [], "unsure": []}
    for f in features:
        e = ev["features"][f.id]
        st, pole, entries = e["status"], e["pole"], e["per_round"]
        if st == "settled":
            groups["settled"].append("- %s %s" % (feats[f.id].pole(pole)["guide"], _cite(entries, pole)))
        elif st == "no-preference":
            groups["no-preference"].append("- %s: either way is fine. %s" % (f.name, _cite(entries, None)))
        elif st == "leaning":
            groups["leaning"].append("- %s %s; one more round to settle." % (feats[f.id].pole(pole)["guide"].rstrip("."), _cite(entries, pole)))
        elif st == "unsure":
            ways = "; ".join("round %d toward %s" % (x["round"], f.pole(x["toward"])["label"].lower())
                             for x in entries if x["toward"])
            groups["unsure"].append("- %s: picks disagree (%s). Retested next round." % (f.name, ways))
    n = settled_count(ev)
    state = "ready" if n >= ready_at else "in training"
    rounds = ev["rounds"]
    span = ("%d to %d" % (rounds[0], rounds[-1]) if len(rounds) > 1 else str(rounds[0])) if rounds else "none yet"
    lines = ["Status: %s (%d of %d features settled) · Rounds: %s" % (state, n, ready_at, span), ""]
    titles = [("settled", "Settled"), ("no-preference", "No preference"), ("leaning", "Leaning"), ("unsure", "Unsure")]
    for key, title in titles:
        lines.append("## " + title)
        lines.extend(groups[key] or ["- None yet."])
        lines.append("")
    return "\n".join(lines).rstrip("\n")


def rules_of(ev: dict, features: List[Feature]) -> dict:
    rules, not_checkable = [], []
    for f in features:
        e = ev["features"][f.id]
        if e["status"] not in ("settled", "leaning") or not e["pole"]:
            continue
        rule = f.pole(e["pole"]).get("rule")
        if not rule:
            not_checkable.append(f.id)
            continue
        rid = "%s-%s" % (f.id, e["pole"])
        e["check"] = rid
        rules.append({"id": rid, "feature": f.id, "check": rule["check"], "params": rule["params"],
                      "status": e["status"], "message": rule["message"]})
    return {"schema": 1, "rules": rules, "not_checkable": sorted(not_checkable)}


def write_pack(voice: Path, features: Optional[List[Feature]] = None) -> dict:
    feats = features or load_features()
    style = voice / "STYLE.md"
    text = style.read_text(encoding="utf-8")
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
        raise VoiceError("STYLE.md: the generated-block markers are missing or out of order; "
                         "nothing was written. Put back:\n%s\n%s" % (START, END))
    ev = evidence(voice, feats)
    rules = rules_of(ev, feats)
    block = style_block(ev, feats, settings(voice)["ready_at"])
    new = text[:text.index(START) + len(START)] + "\n" + block + "\n" + text[text.index(END):]
    if new != text:
        style.write_text(new, encoding="utf-8")
    write_json(voice / "evidence.json", ev)
    write_json(voice / "rules.json", rules)
    return ev
