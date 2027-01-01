"""`outputs/eval.json` and `outputs/eval.md`: the same numbers for code and for people."""

from collections.abc import Sequence
from pathlib import Path

from pydantic import BaseModel

from xword.evals.ab import EvalRow
from xword.evals.metrics import Difference, Metrics, bootstrap, summarise
from xword.news.fetch import write_text
from xword.personas import PERSONAS

NAMES = {persona: persona.replace("_", " ") for persona in PERSONAS}


class EvalReport(BaseModel):
    dates: list[str]
    seeds: list[int]
    before: Metrics
    after: Metrics
    difference: Difference
    curve_seed: int | None           # the one seed on which every version was played, if any
    curve: list[Metrics]
    result: str                      # the outcome in plain words
    rows: list[EvalRow]


def _direction(change: float) -> str:
    return "closer to" if change < 0 else "further from" if change > 0 else "no closer to"


def describe(before: Metrics, after: Metrics, diff: Difference) -> str:
    """Say what happened, whichever way it went."""
    if diff.includes_zero:
        verdict = (
            "The interval includes zero, so this evaluation does not prove that training moved the "
            "puzzles towards or away from the target."
        )
    elif diff.difference < 0:
        verdict = "The interval lies below zero, so the improvement is unlikely to be luck."
    else:
        verdict = "The interval lies above zero: training made the puzzles worse."
    return (
        f"The trained creator (version {after.version}) was {_direction(diff.difference)} the "
        f"target than the untrained one (version {before.version}): "
        f"{after.band_distance} words off per puzzle against {before.band_distance}, a "
        f"difference of {diff.difference} with a 90% interval from {diff.low} to {diff.high}. "
        f"{verdict} It put {after.band_share:.1%} of games on 5 or 6, against "
        f"{before.band_share:.1%}. The error of its own predictions (Brier score, lower is better, "
        f"0.25 is a coin flip) was {after.brier} against {before.brier}."
    )


def build_report(
    rows: Sequence[EvalRow], *, before: int, after: int, curve_seed: int | None = None
) -> EvalReport:
    """`rows` may hold more versions than the two compared; those go to the learning curve."""
    main = [row for row in rows if row.version in (before, after)]
    versions = sorted({row.version for row in rows})
    first, last = summarise(main, before), summarise(main, after)
    diff = bootstrap(main, before, after)
    on_seed = [row for row in rows if row.seed == curve_seed]
    return EvalReport(
        dates=sorted({row.news_date for row in main}), seeds=sorted({row.seed for row in main}),
        before=first, after=last, difference=diff, curve_seed=curve_seed,
        curve=[] if curve_seed is None else [summarise(on_seed, v) for v in versions],
        result=describe(first, last, diff), rows=list(rows),
    )


def _table(head: Sequence[str], body: Sequence[Sequence[object]]) -> str:
    lines = [f"| {' | '.join(head)} |", "|" + "---|" * len(head)]
    return "\n".join(lines + [f"| {' | '.join(map(str, row))} |" for row in body])


def _share(value: float) -> str:
    return f"{value} ({value:.1%})"


def results_table(report: EvalReport) -> str:
    """The headline table, also copied into the README."""
    old, new = report.before, report.after
    return _table(
        ["Measure", f"untrained (v{old.version})", f"trained (v{new.version})", "Better is"],
        [
            ["Puzzles", old.puzzles, new.puzzles, ""],
            ["Persona games", old.games, new.games, ""],
            ["Games on 5 or 6", _share(old.band_share), _share(new.band_share), "higher"],
            ["Words off target per puzzle", old.band_distance, new.band_distance, "lower"],
            ["Prediction error (Brier)", old.brier, new.brier, "lower"],
        ],
    )


def _persona_table(report: EvalReport) -> str:
    body = []
    for persona, name in NAMES.items():
        for metrics in (report.before, report.after):
            body.append([name, f"v{metrics.version}", metrics.mean_solved[persona],
                         _share(metrics.persona_band_share[persona])])
    return _table(["Persona", "Creator", "Mean words solved", "Games on 5 or 6"], body)


def _curve_table(curve: Sequence[Metrics]) -> str:
    return _table(
        ["Creator", "Puzzles", "Games", "Games on 5 or 6", "Words off target", "Brier",
         *(f"{name}: mean solved, on 5 or 6" for name in NAMES.values())],
        [[f"v{m.version}", m.puzzles, m.games, _share(m.band_share), m.band_distance, m.brier,
          *(f"{m.mean_solved[p]}, {m.persona_band_share[p]}" for p in PERSONAS)] for m in curve],
    )


def _row_table(rows: Sequence[EvalRow]) -> str:
    return _table(
        ["Puzzle", "Creator", "Day", "Seed", "Plan", *NAMES.values(), "Words off target", "Brier",
         "Open clue problems"],
        [[
            row.puzzle_id, f"v{row.version}", row.news_date, row.seed, row.plan_mode,
            *(f"{row.solved[p]} ({row.predicted_solved[p]}){' gave up' * row.gave_up[p]}"
              for p in PERSONAS),
            row.band_distance, row.brier, row.open_clue_problems,
        ] for row in rows],
    )


def render(report: EvalReport) -> str:
    diff = report.difference
    parts = [
        "# Before and after, on days never trained on",
        f"Written by `xword eval`. The untrained and the trained creator each made a puzzle for "
        f"the same days ({', '.join(report.dates)}) with the same seeds "
        f"({', '.join(map(str, report.seeds))}), and the same frozen player played them all. "
        "Nothing here is fed back to the creator.",
        "## Result", report.result,
        "## The two creators", results_table(report),
        f"Difference in words off target, v{diff.after} minus v{diff.before}: "
        f"**{diff.difference}**, 90% interval **{diff.low} to {diff.high}** "
        f"({diff.resamples} seeded resamples of {diff.pairs} pairs matched by day and seed). "
        f"The interval {'includes' if diff.includes_zero else 'does not include'} zero.",
        f"The {diff.pairs} pairs come from only {len(report.dates)} news days, and puzzles from one "
        "day share the same pool of answers, so the true uncertainty is larger than the interval "
        "shows.",
        "## By persona", _persona_table(report),
    ]
    if report.curve:
        parts += [
            "## Every version",
            f"One puzzle per day, seed {report.curve_seed} only, so each line is very noisy.",
            _curve_table(report.curve),
        ]
    parts += [
        "## Every puzzle",
        "Words solved out of 8, with the creator's own prediction in brackets.",
        _row_table(report.rows),
        f"Player fingerprint: `{report.rows[0].player_fingerprint}`",
    ]
    return "\n\n".join(parts) + "\n"


def write_report(report: EvalReport, out_dir: str | Path) -> None:
    folder = Path(out_dir)
    write_text(folder / "eval.json", report.model_dump_json(indent=2) + "\n")
    write_text(folder / "eval.md", render(report))


def read_report(out_dir: str | Path) -> EvalReport:
    path = Path(out_dir) / "eval.json"
    if not path.is_file():
        raise ValueError(f"{path} is missing; run `xword eval` first")
    return EvalReport.model_validate_json(path.read_text(encoding="utf-8"))
