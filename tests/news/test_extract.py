"""Page to Article, on three cut-down pages."""

from pathlib import Path

import pytest

from xword.news.extract import clean_text, extract_article, ist_date, trim_words
from xword.news.sources import make_link

SAMPLES = Path(__file__).parent / "samples"
PAGES = {
    "cricket": ("https://indianexpress.com/article/sports/cricket/a-final-1/", "2099-03-14", "sports"),
    "film": ("https://indianexpress.com/article/entertainment/a-film-2/", "2099-03-14", "entertainment"),
    # published 20:20 UTC, which is 01:50 the next day in India
    "budget": ("https://indianexpress.com/article/india/a-plan-3/", "2099-03-15", "current_affairs"),
}


def page(name: str) -> str:
    return (SAMPLES / f"{name}.html").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", PAGES)
def test_samples_become_articles(name):
    url, day, topic = PAGES[name]
    article = extract_article(page(name), make_link(url), day)
    assert article is not None
    assert article.title and "Indian Express" not in article.title
    assert (article.published_date, article.topic) == (day, topic)
    assert len(article.text.split()) >= 120
    assert len(article.id) == 12
    for junk in ("ALSO READ", "Read More", "Click here", "Tags:", "sample tag", "t.co", "@afan"):
        assert junk not in article.text


def test_an_article_from_the_day_before_is_dropped():
    url = PAGES["cricket"][0]
    assert extract_article(page("cricket"), make_link(url), "2099-03-15") is None


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('"isAccessibleForFree": true', '"isAccessibleForFree": false'),
        ('"@type": "NewsArticle"', '"@type": "LiveBlogPosting"'),
    ],
)
def test_subscriber_and_live_pages_are_dropped(old, new):
    html = page("cricket")
    assert old in html
    assert extract_article(html.replace(old, new), make_link(PAGES["cricket"][0]), "2099-03-14") is None


def test_a_short_article_is_dropped():
    html = "<html><head><title>Short</title></head><body><article><p>Too few words.</p></article></body></html>"
    assert extract_article(html, make_link(PAGES["film"][0]), "2099-03-14") is None


def test_indian_date():
    assert ist_date("2026-12-28T23:50:00+00:00") == "2026-12-29"
    assert ist_date("2026-12-28T23:50:00Z") == "2026-12-29"
    assert ist_date("2026-12-28T23:50:00+05:30") == "2026-12-28"
    assert ist_date("2026-12-28") == "2026-12-28"
    assert ist_date("yesterday") is None


def test_cleaning_keeps_real_sentences():
    kept = [
        "He read more than forty books on the subject.",
        "The minister must read the report before Friday, she said.",
        "With PTI reporting the news first, others followed.",
        "- Akhanda: Rs 21 crore",
    ]
    junk = [
        "Must Read | Another film",
        "Memories of Blunder | Another film",
        "Written by Some One",
        "(With inputs from agencies)",
        "With PTI inputs",
        "DISCLAIMER: This article is based on information from the public domain.",
        "- Tags:",
        "- cycling news",
    ]
    assert clean_text("\n".join(kept + junk)).split("\n") == kept


def test_trimming_ends_on_a_sentence():
    assert trim_words("One two three. Four five six.", 5) == "One two three."
    assert trim_words("One two three.\nFour.", 9) == "One two three.\nFour."
