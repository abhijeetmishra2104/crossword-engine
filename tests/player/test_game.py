from xword.validate import check_full

# The sample grid: 1D TRAILER and 4D BUDGET cross 3A ALBUM; 5D MEDAL, 2D WICKET and 6D MERGER
# cross 7A ACTOR.


def test_knowing_everything_solves_8_words_in_8_attempts(run_game, sample_puzzle, knows_all):
    game = run_game(sample_puzzle, "sports_fan", knows_all)
    assert (game.record.words_solved, len(game.guesses), game.record.gave_up) == (8, 8, False)
    assert all(step.correct and step.attempt_no == 1 for step in game.trace.steps)
    assert game.trace.llm_calls == game.llm.calls


def test_the_most_confident_word_goes_first(run_game, sample_puzzle, knows_all, by_id):
    knows_all[by_id["7A"].clue] = [("ACTOR", 99)]
    knows_all[by_id["1D"].clue] = [("TRAILER", 30)]
    guesses = run_game(sample_puzzle, "sports_fan", knows_all).guesses
    assert guesses[0] == ("7A", "ACTOR") and guesses[-1] == ("1D", "TRAILER")


def test_won_letters_reach_the_crossing_words_only(run_game, sample_puzzle, by_id):
    game = run_game(sample_puzzle, "sports_fan", {by_id["3A"].clue: [("ALBUM", 90)]})
    assert game.llm.patterns(by_id["1D"].clue) == ["_______", "__A____"]
    assert game.llm.patterns(by_id["4D"].clue) == ["______", "B_____"]
    assert game.llm.patterns(by_id["2D"].clue) == ["______"]  # not crossed by 3A
    assert game.llm.patterns(by_id["3A"].clue) == ["_____"]  # solved, so never asked again


def test_a_missed_word_waits_for_a_new_letter(run_game, sample_puzzle, by_id):
    table = {
        by_id["7A"].clue: lambda p: [("ACTOR", 80)] if p[0] == "A" else [("TUTOR", 95)],
        by_id["5D"].clue: [("MEDAL", 60)],
        by_id["2D"].clue: [("WICKET", 70)],
    }
    game = run_game(sample_puzzle, "current_affairs_fan", table)
    assert game.guesses[:4] == [("7A", "TUTOR"), ("2D", "WICKET"), ("5D", "MEDAL"), ("7A", "ACTOR")]
    retry = game.trace.steps[3]
    assert (retry.attempt_no, retry.pattern, retry.correct) == (2, "A_T__", True)
    asked_again = [asked for asked in game.llm.asked if asked.pattern == "A_T__"]
    assert ["Already tried and wrong: TUTOR" in asked.text for asked in asked_again] == [True]


def test_a_word_is_tried_at_most_twice_and_never_with_the_same_guess(
    run_game, sample_puzzle, by_id
):
    stubborn = {
        by_id["3A"].clue: [("ALARM", 99), ("ADIEU", 98), ("ALIBI", 97)],
        by_id["1D"].clue: [("TRAILER", 60)],  # gives 3A its A
        by_id["4D"].clue: [("BUDGET", 50)],  # gives 3A its B, after both tries are used
    }
    game = run_game(sample_puzzle, "current_affairs_fan", stubborn)
    assert [guess for word, guess in game.guesses if word == "3A"] == ["ALARM", "ADIEU"]


def test_a_miss_with_no_new_letter_is_not_retried(run_game, sample_puzzle, by_id):
    game = run_game(
        sample_puzzle, "current_affairs_fan", {by_id["2D"].clue: [("BATTER", 90), ("SPIDER", 80)]}
    )
    assert [guess for word, guess in game.guesses if word == "2D"] == ["BATTER"]


def test_low_confidence_counts_as_no_idea(run_game, sample_puzzle, by_id):
    table = {by_id["2D"].clue: [("WICKET", 24.9)], by_id["5D"].clue: [("MEDAL", 25)]}
    game = run_game(sample_puzzle, "sports_fan", table)
    assert game.guesses == [("5D", "MEDAL"), ("1D", ""), ("2D", ""), ("3A", "")]


def test_a_player_who_knows_nothing_gives_up_at_the_persona_limit(run_game, sample_puzzle):
    games = [run_game(sample_puzzle, play.persona, {}) for play in sample_puzzle.plays]
    assert [game.guesses for game in games] == [
        [(word, "") for word in ("1D", "2D", "3A", "4D", "5D", "6D")[:limit]]
        for limit in (3, 4, 6)
    ]
    sample_puzzle.plays = [game.record for game in games]
    assert all(play.gave_up for play in sample_puzzle.plays)
    assert check_full(sample_puzzle) == []


def test_the_trace_matches_the_official_record(run_game, sample_puzzle, by_id):
    game = run_game(sample_puzzle, "entertainment_fan", {by_id["3A"].clue: [("ALBUM", 90)]})
    assert [(step.word, step.guess) for step in game.trace.steps] == game.guesses
    assert sum(step.correct for step in game.trace.steps) == game.record.words_solved
