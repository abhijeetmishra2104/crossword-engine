import pytest

from xword.personas import PERSONAS, readable
from xword.player.bm25 import BM25
from xword.player.chunks import Chunk, make_chunks, split_body
from xword.types import Doc


def test_the_chunk_with_the_rare_word_comes_first():
    texts = ["the team won the match", "the zeppelin landed", "the match was the best of the day"]
    assert BM25(texts).top("the zeppelin in the match", 3)[0] == 1


def test_texts_sharing_no_word_are_left_out():
    assert BM25(["red fox", "blue whale"]).top("whale", 6) == [1]
    assert BM25(["red fox"]).top("whale", 6) == []
    assert BM25([]).top("whale", 6) == []


def test_ties_keep_the_order_and_k_is_a_limit():
    assert BM25(["red fox"] * 4).top("fox", 3) == [0, 1, 2]


def test_a_headline_only_doc_is_one_chunk():
    doc = Doc(article_id="a", title="Rain stops play", text=None)
    assert make_chunks([doc]) == [Chunk("HEADLINE", "Rain stops play")]


def test_a_readable_doc_adds_its_body_with_the_headline_in_front():
    doc = Doc(article_id="a", title="Rain stops play", text="It poured. " * 120)
    headline, *body = make_chunks([doc])
    assert headline == Chunk("HEADLINE", "Rain stops play")
    assert len(body) == 3
    assert all(c.kind == "ARTICLE" and c.text.startswith("Rain stops play: ") for c in body)


def test_split_body_keeps_every_word_in_order_and_whole_sentences():
    text = "One two three. Four five six! Seven eight nine ten eleven twelve thirteen."
    pieces = split_body(text, size=6)
    assert pieces[0] == "One two three. Four five six!"
    assert " ".join(pieces) == text
    assert all(len(piece.split()) <= 6 for piece in pieces)


@pytest.mark.parametrize("persona", PERSONAS.values(), ids=lambda p: p.id)
def test_a_persona_holds_no_body_text_of_other_topics(news_day, persona):
    held = "\n".join(chunk.text for chunk in make_chunks(readable(news_day, persona)))
    for article in news_day.articles:
        assert article.title in held
        for sentence in article.text.split(". "):
            assert (sentence in held) == (article.topic == persona.topic)
