# Improvement log

Written by the code after every round. Each cell is the number of words solved out of 8, with the creator's own prediction in brackets. The target is 5 or 6 for every reader; "words off target" adds up how far each one was from it.

| Round | News day | sports fan | entertainment fan | current affairs fan | Words off target | Plan |
|---|---|---|---|---|---|---|
| 1 | 2026-12-24 | 6 (4.0) | 6 (4.0) | 5 (4.0) | 0 | default |
| 2 | 2026-12-25 | 6 (5.7) | 4 (5.6) gave up | 8 (5.4) | 3 | model |
| 3 | 2026-12-26 | 2 (5.4) gave up | 2 (5.0) gave up | 2 (5.5) gave up | 9 | model |
| 4 | 2026-12-27 | 3 (5.4) gave up | 5 (5.1) | 3 (5.4) | 4 | model |
| 5 | 2026-12-28 | 6 (5.6) | 6 (4.8) | 5 (5.1) | 0 | model |

## Round 1: news of 2026-12-24

Puzzle `round-1`. Creator version 0 made it and became version 1.

**Diagnosis.** The clues were generally well-calibrated for the readers' specific interests. However, level 2 clues for proper nouns (1D) can be ambiguous if the clue is too generic, leading to incorrect guesses. Level 3 clues for common words (6D) are highly effective, but level 3 clues for acronyms (4A) can be solved by anyone if the detail is distinct enough.

**What the statistical model learned**

- A level-2 clue outside the persona's topic: 50% to 12% chance of being solved.
- A level-1 clue in the persona's topic: 50% to 88% chance of being solved.
- A level-2 clue in the persona's topic: 50% to 78% chance of being solved.
- Out-of-topic body clues solved 3 of 10; in-topic body clues solved 5 of 5 so far.

**What changed in the clue playbook**

- Added r1: "When writing level 2 clues for proper nouns, ensure the descriptor is specific enough to avoid common misidentifications." [learned from 1D]

**Answers dropped before publishing, because the clue check failed**

- AVATAR: the clue gives away 5D
- DHOLAKIA: The clue describes Sayani Gupta's reaction, not Rahul Dholakia's.
- JAISWAL: another answer fits as well

**Next plan.** The planner will pick words and clue levels from these new chances. Easiest kind: own-topic headline word with a level-3 clue (95%). Hardest kind: off-topic body-only word with a level-2 clue (12%). Biggest shifts: own-topic headline word with a level-3 clue, 50% to 95%; own-topic headline word with a level-1 clue, 50% to 94%.

```
Creator version 1: chance of solving a typical six-letter word
topic   in headline  level             sports_fan    entertainment_fan  current_affairs_fan
own     yes          1                        96%                  94%                  93%
own     yes          2                        91%                  88%                  87%
own     yes          3                        96%                  94%                  94%
own     no           1                        90%                  87%                  86%
own     no           2                        82%                  76%                  76%
own     no           3                        91%                  88%                  88%
other   yes          1                        76%                  68%                  68%
other   yes          2                        27%                  20%                  20%
other   yes          3                        46%                  37%                  36%
other   no           1                        61%                  52%                  51%
other   no           2                        15%                  11%                  11%
other   no           3                        29%                  22%                  22%
```

Player fingerprint: `2b537ec23e226c9c7759433b685c7206e262723253e2ba871506740ae25af133`

## Round 2: news of 2026-12-25

Puzzle `round-2`. Creator version 1 made it and became version 2.

**Diagnosis.** The entertainment fan struggled because level 1 clues for proper nouns (2A) were too vague, and level 2 clues for common words (7A) were too easy. The current affairs fan solved everything because level 2 clues for proper nouns (2D) and common words (6D) were accessible via their full article access.

**What the statistical model learned**

- A level-1 clue outside the persona's topic with a nine-letter answer: 47% to 70% chance of being solved.
- A level-1 clue outside the entertainment fan's topic: 52% to 44% chance of being solved.
- A level-1 clue outside the persona's topic whose answer is a name: 73% to 60% chance of being solved.
- Out-of-topic body clues solved 6 of 16; in-topic body clues solved 8 of 8 so far.

