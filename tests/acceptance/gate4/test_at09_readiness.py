"""AT09: the persona is in training after three rounds and ready after four."""
import shutil

from abloop.answers import read_all


def test_three_rounds_in_training(cli, persona):
    shutil.rmtree(persona / "rounds" / "4")
    rc, out, err = cli("status", "--voice", "mara", "--json")
    assert rc == 0, err
    assert out["state"] == "in training" and out["settled"] == 4 and out["rounds_closed"] == 3
    rc, txt, err = cli("status", "--voice", "mara")
    assert "in training, 4 of 8 features settled" in txt


def test_four_rounds_ready(cli, persona):
    rc, out, err = cli("status", "--voice", "mara", "--json")
    assert out["state"] == "ready" and out["settled"] == 9 and out["rounds_closed"] == 4
    assert out["quality"]["repeats"] == 8 and out["quality"]["repeats_consistent"] == 6
    rc, txt, err = cli("status", "--voice", "mara")
    assert "ready, 9 of 8 features settled" in txt and "Repeat consistency: 6 of 8" in txt


def test_ready_at_is_a_setting(cli, persona):
    import json
    s = json.loads((persona / "settings.json").read_text())
    s["ready_at"] = 10
    (persona / "settings.json").write_text(json.dumps(s))
    rc, out, err = cli("status", "--voice", "mara", "--json")
    assert out["state"] == "in training" and out["ready_at"] == 10
