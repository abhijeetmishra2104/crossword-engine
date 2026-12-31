"""The self-improvement run: one round per day, each made by the creator the last one produced."""

from collections.abc import Callable
from pathlib import Path

from xword.brain import CreatorState, initial_state, load_state, save_state
from xword.loop.files import save_round
from xword.loop.log import LogEntry, make_entry, read_log, write_log
from xword.loop.round import play_round
from xword.loop.tools import Tools, live_tools


def state_path(out_dir: Path, version: int) -> Path:
    return out_dir / "state" / f"creator_v{version}.json"


def clear(out_dir: Path) -> None:
    """Delete what a training run writes, and nothing else."""
    for pattern in ("rounds/round-*.json", "state/creator_v*.json", "improvement_log.json",
                    "improvement_log.md"):
        for path in out_dir.glob(pattern):
            path.unlink()


def _finished(out_dir: Path, dates: list[str], log: list[LogEntry]) -> int:
    """How many rounds from the first on are complete. The state file is written last, so a round
    without one is played again. Refuses to mix two runs over different days."""
    done = 0
    for number, (date, entry) in enumerate(zip(dates, log, strict=False), start=1):
        if entry.news_date != date:
            raise ValueError(f"round {number} was already played on {entry.news_date}, not {date}; "
                             "use --fresh to start again")
        puzzle = out_dir / "rounds" / f"round-{number}.json"
        if not (state_path(out_dir, number).is_file() and puzzle.is_file()):
            break
        done = number
    return done


def run_training(
    dates: list[str], out_dir: str | Path, tools: Tools, *,
    report: Callable[[LogEntry], None] = lambda entry: None,
) -> CreatorState:
    """`train` with the outside world passed in. `report` is called after each new round."""
    out_dir = Path(out_dir)
    log_path = out_dir / "improvement_log.json"
    log = read_log(log_path)
    done = _finished(out_dir, dates, log)
    if done == len(dates) and dates:
        return load_state(state_path(out_dir, done))
    log = log[:done]
    if done:
        state = load_state(state_path(out_dir, done))
    else:
        state = initial_state()
        save_state(state, state_path(out_dir, 0))

    for number, date in enumerate(dates[done:], start=done + 1):
        result = play_round(state, date, f"round-{number}", learn=True, round_no=number,
                            seed=number, tools=tools)
        if log and result.player_fingerprint != log[0].player_fingerprint:
            raise RuntimeError(f"the player changed between round 1 and round {number}: "
                               "the rounds cannot be compared")
        state = result.state
        log.append(make_entry(result, number))
        save_round(result, out_dir / "rounds")
        write_log(log, log_path)
        save_state(state, state_path(out_dir, number))
        report(log[-1])
    return state


def train(dates: list[str], out_dir: str | Path) -> CreatorState:
    """Run every round not yet done and return the creator after the last one."""
    return run_training(dates, out_dir, live_tools())
