# 10 Play page (optional)

**Goal:** one local web page where a person can play any puzzle file the engine produced, and can
watch how each persona played it. It lets the reviewers judge "would we enjoy playing this" in one
click. Nothing else in the project waits on this spec.

**Needs:** 01. **Runs beside:** anything. **Blocks:** nothing.

**Owns:** `web/`, `src/xword/web/`, `tests/web/`.

## Decisions already made

| Question | Answer | Rejected |
|---|---|---|
| Form | one self-contained `web/index.html` with inline CSS and JavaScript, opened from disk by double-click; no server, no build step, no CDN | a React app, a hosted site, anything that needs the network |
| Data | `xword web` writes `web/puzzles.js` (`window.PUZZLES = [...]`) from `outputs/final/*.json`, falling back to `assignment/sample_puzzle.json` when no outputs exist; the page also accepts a dropped `.json` file | fetching JSON (blocked on `file://`) |
| Motion | CSS transitions only, 120 to 200 ms, on cell focus and on a word turning right; honour `prefers-reduced-motion` | a motion library for a grid of 81 cells |
| Checking | "Check word" tells right or wrong for the current word, as the personas were told; "Reveal word" exists but is tucked away | auto-checking each letter |
| Persona replay | pick a persona, step through its attempts in order: the guess appears in the grid, right or wrong is marked, the miss streak counter moves, and "gave up" shows where it stopped | a static results table only |

## What the page does

- Shows the 9x9 grid with standard numbers, and across and down clue lists. Empty cells are solid.
- Click a cell or a clue to select a word; click again to switch direction; type to fill; arrows
  move; backspace goes back; Tab goes to the next word.
- Each clue shows its topic and, after the word is solved or revealed, a link to its source article.
- A puzzle picker (date and id). Progress is kept in memory only.
- A "How they played" panel: three personas, each with solved count out of 8, gave up or not, and a
  step-through replay.
- Works at 360 px wide (grid scales, clues go below) and with keyboard only. Every control has a
  visible focus ring and an accessible name.

## Design rules (the owner's standing rules; follow all of them)

Colour: split the page by the golden ratio, about 62% one calm base tone, 38% a second tone, and a
single accent used sparingly for the selected word and right answers. Dark ink on a white or very
light cool grey base; not cream.

Do **not** use any of these, which read as machine-made: arrows on every button; little dots between
words; small eyebrow labels over headings; cream backgrounds; one italic word in a headline; sparkle
icons; everything inside a card; the word "quiet"; numbered sections; pulsing green dots; blurry
glows; Instrument Serif; coloured left borders; three icon cards in a row; pills above the headline;
the word "real"; made-up statistics; two-word sentences; sections fading in on scroll; dithering.

Type: system font stack; grid letters in a monospace or tabular face, large and centred. The grid is
the page: no hero, no marketing copy. Title, date, grid, clues, replay.

## Build steps

1. `src/xword/web/build.py` and `cli.py`: `xword web` writes `web/puzzles.js`. It validates each
   file with `check_full` and skips failing files with a warning.
2. `web/index.html`: markup, styles, script. Keep the script in small functions: `numbering(grid)`
   (same scan as the checker), `renderGrid`, `renderClues`, `selectWord`, `typeLetter`, `checkWord`,
   `replayStep`.
3. Keep the pure functions (`numbering`, `checkWord`, `replayStep`) in their own
   `<script id="logic">` block inside `index.html`, with no DOM access, so the test below can
   extract and run them.
4. Open the page from disk in a browser, play the sample to the end with keyboard only, step through
   all three replays, resize to 360 px. Fix what you find.

## Tests (`tests/web/`)

- `xword web` on the official sample writes a `puzzles.js` that parses and holds 1 puzzle with 8
  words; a broken puzzle file is skipped.
- Extract the `<script id="logic">` block and run it with `node` (installed on this Mac; skip the
  test with a clear message if `node` is missing): `numbering(sample.grid)` gives the sample's ids,
  rows and cols; `checkWord` is true for the right letters and false otherwise; replaying the
  sample's sports fan gives 5 solved and a streak of 3 at the end.
- `index.html` contains no `http://` or `https://` resource reference (links to articles are built
  at run time from the data), none of the banned words "quiet" and "real" in visible text, and no
  `@import` or `<link rel="stylesheet">`.

## Acceptance

```
make test
uv run xword web && open web/index.html
```

## Commit batches

1. "Add the command that packs puzzles for the play page"
2. "Add the playable crossword grid with keyboard control"
3. "Add the persona replay panel and small-screen layout"
4. "Hand off agent 10" (handoff: what you checked by hand in the browser, anything left rough)

Then follow section 9 of the contracts.
