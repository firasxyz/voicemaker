"""Command line: `abloop <command> [options]`. Results go to stdout as JSON, so the
plugin's skills can read them; errors go to stderr with a non-zero exit."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from . import __version__


def _out(data) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def _read(path: str) -> str:
    return sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="abloop", description="The engine behind the voice plugin.")
    p.add_argument("--version", action="store_true", help="print the version and exit")
    sub = p.add_subparsers(dest="command", metavar="<command>")

    v = sub.add_parser("voice", help="create or list voices")
    vs = v.add_subparsers(dest="action", metavar="<action>")
    vn = vs.add_parser("new", help="create a voice")
    vn.add_argument("name")
    vn.add_argument("--topics", default="", help="what the user writes about, separated by ';'")
    vs.add_parser("list", help="list voices")

    r = sub.add_parser("round", help="run a survey round")
    rs = r.add_subparsers(dest="action", metavar="<action>")
    rn = rs.add_parser("new", help="plan the next round; prints the slots to write")
    rn.add_argument("--seed", type=int)
    ra = rs.add_parser("add", help="add Claude's two drafts for one item (checked)")
    ra.add_argument("--item", required=True)
    ra.add_argument("--a-file", required=True, help="file with draft A, or - for a JSON object {a, b} on stdin")
    ra.add_argument("--b-file", help="file with draft B")
    rs.add_parser("slots", help="items that still need drafts")
    rs.add_parser("show", help="the neutral text to show the user, in order")
    rr = rs.add_parser("record", help="record the user's pick for one item")
    rr.add_argument("--item", required=True)
    rr.add_argument("--pick", required=True)
    rr.add_argument("--note", default="")
    rd = rs.add_parser("drop", help="take an item (and its repeats) out of the open round")
    rd.add_argument("--item", required=True)
    rs.add_parser("close", help="close the round and update the voice pack")
    for x in (rn, ra, rr, rd) + tuple(rs.choices[k] for k in ("slots", "show", "close")):
        x.add_argument("--voice")
        if x is not rn:
            x.add_argument("--round", type=int, help="round number (default: the latest)")

    c = sub.add_parser("corpus", help="build the corpus of writing the user likes")
    cs = c.add_subparsers(dest="action", metavar="<action>")
    ca = cs.add_parser("add", help="add links, a Substack, a list file (--list) or a folder")
    ca.add_argument("sources", nargs="*")
    ca.add_argument("--list", help="a text file with one link or path per line")
    ca.add_argument("--limit", type=int, default=20, help="most posts to take from one publication")
    cl = cs.add_parser("list", help="list the corpus")
    cr = cs.add_parser("remove", help="remove one text by id")
    cr.add_argument("id")
    for x in (ca, cl, cr):
        x.add_argument("--voice")

    sub.add_parser("demo", help="run the whole flow on the made-up persona, offline")
    stp = sub.add_parser("stats", help="measure writing: sentence length, punctuation, person, hedges")
    stp.add_argument("paths", nargs="+", help="files or folders (.md, .txt)")
    pr = sub.add_parser("profile", help="ready-made voices built from famous writers' work")
    prs = pr.add_subparsers(dest="action", metavar="<action>")
    prs.required = True
    prs.add_parser("list", help="list the profiles")
    pu = prs.add_parser("use", help="make a voice from a profile, ready to write in")
    pu.add_argument("id")
    pu.add_argument("--as", dest="as_name", help="name for the new voice (default: the profile's id)")
    li = sub.add_parser("lint", help="check a draft against the voice's rules")
    li.add_argument("file")
    li.add_argument("--voice")
    le = sub.add_parser("learn", help="rebuild the voice pack from the answer log")
    le.add_argument("--voice")
    stt = sub.add_parser("status", help="where the voice stands")
    stt.add_argument("--voice")
    stt.add_argument("--json", action="store_true")
    return p


def _voice(args):
    from .voice import resolve
    return resolve(getattr(args, "voice", None))


def _round_no(args, voice) -> int:
    from .rounds import current
    from .voice import VoiceError
    n = args.round or current(voice)
    if n is None:
        raise VoiceError("round: no round yet; run `abloop round new`")
    return n


def run(args) -> int:
    from . import rounds
    from .answers import now_iso
    from .learn import write_pack
    from .status import status, text
    from .voice import VoiceError, create, list_voices

    if args.command == "voice":
        if args.action == "new":
            topics = [t.strip() for t in args.topics.split(";") if t.strip()]
            path = create(args.name, topics, now_iso()[:10])
            _out({"voice": args.name, "path": str(path)})
        elif args.action == "list":
            _out({"voices": list_voices()})
        else:
            raise SystemExit("usage: abloop voice new|list")
        return 0
    if args.command == "round":
        voice = _voice(args)
        if args.action == "new":
            _out(rounds.new(voice, args.seed))
        elif args.action == "add":
            if args.a_file == "-":
                try:
                    pair = json.loads(sys.stdin.read())
                    a, b = pair["a"], pair["b"]
                except (ValueError, KeyError, TypeError):
                    raise VoiceError('round add: stdin must be a JSON object {"a": "...", "b": "..."}')
            else:
                if not args.b_file:
                    raise SystemExit("--b-file is needed with --a-file")
                a, b = _read(args.a_file), _read(args.b_file)
            _out(rounds.add(voice, _round_no(args, voice), args.item, a, b))
        elif args.action == "slots":
            _out({"slots": rounds.slots(rounds.load(voice, _round_no(args, voice)))})
        elif args.action == "show":
            _out(rounds.show(voice, _round_no(args, voice)))
        elif args.action == "drop":
            _out(rounds.drop(voice, _round_no(args, voice), args.item))
        elif args.action == "record":
            _out(rounds.record(voice, _round_no(args, voice), args.item, args.pick, args.note))
        elif args.action == "close":
            n = _round_no(args, voice)
            rounds.close(voice, n)
            out = status(voice)
            out["closed_round"] = n
            _out(out)
        else:
            raise SystemExit("usage: abloop round new|add|slots|show|record|drop|close")
        return 0
    if args.command == "corpus":
        from . import corpus
        voice = _voice(args)
        if args.action == "add":
            sources = list(args.sources)
            if args.list:
                sources += [ln.strip() for ln in Path(args.list).read_text(encoding="utf-8").splitlines()
                            if ln.strip() and not ln.startswith("#")]
            if not sources:
                raise SystemExit("give at least one link, folder or file")
            rep = corpus.add_sources(voice, sources, limit=args.limit)
            _out(rep)
            for x in rep["refused"]:
                print("refused: %s: %s" % (x["source"], x["reason"]), file=sys.stderr)
            if rep["refused"] and not rep["added"] and not rep["partial"]:
                return 1
        elif args.action == "list":
            _out({"sources": corpus.list_sources(voice)})
        elif args.action == "remove":
            if not corpus.remove(voice, args.id):
                from .voice import VoiceError
                raise VoiceError("corpus: no text with id %s" % args.id)
            _out({"removed": args.id})
        else:
            raise SystemExit("usage: abloop corpus add|list|remove")
        return 0
    if args.command == "stats":
        from .stats import stats
        _out(stats([Path(p) for p in args.paths]))
        return 0
    if args.command == "profile":
        from . import profiles
        if args.action == "list":
            _out({"profiles": profiles.list_profiles()})
        else:
            _out(profiles.use(args.id, args.as_name))
        return 0
    if args.command == "lint":
        from .lint import lint_file
        out = lint_file(_voice(args), Path(args.file))
        _out(out)
        return 0 if out["ok"] else 1
    if args.command == "demo":
        from .demo import run as demo
        return demo()
    if args.command == "learn":
        voice = _voice(args)
        write_pack(voice)
        _out(status(voice))
        return 0
    if args.command == "status":
        st = status(_voice(args))
        if args.json:
            _out(st)
        else:
            print(text(st))
        return 0
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.version:
        print(__version__)
        return 0
    if not args.command:
        parser.print_help()
        return 0
    from .answers import AnswerError
    from .corpus import CorpusError
    from .rounds import PairRejected
    from .voice import VoiceError
    try:
        return run(args)
    except PairRejected as e:
        _out({"ok": False, "problems": e.problems})
        print("pair rejected: " + "; ".join(e.problems), file=sys.stderr)
        return 1
    except (AnswerError, VoiceError, CorpusError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    except OSError as e:  # a file or folder that is missing or cannot be read
        print("error: %s: %s" % (e.filename or "file", e.strerror or e), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
