"""`xword train`, `xword final` and `xword demo`."""

import argparse
import sys
from pathlib import Path

from xword.brain import load_state
from xword.budget import BudgetExceeded
from xword.config import get_settings
from xword.llm import LLMError
from xword.loop.demo import show_demo
from xword.loop.final import FINAL_PUZZLES, check_dates, default_dates, final
from xword.loop.log import LogEntry
from xword.loop.tools import live_tools
from xword.loop.train import clear, run_training, state_path
from xword.news.fetch import FetchError
from xword.personas import PERSONAS
from xword.types import Play

OUT_DIR = Path("outputs")
TRAINED_VERSION = 5
EXPECTED = (BudgetExceeded, LLMError, FetchError, ValueError)


def _line(entry: LogEntry) -> str:
    solved = "  ".join(f"{persona} {entry.solved[persona]}" for persona in PERSONAS)
    return (f"round {entry.round}  {entry.news_date}  {solved}  | "
            f"{entry.band_distance} off target, {entry.plan_mode} plan, "
            f"{len(entry.changes.playbook)} playbook changes")


def _train(args: argparse.Namespace) -> int:
    dates = args.dates or get_settings().train_dates
    try:
        tools = live_tools()
        if args.fresh:
            clear(OUT_DIR)
        state = run_training(dates, OUT_DIR, tools,
                             report=lambda entry: print(_line(entry), flush=True))
    except EXPECTED as error:
        print(f"train: {error}\nRounds already finished are kept; run the command again to go on.",
              file=sys.stderr)
        return 1
    print(f"creator version {state.version} is in {state_path(OUT_DIR, state.version)}")
    return 0


def _final(args: argparse.Namespace) -> int:
    dates = args.dates or default_dates()
    trained = state_path(OUT_DIR, TRAINED_VERSION)
    try:
        check_dates(dates)
        if not trained.is_file():
            raise ValueError(f"{trained} is missing; run `xword train` first")
        puzzles = final(load_state(trained), dates, OUT_DIR)
    except EXPECTED as error:
        print(f"final: {error}", file=sys.stderr)
        return 1
    for puzzle in puzzles:
        print(f"{puzzle.puzzle_id}  {puzzle.news_date}  {_solved(puzzle.plays)}")
    return 0


def _solved(plays: list[Play]) -> str:
    return "  ".join(f"{play.persona} {play.words_solved}" for play in plays)


def register(subparsers) -> None:
    train = subparsers.add_parser("train", help="run the 5 rounds of the self-improvement loop")
    train.add_argument("--dates", nargs="+", metavar="D", help="by default XWORD_TRAIN_DATES")
    train.add_argument("--fresh", action="store_true",
                       help="delete the rounds, states and log of the last run first")
    train.set_defaults(func=_train)

    final_parser = subparsers.add_parser("final", help="3 puzzles from the trained, frozen creator")
    final_parser.add_argument("--dates", nargs=FINAL_PUZZLES, metavar="D",
                              help="by default the 3 complete days before today")
    final_parser.set_defaults(func=_final)

    demo = subparsers.add_parser("demo", help="the whole loop offline, on made-up news")
    demo.set_defaults(func=lambda args: show_demo())
