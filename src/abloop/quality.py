"""How trustworthy the picks are: repeat consistency and side bias."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from .answers import latest, read_all
from .learn import closed_rounds, pole_of


def quality(voice: Path) -> dict:
    picks = latest(read_all(voice / "answers.jsonl"))
    same = total = a = ab = 0
    for n, data in closed_rounds(voice):
        items = {it["id"]: it for it in data["items"]}
        for it in data["items"]:
            rec = picks.get((n, it["id"]))
            if rec and rec["pick"] in ("a", "b"):
                ab += 1
                a += rec["pick"] == "a"
            if not it["repeat_of"] or not rec:
                continue
            orig = picks.get((n, it["repeat_of"]))
            if not orig:
                continue
            total += 1
            same += pole_of(items[it["repeat_of"]], orig["pick"]) == pole_of(it, rec["pick"])
    consistency: Optional[float] = round(same / total, 2) if total else None
    side_a: Optional[float] = round(a / ab, 2) if ab else None
    return {"repeats": total, "repeats_consistent": same, "consistency": consistency, "share_a": side_a}
