"""Command line: `abloop <command> [options]`. Each command lives in its own module."""
from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from . import __version__


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="abloop", description="The engine behind the voice plugin.")
    p.add_argument("--version", action="store_true", help="print the version and exit")
    p.add_subparsers(dest="command", metavar="<command>")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.version:
        print(__version__)
        return 0
    if not args.command:
        parser.print_help()
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
