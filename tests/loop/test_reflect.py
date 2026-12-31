import pytest

from tests.loop.conftest import with_model
from xword.brain import Rule, initial_state
from xword.llm import FakeLLM, LLMSetupError
from xword.loop.prompts import REFLECT_SCHEMA, reflect_messages
from xword.loop.reflect import apply_edits, reflect

IDS = {"1A", "2D"}


def edit(op="add", rule_id=None, text="Name what the answer did.", evidence=("1A",)):
    return {"op": op, "rule_id": rule_id, "text": text, "evidence": list(evidence)}


def rules(n):
    return [Rule(id=f"r{i}", text=f"Rule number {i}.", evidence=["1A"], added_round=1)
            for i in range(1, n + 1)]


def test_valid_edits_are_applied():
    new, changes, refused = apply_edits(rules(2), [
        edit(text="A new  rule."), edit("replace", "r1", "A better rule."),
        edit("remove", "r2", None, ["2D"]),
    ], IDS, 4)
    assert [(r.id, r.text, r.added_round) for r in new] == [
        ("r1", "A better rule.", 4), ("r3", "A new rule.", 4)
    ]
    assert [(c.op, c.rule_id, c.old_text) for c in changes] == [
        ("add", "r3", None), ("replace", "r1", "Rule number 1."), ("remove", "r2", "Rule number 2.")
    ]
    assert refused == []


@pytest.mark.parametrize(("bad", "why"), [
    (edit(evidence=["9A"]), "9A"),
    (edit(evidence=["1A", "9A"]), "9A"),
    (edit(evidence=[]), "no words"),
    (edit(text=" ".join(["word"] * 40)), "40 words"),
    (edit(text="  "), "no text"),
    (edit(text="rule number 1"), "already says"),
    (edit("replace", "r9"), "no rule r9"),
    (edit("remove", None, None), "no rule"),
    (edit("rewrite"), "agreed form"),
    ("junk", "agreed form"),
])
def test_bad_edits_are_refused(bad, why):
    new, changes, refused = apply_edits(rules(1), [bad], IDS, 2)
    assert new == rules(1) and changes == []
    assert len(refused) == 1 and why in refused[0]


def test_a_ninth_rule_is_refused_but_a_replacement_is_not():
    new, changes, refused = apply_edits(rules(8), [edit(), edit("replace", "r8")], IDS, 2)
    assert len(new) == 8 and [c.op for c in changes] == ["replace"]
    assert "8 rules" in refused[0]


def test_only_three_edits_count():
    new, _, _ = apply_edits([], [edit(text=f"Rule {i}") for i in range(5)], IDS, 1)
    assert len(new) == 3


@pytest.mark.parametrize("reply", ["not json", {"diagnosis": "x", "edits": "junk"}])
def test_an_unusable_answer_changes_nothing(play_one, tools, reply):
    result = play_one(tools=with_model(tools, REFLECT_SCHEMA, lambda messages: reply))
    assert result.state.playbook == [] and result.reflection.changes == []
    assert "no playbook change" in result.reflection.diagnosis.lower()
    assert result.state.version == 1


def test_a_wrong_key_is_raised(play_one):
    def refuse(messages, json_schema):
        raise LLMSetupError("bad key")

    result = play_one()
    with pytest.raises(LLMSetupError):
        reflect(initial_state(), result.puzzle, result.plan.metas, FakeLLM(refuse))


def test_the_model_sees_every_guess_and_rule(play_one):
    result = play_one()
    text = reflect_messages(result.puzzle, result.plan.metas, rules(1))[1]["content"]
    for word in result.puzzle.words:
        assert f"{word.id} {word.answer} | level" in text and word.clue in text
    assert text.count("sports_fan: ") == 8
    assert "(blank)" in text and "r1: Rule number 1." in text
