from collections import Counter
from hashlib import sha1
from pathlib import Path

import pytest

from xword.types import NewsDay

NEWS = Path(__file__).resolve().parents[2] / "fixtures/news"


@pytest.mark.parametrize("date", ["2099-01-01", "2099-01-02"])
def test_the_made_up_days_have_the_promised_shape(date):
    day = NewsDay.model_validate_json((NEWS / f"{date}.json").read_text())
    assert day.date == date
    assert Counter(a.topic for a in day.articles) == {
        "sports": 4, "entertainment": 4, "current_affairs": 3, "other": 1,
    }
    for article in day.articles:
        assert article.published_date == date
        assert article.url.startswith("https://example.com/")
        assert article.id == sha1(article.url.encode()).hexdigest()[:12]
        assert 80 <= len(article.text.split()) <= 150


def test_the_shared_fixture_loads(news_day):
    assert news_day.date == "2099-01-01"
