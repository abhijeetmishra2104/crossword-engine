"""Answers the model proposes are kept only if the article proves them."""

from collections import Counter

import pytest

from tests.content.conftest import ContentLLM, article, proposal, sentence
from xword.content import mine_candidates
from xword.content.mine import MAIN_TOPICS, POOL_MAX, mine
from xword.content.text import has_word, stop_words
from xword.llm import FakeLLM, LLMError
from xword.types import Article, NewsDay

CHESS = "Schoolgirl Tara Wexlani becomes youngest chess champion"
FILM = "Space drama Lantern of Mars breaks opening day record"


def answers(day, mined) -> list[str]:
    return [c.answer for c in mine_candidates(day, ContentLLM(mined))]


def test_a_proven_answer_is_kept_with_its_details(news_day):
    line = sentence(news_day, "mango", "Wexlani")
    [cand] = mine_candidates(news_day, ContentLLM({CHESS: [proposal("mango", line, 9)]}))
    story = article(news_day, "Wexlani")
    assert (cand.answer, cand.topic, cand.article_id) == ("MANGO", "sports", story.id)
    assert (cand.in_headline, cand.evidence, cand.salience) == (False, line, 5)


@pytest.mark.parametrize("answer", ["WICKET", "AB", "TWENTY20", "THURSDAY", "ICE CREAM", "MANG"])
def test_unusable_answers_are_dropped(news_day, answer):
    assert answers(news_day, {CHESS: [proposal(answer, sentence(news_day, "mango", "Wexlani"))]}) == []


@pytest.mark.parametrize("evidence", [
    "She bought a mango from the market on her way home.", "a mango ice cream", CHESS,
])
def test_evidence_must_be_a_sentence_of_the_body(news_day, evidence):
    assert answers(news_day, {CHESS: [proposal("MANGO", evidence)]}) == []


def test_evidence_may_differ_in_spacing_and_quote_marks(news_day):
    story = article(news_day, "Wexlani")
    story.text += " “It’s  a  mango kind of day,” she said."
    assert answers(news_day, {CHESS: [proposal("MANGO", '"It\'s a mango kind of day," she said.')]})


def test_the_evidence_must_name_the_answer(news_day):
    line = sentence(news_day, "library", "Wexlani")
    assert answers(news_day, {CHESS: [proposal("MANGO", line)]}) == []
    assert answers(news_day, {CHESS: [proposal("WEXLANI", line)]}) == ["WEXLANI"]


def test_initials_need_a_headline(news_day):
    line = "The NMC wrote to every college about its empty posts."
    article(news_day, "Wexlani").text += f" {line}"
    mined = {CHESS: [proposal("NMC", line, kind="proper")]}
    assert answers(news_day, mined) == []
    news_day.articles[-1].title = "NMC raises the retirement age"
    assert answers(news_day, mined) == ["NMC"]


def test_an_illness_is_never_an_answer(news_day):
    """The clue check let "Neurological condition affecting ..." a named person through."""
    line = "His family says he also has dementia and needs constant care."
    article(news_day, "Wexlani").text += f" {line}"
    assert answers(news_day, {CHESS: [proposal("DEMENTIA", line)]}) == []


def test_a_sensitive_article_gives_nothing(news_day):
    good = proposal("MANGO", sentence(news_day, "mango", "Wexlani"))
    assert answers(news_day, {CHESS: ("sensitive", [good])}) == []


def test_quiz_articles_are_never_read(news_day):
    article(news_day, "Wexlani").section = "upsc-current-affairs/upsc-essentials"
    llm = ContentLLM()
    mine_candidates(news_day, llm)
    assert llm.calls == len(news_day.articles) - 1


def test_in_headline_looks_at_every_headline_of_the_day(news_day):
    line = sentence(news_day, "library", "Wexlani")
    news_day.articles[-1].title = "Old library reopens"
    [cand] = mine_candidates(news_day, ContentLLM({CHESS: [proposal("LIBRARY", line)]}))
    assert cand.in_headline


def test_a_repeated_answer_keeps_the_more_salient_article(news_day):
    article(news_day, "Lantern").text += " A mango tree grows in the garden on Mars."
    mined = {
        CHESS: [proposal("MANGO", sentence(news_day, "mango", "Wexlani"), 2)],
        FILM: [proposal("MANGO", "A mango tree grows in the garden on Mars.", 4)],
    }
    [cand] = mine_candidates(news_day, ContentLLM(mined))
    assert cand.article_id == article(news_day, "Lantern").id


