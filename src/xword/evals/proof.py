"""The thirty-day test: is the trained creator closer to the target than the untrained one?

The rules are in `specs/11-proof.md` and were fixed before any of these days was downloaded.
"""

import hashlib
import random
from collections.abc import Callable, Sequence
from datetime import date, timedelta
from pathlib import Path
from statistics import mean

from pydantic import BaseModel

from xword.evals.ab import EvalRow, evaluate
from xword.evals.metrics import DIGITS, Metrics, summarise
from xword.loop.tools import Tools, live_tools
from xword.loop.train import state_path
from xword.news.cli import thin_topics
from xword.news.fetch import FetchError, write_text
from xword.personas import PERSONAS

BEFORE, AFTER, SEED = 0, 5, 1
FIRST_DAY, DAYS = date(2026, 11, 21), 30
PROOF_DAYS = tuple((FIRST_DAY + timedelta(days=n)).isoformat() for n in range(DAYS))
CREATORS = {
    BEFORE: "173680c6bcb6892efa3e457d7ca6afc673599e962e146b453aba79a02bc57a51",
    AFTER: "92109a843c05781be0a4b15c7a4e81f10bd2e19e93bc3a0dd93a5608bf9a3e6c",
}
INTERVAL = 0.95
RESAMPLES = 10_000
SIGN_FLIPS = 100_000


class Proof(BaseModel):
    days: list[str]
    left_out: dict[str, str]         # day -> why
    before: Metrics
    after: Metrics
    difference: float                # words off target, after minus before; below zero is better
    low: float
    high: float
    sign_flip_p: float
    better: int                      # days on which the trained creator was closer
    equal: int
    worse: int
    proven: bool
    rows: list[EvalRow]


def check_creators(out_dir: Path, expected: dict[int, str]) -> None:
    for version, known in expected.items():
        path = state_path(out_dir, version)
        found = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "no file"
        if found != known:
            raise ValueError(f"{path} is not the submitted creator; the test must not run")


def interval(gaps: Sequence[float]) -> tuple[float, float]:
    """Bootstrap over days: each gap is one day."""
    rng = random.Random(0)
    means = sorted(mean(rng.choices(gaps, k=len(gaps))) for _ in range(RESAMPLES))
    tail = (1 - INTERVAL) / 2
    return means[int(tail * RESAMPLES)], means[int((1 - tail) * RESAMPLES) - 1]


def sign_flip_p(gaps: Sequence[float]) -> float:
    """How often a mean this far from zero turns up when each day's sign is a coin toss."""
    rng = random.Random(0)
    seen, sizes = abs(sum(gaps)), [abs(gap) for gap in gaps]
    hits = 0
    for _ in range(SIGN_FLIPS):
        bits = rng.getrandbits(len(sizes))
        total = sum(size if bits >> i & 1 else -size for i, size in enumerate(sizes))
        hits += abs(total) >= seen
    return (hits + 1) / (SIGN_FLIPS + 1)


def build_proof(rows: Sequence[EvalRow], left_out: dict[str, str]) -> Proof:
    distance = {(row.version, row.news_date): row.band_distance for row in rows}
    days = sorted({row.news_date for row in rows})
    gaps = [distance[AFTER, day] - distance[BEFORE, day] for day in days]
    low, high = interval(gaps)
    return Proof(
        days=days, left_out=left_out, before=summarise(rows, BEFORE), after=summarise(rows, AFTER),
        difference=round(mean(gaps), DIGITS), low=round(low, DIGITS), high=round(high, DIGITS),
        sign_flip_p=round(sign_flip_p(gaps), 5), better=sum(gap < 0 for gap in gaps),
        equal=sum(gap == 0 for gap in gaps), worse=sum(gap > 0 for gap in gaps),
        proven=high < 0, rows=list(rows),
    )


def conclusion(proof: Proof) -> str:
    numbers = (
        f"Over {len(proof.days)} news days the trained creator was {proof.after.band_distance} words "
        f"off target per puzzle against {proof.before.band_distance} for the untrained one: a "
        f"difference of {proof.difference}, with a 95% interval from {proof.low} to {proof.high}."
    )
    if proof.proven:
        return f"{numbers} The whole interval is below zero, so the improvement is proven by the rule " \
               "set in advance."
    if proof.low > 0:
        return f"{numbers} The whole interval is above zero: training made the puzzles worse."
    return f"{numbers} The interval includes zero, so this test does not prove an improvement."


def render(proof: Proof) -> str:
    before, after = proof.before, proof.after
    lines = [
        "# The thirty-day test", "",
        "Written by `xword prove`. The rules are in `specs/11-proof.md` and were committed before any "
        "of these days was downloaded. The creators are the submitted files, unchanged.", "",
        conclusion(proof), "",
        "| Measure | Untrained (v0) | Trained (v5) | Better is |", "|---|---|---|---|",
        f"| Words off target per puzzle | {before.band_distance} | {after.band_distance} | lower |",
        f"| Games on 5 or 6 | {before.band_share:.1%} | {after.band_share:.1%} | higher |",
        f"| Prediction error (Brier) | {before.brier} | {after.brier} | lower |",
        *(f"| Mean words solved, {person.replace('_', ' ')} | {before.mean_solved[person]} | "
          f"{after.mean_solved[person]} | 5 to 6 |" for person in PERSONAS), "",
        f"The trained creator was closer on {proof.better} days, level on {proof.equal} and further off "
        f"on {proof.worse}. Sign-flip test: p = {proof.sign_flip_p}.", "",
        "## Every day", "",
        "Words solved by the sports, entertainment and current affairs fans, then words off target.", "",
        "| Day | Untrained | Off | Trained | Off |", "|---|---|---|---|---|",
    ]
    found = {(row.version, row.news_date): row for row in proof.rows}
    for day in proof.days:
        cells = []
        for version in (BEFORE, AFTER):
            row = found[version, day]
            cells += [", ".join(str(row.solved[person]) for person in PERSONAS), str(row.band_distance)]
        lines.append(f"| {day} | {' | '.join(cells)} |")
    lines += ["", "## Days left out", ""]
    lines += [f"- {day}: {why}" for day, why in proof.left_out.items()] or ["None."]
    return "\n".join(lines) + "\n"


def prove(
    out_dir: str | Path = "outputs", *, days: Sequence[str] = PROOF_DAYS,
    creators: dict[int, str] = CREATORS, tools: Tools | None = None,
    report: Callable[[str], None] = lambda line: None,
) -> Proof:
    """Run the test and write `proof.json` and `proof.md`. The news comes first, so that which days
    count is settled before any puzzle is played."""
    out_dir = Path(out_dir)
    check_creators(out_dir, creators)
    tools = tools or live_tools()
    left_out: dict[str, str] = {}
    for day in days:
        try:
            if thin := thin_topics(tools.load_day(day)):
                left_out[day] = f"too few articles on {', '.join(thin)}"
        except FetchError as error:
            left_out[day] = f"news not available ({error})"
        report(f"{day}  {left_out.get(day, 'ready')}")
    rows = evaluate(
        (BEFORE, AFTER), [day for day in days if day not in left_out], [SEED], out_dir=out_dir,
        folder="proof", tools=tools,
        report=lambda row: report(f"{row.puzzle_id}  {list(row.solved.values())}  "
                                  f"{row.band_distance} off target"),
    )
    proof = build_proof(rows, left_out)
    write_text(out_dir / "proof.json", proof.model_dump_json(indent=2) + "\n")
    write_text(out_dir / "proof.md", render(proof))
    return proof
