import json

import pytest

from xword.brain import (
    CreatorState,
    Observation,
    Rule,
    initial_state,
    load_state,
    predict,
    save_state,
)
from xword.types import WordMeta

META = WordMeta(
    word_id="1A", answer="WICKET", article_id="a", topic="sports", level=2, kind="common",
    in_headline=False, length=6, checked_ratio=1 / 3,
)


@pytest.mark.parametrize("persona", ["sports_fan", "entertainment_fan", "current_affairs_fan"])
@pytest.mark.parametrize("level", [1, 2, 3])
def test_a_new_creator_knows_nothing(persona, level):
    state = initial_state()
    assert state.version == 0 and not state.observations and not state.playbook
    assert predict(state, persona, META.model_copy(update={"level": level})) == 0.5


def test_a_state_survives_the_round_trip(tmp_path):
    state = CreatorState(
        version=3,
        weights=[0.1 + 0.2, -1 / 3] + [0.0] * 10,
        observations=[Observation(round=1, persona="sports_fan", meta=META, solved=True)],
        playbook=[Rule(id="r1", text="Name the film, not the actor", evidence=["3A"], added_round=1)],
    )
    path = tmp_path / "new" / "creator_v3.json"
    save_state(state, path)
    assert load_state(path) == state
    assert list(json.loads(path.read_text())) == ["version", "weights", "observations", "playbook"]
    first = path.read_bytes()
    save_state(load_state(path), path)
    assert path.read_bytes() == first
    assert [p.name for p in path.parent.iterdir()] == ["creator_v3.json"]
