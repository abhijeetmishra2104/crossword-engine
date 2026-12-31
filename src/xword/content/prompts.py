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
VERIFY_SCHEMA = _object(supported=_YES_NO, unique=_YES_NO, tasteful=_YES_NO, problem=_TEXT)

MINE_SYSTEM = f"""You choose answers for a daily news crossword in India. You are given one news \
article. Pick up to {MAX_ANSWERS} words from it that would make good crossword answers.

First decide "sensitive". It is true when the article is mainly about death, killing, violence, \
sexual crime, an accident or a disaster. A crossword must not make a game of these. If it is true, \
return no answers.

Each answer:
- is ONE word of 3 to 9 letters, A to Z only, that appears in the article exactly in that form. \
Never join two words, never use digits, avoid abbreviations.
- is a word a reader would remember from this story and enjoy writing into a grid.
- for a person, is the surname. Use a first name only if the public knows the person by it alone \
(SACHIN, KAREENA).
- for a film, show or company with a longer name, is not one word cut out of that name.
- is not a generic word that fits any story (REPORT, PEOPLE, YEAR, MATCH, FILM, ACTOR, MINISTER).
- is never a community, religion, caste or nationality, and never a person accused of a crime.

Give two names and two ordinary words whenever the article allows. The ordinary words are the concrete, colourful \
things of the story (KAFTAN, LENTILS, TROPHY, SMASH, CYCLONE, VISA), not abstract ones. Aim for two \
answers from the headline and two that are only in the body.

For each answer give:
- "kind": "proper" for a name of a person, place, team, film or company, "common" for an ordinary \
word.
- "evidence": one or two neighbouring sentences copied from the body, letter for letter, not from \
the headline. They must contain the answer itself, show who or what it is, and hold concrete and \
interesting details that the headline does not give. Take two sentences when one holds a single \
fact. Do not shorten, join or reword them.
- "salience": 5 for the one answer the story is about, 4 or 3 when it plays a real part, 2 or 1 \
when it is a passing mention. At most one answer gets 5.

Reply with compact JSON on one line. For a sensitive article: {{"sensitive": true, "answers": []}}"""

CLUES_SYSTEM = """You write clues for a daily news crossword in India. The solvers have read the \
news. You get one answer, the headline of its story and a sentence or two of evidence from the article. \
Write three clues for the same answer, from easy to hard.

"level1", easy: someone who has seen only the headline can answer it. Say what kind of thing the \
answer is (a film, a batter, a city, a dish) and tie it to what the headline says.
"level2", fair: built on a concrete detail from the evidence that the headline does not give. Only \
someone who read the article would be sure.
"level3", tough: another detail from the evidence than level2 uses, told indirectly. Point at the answer through \
what it did, what it was used for or what followed. Leave out every name and every main word of the \
headline. It must still have a concrete hook and point to one answer: no riddles, no wordplay.

Every clue:
- is 4 to 14 words on one line, a crisp phrase, with no full stop and no question mark.
- can be swapped for the answer in a sentence: a person is described as a person, a plural as \
several things.
- uses only facts stated in the headline or the evidence. Read them carefully for who did what. \
Never add a title, a job, a place or a result that is not there.
- never contains the answer, part of it, or another form of it.
- never opens with an empty label: no "The individual who", "The person who", "The official who", \
"The title of", "The term for", "The surname of". Name the real role (batter, singer, port) or start \
with the action. Avoid the pale nouns "subject", "entity", "figure" and "performer" too.
- says he or she only if the evidence does.
- keeps to the one person or thing the answer names. When the evidence mentions several people, be \
sure the detail belongs to the answer and not to another of them.
- never mentions the headline, the article or the puzzle, and has no blanks to fill.
- does not lean on a date alone.

Good clues:
- WICKET: It fell on the last ball to seal a one-run win
- ALBUM: Surprise midnight release with 11 new songs
- MERGER: Deal turning two rival airlines into one

Two full examples:
Headline: Veteran spinner Rao retires after home Test
Evidence: Rao, who drove a milk van until he was 24, finished with 312 wickets.
Answer: RAO
level1: Veteran spinner who has played his last Test
level2: Retiring bowler who finished with 312 wickets
level3: He drove a milk van before he troubled batters

Headline: City zoo's new panda draws record crowd
Evidence: The panda, which slept through its own welcome party, gets through 14 kilos of bamboo a day.
Answer: BAMBOO
level1: Favourite food of the zoo's new panda
level2: Zoo newcomer eats 14 kilos of it a day
level3: Daily order for a guest who slept through the welcome party"""

VERIFY_SYSTEM = """You check clues for a news crossword before it is printed. You get a news \
article, a clue and its answer.

"supported": true if the article shows that the clue is a true \
description of the answer. A general fact everyone knows (Mumbai is a city) is fine. False if the \
clue states something the article does not show, or describes something other than the answer.
"unique": true if a person who knows this story would settle on this answer. False only if you can \
name another word of the same length that fits the clue and the story just as well.
"tasteful": false if the clue or its answer makes a game of a real person's illness, death, grief \
or suffering, or if the answer names somebody accused or suspected of a crime, or a victim of one. \
Ordinary politics, disputes, criticism, defeats and gossip are fine, and so is everything else.
"problem": one short sentence naming what is wrong, or an empty string when all three are true."""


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


def verify_messages(article: Article, clue: str, answer: str) -> list[dict]:
    return _chat(
        VERIFY_SYSTEM,
        f"Headline: {article.title}\n\nBody:\n{article.text}\n\n"
        f"Clue: {clue}\nAnswer: {answer} ({len(answer)} letters)",
    )
