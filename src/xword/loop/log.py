"""The improvement log: one entry per round, as JSON, and the same facts as Markdown."""

import json
from pathlib import Path
from statistics import mean

from pydantic import BaseModel

from xword.brain import CreatorState, predict
from xword.brain.explain import table, topic_for, typical_word
from xword.brain.sim import band_distance
from xword.loop.reflect import PlaybookChange
from xword.loop.round import RoundResult
from xword.news.fetch import write_text
from xword.personas import PERSONAS
from xword.types import PersonaId

SHIFTS_SHOWN = 2


class Changes(BaseModel):
    model: list[str]
    playbook: list[PlaybookChange]
    playbook_refused: list[str]      # edits the model proposed and the code did not allow
    next_plan: str


class LogEntry(BaseModel):
    round: int
    news_date: str
    puzzle_id: str
    creator_version_before: int
    creator_version_after: int
    plan_mode: str
    solved: dict[PersonaId, int]
    gave_up: dict[PersonaId, bool]
    predicted_solved: dict[PersonaId, float]
    band_distance: int               # words away from 5 or 6, summed over the personas
    dropped_answers: dict[str, str]  # refused by the clue check before publishing, and why
    clue_problems: dict[str, str]    # still open when the puzzle was published
    diagnosis: str
    changes: Changes
    beliefs: str                     # what the creator now expects of 12 kinds of word
    player_fingerprint: str


def _kinds_of_word(state: CreatorState) -> dict[str, float]:
    """The 12 rows of `explain.table`, in words, with the chance averaged over the personas."""
    return {
        f"{'own-topic' if own else 'off-topic'} {'headline' if headline else 'body-only'} "
        f"word with a level-{level} clue": mean(
            predict(state, persona, typical_word(topic_for(persona, own), level,
                                                 in_headline=headline))
            for persona in PERSONAS
        )
        for own in (True, False) for headline in (True, False) for level in (1, 2, 3)
    }


def next_plan(before: CreatorState, after: CreatorState) -> str:
    """What the planner will now do differently: which words it takes to be easy or hard."""
    old, new = _kinds_of_word(before), _kinds_of_word(after)
    easiest, hardest = max(new, key=new.get), min(new, key=new.get)
    shifts = sorted(new, key=lambda kind: -abs(new[kind] - old[kind]))[:SHIFTS_SHOWN]
    moved = "; ".join(f"{kind}, {old[kind]:.0%} to {new[kind]:.0%}" for kind in shifts)
    return (
        "The planner will pick words and clue levels from these new chances. "
        f"Easiest kind: {easiest} ({new[easiest]:.0%}). "
        f"Hardest kind: {hardest} ({new[hardest]:.0%}). Biggest shifts: {moved}."
    )


def make_entry(result: RoundResult, round_no: int) -> LogEntry:
    if result.reflection is None:
        raise ValueError("only a round that learned has a log entry")
    plays = result.puzzle.plays
    return LogEntry(
        round=round_no, news_date=result.puzzle.news_date, puzzle_id=result.puzzle.puzzle_id,
        creator_version_before=result.before.version, creator_version_after=result.state.version,
        plan_mode=result.plan.mode,
        solved={play.persona: play.words_solved for play in plays},
        gave_up={play.persona: play.gave_up for play in plays},
        predicted_solved={p: round(n, 1) for p, n in result.plan.expected_solved.items()},
        band_distance=sum(band_distance(play.words_solved) for play in plays),
        dropped_answers=result.excluded, clue_problems=result.problems,
        diagnosis=result.reflection.diagnosis,
        changes=Changes(
            model=result.model_changes, playbook=result.reflection.changes,
            playbook_refused=result.reflection.refused,
            next_plan=next_plan(result.before, result.state),
        ),
        beliefs=table(result.state), player_fingerprint=result.player_fingerprint,
    )


def summary_table(entries: list[LogEntry]) -> str:
    """Solved words with the prediction in brackets, one row per round."""
    names = [persona.replace("_", " ") for persona in PERSONAS]
    lines = [
        f"| Round | News day | {' | '.join(names)} | Words off target | Plan |",
        "|" + "---|" * (len(names) + 4),
    ]
    for entry in entries:
        solved = " | ".join(
            f"{entry.solved[p]} ({entry.predicted_solved[p]}){' gave up' * entry.gave_up[p]}"
            for p in PERSONAS
        )
        lines.append(f"| {entry.round} | {entry.news_date} | {solved} | {entry.band_distance} | "
                     f"{entry.plan_mode} |")
    return "\n".join(lines)


def _change(change: PlaybookChange) -> str:
    verb = {"add": "Added", "replace": "Replaced", "remove": "Removed"}[change.op]
    line = f"- {verb} {change.rule_id}"
    if change.text:
        line += f': "{change.text}"'
    if change.old_text:
        line += f' (it said: "{change.old_text}")'
    return f"{line} [learned from {', '.join(change.evidence)}]"


def _section(entry: LogEntry) -> str:
    changes = entry.changes
    lines = [
        f"## Round {entry.round}: news of {entry.news_date}",
        f"Puzzle `{entry.puzzle_id}`. Creator version {entry.creator_version_before} made it and "
        f"became version {entry.creator_version_after}.",
        f"**Diagnosis.** {entry.diagnosis}",
        "**What the statistical model learned**",
        "\n".join(f"- {line}" for line in changes.model),
        "**What changed in the clue playbook**",
        "\n".join(map(_change, changes.playbook)) or "- No playbook change.",
    ]
    for title, notes in (
        ("Playbook edits refused by the code", changes.playbook_refused),
        ("Answers dropped before publishing, because the clue check failed",
         [f"{answer}: {why}" for answer, why in entry.dropped_answers.items()]),
        ("Clue problems still open when published",
         [f"{word}: {why}" for word, why in entry.clue_problems.items()]),
    ):
        if notes:
            lines += [f"**{title}**", "\n".join(f"- {note}" for note in notes)]
    lines += [
        f"**Next plan.** {changes.next_plan}",
        f"```\n{entry.beliefs}\n```",
        f"Player fingerprint: `{entry.player_fingerprint}`",
    ]
    return "\n\n".join(lines)


def render(entries: list[LogEntry]) -> str:
    return "\n\n".join([
        "# Improvement log",
        "Written by the code after every round. Each cell is the number of words solved out of 8, "
        "with the creator's own prediction in brackets. The target is 5 or 6 for every reader; "
        '"words off target" adds up how far each one was from it.',
        summary_table(entries),
        *map(_section, entries),
    ]) + "\n"


def read_log(path: Path) -> list[LogEntry]:
    if not path.is_file():
        return []
    return [LogEntry.model_validate(row) for row in json.loads(path.read_text(encoding="utf-8"))]


def write_log(entries: list[LogEntry], path: Path) -> None:
    """The JSON file, and the Markdown beside it."""
    rows = [entry.model_dump() for entry in entries]
    write_text(path, json.dumps(rows, indent=2, ensure_ascii=False) + "\n")
    write_text(path.with_suffix(".md"), render(entries))
