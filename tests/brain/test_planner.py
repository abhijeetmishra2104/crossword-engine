import random
from collections import Counter

import pytest

from xword.brain import initial_state, plan
from xword.brain.features import FEATURE_NAMES, is_in_topic
from xword.brain.planner import MAIN_TOPICS, default_plan
from xword.brain.sim import fake_candidates, fake_layouts
from xword.personas import PERSONAS

SPREAD = [1, 1, 1, 2, 2, 2, 3, 3]


def knowing(**weights: float):
    values = [weights.get(name, 0.0) for name in FEATURE_NAMES]
    return initial_state().model_copy(update={"version": 1, "weights": values})


# In-topic is easy, out-of-topic body clues are impossible, out-of-topic level 1 is likely.
TAUGHT = knowing(bias=1.0, in_topic=3.0, level2=-7.0, level3=-7.0, in_topic_x_body=7.0)


def pool(seed: int):
    cands = fake_candidates(seed)
    return cands, fake_layouts(cands, seed)


@pytest.mark.parametrize("seed", range(10))
def test_a_new_creator_uses_the_default_plan(seed):
    made = plan(initial_state(), *pool(seed), seed=seed)
    assert made.mode == "default"
    assert sorted(made.levels.values()) == SPREAD
    assert set(made.expected_solved.values()) == {4.0}
    topics = Counter(meta.topic for meta in made.metas)
    assert all(topics[topic] >= 2 for topic in MAIN_TOPICS)


def test_the_default_plan_takes_the_best_scoring_balanced_layout():
    cands, layouts = pool(1)
    topic = {c.answer: c.topic for c in cands}

    def balanced(layout):
        counts = Counter(topic[p.answer] for p in layout.placements)
        return all(counts[t] >= 2 for t in MAIN_TOPICS)

    best = max(filter(balanced, layouts), key=lambda layout: layout.score)
    assert plan(initial_state(), cands, layouts).layout == best


def test_default_levels_depend_on_the_seed():
    orders = {tuple(plan(initial_state(), *pool(1), seed=s).levels.values()) for s in range(6)}
    assert len(orders) > 1


@pytest.mark.parametrize("seed", range(20))
@pytest.mark.parametrize("state", [initial_state(), TAUGHT], ids=["default", "model"])
def test_hard_rules_hold(seed, state):
    cands, layouts = pool(seed)
    rng = random.Random(seed)
    cands = [  # drop clues at random; every word keeps at least one
        c.model_copy(update={"clues": {
            level: c.clues[level] for level in rng.sample([1, 2, 3], rng.choice([1, 2, 3, 3]))
        }})
        for c in cands
    ]
    exclude = frozenset(c.answer for c in rng.sample(cands, 3))
    made = plan(state, cands, layouts, seed=seed, exclude=exclude)

    clues = {c.answer: c.clues for c in cands}
    topics = Counter(meta.topic for meta in made.metas)
    assert made.mode == ("model" if state is TAUGHT else "default")
    assert len(made.metas) == 8
    assert all(topics[topic] >= 1 for topic in MAIN_TOPICS)
    assert max(topics.values()) <= 4
    assert not exclude & made.levels.keys()
    assert all(level in clues[answer] for answer, level in made.levels.items())
    assert {meta.answer: meta.level for meta in made.metas} == made.levels
    assert plan(state, cands, layouts, seed=seed, exclude=exclude) == made


def test_excluding_a_chosen_word_replaces_it():
    cands, layouts = pool(3)
    first = plan(TAUGHT, cands, layouts)
    banned = first.metas[0].answer
    assert banned not in plan(TAUGHT, cands, layouts, exclude=frozenset([banned])).levels


def test_no_usable_layout_is_an_error():
    cands, layouts = pool(0)
    with pytest.raises(ValueError, match="none of the 60 layouts"):
        plan(initial_state(), cands, layouts, exclude=frozenset(c.answer for c in cands))
    with pytest.raises(ValueError, match="none of the 0 layouts"):
        plan(initial_state(), cands, [])
    one_topic = [c.model_copy(update={"topic": "sports"}) for c in cands]
    with pytest.raises(ValueError, match="more than 4 words"):
        plan(initial_state(), one_topic, layouts)


def test_a_day_without_one_topic_still_gets_a_plan():
    cands, layouts = pool(2)
    cands = [
        c.model_copy(update={"topic": "other"}) if c.topic == "sports" else c for c in cands
    ]
    topics = {meta.topic for meta in plan(TAUGHT, cands, layouts).metas}
    assert {"entertainment", "current_affairs"} <= topics


@pytest.mark.parametrize("seed", range(5))
def test_what_it_learned_changes_the_plan(seed):
    cands, layouts = pool(seed)
    made = plan(TAUGHT, cands, layouts, seed=seed)
    default = default_plan(TAUGHT, cands, layouts, seed=seed)
    assert made.mode == "model"
    out_of_topic = [
        meta.level for persona in PERSONAS for meta in made.metas if not is_in_topic(persona, meta)
    ]
    assert out_of_topic.count(1) > len(out_of_topic) / 2
    assert sum(made.band_prob.values()) > sum(default.band_prob.values())
    assert made.objective > default.objective
