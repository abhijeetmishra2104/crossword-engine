# A crossword engine that learns

## Key choices

- **Learning is a small statistical model.** After each round a logistic regression is refit on every (reader, word, solved) result. Its twelve weights suit 24 to 120 examples, and I can read them.
- **A planner uses that model.** It searches hundreds of legal grids and picks the words and clue levels most likely to leave all three readers on 5 or 6.
- **A short playbook holds clue advice.** The language model may edit up to eight rules.
- **The player is sealed and frozen.** It sees no answers, and its code fingerprint is logged every round.
- **One open model** (Gemma 4 26B) runs on free GPU credit.

## What I rejected

- Trying drafts on the player before publishing. That is an answer key, not learning.
- Fine-tuning: too little data.
- Letting the model draw grids or rewrite its own prompt freely: unreliable.
- Judging by the five training rounds alone: too noisy.

## What the creator learned

From the improvement log:

> A level-2 clue outside the persona's topic: 50% to 12% chance of being solved.

> A level-1 clue in the persona's topic: 50% to 88% chance of being solved.

> Out-of-topic body clues solved 12 of 43; in-topic body clues solved 18 of 20 so far.

The largest final weights: long answer -2.63, own topic +2.34, own-topic word with a harder clue +1.87, headline word outside the topic +1.20, hardest clue level -0.97. The long-answer weight rests on few words.

The playbook learned little: two rules.

## Did it improve?

Yes, on average. With rules published first, I ran the submitted creator once against the untrained one on 30 unused news days.

| | Untrained | Trained |
|---|---|---|
| Words off target per puzzle | 2.833 | 1.433 |
| Games on 5 or 6 | 44.4% | 61.1% |
| Prediction error (Brier) | 0.25 | 0.148 |

The difference is -1.4 words (95% interval -2.367 to -0.467). It was closer on 18 days, level on 7 and worse on 5. The current affairs fan did not gain, and four games in ten still miss.

An earlier three-day test did not prove it: 3.0 against 1.778 (90% interval -2.444 to 0.0). I ran that pipeline three times, fixing tasteless clues seen partly in previews of final days. Earlier differences: -2.111 and -2.556. I had also tuned clue prompts on one of those three days.

Training rounds missed by 0, 3, 9, 4 and 0 words. The final puzzles scored 5/6/5, 6/7/6 and 1/5/2, so the last missed badly.

## Where the player is unlike a real person

- It reads every article in its topic and forgets nothing.
- It knows nothing of yesterday's news or long-running stories.
- Its reading is all or nothing by topic. Real fans overlap.
- It finds notes by matching words, so a synonym can hide a fact.
- It is told right or wrong at once.
- Its general knowledge is a language model's: broader and stranger than a person's.
- It is deterministic, and never tired or lucky.
- A miss streak is its only reason to quit.

So the creator learned this player. Real readers would need their own rounds.