def test_forms_of_one_word_do_not_share_a_pool(news_day):
    article(news_day, "Wexlani").text += " Two mangoes were left in the empty hall."
    assert answers(news_day, {CHESS: [
        proposal("MANGOES", "Two mangoes were left in the empty hall.", 3),
        proposal("MANGO", sentence(news_day, "mango", "Wexlani"), 4),
    ]}) == ["MANGO"]


def test_an_article_gives_its_two_best(news_day):
    line = sentence(news_day, "queen", "Wexlani")
    assert answers(news_day, {CHESS: [
        proposal("ROOK", line, 1), proposal("QUEEN", line, 5), proposal("BISHOP", line, 3),
    ]}) == ["QUEEN", "BISHOP"]


def test_an_article_gives_a_name_and_an_ordinary_word_first(news_day):
    line = sentence(news_day, "Pellam", "Wexlani")
    assert answers(news_day, {CHESS: [
        proposal("GORAV", line, 5, "proper"), proposal("PELLAM", line, 4, "proper"),
        proposal("POINTS", line, 1), proposal("CHAMPION", line, 2),
    ]}) == ["GORAV", "CHAMPION"]


def test_order_is_stable_and_by_salience(news_day, full_llm):
    first, second = mine_candidates(news_day, full_llm), mine_candidates(news_day, full_llm)
    assert first == second
    assert first == sorted(first, key=lambda c: (-c.salience, c.answer))
    assert len(first) >= 16


def test_a_big_day_is_cut_to_a_balanced_pool():
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    stories, mined = [], {}
    for t, (topic, count) in enumerate(
        [("sports", 26), ("entertainment", 26), ("current_affairs", 5), ("other", 10)]
    ):
        for i in range(count):
            words = [f"{letters[t]}{letters[i]}{end}QZ" for end in "XY"]
            line = f"Here the words {words[0].title()} and {words[1].title()} stand."
            title = f"Story {topic} {i}"
            stories.append(Article(
                id=title, url="http://x", title=title, published_date="2099-01-01", topic=topic,
                section=topic, source="x", text=line,
            ))
            mined[title] = [proposal(word, line, 5 if topic == "sports" else 2) for word in words]
    pool = mine_candidates(NewsDay(date="2099-01-01", articles=stories), ContentLLM(mined))
    counts = Counter(c.topic for c in pool)
    assert len(pool) == POOL_MAX
    assert counts == {"sports": 16, "entertainment": 16, "current_affairs": 10, "other": 6}
    assert min(counts[topic] for topic in MAIN_TOPICS) >= 8


def test_body_answers_are_not_crowded_out_by_headline_answers():
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    stories, mined = [], {}
    for i, code in enumerate(letters + letters.lower()):
        words = [f"{code.upper()}{'Q' if i < 26 else 'Z'}{end}" for end in ("XX", "YY")]
        line = f"Here the two words {words[0].title()} and {words[1].title()} stand."
        title = f"Story {i} {words[0]}"
        stories.append(Article(
            id=title, url="http://x", title=title, published_date="2099-01-01", topic="sports",
            section="sports", source="x", text=line,
        ))
        mined[title] = [proposal(words[0], line, 5), proposal(words[1], line, 2)]
    pool = mine_candidates(NewsDay(date="2099-01-01", articles=stories), ContentLLM(mined))
    assert Counter(c.in_headline for c in pool) == {True: 24, False: 24}


def test_drops_are_counted(news_day):
    tally = Counter()
    line = sentence(news_day, "mango", "Wexlani")
    mine(news_day, ContentLLM({CHESS: [proposal("WICKET", line), proposal("AB", line)]}), tally)
    assert tally["answer not in the article"] == tally["not one word of 3 to 9 letters"] == 1


def test_a_dead_model_is_an_error_not_an_empty_day(news_day):
    with pytest.raises(LLMError):
        mine_candidates(news_day, FakeLLM(lambda *_: "nonsense"))


def test_word_search_ignores_case_accents_and_parts():
    assert has_word("Beyoncé’s show", "BEYONCE")
    assert not has_word("Wickets fell", "WICKET")
    assert 250 <= len(stop_words()) <= 400
