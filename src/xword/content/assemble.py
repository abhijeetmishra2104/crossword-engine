"""Turn a chosen layout and its clue levels into a puzzle in the submission format."""

from collections.abc import Mapping, Sequence

from xword.types import Candidate, Layout, NewsDay, Puzzle, Source, Word
from xword.validate import check_structure


def assemble(
    puzzle_id: str, day: NewsDay, plan_layout: Layout, levels: Mapping[str, int],
    cands: Sequence[Candidate],
) -> Puzzle:
    """An unplayed puzzle that passes every rule except the plays. Raises ValueError otherwise."""
    pool = {cand.answer: cand for cand in cands}
    articles = {article.id: article for article in day.articles}
    words = []
    for place in plan_layout.placements:
        cand = pool.get(place.answer)
        if cand is None:
            raise ValueError(f"{place.answer} is not among the candidates")
        level = levels.get(place.answer)
        if not cand.clues.get(level):
            raise ValueError(f"{place.answer} has no clue at level {level}")
        article = articles.get(cand.article_id)
        if article is None:
            raise ValueError(f"{place.answer} comes from an article that is not in {day.date}")
        words.append(Word(
            id=place.id, direction=place.direction, row=place.row, col=place.col,
            answer=place.answer, clue=cand.clues[level], topic=cand.topic,
            source=Source(title=article.title, url=article.url,
                          published_date=article.published_date),
        ))
    puzzle = Puzzle(puzzle_id=puzzle_id, news_date=day.date, grid=plan_layout.grid, words=words)
    if errors := check_structure(puzzle):
        raise ValueError(f"{puzzle_id} breaks the rules: {'; '.join(errors)}")
    return puzzle
