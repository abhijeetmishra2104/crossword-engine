# Improvement log

Written by the code after every round. Each cell is the number of words solved out of 8, with the creator's own prediction in brackets. The target is 5 or 6 for every reader; "words off target" adds up how far each one was from it.

| Round | News day | sports fan | entertainment fan | current affairs fan | Words off target | Plan |
|---|---|---|---|---|---|---|
| 1 | 2026-12-24 | 5 (4.0) | 6 (4.0) | 6 (4.0) | 0 | default |
| 2 | 2026-12-25 | 5 (5.5) gave up | 4 (5.8) gave up | 3 (5.7) | 3 | model |
| 3 | 2026-12-26 | 6 (5.5) | 7 (5.5) | 6 (5.4) | 1 | model |
| 4 | 2026-12-27 | 5 (5.5) | 5 (5.3) | 5 (5.3) | 0 | model |
| 5 | 2026-12-28 | 6 (5.4) | 5 (5.8) | 7 (5.5) | 1 | model |

## Round 1: news of 2026-12-24

Puzzle `round-1`. Creator version 0 made it and became version 1.

**Diagnosis.** The clues were generally well-balanced, but level 3 clues for proper nouns (2D, 5A) proved too difficult even for readers with full article access. Level 2 clues for common words (6A) were too hard for those without the specific article, while level 1 clues for proper nouns (3D, 7A) were too easy for everyone.

**What the statistical model learned**

- A level-3 clue outside the persona's topic: 50% to 7% chance of being solved.
- A level-1 clue outside the persona's topic whose answer is a name: 50% to 89% chance of being solved.
- A level-1 clue outside the persona's topic with a nine-letter answer: 50% to 78% chance of being solved.
- Out-of-topic body clues solved 4 of 10; in-topic body clues solved 4 of 5 so far.

**What changed in the clue playbook**

- No playbook change.

**Next plan.** The planner will pick words and clue levels from these new chances. Easiest kind: own-topic body-only word with a level-2 clue (91%). Hardest kind: off-topic body-only word with a level-3 clue (7%). Biggest shifts: off-topic body-only word with a level-3 clue, 50% to 7%; off-topic headline word with a level-3 clue, 50% to 7%.

```
Creator version 1: chance of solving a typical six-letter word
topic   in headline  level             sports_fan    entertainment_fan  current_affairs_fan
own     yes          1                        72%                  83%                  80%
own     yes          2                        81%                  89%                  87%
own     yes          3                        15%                  26%                  22%
own     no           1                        80%                  89%                  87%
own     no           2                        88%                  93%                  92%
own     no           3                        23%                  36%                  32%
other   yes          1                        59%                  74%                  70%
other   yes          2                        56%                  70%                  67%
other   yes          3                         5%                   9%                   8%
other   no           1                        57%                  72%                  68%
other   no           2                        53%                  68%                  65%
other   no           3                         4%                   8%                   7%
```

Player fingerprint: `2b537ec23e226c9c7759433b685c7206e262723253e2ba871506740ae25af133`

## Round 2: news of 2026-12-25

Puzzle `round-2`. Creator version 1 made it and became version 2.

**Diagnosis.** The clues were too vague for level 3 answers, leading to incorrect guesses like 'FIGHT' for 'ASHES'. Level 2 clues for proper nouns were effective, but level 1 clues for proper nouns (like 'AMBANI') were too easy, while level 2 clues for specific locations (like 'UJJAIN') were too difficult for those without the full article.

**What the statistical model learned**

- A level-1 clue outside the persona's topic whose answer is a name: 89% to 47% chance of being solved.
- A level-1 clue outside the persona's topic with a nine-letter answer: 78% to 75% chance of being solved.
- A level-3 clue outside the persona's topic: 7% to 32% chance of being solved.
- Out-of-topic body clues solved 9 of 22; in-topic body clues solved 8 of 11 so far.

**What changed in the clue playbook**

