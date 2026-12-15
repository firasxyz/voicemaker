"""The feature list: what a survey can ask about, the two poles of each, and the
guide line and lint rule each pole brings."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional

STARTER = Path(__file__).resolve().parents[2] / "features" / "starter.json"


class Feature(NamedTuple):
    id: str
    name: str
    measure: Optional[str]
    high_pole: Optional[str]
    poles: List[dict]

    @property
    def pole_ids(self) -> List[str]:
        return [p["id"] for p in self.poles]

    def pole(self, pole_id: str) -> dict:
        for p in self.poles:
            if p["id"] == pole_id:
                return p
        raise KeyError(pole_id)

    def other(self, pole_id: str) -> str:
        return [p for p in self.pole_ids if p != pole_id][0]


def load_features(path: Optional[Path] = None) -> List[Feature]:
    data = json.loads(Path(path or STARTER).read_text(encoding="utf-8"))
    out = []
    for f in data["features"]:
        if len(f["poles"]) != 2:
            raise ValueError("feature %s must have exactly two poles" % f["id"])
        out.append(Feature(f["id"], f["name"], f.get("measure"), f.get("high_pole"), f["poles"]))
    return out


def by_id(features: List[Feature]) -> Dict[str, Feature]:
    return {f.id: f for f in features}
