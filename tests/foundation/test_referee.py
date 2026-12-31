import pytest

from xword.personas import PERSONAS
from xword.referee import GameOver, Referee, public_view
from xword.validate import check_full


@pytest.mark.parametrize("persona_id", PERSONAS)
def test_replaying_the_sample_gives_the_same_play(sample_puzzle, persona_id):
    expected = next(p for p in sample_puzzle.plays if p.persona == persona_id)
    referee = Referee(sample_puzzle, PERSONAS[persona_id])
    for attempt in expected.attempts:
        referee.submit(attempt.word, attempt.guess)
    assert referee.play() == expected


def test_three_misses_end_the_sports_fans_game(sample_puzzle):
    referee = Referee(sample_puzzle, PERSONAS["sports_fan"])
    for guess in ("", "WRONG", " "):
        assert not referee.over
        assert referee.submit("1D", guess) is False
    assert referee.over
    assert referee.play().gave_up
    with pytest.raises(GameOver):
        referee.submit("2D", "WICKET")
    assert len(referee.play().attempts) == 3


def test_a_right_guess_resets_the_streak(sample_puzzle):
    referee = Referee(sample_puzzle, PERSONAS["sports_fan"])
    for guess in ("", "", "trailer ", "", ""):
        referee.submit("1D", guess)
    assert not referee.over
    assert referee.play().words_solved == 1
    assert referee.play().attempts[2].guess == "TRAILER"


def test_solving_everything_ends_the_game_and_passes_the_checker(sample_puzzle):
    plays = []
    for persona in PERSONAS.values():
        referee = Referee(sample_puzzle, persona)
        for word in sample_puzzle.words:
            assert referee.submit(word.id, word.answer)
        assert referee.over
        plays.append(referee.play())
    assert all(p.words_solved == 8 and not p.gave_up for p in plays)
    sample_puzzle.plays = plays
    assert check_full(sample_puzzle) == []


def test_an_unknown_word_is_refused_and_not_recorded(sample_puzzle):
    referee = Referee(sample_puzzle, PERSONAS["sports_fan"])
    with pytest.raises(ValueError):
        referee.submit("9Z", "WICKET")
    assert referee.play().attempts == []


def test_the_public_view_hides_everything_private(sample_puzzle):
    public = public_view(sample_puzzle)
    text = public.model_dump_json()
    for word in sample_puzzle.words:
        assert word.answer not in text.upper()
    assert "topic" not in text and "source" not in text
    assert public.mask[0] == ".#####.##"
    assert [w.length for w in public.words] == [len(w.answer) for w in sample_puzzle.words]
