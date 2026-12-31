import json
import re

from xword.loop.log import make_entry, next_plan, read_log, render, write_log


def numbers(value) -> list[str]:
    if isinstance(value, dict):
        return [n for item in value.values() for n in numbers(item)]
    if isinstance(value, list):
        return [n for item in value for n in numbers(item)]
    if isinstance(value, str):
        return re.findall(r"\d+(?:\.\d+)?", value)
    return [] if isinstance(value, bool) or value is None else [str(value)]


def test_the_entry_matches_the_round(play_one):
    result = play_one()
    entry = make_entry(result, 1)
    assert entry.solved == {p.persona: p.words_solved for p in result.puzzle.plays}
    assert entry.gave_up == {p.persona: p.gave_up for p in result.puzzle.plays}
    assert set(entry.predicted_solved.values()) == {4.0}
    assert (entry.creator_version_before, entry.creator_version_after) == (0, 1)
    assert entry.changes.model == result.model_changes


def test_the_markdown_holds_every_number_of_the_json(play_one, tmp_path):
    entry = make_entry(play_one(), 1).model_copy(update={
        "dropped_answers": {"WICKET": "off by 77"}, "clue_problems": {"9D": "maybe 88"},
    })
    write_log([entry], tmp_path / "improvement_log.json")
    rows = json.loads((tmp_path / "improvement_log.json").read_text())
    text = (tmp_path / "improvement_log.md").read_text()
    found = set(re.findall(r"\d+(?:\.\d+)?", text))
    assert set(numbers(rows)) <= found
    assert read_log(tmp_path / "improvement_log.json") == [entry]


def test_no_playbook_change_is_said(play_one):
    entry = make_entry(play_one(), 1)
    entry.changes.playbook = []
    assert "No playbook change" in render([entry])


def test_next_plan_names_the_extremes(play_one):
    result = play_one()
    text = next_plan(result.before, result.state)
    assert "Easiest kind" in text and "50% to" in text
