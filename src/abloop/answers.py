"""The answer log: one JSON record per line, only ever appended (ADR 001).

A changed answer is a new record that names the one it corrects; the latest
record for an item counts. Every record is validated before it is written.
"""
from __future__ import annotations

import json
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

PICKS = ("a", "b", "either", "neither")
FIELDS = ("schema", "id", "ts", "round", "item", "pick", "note", "corrects")


class AnswerError(ValueError):
    """A record that may not be written. The message starts with the field name."""


def now_iso() -> str:
    """The current time, or ABLOOP_NOW when set (for reproducible examples)."""
    fixed = os.environ.get("ABLOOP_NOW")
    if fixed:
        return fixed
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def new_record(round_no: int, item: str, pick: str, note: str = "",
               corrects: Optional[str] = None, rid: Optional[str] = None) -> dict:
    return {"schema": 1, "id": rid or str(uuid.uuid4()), "ts": now_iso(), "round": round_no,
            "item": item, "pick": pick, "note": note, "corrects": corrects}


def validate(rec: dict) -> None:
    if set(rec) != set(FIELDS):
        missing = sorted(set(FIELDS) - set(rec))
        extra = sorted(set(rec) - set(FIELDS))
        raise AnswerError("fields: missing %s, unexpected %s" % (missing, extra))
    if rec["schema"] != 1:
        raise AnswerError("schema: must be 1")
    if not isinstance(rec["id"], str) or not rec["id"]:
        raise AnswerError("id: must be a non-empty string")
    if not isinstance(rec["ts"], str) or "T" not in rec["ts"]:
        raise AnswerError("ts: must be an ISO date and time")
    if not isinstance(rec["round"], int) or isinstance(rec["round"], bool) or rec["round"] < 1:
        raise AnswerError("round: must be a whole number from 1")
    if not isinstance(rec["item"], str) or not rec["item"]:
        raise AnswerError("item: must be a non-empty string")
    if rec["pick"] not in PICKS:
        raise AnswerError("pick: must be one of %s" % ", ".join(PICKS))
    if not isinstance(rec["note"], str):
        raise AnswerError("note: must be text")
    if rec["corrects"] is not None and not isinstance(rec["corrects"], str):
        raise AnswerError("corrects: must be a record id or null")


def read_all(path: Path) -> List[dict]:
    if not path.exists():
        return []
    out = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
            validate(rec)
        except (ValueError, AnswerError) as e:
            raise AnswerError("line %d of %s: %s" % (n, path.name, e))
        out.append(rec)
    return out


class _Lock:
    """A lock file made with O_CREAT|O_EXCL: works the same on every system."""

    def __init__(self, path: Path, timeout: float = 10.0):
        self.path = path.with_name(path.name + ".lock")
        self.timeout = timeout

    def __enter__(self):
        deadline = time.time() + self.timeout
        while True:
            try:
                fd = os.open(str(self.path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.close(fd)
                return self
            except FileExistsError:
                if time.time() > deadline:
                    raise AnswerError("lock: %s is held; remove it if no other run is going" % self.path.name)
                time.sleep(0.05)

    def __exit__(self, *exc):
        try:
            os.remove(str(self.path))
        except FileNotFoundError:
            pass


def append(path: Path, rec: dict) -> None:
    validate(rec)
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n"
    with _Lock(path):
        with open(str(path), "a", encoding="utf-8") as f:
            f.write(line)


def latest(records: List[dict]) -> Dict[Tuple[int, str], dict]:
    """The record that counts for each (round, item): the last one written."""
    out: Dict[Tuple[int, str], dict] = {}
    for r in records:
        out[(r["round"], r["item"])] = r
    return out
