"""The numbers: how often the target is hit, how far off it is, and how sure we can be."""

import random
from collections.abc import Sequence
from statistics import mean

from pydantic import BaseModel

from xword.brain.sim import band_distance
from xword.evals.ab import EvalRow
from xword.personas import PERSONAS
from xword.types import PersonaId

RESAMPLES = 1000
INTERVAL = 0.90
DIGITS = 3


class Metrics(BaseModel):
    version: int
    puzzles: int
    games: int
    band_share: float                # share of persona games that landed on 5 or 6
    band_distance: float             # words off target, summed over personas, mean per puzzle
    brier: float
    mean_solved: dict[PersonaId, float]
    persona_band_share: dict[PersonaId, float]


class Difference(BaseModel):
    """Band distance of `after` minus `before`. Below zero means the trained creator is closer."""

    before: int
    after: int
    pairs: int
    difference: float
    low: float
    high: float
    resamples: int
    includes_zero: bool


def summarise(rows: Sequence[EvalRow], version: int) -> Metrics:
    own = [row for row in rows if row.version == version]
    if not own:
        raise ValueError(f"no puzzles by creator version {version}")
    games = [solved for row in own for solved in row.solved.values()]
    return Metrics(
        version=version, puzzles=len(own), games=len(games),
        band_share=round(mean(band_distance(n) == 0 for n in games), DIGITS),
        band_distance=round(mean(row.band_distance for row in own), DIGITS),
        brier=round(mean(row.brier for row in own), DIGITS),
        mean_solved={p: round(mean(row.solved[p] for row in own), DIGITS) for p in PERSONAS},
        persona_band_share={
            p: round(mean(band_distance(row.solved[p]) == 0 for row in own), DIGITS)
            for p in PERSONAS
        },
    )


def bootstrap(
    rows: Sequence[EvalRow], before: int, after: int, *, resamples: int = RESAMPLES, seed: int = 0
) -> Difference:
    """Resample matched puzzles (same day, same seed), so easy and hard days cancel out."""
    distance = {(row.version, row.news_date, row.seed): row.band_distance for row in rows}
    gaps = [
        distance[after, date, s] - d
        for (version, date, s), d in sorted(distance.items())
        if version == before and (after, date, s) in distance
    ]
    if not gaps:
        raise ValueError(f"versions {before} and {after} share no day and seed")
    rng = random.Random(seed)
    means = sorted(mean(rng.choices(gaps, k=len(gaps))) for _ in range(resamples))
    tail = (1 - INTERVAL) / 2
    low = means[int(tail * resamples)]
    high = means[min(resamples - 1, int((1 - tail) * resamples))]
    return Difference(
        before=before, after=after, pairs=len(gaps), difference=round(mean(gaps), DIGITS),
        low=round(low, DIGITS), high=round(high, DIGITS), resamples=resamples,
        includes_zero=low <= 0 <= high,
    )