- Added r1: "Avoid overly metaphorical or abstract clues for level 3 common words to prevent incorrect guesses." [learned from 1D]
- Added r2: "For level 2 proper noun clues, ensure the identifying detail is prominent enough to be found in a headline." [learned from 6A]

**Next plan.** The planner will pick words and clue levels from these new chances. Easiest kind: own-topic headline word with a level-1 clue (96%). Hardest kind: off-topic body-only word with a level-3 clue (32%). Biggest shifts: own-topic headline word with a level-3 clue, 21% to 83%; off-topic headline word with a level-3 clue, 7% to 66%.

```
Creator version 2: chance of solving a typical six-letter word
topic   in headline  level             sports_fan    entertainment_fan  current_affairs_fan
own     yes          1                        97%                  97%                  95%
own     yes          2                        93%                  93%                  91%
own     yes          3                        84%                  85%                  80%
own     no           1                        93%                  94%                  91%
own     no           2                        87%                  87%                  83%
own     no           3                        73%                  74%                  67%
other   yes          1                        94%                  95%                  93%
other   yes          2                        84%                  85%                  79%
other   yes          3                        68%                  69%                  62%
other   no           1                        80%                  81%                  74%
other   no           2                        54%                  56%                  47%
other   no           3                        33%                  35%                  27%
```

Player fingerprint: `2b537ec23e226c9c7759433b685c7206e262723253e2ba871506740ae25af133`

## Round 3: news of 2026-12-26

Puzzle `round-3`. Creator version 2 made it and became version 3.

**Diagnosis.** The clues were generally well-balanced, but level 1 clues for proper nouns in article bodies (5D) were too difficult for readers who only saw headlines. Level 3 clues for proper nouns (1D, 3D) were appropriately challenging for those without the full article, though 3D was solved by non-specialists, suggesting it might be slightly too easy.

**What the statistical model learned**

- A level-1 clue outside the persona's topic with every letter crossed: 93% to 78% chance of being solved.
- A level-1 clue outside the persona's topic whose answer is a name: 47% to 57% chance of being solved.
- A level-1 clue in the persona's topic: 93% to 94% chance of being solved.
- Out-of-topic body clues solved 10 of 26; in-topic body clues solved 10 of 13 so far.

**What changed in the clue playbook**

- No playbook change.

**Next plan.** The planner will pick words and clue levels from these new chances. Easiest kind: own-topic headline word with a level-1 clue (95%). Hardest kind: off-topic body-only word with a level-3 clue (25%). Biggest shifts: off-topic body-only word with a level-2 clue, 53% to 35%; off-topic headline word with a level-2 clue, 83% to 68%.

```
Creator version 3: chance of solving a typical six-letter word
topic   in headline  level             sports_fan    entertainment_fan  current_affairs_fan
own     yes          1                        95%                  96%                  93%
own     yes          2                        86%                  89%                  82%
own     yes          3                        79%                  83%                  74%
own     no           1                        94%                  95%                  92%
own     no           2                        84%                  87%                  79%
own     no           3                        76%                  81%                  71%
other   yes          1                        89%                  91%                  86%
other   yes          2                        69%                  74%                  62%
other   yes          3                        58%                  64%                  51%
other   no           1                        65%                  71%                  59%
other   no           2                        34%                  41%                  29%
other   no           3                        25%                  30%                  20%
```

Player fingerprint: `2b537ec23e226c9c7759433b685c7206e262723253e2ba871506740ae25af133`

## Round 4: news of 2026-12-27

Puzzle `round-4`. Creator version 3 made it and became version 4.

**Diagnosis.** The clues were generally well-balanced, but level 3 clues for proper nouns (BAFNA, HARIS) were too difficult because they relied on specific details without enough context to narrow down the identity. Additionally, level 1 clues for proper nouns (KHAN) can lead to ambiguity if the clue is too generic, allowing wrong guesses.

**What the statistical model learned**

