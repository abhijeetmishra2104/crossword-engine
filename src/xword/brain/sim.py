"""A made-up player, words and grids, for tests and the offline demo. No news, no model.

The planner never sees SECRET_WEIGHTS: like the real player, it is known only by its plays.
"""

import random
from collections.abc import Callable
from dataclasses import dataclass
from statistics import mean

from xword.brain.features import FEATURE_NAMES, features
from xword.brain.learn import update
from xword.brain.model import predict_proba
from xword.brain.planner import plan
from xword.brain.state import initial_state, predict
from xword.personas import PERSONAS
from xword.referee import Referee
from xword.types import Candidate, Layout, PersonaId, Play, Puzzle, Source, Word, WordMeta
from xword.validate import derive_slots

TOPICS = ("sports", "entertainment", "current_affairs", "other")
TOPIC_SHARES = (3, 3, 3, 1)
SECRET_WEIGHTS = {
    "bias": 0.0,
    "in_topic": 2.0,
    "in_headline": 0.5,
    "level2": -2.0,
    "level3": -3.0,
    "in_topic_x_body": 1.5,
    "out_topic_x_headline": 1.0,
    "proper": 0.3,
    "checked_ratio": 1.0,
    "long": -0.3,
    "is_sports_fan": 0.0,
    "is_entertainment_fan": 0.0,
}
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


def true_chance(persona: PersonaId, meta: WordMeta) -> float:
    return predict_proba([SECRET_WEIGHTS[name] for name in FEATURE_NAMES], features(persona, meta))


def play_through(
    persona: PersonaId, metas: list[WordMeta], submit: Callable[[str, str], bool],
    is_over: Callable[[], bool], seed: int,
) -> None:
    """One game against any referee: the surest word first, one try each, `""` when it fails."""
    rng = random.Random(f"{seed}-{persona}")
    luck = {meta.word_id: rng.random() for meta in metas}
    for meta in sorted(metas, key=lambda meta: -true_chance(persona, meta)):
        if is_over():
            return
        knows = luck[meta.word_id] < true_chance(persona, meta)
        submit(meta.word_id, meta.answer if knows else "")


def simulate_play(persona: PersonaId, metas: list[WordMeta], seed: int) -> Play:
    """The official record of one simulated game, kept by the real referee."""
    source = Source(title="Invented", url="http://example.com", published_date="2099-01-01")
    puzzle = Puzzle(puzzle_id="sim", news_date="2099-01-01", grid=GRID, words=[
        Word(id=meta.word_id, direction="across", row=1, col=1, answer=meta.answer, clue="",
             topic=meta.topic, source=source)
        for meta in metas
    ])
    referee = Referee(puzzle, PERSONAS[persona])
    play_through(persona, metas, referee.submit, lambda: referee.over, seed)
    return referee.play()


def band_distance(solved: int) -> int:
    """0 on target, else how many words away from the nearer edge of 5 to 6."""
    return max(5 - solved, solved - 6, 0)


@dataclass(frozen=True)
class RoundStats:
    distance: float                  # summed over the 3 personas, mean over seeds
    brier: float                     # of the predictions made before play
    in_band: float                   # share of games that landed on 5 or 6
    solved: dict[PersonaId, float]


def simulate(rounds: int, seeds: int, *, learn: bool = True) -> list[RoundStats]:
    """The whole loop, once per seed: plan on a new day, play, update. One entry per round.

    With `learn=False` the creator stays at version 0, on the same days and with the same luck.
    """
    games: list[list[list[int]]] = [[] for _ in range(rounds)]
    errors: list[list[float]] = [[] for _ in range(rounds)]
    for seed in range(seeds):
        state = initial_state()
        for i in range(rounds):
            day = seed * 1000 + i
            cands = fake_candidates(day)
            metas = plan(state, cands, fake_layouts(cands, day), seed=day).metas
            plays = [simulate_play(persona, metas, day) for persona in PERSONAS]
            after, _ = update(state, i + 1, metas, plays)
            errors[i] += [
                (predict(state, o.persona, o.meta) - o.solved) ** 2
                for o in after.observations[-len(metas) * len(plays):]
            ]
            games[i].append([play.words_solved for play in plays])
            if learn:
                state = after
    return [
        RoundStats(
            distance=mean(sum(map(band_distance, puzzle)) for puzzle in played),
            brier=mean(error),
            in_band=mean(band_distance(solved) == 0 for puzzle in played for solved in puzzle),
            solved=dict(zip(PERSONAS, map(mean, zip(*played, strict=True)), strict=True)),
        )
        for played, error in zip(games, errors, strict=True)
    ]
