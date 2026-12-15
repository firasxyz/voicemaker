"""The one-change check: two drafts may differ in exactly one feature.

A pair passes when the drafts are on the same topic and of similar length, the
tested feature (if it can be measured) moves in the stated direction, and every
other measurable feature stays put. Claude writes the drafts; this module only
checks them. Problems are returned as strings that start with the reason.
"""
from __future__ import annotations

import re
from typing import Callable, Dict, List, Optional

from .features import Feature, load_features

WORD = re.compile(r"[A-Za-z0-9]+(?:'[A-Za-z]+)?")
SENT_SPLIT = re.compile(r"(?<=[.!?])[\"')\]]*\s+")
FIRST = re.compile(r"\bI\b|\b(?:me|my|mine|myself|we|us|our|ours|ourselves)\b", re.I)
DASH = re.compile("—|–| - |--")
HEDGES = ("maybe", "perhaps", "might", "possibly", "probably", "somewhat", "arguably",
          "i think", "it seems", "sort of", "kind of", "in some ways", "could be", "i suspect")
CONTRACTION = re.compile(r"\b\w+(?:n't|'re|'ve|'ll|'m|'d)\b|\b(?:it|that|there|what|here|he|she|let)'s\b", re.I)
LIST_LINE = re.compile(r"^\s*(?:[-*•]|\d+\.)\s", re.M)
STOP = set("""a an and are as at be been but by for from had has have he her his i if in into is it its
me my no not of on or our she so than that the their them then there these they this to too up us
was we were what when which who will with would you your just very about after all also any because
before can could did do does don't down each even get got how its it's more most much must now off
once only other out over own same should some such them then through under until while why""".split())


def normalize(text: str) -> str:
    return text.replace("’", "'").replace("‘", "'")


def words(text: str) -> List[str]:
    return WORD.findall(normalize(text))


def sentences(text: str) -> List[str]:
    parts = [p.strip() for p in SENT_SPLIT.split(normalize(text).strip())]
    return [p for p in parts if WORD.search(p)]


def _sentence_length(t: str) -> float:
    s = sentences(t)
    return len(words(t)) / max(1, len(s))


def _count(pattern: "re.Pattern[str]") -> Callable[[str], float]:
    return lambda t: float(len(pattern.findall(normalize(t))))


def _hedging(t: str) -> float:
    low = " " + " ".join(w.lower() for w in words(t)) + " "
    return float(sum(low.count(" " + h + " ") for h in HEDGES))


MEASURES: Dict[str, Callable[[str], float]] = {
    "sentence_length": _sentence_length,
    "dashes": _count(DASH),
    "first_person": _count(FIRST),
    "questions": lambda t: float(t.count("?")),
    "hedging": _hedging,
    "contractions": _count(CONTRACTION),
    "lists": _count(LIST_LINE),
}


def moved(measure: str, high: float, low: float) -> bool:
    """Did the measure move clearly from the low draft to the high draft?"""
    if measure == "sentence_length":
        return high >= 1.4 * max(low, 1.0)
    if measure in ("contractions", "first_person"):
        return high >= 3 and low == 0
    if measure == "hedging":
        return high >= 2 and low == 0
    return high >= 1 and low == 0


def stable(measure: str, a: float, b: float) -> bool:
    """Did the measure stay put between the drafts?"""
    if measure == "sentence_length":
        lo, hi = sorted((a, b))
        return hi <= 1.25 * max(lo, 1.0)
    if measure in ("first_person", "hedging", "contractions"):
        return abs(a - b) <= 1
    return a == b


def content_words(text: str) -> set:
    return {w.lower() for w in words(text) if len(w) > 3 and w.lower() not in STOP}


def check_pair(feature_id: str, a: str, b: str, a_pole: str,
               features: Optional[List[Feature]] = None) -> List[str]:
    """Problems with a pair; an empty list means the pair passes.

    `a_pole` is the pole draft `a` is written for; `b` is written for the other pole.
    """
    feats = {f.id: f for f in (features or load_features())}
    if feature_id not in feats:
        return ["feature: unknown feature %r" % feature_id]
    f = feats[feature_id]
    if a_pole not in f.pole_ids:
        return ["pole: %r is not a pole of %s" % (a_pole, feature_id)]
    problems: List[str] = []
    if not a.strip() or not b.strip():
        return ["empty: both drafts need text"]
    na, nb = len(words(a)), len(words(b))
    lo, hi = sorted((na, nb))
    if hi > 1.2 * lo:
        problems.append("length: one draft is %d%% longer than the other (limit 20%%)" % round(100.0 * (hi - lo) / lo))
    ca, cb = content_words(a), content_words(b)
    overlap = len(ca & cb) / max(1, len(ca | cb))
    if overlap < 0.25:
        problems.append("topic: the drafts share too few words (%.0f%%); write both on the same topic" % (100 * overlap))
    if f.measure:
        m = MEASURES[f.measure]
        high, low = (a, b) if a_pole == f.high_pole else (b, a)
        if not moved(f.measure, m(high), m(low)):
            problems.append("%s: the drafts do not differ clearly in %s" % (f.id, f.name.lower()))
    for other in feats.values():
        if other.id == f.id or not other.measure or other.measure == f.measure:
            continue
        m = MEASURES[other.measure]
        if not stable(other.measure, m(a), m(b)):
            problems.append("%s: the drafts also differ in %s" % (other.id, other.name.lower()))
    return problems
