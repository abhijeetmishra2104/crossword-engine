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

The largest final weights: long answer -2.63, own topic +2.34, own-topic word with a harder clue +1.87, headline word outside the topic +1.20, hardest clue level -0.97. I trust the topic effect; the long-answer weight rests on few words.

The playbook learned little: two rules, one of them rewritten twice.

## Did it improve?

Probably, but this run does not prove it. The untrained and trained creators each made nine puzzles, on three days outside the training rounds, with matching seeds.

| | Untrained | Trained |
|---|---|---|
| Words off target per puzzle | 3.0 | 1.778 |
| Games on 5 or 6 | 40.7% | 40.7% |
| Prediction error (Brier) | 0.25 | 0.161 |

The difference is -1.222 words, with a 90% interval from -2.444 to 0.0, which includes zero. Misses got smaller, not rarer. Training rounds missed by 0, 3, 9, 4 and 0 words. The three final puzzles scored 5/6/5, 6/7/6 and 1/5/2, so the last one missed badly.

I ran everything three times, fixing tasteless clues between. The earlier differences were -2.111 and -2.556, both clear of zero. I submit the last because I stand behind its clues. Five rounds depend heavily on luck. I had also tuned clue prompts on one of these days.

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