**What changed in the clue playbook**

- No playbook change.

**Next plan.** The planner will pick words and clue levels from these new chances. Easiest kind: own-topic headline word with a level-3 clue (98%). Hardest kind: off-topic body-only word with a level-2 clue (34%). Biggest shifts: off-topic headline word with a level-2 clue, 22% to 64%; off-topic headline word with a level-3 clue, 40% to 70%.

```
Creator version 2: chance of solving a typical six-letter word
topic   in headline  level             sports_fan    entertainment_fan  current_affairs_fan
own     yes          1                        96%                  88%                  96%
own     yes          2                        98%                  94%                  98%
own     yes          3                        98%                  95%                  99%
own     no           1                        92%                  80%                  93%
own     no           2                        96%                  90%                  97%
own     no           3                        97%                  92%                  98%
other   yes          1                        90%                  75%                  91%
other   yes          2                        72%                  46%                  75%
other   yes          3                        77%                  53%                  80%
other   no           1                        70%                  44%                  73%
other   no           2                        40%                  18%                  44%
other   no           3                        47%                  23%                  51%
```

Player fingerprint: `2b537ec23e226c9c7759433b685c7206e262723253e2ba871506740ae25af133`

## Round 3: news of 2026-12-26

Puzzle `round-3`. Creator version 2 made it and became version 3.

**Diagnosis.** The clues were too difficult for readers with full article access. Level 3 clues often relied on obscure biographical details or indirect descriptions that failed to trigger the answer, even when the topic was known. Level 2 clues for proper nouns were too vague, providing only job titles or ages which lack sufficient identifying power.

**What the statistical model learned**

- A level-1 clue outside the persona's topic with a nine-letter answer: 70% to 16% chance of being solved.
- A level-1 clue outside the persona's topic with every letter crossed: 47% to 31% chance of being solved.
- A level-3 clue outside the persona's topic: 40% to 9% chance of being solved.
- Out-of-topic body clues solved 8 of 31; in-topic body clues solved 12 of 14 so far.

**What changed in the clue playbook**

- Replaced r1: "When writing level 2 clues for proper nouns, include a unique identifier (like a specific role or achievement) to prevent ambiguity." (it said: "When writing level 2 clues for proper nouns, ensure the descriptor is specific enough to avoid common misidentifications.") [learned from 1D, 2D]

**Answers dropped before publishing, because the clue check failed**

- PATEL: The clue describes Axar Patel himself, rather than his partner.

**Next plan.** The planner will pick words and clue levels from these new chances. Easiest kind: own-topic headline word with a level-2 clue (94%). Hardest kind: off-topic body-only word with a level-3 clue (9%). Biggest shifts: off-topic body-only word with a level-3 clue, 40% to 9%; off-topic headline word with a level-3 clue, 70% to 39%.

```
Creator version 3: chance of solving a typical six-letter word
topic   in headline  level             sports_fan    entertainment_fan  current_affairs_fan
own     yes          1                        94%                  84%                  95%
own     yes          2                        97%                  90%                  97%
own     yes          3                        93%                  82%                  94%
own     no           1                        84%                  63%                  85%
own     no           2                        90%                  74%                  91%
own     no           3                        82%                  59%                  83%
other   yes          1                        81%                  58%                  83%
other   yes          2                        63%                  36%                  66%
other   yes          3                        46%                  22%                  49%
other   no           1                        38%                  17%                  41%
other   no           2                        20%                   7%                  22%
other   no           3                        11%                   4%                  12%
```

Player fingerprint: `2b537ec23e226c9c7759433b685c7206e262723253e2ba871506740ae25af133`

## Round 4: news of 2026-12-27

Puzzle `round-4`. Creator version 3 made it and became version 4.

**Diagnosis.** The level 1 clues for proper nouns were too specific to the article content (e.g., specific prize lists or political affiliations), making them impossible for readers who only saw the headlines. Conversely, level 3 clues for common words were too vague, failing to provide enough context for non-specialists.

