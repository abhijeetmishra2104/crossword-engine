"""Play saved creator versions on the same days, with the same seeds, against the same player.

States are only read. Nothing learned here ever reaches the creator.
"""

from collections.abc import Callable, Sequence
from pathlib import Path

from pydantic import BaseModel

from xword.brain import CreatorState, load_state, predict
from xword.brain.sim import band_distance
from xword.loop.files import save_round
from xword.loop.round import RoundResult, play_round
from xword.loop.tools import Tools, live_tools
from xword.loop.train import state_path
from xword.types import PersonaId


class EvalRow(BaseModel):
    """One puzzle: who made it, on which day, and how the three personas did."""

    puzzle_id: str
    version: int
    news_date: str
    seed: int
    plan_mode: str
    solved: dict[PersonaId, int]
    gave_up: dict[PersonaId, bool]
    predicted_solved: dict[PersonaId, float]
    band_distance: int               # words away from 5 or 6, summed over the personas
    brier: float                     # of the 24 chances the creator gave before play
    open_clue_problems: int
    player_fingerprint: str


def puzzle_brier(result: RoundResult) -> float:
    """Mean squared error of the creator's own chances, one per persona and word."""
    answers = {word.id: word.answer for word in result.puzzle.words}
    errors = []
    for play in result.puzzle.plays:
        solved = {a.word for a in play.attempts if a.guess == answers[a.word]}
        errors += [
            (predict(result.before, play.persona, meta) - (meta.word_id in solved)) ** 2
            for meta in result.plan.metas
        ]
    return sum(errors) / len(errors)


def make_row(result: RoundResult, version: int, seed: int) -> EvalRow:
    plays = result.puzzle.plays
    return EvalRow(
        puzzle_id=result.puzzle.puzzle_id, version=version, news_date=result.puzzle.news_date,
        seed=seed, plan_mode=result.plan.mode,
        solved={play.persona: play.words_solved for play in plays},
        gave_up={play.persona: play.gave_up for play in plays},
        predicted_solved={p: round(n, 1) for p, n in result.plan.expected_solved.items()},
        band_distance=sum(band_distance(play.words_solved) for play in plays),
        brier=round(puzzle_brier(result), 3), open_clue_problems=len(result.problems),
        player_fingerprint=result.player_fingerprint,
    )


def load_versions(versions: Sequence[int], out_dir: Path) -> dict[int, CreatorState]:
    states = {}
    for version in versions:
        path = state_path(out_dir, version)
        if not path.is_file():
            raise ValueError(f"{path} is missing; run `xword train` first")
        states[version] = load_state(path)
    return states


def evaluate(
    versions: Sequence[int], dates: Sequence[str], seeds: Sequence[int], *,
    out_dir: str | Path = "outputs", folder: str = "eval", tools: Tools | None = None,
    report: Callable[[EvalRow], None] = lambda row: None,
) -> list[EvalRow]:
    """One puzzle per version, day and seed. The puzzles go to `<out_dir>/<folder>/`."""
    out_dir = Path(out_dir)
    states = load_versions(versions, out_dir)
    tools = tools or live_tools()
    rows: list[EvalRow] = []
    for date in dates:
        for seed in seeds:
            for version, state in states.items():
                result = play_round(
                    state, date, f"eval-v{version}-{date}-s{seed}", learn=False,
                    round_no=max(1, version), seed=seed, tools=tools,
                )
                row = make_row(result, version, seed)
                if rows and row.player_fingerprint != rows[0].player_fingerprint:
                    raise RuntimeError("the player changed during the evaluation")
                save_round(result, out_dir / folder)
                rows.append(row)
                report(row)
    return rows
