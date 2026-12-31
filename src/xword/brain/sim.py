"""Made-up words and grids for tests and the offline demo. No news, no model."""

import random

from xword.types import Candidate, Layout
from xword.validate import derive_slots

TOPICS = ("sports", "entertainment", "current_affairs", "other")
TOPIC_SHARES = (3, 3, 3, 1)
# One legal grid. Fake layouts borrow its slots; their answers do not match its letters.
GRID = [
    "T#####W##",
    "R#####I##",
    "ALBUM#C##",
    "I#U#E#K#M",
    "L#D#D#E#E",
    "E#G#ACTOR",
    "R#E#L###G",
    "##T#####E",
    "###SINGER",
]


def _fake_word(rng: random.Random) -> str:
    return "".join(
        rng.choice("AEIOU" if i % 2 else "BDGKLMNPRST") for i in range(rng.randint(3, 9))
    )


def fake_candidates(seed: int, n: int = 45) -> list[Candidate]:
    """A day's worth of invented answers, each with a clue at all three levels."""
    rng = random.Random(seed)
    words: dict[str, None] = {}
    while len(words) < n:
        words[_fake_word(rng)] = None
    return [
        Candidate(
            answer=word,
            article_id=f"fake{i:08d}",
            topic=rng.choices(TOPICS, TOPIC_SHARES)[0],
            kind=rng.choice(["proper", "common"]),
            in_headline=rng.random() < 0.5,
            evidence="An invented sentence.",
            salience=rng.randint(1, 5),
            clues={level: f"({level})" for level in (1, 2, 3)},
        )
        for i, word in enumerate(words)
    ]


def fake_layouts(cands: list[Candidate], seed: int, n: int = 60) -> list[Layout]:
    """Random sets of 8 words with invented crossings and scores: enough to plan on, not to print."""
    rng = random.Random(seed)
    slots = derive_slots(GRID)
    layouts = []
    for _ in range(n):
        answers = [c.answer for c in rng.sample(cands, len(slots))]
        layouts.append(Layout(
            grid=GRID,
            placements=[
                slot.model_copy(update={"answer": answer})
                for slot, answer in zip(slots, answers, strict=True)
            ],
            crossed={answer: rng.randint(1, min(3, len(answer))) for answer in answers},
            score=rng.uniform(0.8, 1.6),
        ))
    return layouts
