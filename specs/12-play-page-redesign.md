# 12 Play page redesign

**Goal:** the play page should feel like a finished game that belongs beside dubdub's app, and make
the idea behind the project clear: three fans, each strong in one topic, playing the puzzle you played.

**Needs:** 10. **Runs beside:** 11. **Owns:** `web/index.html`, `tests/web/`.

## Reference

`dubdubgo.com` is a parked domain that is for sale. The company's site is `www.godubdub.com`.
Taken from it: near-black base (`#111111`), raised surface (`#1b1b1b`), one orange (`#f96922`), bold
rounded sans type, buttons with a solid darker base that press down, a colour for each topic.
Not taken: the logo, the mascot, artwork or wording. The page must not pass as dubdub's own.

## Decisions

| Question | Answer |
|---|---|
| Form | still one file, opened from disk, nothing from the network |
| Grid | letter cells are light tiles; empty cells are barely lighter than the dark base. No black squares |
| Selected word | pale orange tiles, solid orange for the current letter |
| Solved word | its tiles take the topic's colour: sports blue, entertainment pink, current affairs green, other grey |
| Orange | only for where you are and the main button |
| Current clue | a large bar directly above the grid, with previous and next |
| Puzzles | the packed days as a row of tabs |
| Progress | your own row at the top of the score table: one square per word, in the topic's colour once solved |
| End of game | your score beside the three fans' scores on the same puzzle, and a way to watch each of them |
| Replay | stays, and can play by itself as well as step |
| Motion | 120 to 220 ms, only as a response to an action: key press, right word, wrong word. None with reduced motion |

## Rules that still hold

All the owner's rules in spec 10 hold, except the light base, which this request replaces. So: no eyebrow
labels, no dots between words, no arrows on every button, no sparkles, no glows or gradients, no
italic word in a headline, no card around everything, no numbered sections, no coloured left borders, no fading in on
scroll, no made-up numbers, no marketing copy. No purple.

## Must still work

- Everything spec 10 lists: keyboard only, phone typing, check, reveal, dropped files, replays.
- Text contrast of at least 4.5 to 1, a visible focus ring, accessible names, 44 px touch targets.
- 1440, 1024, 768, 390 and 320 px wide with nothing running off the side.
- The `<script id="logic">` block with the same functions, run by the same tests.

## Tests

The existing page tests pass unchanged. New: the score comparison, the progress count, and contrast
of every text and tile colour pair, worked out from the colours in the file.

## Commit batches

1. "Write the spec for the play page redesign"
2. "Redesign the play page"
3. "Hand off spec 12"
