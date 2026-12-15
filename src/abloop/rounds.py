"""A survey round: the engine plans the slots and hides the sides; Claude writes the
drafts; the engine checks each pair, shows neutral text, records picks and closes."""
from __future__ import annotations

import random
from pathlib import Path
from typing import Dict, List, Optional

from . import answers
from .features import by_id, load_features
from .learn import evidence, plan_features, round_dirs, write_pack
from .pairs import check_pair
from .voice import VoiceError, read_json, settings, write_json


class PairRejected(ValueError):
    def __init__(self, problems: List[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


def _path(voice: Path, n: int) -> Path:
    return voice / "rounds" / str(n) / "items.json"


def load(voice: Path, n: int) -> dict:
    p = _path(voice, n)
    if not p.exists():
        raise VoiceError("round: there is no round %d" % n)
    return read_json(p)


def save(voice: Path, data: dict) -> None:
    write_json(_path(voice, data["round"]), data)


def current(voice: Path) -> Optional[int]:
    rds = round_dirs(voice)
    return rds[-1][0] if rds else None


def new(voice: Path, seed: Optional[int] = None) -> dict:
    feats = load_features()
    fmap = by_id(feats)
    last = current(voice)
    if last is not None and not load(voice, last).get("closed"):
        raise VoiceError("round: round %d is still open; finish and close it first" % last)
    n = (last or 0) + 1
    s = settings(voice)
    seed = n if seed is None else seed
    rng = random.Random(seed)
    chosen = plan_features(evidence(voice, feats), feats, s["features_per_round"])
    if not chosen:
        raise VoiceError("round: every feature is settled; nothing left to ask")
    items = []
    k = 0
    for fid in chosen:
        poles = fmap[fid].pole_ids
        for i in range(s["items_per_feature"]):
            k += 1
            a_pole = poles[i % 2]
            items.append({"id": "r%d-%02d" % (n, k), "feature": fid, "a_pole": a_pole,
                          "b_pole": fmap[fid].other(a_pole), "a": None, "b": None, "repeat_of": None})
    order = [it["id"] for it in items]
    rng.shuffle(order)
    # Hidden repeats: originals from different features, sides swapped, placed at least 3 items later.
    by_feature: Dict[str, List[dict]] = {}
    for it in items:
        by_feature.setdefault(it["feature"], []).append(it)
    repeat_features = rng.sample(sorted(by_feature), min(s["repeats_per_round"], len(by_feature)))
    for fid in repeat_features:
        orig = rng.choice(by_feature[fid])
        k += 1
        rep = {"id": "r%d-%02d" % (n, k), "feature": fid, "a_pole": orig["b_pole"], "b_pole": orig["a_pole"],
               "a": None, "b": None, "repeat_of": orig["id"]}
        items.append(rep)
        lo = order.index(orig["id"]) + 3
        pos = rng.randint(lo, len(order)) if lo <= len(order) else len(order)
        order.insert(pos, rep["id"])
    # Number items in the order they are shown, so a number says nothing about feature or side.
    new_id = {old: "r%d-%02d" % (n, pos + 1) for pos, old in enumerate(order)}
    for it in items:
        it["id"] = new_id[it["id"]]
        if it["repeat_of"]:
            it["repeat_of"] = new_id[it["repeat_of"]]
    items.sort(key=lambda it: it["id"])
    order = [it["id"] for it in items]
    data = {"schema": 1, "round": n, "seed": seed, "closed": False, "order": order, "items": items}
    save(voice, data)
    return {"round": n, "slots": slots(data)}


def slots(data: dict) -> List[dict]:
    """What Claude has to write: every original item still without drafts."""
    fmap = by_id(load_features())
    out = []
    for it in data["items"]:
        if it["repeat_of"] or it["a"] is not None:
            continue
        f = fmap[it["feature"]]
        out.append({"item": it["id"], "feature": f.id, "feature_name": f.name,
                    "write_a": f.pole(it["a_pole"])["guide"], "write_b": f.pole(it["b_pole"])["guide"]})
    return out


def add(voice: Path, n: int, item_id: str, a: str, b: str) -> dict:
    data = load(voice, n)
    if data.get("closed"):
        raise VoiceError("round: round %d is closed" % n)
    items = {it["id"]: it for it in data["items"]}
    it = items.get(item_id)
    if it is None:
        raise VoiceError("item: round %d has no item %s" % (n, item_id))
    if it["repeat_of"]:
        raise VoiceError("item: %s is a repeat; it is filled from %s" % (item_id, it["repeat_of"]))
    picked = answers.latest(answers.read_all(voice / "answers.jsonl"))
    if (n, item_id) in picked:
        raise VoiceError("item: %s already has a pick; its drafts can no longer change" % item_id)
    problems = check_pair(it["feature"], a, b, it["a_pole"])
    if problems:
        raise PairRejected(problems)
    it["a"], it["b"] = a, b
    for rep in data["items"]:
        if rep["repeat_of"] == item_id:
            rep["a"], rep["b"] = b, a
    save(voice, data)
    return {"round": n, "item": item_id, "ok": True, "left": len(slots(data))}


def show(voice: Path, n: int) -> dict:
    data = load(voice, n)
    missing = [it["id"] for it in data["items"] if it["a"] is None and not it["repeat_of"]]
    if missing:
        raise VoiceError("round: these items still need drafts: %s" % ", ".join(missing))
    items = {it["id"]: it for it in data["items"]}
    picked = answers.latest(answers.read_all(voice / "answers.jsonl"))
    return {"round": n, "items": [{"item": i, "a": items[i]["a"], "b": items[i]["b"]} for i in data["order"]],
            "picked": [i for i in data["order"] if (n, i) in picked]}


def drop(voice: Path, n: int, item_id: str) -> dict:
    """Take an item, and its repeats, out of an open round: for a pair that cannot be written."""
    data = load(voice, n)
    if data.get("closed"):
        raise VoiceError("round: round %d is closed" % n)
    items = {it["id"]: it for it in data["items"]}
    it = items.get(item_id)
    if it is None:
        raise VoiceError("item: round %d has no item %s" % (n, item_id))
    if it["repeat_of"]:
        raise VoiceError("item: %s is a repeat; drop %s instead" % (item_id, it["repeat_of"]))
    gone = {item_id} | {i["id"] for i in data["items"] if i["repeat_of"] == item_id}
    picked = answers.latest(answers.read_all(voice / "answers.jsonl"))
    if any((n, g) in picked for g in gone):
        raise VoiceError("item: %s already has a pick; it stays in the round" % item_id)
    data["items"] = [i for i in data["items"] if i["id"] not in gone]
    data["order"] = [i for i in data["order"] if i not in gone]
    save(voice, data)
    return {"round": n, "dropped": sorted(gone), "items_left": len(data["items"])}


def record(voice: Path, n: int, item_id: str, pick: str, note: str = "") -> dict:
    data = load(voice, n)
    items = {it["id"]: it for it in data["items"]}
    if item_id not in items:
        raise answers.AnswerError("item: round %d has no item %s" % (n, item_id))
    if data.get("closed"):
        raise answers.AnswerError("round: round %d is closed; its picks are final" % n)
    if items[item_id]["a"] is None or items[item_id]["b"] is None:
        raise answers.AnswerError("item: %s has no drafts yet" % item_id)
    log = voice / "answers.jsonl"
    prev = answers.latest(answers.read_all(log)).get((n, item_id))
    rec = answers.new_record(n, item_id, pick, note, corrects=prev["id"] if prev else None)
    answers.append(log, rec)
    picked = answers.latest(answers.read_all(log))
    left = [i for i in data["order"] if (n, i) not in picked]
    return {"round": n, "item": item_id, "recorded": rec["id"], "corrects": rec["corrects"], "left": len(left)}


def close(voice: Path, n: int) -> dict:
    data = load(voice, n)
    picked = answers.latest(answers.read_all(voice / "answers.jsonl"))
    left = [i for i in data["order"] if (n, i) not in picked]
    if left:
        raise VoiceError("round: these items have no pick yet: %s" % ", ".join(left))
    data["closed"] = True
    save(voice, data)
    write_pack(voice)
    return {"round": n, "closed": True}
