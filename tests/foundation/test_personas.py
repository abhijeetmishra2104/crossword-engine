from xword.personas import PERSONAS, readable
from xword.types import Article, NewsDay


def test_limits():
    assert {p.id: (p.topic, p.miss_limit) for p in PERSONAS.values()} == {
        "sports_fan": ("sports", 3),
        "entertainment_fan": ("entertainment", 4),
        "current_affairs_fan": ("current_affairs", 6),
    }


def test_full_text_only_on_the_personas_own_topic():
    topics = ["sports", "entertainment", "current_affairs", "other"]
    day = NewsDay(date="2099-01-01", articles=[
        Article(
            id=topic, url=f"https://example.com/{topic}", title=f"{topic} title",
            published_date="2099-01-01", topic=topic, section=topic, source="example.com",
            text=f"{topic} body",
        )
        for topic in topics
    ])
    for persona in PERSONAS.values():
        docs = readable(day, persona)
        assert [d.title for d in docs] == [f"{t} title" for t in topics]
        assert {d.article_id: d.text for d in docs if d.text} == {
            persona.topic: f"{persona.topic} body"
        }
