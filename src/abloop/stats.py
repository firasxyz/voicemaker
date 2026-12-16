"""`abloop stats`: measure a body of writing. Deterministic; numbers rounded to 2 places.

Used to build profiles from a writer's own work, and by anyone to compare texts."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, Iterable, List

from .pairs import CONTRACTION, DASH, FIRST, HEDGES, LIST_LINE, normalize, sentences, words

SECOND = re.compile(r"\b(?:you|your|yours|yourself|yourselves|thou|thee|thy|thine|ye)\b", re.I)
FRONT = re.compile(r"\A---\n.*?\n---\n", re.S)


def read_texts(paths: Iterable[Path]) -> List[str]:
    files: List[Path] = []
    for p in paths:
        p = Path(p)
        if p.is_dir():
            files += sorted(f for f in p.rglob("*") if f.suffix in (".md", ".txt") and f.name != "README.md")
        else:
            files.append(p)
    out = []
    for f in files:
        t = FRONT.sub("", f.read_text(encoding="utf-8"))
        t = "\n".join(l for l in t.splitlines() if not l.lstrip().startswith("#"))
        out.append(t)
    return out


def _pct(values: List[int], q: float) -> float:
    if not values:
        return 0.0
    v = sorted(values)
    return float(v[min(len(v) - 1, int(round(q * (len(v) - 1))))])


def measure(texts: List[str]) -> Dict[str, float]:
    sent_lens: List[int] = []
    para_sents: List[int] = []
    n_words = n_chars = dashes = semis = colons = commas = qs = ex = first = second = contr = hedges = lists = 0
    for t in texts:
        t = normalize(t)
        lists += len(LIST_LINE.findall(t))
        for para in re.split(r"\n\s*\n", t):
            para = " ".join(para.split())
            ss = sentences(para)
            if not ss:
                continue
            para_sents.append(len(ss))
            for s in ss:
                w = words(s)
                sent_lens.append(len(w))
                n_words += len(w)
                n_chars += sum(len(x) for x in w)
                qs += s.rstrip("\"')]").endswith("?")
                ex += s.rstrip("\"')]").endswith("!")
            dashes += len(DASH.findall(para))
            semis += para.count(";")
            colons += para.count(":")
            commas += para.count(",")
            first += len(FIRST.findall(para))
            second += len(SECOND.findall(para))
            contr += len(CONTRACTION.findall(para))
            low = " " + " ".join(x.lower() for x in words(para)) + " "
            hedges += sum(low.count(" " + h + " ") for h in HEDGES)
    ns = max(1, len(sent_lens))
    k = 1000.0 / max(1, n_words)

    def r(x: float) -> float:
        return round(x, 2)
    return {
        "words": n_words,
        "sentences": len(sent_lens),
        "paragraphs": len(para_sents),
        "sentence_words_mean": r(n_words / ns),
        "sentence_words_median": _pct(sent_lens, 0.5),
        "sentence_words_p90": _pct(sent_lens, 0.9),
        "short_sentence_share": r(100.0 * sum(1 for x in sent_lens if x <= 8) / ns),
        "long_sentence_share": r(100.0 * sum(1 for x in sent_lens if x > 30) / ns),
        "paragraph_sentences_mean": r(len(sent_lens) / max(1, len(para_sents))),
        "word_length_mean": r(n_chars / max(1, n_words)),
        "commas_per_sentence": r(commas / ns),
        "dashes_per_1k": r(dashes * k),
        "semicolons_per_1k": r(semis * k),
        "colons_per_1k": r(colons * k),
        "questions_per_100_sentences": r(100.0 * qs / ns),
        "exclamations_per_100_sentences": r(100.0 * ex / ns),
        "first_person_per_1k": r(first * k),
        "second_person_per_1k": r(second * k),
        "contractions_per_1k": r(contr * k),
        "hedges_per_1k": r(hedges * k),
        "list_lines_per_1k": r(lists * k),
    }


def stats(paths: Iterable[Path]) -> Dict[str, float]:
    return measure(read_texts(paths))
