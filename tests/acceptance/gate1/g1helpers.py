"""Helpers shared by the engine acceptance tests."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PERSONA = ROOT / "examples" / "persona"


def fill_round(cli, bank, voice="v"):
    """Ask for a new round and fill every slot from the persona's pair bank."""
    rc, plan, err = cli("round", "new", "--voice", voice)
    assert rc == 0, err
    items = json.loads((Path(os.environ["ABLOOP_HOME"]) / "voices" / voice / "rounds" / str(plan["round"]) / "items.json").read_text())
    by_id = {it["id"]: it for it in items["items"]}
    used = {}
    for s in plan["slots"]:
        i = used.get(s["feature"], 0)
        used[s["feature"]] = i + 1
        d = bank[s["feature"]][i % 2]
        it = by_id[s["item"]]
        rc, out, err = cli("round", "add", "--voice", voice, "--item", s["item"], "--a-file", "-",
                           stdin=json.dumps({"a": d[it["a_pole"]], "b": d[it["b_pole"]]}))
        assert rc == 0, (out, err)
    return plan
