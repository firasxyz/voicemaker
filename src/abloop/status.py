"""Where a voice stands: settled features, readiness, pick quality, what to do next."""
from __future__ import annotations

import math
from pathlib import Path

from .features import load_features
from .learn import evidence, round_dirs, settled_count
from .quality import quality
from .voice import read_json, settings


def status(voice: Path) -> dict:
    feats = load_features()
    ev = evidence(voice, feats)
    s = settings(voice)
    n = settled_count(ev)
    profile = read_json(voice / "voice.json").get("profile")
    ready = n >= s["ready_at"] or bool(profile)
    open_round = None
    rds = round_dirs(voice)
    if rds and not read_json(rds[-1][1] / "items.json").get("closed"):
        open_round = rds[-1][0]
    counts = {}
    for v in ev["features"].values():
        counts[v["status"]] = counts.get(v["status"], 0) + 1
    corpus = voice / "corpus" / "sources.json"
    corpus_n = len([x for x in read_json(corpus)["sources"] if x.get("status") == "ok"]) if corpus.exists() else 0
    if open_round:
        nxt = "Finish round %d." % open_round
    elif profile and n < s["ready_at"]:
        nxt = "Ready, from the %s profile. Write in it, or answer survey rounds to make it your own." % profile
    elif ready:
        nxt = "Ready. Ask for a draft in this voice; more rounds keep sharpening it."
    else:
        # A feature settles over at least two rounds and a round tests five: about 2.5 a round.
        left = max(1, math.ceil((s["ready_at"] - n) / 2.5))
        nxt = "Start round %d. About %d more round%s to ready." % (
            (rds[-1][0] if rds else 0) + 1, left, "" if left == 1 else "s")
    return {"voice": ev["voice"], "state": "ready" if ready else "in training", "settled": n,
            "ready_at": s["ready_at"], "rounds_closed": len(ev["rounds"]), "open_round": open_round,
            "features": {k: v["status"] for k, v in ev["features"].items()}, "counts": counts,
            "quality": quality(voice), "corpus_texts": corpus_n, "next": nxt,
            "path": str(voice), "profile": profile}


def text(st: dict) -> str:
    q = st["quality"]
    lines = ["Voice: %s (%s)" % (st["voice"], st["path"]),
             "State: %s, %d of %d features settled (no preference counts as settled)" % (
                 st["state"], st["settled"], st["ready_at"]),
             "Rounds closed: %d%s" % (st["rounds_closed"], (", round %d open" % st["open_round"]) if st["open_round"] else ""),
             "Corpus: %d texts" % st["corpus_texts"]]
    if q["repeats"]:
        lines.append("Repeat consistency: %d of %d" % (q["repeats_consistent"], q["repeats"]))
    lines.append("Next: " + st["next"])
    return "\n".join(lines)
