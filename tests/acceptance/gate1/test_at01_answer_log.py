"""AT01: the answer log only grows, validates every record and keeps corrections."""
import json

from g1helpers import fill_round


def lines(home):
    return (home / "voices" / "v" / "answers.jsonl").read_text().splitlines()


def test_picks_are_appended_and_valid(cli, home, bank):
    assert cli("voice", "new", "v", "--topics", "bread; hiring")[0] == 0
    fill_round(cli, bank)
    order = cli("round", "show", "--voice", "v")[1]["items"]
    for it, pick in zip(order[:3], ("a", "b", "either")):
        rc, out, err = cli("round", "record", "--voice", "v", "--item", it["item"], "--pick", pick)
        assert rc == 0, err
    recs = [json.loads(x) for x in lines(home)]
    assert len(recs) == 3
    for r in recs:
        assert r["schema"] == 1 and r["round"] == 1 and r["corrects"] is None
        assert set(r) == {"schema", "id", "ts", "round", "item", "pick", "note", "corrects"}


def test_bad_records_are_refused_with_the_field_named(cli, home, bank):
    cli("voice", "new", "v")
    fill_round(cli, bank)
    rc, _, err = cli("round", "record", "--voice", "v", "--item", "r1-01", "--pick", "c")
    assert rc != 0 and "pick" in err
    rc, _, err = cli("round", "record", "--voice", "v", "--item", "r9-99", "--pick", "a")
    assert rc != 0 and "item" in err
    assert not (home / "voices" / "v" / "answers.jsonl").exists()


def test_a_changed_answer_is_a_new_record_and_old_lines_never_change(cli, home, bank):
    cli("voice", "new", "v")
    fill_round(cli, bank)
    cli("round", "record", "--voice", "v", "--item", "r1-01", "--pick", "a")
    cli("round", "record", "--voice", "v", "--item", "r1-02", "--pick", "b")
    before = lines(home)
    rc, out, err = cli("round", "record", "--voice", "v", "--item", "r1-01", "--pick", "b")
    assert rc == 0, err
    after = lines(home)
    assert after[:2] == before
    last = json.loads(after[2])
    assert last["corrects"] == json.loads(before[0])["id"] and last["pick"] == "b"
    from abloop.answers import latest, read_all
    assert latest(read_all(home / "voices" / "v" / "answers.jsonl"))[(1, "r1-01")]["pick"] == "b"


def test_a_broken_line_is_named(home):
    from abloop.answers import AnswerError, read_all
    p = home / "answers.jsonl"
    p.write_text('{"schema": 1}\n')
    try:
        read_all(p)
    except AnswerError as e:
        assert "line 1" in str(e)
    else:
        raise AssertionError("a broken line was accepted")
