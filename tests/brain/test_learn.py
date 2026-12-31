import re

import pytest

from xword.brain import initial_state, plan, update
from xword.brain.explain import table
from xword.brain.features import FEATURE_NAMES
from xword.brain.learn import EXAMPLES
from xword.brain.planner import MAIN_TOPICS
from xword.brain.sim import fake_candidates, fake_layouts
from xword.brain.state import Rule
from xword.personas import PERSONAS
from xword.types import Attempt, Play


@pytest.fixture
def metas():
    cands = fake_candidates(0)
    return plan(initial_state(), cands, fake_layouts(cands, 0)).metas


def play(persona, metas, solved, missed=()) -> Play:
    """Right guesses for `solved`, wrong ones for `missed`, nothing for the rest."""
    attempts = [Attempt(word=m.word_id, guess="WRONG") for m in missed]
    attempts += [Attempt(word=m.word_id, guess=m.answer) for m in solved]
    return Play(persona=persona, attempts=attempts, gave_up=False, words_solved=len(solved))


def own_topic_only(metas) -> list[Play]:
    return [
        play(name, metas, [m for m in metas if m.topic == persona.topic])
        for name, persona in PERSONAS.items()
    ]


def test_an_update_adds_24_rows_and_one_version(metas):
    before = initial_state()
    after, changes = update(before, 1, metas, own_topic_only(metas))
    assert after.version == 1
    assert len(after.observations) == 24
    assert {o.round for o in after.observations} == {1}
    assert before == initial_state()
    again, _ = update(after, 2, metas, own_topic_only(metas))
    assert (again.version, len(again.observations)) == (2, 48)
    assert len(changes) == 4
    assert all(re.search(r": \d+% to \d+% chance of being solved\.$", c) for c in changes[:3])


def test_solved_means_a_right_guess_for_that_word(metas):
    first, second, third = metas[:3]
    plays = [
        play("sports_fan", metas, solved=[first], missed=[first, second]),
        # The right answer given for the wrong word does not count.
        Play(persona="entertainment_fan", gave_up=False, words_solved=0,
             attempts=[Attempt(word=second.word_id, guess=third.answer)]),
        play("current_affairs_fan", metas, solved=metas),
    ]
    after, _ = update(initial_state(), 1, metas, plays)
    solved = {(o.persona, o.meta.answer) for o in after.observations if o.solved}
    # Everything the sports fan never attempted is there, and counts as unsolved.
    assert {answer for persona, answer in solved if persona == "sports_fan"} == {first.answer}
    assert not {answer for persona, answer in solved if persona == "entertainment_fan"}
    assert len({answer for persona, answer in solved if persona == "current_affairs_fan"}) == 8


def test_the_raw_counts_are_right(metas):
    _, changes = update(initial_state(), 1, metas, own_topic_only(metas))
    body = [m for m in metas if m.level >= 2]
    own = sum(m.topic in MAIN_TOPICS for m in body)
    assert changes[-1] == (
        f"Out-of-topic body clues solved 0 of {3 * len(body) - own}; "
        f"in-topic body clues solved {own} of {own} so far."
    )


def test_it_learns_that_the_topic_matters(metas):
    after, _ = update(initial_state(), 1, metas, own_topic_only(metas))
    assert after.weights[FEATURE_NAMES.index("in_topic")] > 0.5


def test_the_playbook_is_left_alone(metas):
    rules = [Rule(id="r1", text="Be kind", evidence=["1D"], added_round=1)]
    state = initial_state().model_copy(update={"playbook": rules})
    after, _ = update(state, 1, metas, own_topic_only(metas))
    assert after.playbook == rules


def test_every_persona_must_have_played_once(metas):
    plays = own_topic_only(metas)
    for wrong in (plays[:2], [plays[0], *plays[:2]]):
        with pytest.raises(ValueError, match="each persona"):
            update(initial_state(), 1, metas, wrong)


def test_every_weight_has_its_own_example():
    assert tuple(EXAMPLES) == FEATURE_NAMES
    assert len({words for words, _, _ in EXAMPLES.values()}) == len(FEATURE_NAMES)


def test_the_table_has_12_rows_of_3_chances(metas):
    lines = table(initial_state()).splitlines()
    assert len(lines) == 14
    assert all(line.count("50%") == 3 for line in lines[2:])
    after, _ = update(initial_state(), 1, metas, own_topic_only(metas))
    assert table(after) != table(initial_state())
