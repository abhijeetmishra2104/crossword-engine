"""Everything the creator says to the model about answers and clues."""

from collections.abc import Mapping, Sequence

from xword.types import Article, Candidate

MAX_ANSWERS = 4


def _object(**properties: dict) -> dict:
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


_TEXT = {"type": "string"}
_YES_NO = {"type": "boolean"}

MINE_SCHEMA = _object(
    sensitive=_YES_NO,
    answers={
        "type": "array",
        "maxItems": MAX_ANSWERS,
        "items": _object(
            answer=_TEXT,
            kind={"type": "string", "enum": ["proper", "common"]},
            evidence=_TEXT,
            salience={"type": "integer", "minimum": 1, "maximum": 5},
        ),
    },
)
CLUES_SCHEMA = _object(level1=_TEXT, level2=_TEXT, level3=_TEXT)
VERIFY_SCHEMA = _object(supported=_YES_NO, unique=_YES_NO, problem=_TEXT)

MINE_SYSTEM = f"""You choose answers for a daily news crossword in India. You are given one news \
article. Pick up to {MAX_ANSWERS} words from it that would make good crossword answers.

First decide "sensitive". It is true when the article is mainly about death, killing, violence, \
sexual crime, an accident or a disaster. A crossword must not make a game of these. If it is true, \
return no answers.

Each answer:
- is ONE word of 3 to 9 letters, A to Z only, that appears in the article exactly in that form. \
Never join two words, never use digits, avoid abbreviations.
- is the word a reader would remember from this story: a surname, a team, a film, a place, or the \
thing at the centre of the event (WICKET, TRAILER, MERGER, TROPHY).
- is not a generic word that fits any story (REPORT, PEOPLE, YEAR, MATCH, FILM, MINISTER).
Include at least one answer from the headline and at least one that is only in the body, when good \
ones exist. Mix names and ordinary words.

For each answer give:
- "kind": "proper" for a name of a person, place, team, film or company, "common" for an ordinary \
word.
- "evidence": ONE full sentence copied from the body, letter for letter, not from the headline. It \
must contain the answer, or be plainly about it, and hold a concrete and interesting detail that the \
headline does not give. Do not shorten or reword it.
- "salience": 5 when the story is about this answer, 3 when it plays a real part, 1 when it is a \
passing mention."""

CLUES_SYSTEM = """You write clues for a daily news crossword in India. The solvers have read the \
news. You get one answer, the headline of its story and one sentence of evidence from the article. \
Write three clues for the same answer, from easy to hard.

"level1", easy: someone who has seen only the headline can answer it. Say what kind of thing the \
answer is (a film, a batter, a city, a dish) and tie it to what the headline says.
"level2", fair: built on a concrete detail from the evidence that the headline does not give. Only \
someone who read the article would be sure.
"level3", tough: also built on a detail from the evidence, but indirect. Describe the answer by its \
role, by what it did or by what followed, and leave out the famous names that would give it away. It \
must still point to one answer: no riddles, no wordplay, no vague lines.

Every clue:
- is 4 to 14 words on one line, a phrase and not a full lesson, with no full stop and no question mark.
- matches the answer in kind and number: a clue for a person describes a person, a clue for a plural \
describes several things.
- uses only facts stated in the headline or the evidence. Never add a title, a job, a place or a \
result that is not there.
- never contains the answer, part of it, or another form of it.
- never says "this person", "this word", "the headline" or "the article", and has no blanks to fill.
- does not lean on a date alone.
- differs from the other two in the fact it uses or in the way it points.

Good clues:
- WICKET: It fell on the last ball to seal a one-run win
- ALBUM: Surprise midnight release with 11 new songs
- MERGER: Deal turning two rival airlines into one"""

VERIFY_SYSTEM = """You check clues for a news crossword before it is printed. You get a headline, a \
sentence from the article, a clue and its answer.

"supported": true if the headline and the sentence together show that the clue is a true \
description of the answer. A general fact everyone knows (Mumbai is a city) is fine. False if the \
clue states something they do not show, or describes something other than the answer.
"unique": true if a person who knows this story would settle on this answer. False only if you can \
name another word of the same length that fits the clue and the story just as well.
"problem": one short sentence naming what is wrong, or an empty string when both are true."""


def _chat(system: str, user: str) -> list[dict]:
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def mine_messages(article: Article) -> list[dict]:
    return _chat(
        MINE_SYSTEM,
        f"Topic: {article.topic}\nHeadline: {article.title}\n\nBody:\n{article.text}",
    )


def clue_messages(
    cand: Candidate, headline: str, playbook: Sequence[str],
    failed: Mapping[int, tuple[str, str]] | None = None,
) -> list[dict]:
    """The request for three clues. `failed` maps a level to its rejected clue and the reason."""
    system = CLUES_SYSTEM
    if playbook:
        lessons = "\n".join(f"- {line}" for line in playbook)
        system += f"\n\nLessons from earlier puzzles:\n{lessons}"
    user = (
        f"Headline: {headline}\nEvidence: {cand.evidence}\n"
        f"Answer: {cand.answer} ({cand.kind} word, {len(cand.answer)} letters)"
    )
    if failed:
        problems = "\n".join(
            f'- level{level} "{clue}": {reason}' for level, (clue, reason) in sorted(failed.items())
        )
        user += (
            f"\n\nAn editor rejected these clues:\n{problems}\n"
            "Write all three again, with new clues for the rejected levels."
        )
    return _chat(system, user)


def verify_messages(headline: str, evidence: str, clue: str, answer: str) -> list[dict]:
    return _chat(
        VERIFY_SYSTEM,
        f"Headline: {headline}\nSentence: {evidence}\nClue: {clue}\n"
        f"Answer: {answer} ({len(answer)} letters)",
    )
