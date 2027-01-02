"""The page is one file: its logic block runs in node, the rest is checked as text."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PAGE = (ROOT / "web/index.html").read_text(encoding="utf-8")
SAMPLE = json.loads((ROOT / "assignment/sample_puzzle.json").read_text())


def run_logic(expression: str) -> object:
    """The value of a JavaScript expression, with the page's logic and `sample` in scope."""
    if shutil.which("node") is None:
        pytest.skip("node is not installed, so the page's logic cannot be run")
    logic = re.search(r'<script id="logic">(.*?)</script>', PAGE, re.S).group(1)
    script = f"{logic}\nconst sample = {json.dumps(SAMPLE)};\nconsole.log(JSON.stringify({expression}));"
    done = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_numbering_matches_the_sample():
    keys = ("id", "direction", "row", "col", "answer")
    slots = run_logic("numbering(sample.grid)")
    by_id = lambda slot: slot["id"]  # noqa: E731
    assert sorted(slots, key=by_id) == sorted(
        ({key: word[key] for key in keys} for word in SAMPLE["words"]), key=by_id
    )


def test_check_word_needs_every_letter_right():
    album = "sample.words.find((w) => w.id === '3A')"
    right = {f"2,{col}": letter for col, letter in enumerate("ALBUM")}
    for letters, expected in (
        (right, True),
        (right | {"2,4": "S"}, False),
        ({k: v for k, v in right.items() if k != "2,4"}, False),
        ({}, False),
    ):
        assert run_logic(f"checkWord({album}, {json.dumps(letters)})") is expected


def test_arrows_pass_over_empty_cells_and_stop_at_the_edge():
    assert run_logic("nextCell(sample.grid, '0,0', 0, 1)") == "0,6"
    assert run_logic("nextCell(sample.grid, '0,6', 0, 1)") == "0,6"


def test_dropped_files_are_checked():
    assert run_logic("problemWith(sample)") == ""
    assert run_logic("problemWith(null)") == "it is not a puzzle file"
    assert run_logic("problemWith({...sample, words: sample.words.slice(1)})") == (
        "the words do not match the grid"
    )
    assert run_logic("problemWith({...sample, grid: ['ABC']})") == "the grid is not 9 by 9"


def test_the_page_loads_nothing_from_the_network():
    assert not re.search(r"https?://", PAGE)
    assert "@import" not in PAGE
    assert not re.search(r"<link[^>]*stylesheet", PAGE)


@pytest.mark.parametrize("word", ["quiet", "real"])
def test_banned_words_are_absent(word):
    # The whole file is searched, because the script also writes visible text.
    assert not re.search(rf"\b{word}\b", PAGE, re.I)


def test_replay_of_the_sports_fan_ends_with_five_solved_and_a_streak_of_three():
    play = "sample.plays[0]"
    end = run_logic(f"replayStep(sample, {play}, {play}.attempts.length)")
    assert len(end["solved"]) == 5
    assert (end["streak"], end["limit"], end["gaveUp"]) == (3, 3, True)
    start = run_logic(f"replayStep(sample, {play}, 0)")
    assert (start["letters"], start["solved"], start["last"]) == ({}, [], None)


def test_replay_agrees_with_every_recorded_play():
    ends = run_logic("sample.plays.map((p) => replayStep(sample, p, p.attempts.length))")
    for play, end in zip(SAMPLE["plays"], ends, strict=True):
        assert (len(end["solved"]), end["gaveUp"]) == (play["words_solved"], play["gave_up"])


def test_a_wrong_guess_shows_until_the_next_try_and_a_right_one_clears_the_streak():
    play = {"persona": "sports_fan", "attempts": [
        {"word": "3A", "guess": "SONGS"}, {"word": "3A", "guess": "ALBUM"}, {"word": "1D", "guess": ""},
    ]}
    wrong, right, blank = run_logic(f"[1, 2, 3].map((n) => replayStep(sample, {json.dumps(play)}, n))")
    row = lambda state: "".join(state["letters"].get(f"2,{col}", "_") for col in range(5))  # noqa: E731
    assert (row(wrong), wrong["streak"], wrong["last"]["right"]) == ("SONGS", 1, False)
    assert (row(right), right["streak"], right["last"]["right"]) == ("ALBUM", 0, True)
    assert (row(blank), blank["streak"], blank["solved"]) == ("ALBUM", 1, ["3A"])


def test_a_file_with_unreadable_plays_is_refused_but_an_unplayed_one_is_fine():
    assert run_logic("problemWith({...sample, plays: []})") == ""
    assert run_logic("problemWith({...sample, plays: [{persona: 'cat', attempts: []}]})") == (
        "its plays cannot be read"
    )


def test_the_last_line_compares_you_with_the_fans():
    assert run_logic("finishLine(7, 8, [5, 6, 5])") == (
        "Puzzle finished. You solved 7 of 8 words, more than any of the 3 fans."
    )
    assert run_logic("finishLine(6, 8, [5, 6, 1])").endswith("more than 2 of the 3 fans.")
    assert run_logic("finishLine(1, 8, [5, 6, 1])").endswith("No fan did worse.")
    assert run_logic("finishLine(3, 8, [])") == "Puzzle finished. You solved 3 of 8 words."


def test_revealed_words_do_not_count_as_solved():
    assert run_logic("solvedCount({'1A': 'solved', '2D': 'revealed', '3A': 'solved'})") == 2


def luminance(name: str) -> float:
    value = re.search(rf"--{name}: #([0-9a-f]{{6}});", PAGE).group(1)
    parts = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    red, green, blue = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in parts)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


@pytest.mark.parametrize(("front", "back"), [
    *((text, back) for text in ("text", "soft") for back in ("base", "surface", "raised")),
    ("text", "key"), ("accent", "base"), ("ink", "accent"), ("ink", "accent-pale"), ("ink", "tile"),
    ("ink-soft", "tile"), ("ink", "text"),
    *(("on-topic", topic) for topic in ("sports", "entertainment", "current_affairs", "other")),
])
def test_text_can_be_read_on_its_background(front, back):
    light, dark = sorted((luminance(front), luminance(back)), reverse=True)
    assert (light + 0.05) / (dark + 0.05) >= 4.5
