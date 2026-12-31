# 07 Answers and clues

**Goal:** turn a `NewsDay` into a pool of good crossword answers, each with three clues of rising
difficulty, all provably taken from that day's news; then assemble a chosen layout into a puzzle in
the exact submission format. This is where "would we enjoy playing it" is won or lost.

**Needs:** 01, 02, 03, 04. **Blocks:** 08.

**Owns:** `src/xword/content/`, `tests/content/`.

## Decisions already made

| Question | Answer | Rejected |
|---|---|---|
| Finding answers | one model call per article proposes up to 4 answers; code then checks every claim | named-entity tools alone (miss good common words like WICKET), TF-IDF alone (dull words) |
| What an answer is | one word, `A-Z`, 3 to 9 letters, that appears as a whole word in the article's headline or body | joined phrases (`NEWDELHI`), abbreviations under 3 letters, numbers |
| Proof of source | `evidence` must be a sentence found in the article (compare after collapsing whitespace and quotes). The clue is written only from the headline and that evidence | trusting the model |
| Sensitive stories | the model flags articles mainly about death, violence, sexual crime, accidents or disasters; those give no answers | making a game out of tragedies |
| Pool size | 36 to 48 candidates per day, at least 8 from each main topic when the day allows, at most 2 per article | hundreds (clue cost), one per topic (no grid choice) |
| Clues | one call per candidate returns levels 1, 2 and 3 together, so they stay distinct | three calls |
| Level 1 | answerable from the headline alone; says what kind of thing the answer is | |
| Level 2 | built on a detail that is only in the article body | |
| Level 3 | a body detail, phrased indirectly (description, role, consequence), never a riddle with no anchor | cryptic wordplay (unfair in a news quiz) |
| Clue shape | 4 to 14 words, one line, no "this person", no question marks unless it is a pun, no dates as the only hook, no answer or its obvious forms | fill-in-the-blank for everything |
| Leak check | `xword.validate.clue_leaks` (the checker's rule), plus: the clue must not contain the answer's stem (first `max(4, len-2)` letters) as a whole-word prefix | checking only at the end |
| Checking the final 8 | one model call per chosen clue: given the headline, the evidence and the clue, is the answer supported, and is another answer equally good? | checking all 140 clues |
| Playbook | the creator's learned rules (a list of short strings) are added to the clue-writing prompt under "Lessons from earlier puzzles" | ignoring them |

## Build steps

1. `prompts.py`: three prompts with JSON schemas.
   - **Mine**: input headline, body, topic. Output
     `{"sensitive": bool, "answers": [{"answer", "kind": "proper"|"common", "evidence", "salience": 1-5}]}`.
     Guidance in the prompt: prefer the word a reader would remember from this story (a surname, a
     team, a film, a place, a thing at the centre of the event); salience 5 = the story is about it,
     1 = passing mention; no generic words (`REPORT`, `PEOPLE`, `YEAR`).
   - **Clues**: input headline, evidence, answer, kind, playbook lines. Output
     `{"level1", "level2", "level3"}`. Include the level definitions, the shape rules and three good
     examples in the style of the official sample ("It fell on the last ball to seal a one-run win"
     for WICKET).
   - **Verify**: output `{"supported": bool, "unique": bool, "problem": string}`.
2. `mine.py`: `mine_candidates(day, llm)`.
   Batch all articles through `llm.map_json`. Then in code: upper-case; regex; whole-word presence in
   the article; evidence found in the article; stop-list (`content/stoplist.txt`: common English
   function words, weekdays, months, generic news words, about 300 entries); drop sensitive
   articles; set `in_headline` by whole-word search across **all** headlines of the day; set `topic`
   from the article; keep the highest-salience article for a repeated answer; cap 2 per article;
   balance topics; sort by salience then answer for stable output.
3. `clues.py`: `write_clues(cands, day, playbook, llm)`. Batch; for each level run the shape and leak
   checks; a failed level is retried once with the failure named, then dropped (the candidate keeps
   the levels that passed; a candidate with no clue is removed). Level 2 and 3 must not be word-for-
   word headline restatements: reject when 70% or more of the clue's content words are in the headline.
4. `assemble.py`: `assemble(puzzle_id, day, layout, levels, cands) -> Puzzle`: one `Word` per
   placement with `id`, `direction`, `row`, `col` from the layout, the clue at the chosen level,
   `topic`, and `source` = the article's `title`, `url`, `published_date`. Must return a puzzle for
   which `check_structure` is empty; otherwise raise with the errors.
5. `verify.py`: `verify_clues(puzzle, day, llm) -> dict[word_id, problem]`, empty when all 8 pass.
6. `cache.py`: mined candidates with clues are saved per day and playbook hash under
   `$XWORD_CACHE_DIR/content/` so a rerun costs nothing.
7. `cli.py`: `xword content --date D [--show 15]` prints the pool: answer, topic, kind,
   in_headline, salience and the three clues.
8. **Quality pass on real news (one sitting, time-box 45 minutes, allowance in section 10 of the
   contracts; run `uv run xword budget` before and after).** Run the command on 2026-12-21 and
   2026-12-24. Read every clue. Fix the prompts until, by your own count over 40 clues: at least 90%
   are factually supported, no clue leaks, level 3 is noticeably harder than level 1, and at least
   half make you want to solve them. Paste 10 examples (good and bad) in the handoff.

## Tests (`tests/content/`)

Offline with `FakeLLM`, on the fixture day:

- Mining drops: an answer not in the article; evidence not in the article; `AB`; `TWENTY20`; a
  stop-list word; every answer from an article flagged sensitive.
- `in_headline` is true for an answer that appears only in a different article's headline.
- A repeated answer keeps the higher-salience article; no article gives more than 2; output order is
  stable across runs.
- Clue checks: a clue containing the answer is rejected; "Past art sale" is rejected for `START`;
  a 3-word clue and a 20-word clue are rejected; a level-2 clue that restates the headline is
  rejected; a failed level is retried exactly once (count the fake's calls).
- The playbook lines appear in the clue prompt.
- `assemble` on a layout from `generate_layouts` over the fixture pool returns a puzzle with 8 words,
  `check_structure` empty, every `source.published_date` equal to the day, and (with three dummy
  plays produced by a referee that submits nothing right) `check_full` empty.
- `verify_clues` returns the word ids the fake marks unsupported.

Live (marked `live`): mining 2026-12-24 gives at least 30 candidates with at least 6 per main topic;
every answer is in its article; no clue leaks; assembling the best layout passes `check_structure`.

## Acceptance

```
make test
uv run pytest -q -m live tests/content
uv run xword content --date 2026-12-24 --show 15
```

## Commit batches

1. "Add answer mining from articles with source checks"
2. "Add three-level clue writing with leak and shape checks"
3. "Assemble layouts into puzzles in the submission format"
4. "Add clue verification, the content cache and the content command"
5. "Tune the prompts on real news days"
6. "Hand off agent 07" (handoff: pool sizes per day, share of clues rejected by each check, the 10
   example clues, dollars spent)

Then follow section 9 of the contracts.
