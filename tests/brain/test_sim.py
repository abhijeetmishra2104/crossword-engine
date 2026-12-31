from statistics import mean

import pytest

from xword import cli
from xword.brain.cli import render
from xword.brain.sim import (
    band_distance,
    fake_candidates,
    fake_layouts,
    simulate,
    simulate_play,
    true_chance,
)
from xword.personas import PERSONAS
from xword.types import WordMeta
from xword.validate import check_full


def metas_of(puzzle, level: int) -> list[WordMeta]:
    return [
        WordMeta(
            word_id=w.id, answer=w.answer, article_id="a", topic=w.topic, level=level,
            kind="common", in_headline=False, length=len(w.answer), checked_ratio=0.25,
        )
        for w in puzzle.words
    ]


def test_band_distance():
    assert [band_distance(n) for n in range(9)] == [5, 4, 3, 2, 1, 0, 0, 1, 2]


@pytest.mark.parametrize("level", [1, 2, 3])
@pytest.mark.parametrize("seed", range(10))
def test_simulated_plays_pass_the_official_checker(sample_puzzle, level, seed):
    metas = metas_of(sample_puzzle, level)
    sample_puzzle.plays = [simulate_play(persona, metas, seed) for persona in PERSONAS]
    assert check_full(sample_puzzle) == []


def test_a_persona_stops_at_its_miss_limit(sample_puzzle):
    metas = metas_of(sample_puzzle, 3)
    gave_up = 0
    for seed in range(30):
        for name, persona in PERSONAS.items():
            play = simulate_play(name, metas, seed)
            if play.gave_up:
                gave_up += 1
                assert [a.guess for a in play.attempts[-persona.miss_limit:]] == (
                    [""] * persona.miss_limit
                )
    assert gave_up > 0


def test_the_hidden_player_prefers_its_own_topic_and_easy_clues(sample_puzzle):
    easy, hard = metas_of(sample_puzzle, 1)[0], metas_of(sample_puzzle, 3)[0]
    fan = next(name for name, p in PERSONAS.items() if p.topic == easy.topic)
    other = next(name for name, p in PERSONAS.items() if p.topic != easy.topic)
    assert true_chance(fan, easy) > true_chance(other, easy) > true_chance(other, hard)


def test_the_same_seed_gives_the_same_day_and_game(sample_puzzle):
    assert fake_candidates(4) == fake_candidates(4) != fake_candidates(5)
    cands = fake_candidates(4)
    assert len(cands) == 45
    assert fake_layouts(cands, 1) == fake_layouts(cands, 1) != fake_layouts(cands, 2)
    metas = metas_of(sample_puzzle, 2)
    assert simulate_play("sports_fan", metas, 1) == simulate_play("sports_fan", metas, 1)


def test_the_creator_learns():
    """The point of the whole package: it gets closer to the target by reading plays alone."""
    learning = simulate(rounds=5, seeds=30)
    untrained = simulate(rounds=5, seeds=30, learn=False)
    print("\n" + render(learning, untrained))
    late = mean(stats.distance for stats in learning[3:])
    assert late < learning[0].distance
    assert learning[4].brier < learning[0].brier
    # Not just luckier days: the untrained creator had the same ones.
    assert late < mean(stats.distance for stats in untrained[3:])


def test_the_command_prints_one_line_per_round(capsys):
    assert cli.main(["brain-sim", "--rounds", "2", "--seeds", "2"]) == 0
    assert len(capsys.readouterr().out.splitlines()) == 4
    with pytest.raises(SystemExit):
        cli.main(["brain-sim", "--rounds", "0"])
