"""The final puzzles: the trained creator, frozen, on days it has never seen."""

from datetime import date as Date
from datetime import datetime, timedelta
from pathlib import Path

from xword.brain import CreatorState
from xword.config import TIMEZONE, get_settings
from xword.loop.files import save_round
from xword.loop.round import play_round
from xword.loop.tools import Tools, live_tools
from xword.types import Puzzle

FINAL_PUZZLES = 3
SEED_BASE = 100


def _today() -> Date:
    return datetime.now(TIMEZONE).date()


def default_dates() -> list[str]:
    """The three complete days before today, in India."""
    return [
        (_today() - timedelta(days=back)).isoformat() for back in range(FINAL_PUZZLES, 0, -1)
    ]


def check_dates(dates: list[str]) -> None:
    settings = get_settings()
    if len(set(dates)) != len(dates):
        raise ValueError("the final days must all be different")
    if seen := sorted({*dates} & {*settings.train_dates, *settings.valid_dates}):
        raise ValueError(f"{', '.join(seen)} was used for training or validation; "
                         "the final puzzles need unseen days")


def run_final(
    state: CreatorState, dates: list[str], out_dir: str | Path, tools: Tools
) -> list[Puzzle]:
    """`final` with the outside world passed in."""
    check_dates(dates)
    puzzles = []
    for number, date in enumerate(dates, start=1):
        result = play_round(state, date, f"final-{number}", learn=False, round_no=number,
                            seed=SEED_BASE + number, tools=tools)
        save_round(result, Path(out_dir) / "final")
        puzzles.append(result.puzzle)
    return puzzles


def final(state: CreatorState, dates: list[str], out_dir: str | Path) -> list[Puzzle]:
    """Make and play one puzzle per day. The state is only read: no update, no reflection."""
    return run_final(state, dates, out_dir, live_tools())
