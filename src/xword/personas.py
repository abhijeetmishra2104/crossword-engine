"""The three readers, and what each of them has read on a given day."""

from xword.types import Doc, NewsDay, Persona, PersonaId

PERSONAS: dict[PersonaId, Persona] = {
    "sports_fan": Persona(id="sports_fan", topic="sports", miss_limit=3),
    "entertainment_fan": Persona(id="entertainment_fan", topic="entertainment", miss_limit=4),
    "current_affairs_fan": Persona(id="current_affairs_fan", topic="current_affairs", miss_limit=6),
}


def readable(day: NewsDay, persona: Persona) -> list[Doc]:
    """Every article of the day: in full on the persona's own topic, headline only otherwise."""
    return [
        Doc(
            article_id=article.id,
            title=article.title,
            text=article.text if article.topic == persona.topic else None,
        )
        for article in day.articles
    ]
