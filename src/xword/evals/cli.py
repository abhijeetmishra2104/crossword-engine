"""`xword eval` and `xword pack`."""

import argparse
import sys
from pathlib import Path

from xword import budget
from xword.budget import BudgetExceeded
from xword.config import get_settings
from xword.evals.ab import EvalRow, evaluate
from xword.evals.pack import pack, refresh_readme
from xword.evals.proof import conclusion, prove
from xword.evals.report import build_report, write_report
from xword.llm import LLMError
from xword.news.fetch import FetchError
from xword.personas import PERSONAS

OUT_DIR = Path("outputs")
ONE_PAGE = Path("docs/one_page.md")
SUBMISSION = Path("submission")
README = Path("README.md")
BEFORE, AFTER = 0, 5
CURVE_SEED = 1
CURVE_MIN_USD = 10.0


def _line(row: EvalRow) -> str:
    solved = "  ".join(f"{persona} {row.solved[persona]}" for persona in PERSONAS)
    return f"{row.puzzle_id}  {solved}  | {row.band_distance} off target, Brier {row.brier}"


def _eval(args: argparse.Namespace) -> int:
    dates, seeds = get_settings().valid_dates, range(1, args.seeds + 1)

    def show(row: EvalRow) -> None:
        print(_line(row), flush=True)

    try:
        rows = evaluate((BEFORE, AFTER), dates, seeds, out_dir=OUT_DIR, report=show)
        report = build_report(rows, before=BEFORE, after=AFTER)
        write_report(report, OUT_DIR)
        if args.curve:
            if (left := budget.remaining()) <= CURVE_MIN_USD:
                print(f"learning curve skipped: ${left:.2f} left, more than "
                      f"${CURVE_MIN_USD:.2f} needed")
            else:
                rows += evaluate(range(BEFORE + 1, AFTER), dates, [CURVE_SEED], out_dir=OUT_DIR,
                                 report=show)
                report = build_report(rows, before=BEFORE, after=AFTER, curve_seed=CURVE_SEED)
                write_report(report, OUT_DIR)
    except (BudgetExceeded, LLMError, FetchError, ValueError) as error:
        print(f"eval: {error}", file=sys.stderr)
        return 1
    print(f"\n{report.result}")
    return 0


def _prove(args: argparse.Namespace) -> int:
    try:
        proof = prove(OUT_DIR, report=lambda line: print(line, flush=True))
    except (BudgetExceeded, LLMError, ValueError) as error:
        print(f"prove: {error}", file=sys.stderr)
        return 1
    print(f"\n{conclusion(proof)}")
    return 0


def _pack(args: argparse.Namespace) -> int:
    try:
        written = pack(OUT_DIR, ONE_PAGE, SUBMISSION)
        refresh_readme(README, OUT_DIR)
    except ValueError as error:
        print(f"pack: {error}", file=sys.stderr)
        return 1
    print("\n".join(map(str, [*written, README])))
    return 0


def _seeds(text: str) -> int:
    number = int(text)
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


def register(subparsers) -> None:
    parser = subparsers.add_parser("eval", help="untrained against trained creator, unseen days")
    parser.add_argument("--seeds", type=_seeds, default=3, help="puzzles per day and version")
    parser.add_argument("--curve", action="store_true",
                        help=f"also versions 1 to 4, if more than ${CURVE_MIN_USD:.0f} remains")
    parser.set_defaults(func=_eval)

    proving = subparsers.add_parser("prove", help="the thirty-day test in specs/11-proof.md")
    proving.set_defaults(func=_prove)

    packing = subparsers.add_parser("pack", help="build submission/ and the README results")
    packing.set_defaults(func=_pack)