**What the statistical model learned**

- A level-3 clue outside the persona's topic: 9% to 11% chance of being solved.
- A level-2 clue outside the persona's topic: 16% to 17% chance of being solved.
- A level-1 clue in the persona's topic with the answer in a headline: 91% to 87% chance of being solved.
- Out-of-topic body clues solved 8 of 35; in-topic body clues solved 14 of 16 so far.

**What changed in the clue playbook**

- Replaced r1: "When writing level 1 clues for proper nouns, ensure the clue relies on information present in the headline to be solvable by all readers." (it said: "When writing level 2 clues for proper nouns, include a unique identifier (like a specific role or achievement) to prevent ambiguity.") [learned from 3D, 6D, 7A]

**Next plan.** The planner will pick words and clue levels from these new chances. Easiest kind: own-topic headline word with a level-2 clue (95%). Hardest kind: off-topic body-only word with a level-3 clue (11%). Biggest shifts: off-topic headline word with a level-1 clue, 74% to 59%; own-topic body-only word with a level-3 clue, 75% to 84%.

```
Creator version 4: chance of solving a typical six-letter word
topic   in headline  level             sports_fan    entertainment_fan  current_affairs_fan
own     yes          1                        90%                  80%                  91%
own     yes          2                        96%                  92%                  96%
own     yes          3                        93%                  87%                  94%
own     no           1                        81%                  66%                  83%
own     no           2                        92%                  85%                  93%
own     no           3                        88%                  77%                  89%
other   yes          1                        65%                  46%                  67%
other   yes          2                        55%                  36%                  58%
other   yes          3                        42%                  25%                  45%
other   no           1                        27%                  14%                  29%
other   no           2                        20%                  10%                  22%
other   no           3                        13%                   6%                  14%
```

Player fingerprint: `2b537ec23e226c9c7759433b685c7206e262723253e2ba871506740ae25af133`

## Round 5: news of 2026-12-28

Puzzle `round-5`. Creator version 4 made it and became version 5.

**Diagnosis.** The clues were generally well-balanced, but level 1 clues for proper nouns occasionally allowed for incorrect guesses (7A) because the clue provided a description that could apply to multiple famous figures. Level 2 clues for non-specialists (2D) were too difficult because they relied on specific details not present in headlines.

**What the statistical model learned**

- A level-1 clue outside the persona's topic with every letter crossed: 20% to 27% chance of being solved.
- A level-1 clue outside the persona's topic with a nine-letter answer: 11% to 7% chance of being solved.
- A level-2 clue in the persona's topic: 90% to 92% chance of being solved.
- Out-of-topic body clues solved 12 of 43; in-topic body clues solved 18 of 20 so far.

**What changed in the clue playbook**

- Added r2: "For level 1 clues involving proper nouns, ensure the description is specific enough to exclude other famous figures with the same role or title." [learned from 7A]

**Next plan.** The planner will pick words and clue levels from these new chances. Easiest kind: own-topic headline word with a level-2 clue (96%). Hardest kind: off-topic body-only word with a level-3 clue (9%). Biggest shifts: off-topic headline word with a level-2 clue, 50% to 58%; off-topic headline word with a level-1 clue, 59% to 65%.

```
Creator version 5: chance of solving a typical six-letter word
topic   in headline  level             sports_fan    entertainment_fan  current_affairs_fan
own     yes          1                        87%                  80%                  88%
own     yes          2                        97%                  95%                  97%
own     yes          3                        94%                  91%                  95%
own     no           1                        76%                  63%                  77%
own     no           2                        94%                  89%                  94%
own     no           3                        88%                  81%                  89%
other   yes          1                        69%                  56%                  71%
other   yes          2                        62%                  48%                  64%
other   yes          3                        46%                  32%                  48%
other   no           1                        23%                  14%                  24%
other   no           2                        18%                  11%                  19%
other   no           3                        10%                   6%                  11%
```

Player fingerprint: `2b537ec23e226c9c7759433b685c7206e262723253e2ba871506740ae25af133`
