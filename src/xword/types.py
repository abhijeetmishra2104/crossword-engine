"""Data types shared by every part of the engine. Frozen: see the change rule in the contracts."""

import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator

Topic = Literal["sports", "entertainment", "current_affairs", "other"]
PersonaId = Literal["sports_fan", "entertainment_fan", "current_affairs_fan"]
Direction = Literal["across", "down"]
Level = Literal[1, 2, 3]            # 1 gimme, 2 fair, 3 tough
Kind = Literal["proper", "common"]


def grid_shape_ok(grid: list[str]) -> bool:
    return len(grid) == 9 and all(re.fullmatch(r"[A-Z#]{9}", row) for row in grid)


class Persona(BaseModel):
    id: PersonaId
    topic: Topic                     # the one topic it reads in full
    miss_limit: int                  # 3, 4, 6

# ---- news -------------------------------------------------------------
class Article(BaseModel):
    id: str                          # first 12 hex chars of sha1(url)
    url: str
    title: str
    published_date: str              # YYYY-MM-DD in IST
    topic: Topic
    section: str                     # the publisher's own section, e.g. "sports/cricket"
    source: str                      # domain, e.g. "indianexpress.com"
    text: str                        # cleaned body, no title

class NewsDay(BaseModel):
    date: str
    articles: list[Article]

class Doc(BaseModel):                # what one persona may read
    article_id: str
    title: str
    text: str | None                 # None means headline only

# ---- creator side -----------------------------------------------------
class Candidate(BaseModel):
    answer: str = Field(pattern=r"^[A-Z]{3,9}$")  # unique within a day
    article_id: str
    topic: Topic
    kind: Kind
    in_headline: bool                # answer appears in ANY headline of that day
    evidence: str                    # sentence copied from the article that supports the clues
    salience: int = Field(ge=1, le=5)
    clues: dict[int, str] = {}       # level -> clue, filled by the clue writer

class Placement(BaseModel):
    id: str                          # "3A"
    answer: str
    direction: Direction
    row: int                         # 1-based
    col: int

class Layout(BaseModel):
    grid: list[str]                  # 9 strings of 9, A-Z or '#'
    placements: list[Placement]      # exactly 8, in id order as the checker numbers them
    crossed: dict[str, int]          # answer -> how many of its letters are shared
    score: float                     # layout quality, higher is better

    @field_validator("grid")
    @classmethod
    def _grid_is_9x9(cls, grid: list[str]) -> list[str]:
        if not grid_shape_ok(grid):
            raise ValueError("grid must be 9 strings of 9 characters, A-Z or #")
        return grid

class WordMeta(BaseModel):           # the creator's private notes about one word
    word_id: str
    answer: str
    article_id: str
    topic: Topic
    level: Level
    kind: Kind
    in_headline: bool
    length: int
    checked_ratio: float             # crossed letters / length

# ---- the submitted format (keys match the sample exactly) --------------
class Source(BaseModel):
    title: str
    url: str
    published_date: str

class Word(BaseModel):
    id: str
    direction: Direction
    row: int
    col: int
    answer: str
    clue: str
    topic: Topic
    source: Source

class Attempt(BaseModel):
    word: str
    guess: str

class Play(BaseModel):
    persona: PersonaId
    attempts: list[Attempt]
    gave_up: bool
    words_solved: int

class Puzzle(BaseModel):
    puzzle_id: str
    news_date: str
    grid: list[str]
    words: list[Word]
    plays: list[Play] = []

# ---- what the player sees ---------------------------------------------
class PublicWord(BaseModel):
    id: str
    direction: Direction
    row: int
    col: int
    length: int
    clue: str

class PublicPuzzle(BaseModel):
    puzzle_id: str
    news_date: str
    mask: list[str]                  # 9 strings of 9: '.' letter cell, '#' empty
    words: list[PublicWord]

class TraceStep(BaseModel):          # debugging only; the creator never reads this
    word: str
    guess: str
    correct: bool
    confidence: float
    pattern: str                     # e.g. "W_C__T"
    attempt_no: int

class PlayTrace(BaseModel):
    persona: PersonaId
    steps: list[TraceStep]
    llm_calls: int
    player_fingerprint: str