- A level-1 clue in the persona's topic: 94% to 96% chance of being solved.
- A level-3 clue outside the persona's topic: 25% to 20% chance of being solved.
- A level-1 clue outside the persona's topic with the answer in a headline: 89% to 89% chance of being solved.
- Out-of-topic body clues solved 10 of 33; in-topic body clues solved 12 of 15 so far.

**What changed in the clue playbook**

- Replaced r2: "For level 2 or 3 proper noun clues, provide enough context to distinguish the subject from other potential candidates." (it said: "For level 2 proper noun clues, ensure the identifying detail is prominent enough to be found in a headline.") [learned from 2A, 4D, 5A]

**Next plan.** The planner will pick words and clue levels from these new chances. Easiest kind: own-topic headline word with a level-1 clue (96%). Hardest kind: off-topic body-only word with a level-3 clue (20%). Biggest shifts: own-topic body-only word with a level-2 clue, 83% to 89%; own-topic body-only word with a level-3 clue, 76% to 81%.

```
Creator version 4: chance of solving a typical six-letter word
topic   in headline  level             sports_fan    entertainment_fan  current_affairs_fan
own     yes          1                        96%                  97%                  95%
own     yes          2                        90%                  93%                  87%
own     yes          3                        82%                  87%                  78%
own     no           1                        96%                  97%                  95%
own     no           2                        89%                  92%                  87%
own     no           3                        81%                  86%                  77%
other   yes          1                        89%                  92%                  86%
other   yes          2                        68%                  76%                  63%
other   yes          3                        52%                  61%                  46%
other   no           1                        64%                  73%                  58%
other   no           2                        32%                  41%                  27%
other   no           3                        19%                  26%                  16%
```

Player fingerprint: `2b537ec23e226c9c7759433b685c7206e262723253e2ba871506740ae25af133`

## Round 5: news of 2026-12-28

Puzzle `round-5`. Creator version 4 made it and became version 5.

**Diagnosis.** The clues were generally well-balanced, but level 3 clues for proper nouns (6D) were too obscure, even for readers with the full article, as they lacked a defining characteristic or category. Level 1 clues for proper nouns (1A) occasionally led to incorrect guesses because the context was too broad.

**What the statistical model learned**

- A level-1 clue outside the persona's topic with every letter crossed: 76% to 89% chance of being solved.
- A level-1 clue outside the persona's topic with a nine-letter answer: 64% to 77% chance of being solved.
- A level-1 clue outside the persona's topic: 65% to 64% chance of being solved.
- Out-of-topic body clues solved 13 of 39; in-topic body clues solved 12 of 15 so far.

**What changed in the clue playbook**

- Replaced r2: "For level 2 or 3 proper noun clues, provide enough context to distinguish the subject from other potential candidates, including their profession or nationality." (it said: "For level 2 or 3 proper noun clues, provide enough context to distinguish the subject from other potential candidates.") [learned from 1A, 6D]

**Next plan.** The planner will pick words and clue levels from these new chances. Easiest kind: own-topic headline word with a level-1 clue (97%). Hardest kind: off-topic body-only word with a level-3 clue (28%). Biggest shifts: off-topic body-only word with a level-3 clue, 20% to 28%; off-topic headline word with a level-2 clue, 69% to 63%.

```
Creator version 5: chance of solving a typical six-letter word
topic   in headline  level             sports_fan    entertainment_fan  current_affairs_fan
own     yes          1                        97%                  97%                  97%
own     yes          2                        88%                  89%                  86%
own     yes          3                        85%                  86%                  83%
own     no           1                        97%                  97%                  96%
own     no           2                        86%                  87%                  85%
own     no           3                        83%                  84%                  81%
other   yes          1                        86%                  87%                  85%
other   yes          2                        63%                  65%                  61%
other   yes          3                        57%                  59%                  54%
other   no           1                        64%                  66%                  61%
other   no           2                        33%                  35%                  31%
other   no           3                        28%                  30%                  26%
```

Player fingerprint: `2b537ec23e226c9c7759433b685c7206e262723253e2ba871506740ae25af133`
