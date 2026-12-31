"""`xword web`: pack the final puzzles for the play page."""

import argparse
import sys
from pathlib import Path

from xword.web.build import OUT, build, find_puzzles


def _web(args: argparse.Namespace) -> int:
    puzzles = build(args.files or find_puzzles(), args.out)
    if not puzzles:
        print(f"no valid puzzle, {args.out} was not written", file=sys.stderr)
        return 1
    print(f"{args.out}: {', '.join(f'{p.puzzle_id} ({p.news_date})' for p in puzzles)}")
    return 0


def register(subparsers) -> None:
    parser = subparsers.add_parser("web", help="pack puzzles for the play page, web/index.html")
    parser.add_argument(
        "files", nargs="*", type=Path, metavar="FILE",
        help="puzzle files; default outputs/final, or the official sample if that is empty",
    )
    parser.add_argument("--out", type=Path, default=OUT)
    parser.set_defaults(func=_web)
