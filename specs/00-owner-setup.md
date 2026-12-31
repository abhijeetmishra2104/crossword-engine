# 00 Owner setup (you, not an agent)

Five minutes now, ten minutes at the end.

## Now, before any agent starts

1. **Cap Modal spend at the $30 credit.** Open modal.com, Settings, Usage and billing.
   - On 31 December Modal reported **$26.46 of December's $30 already used** by earlier apps, so
     about $3.50 is left until the credit renews on 1 January. The plan spends about $2.50 of it
     today and about $10 in January.
   - If a card is on file: set the workspace budget to $30 so nothing beyond the credit can be
     charged, or remove the card. If no card is on file, Modal simply stops at $30.
   - The code has its own stop at $28.50 for the month. `make budget` shows where you are at any
     time; `modal billing summary` is Modal's own number.
   - Do not start other Modal apps of yours until this is submitted; they draw on the same credit.
2. **Nothing else to install.** Already checked on this Mac: `git` identity is
   `abhijeetmishra2104 <mishrabhijeet2104@gmail.com>`, `gh` is logged in, `uv`, `modal` and `claude`
   are installed, Modal is logged in as `abhijeetmishra2104`.

## While agents run

- Merge finished agents with `./specs/run.sh merge NN`. Read `specs/handoff/NN.md` first; it is short.
- When the day's work is done, run `make llm-down` so no GPU idles.

## At submission

1. Run `make all` once more if agent 09 says the outputs are stale, then check that
   `python assignment/check_puzzle.py submission/final-*.json` prints three `PASS` lines.
2. Play the three final puzzles yourself (`web/index.html` if spec 10 was built). Fix nothing by
   hand; if a clue is bad, tell agent 09 and it reruns.
3. Read `submission/one_page.md` and correct anything that does not sound like you.
4. Make the repo public: `gh repo edit abhijeetmishra2104/crossword-engine --visibility public --accept-visibility-change-consequences`
5. Email supan@godubdub.com from the address you applied with.
   Subject, exactly: `Crossword Assignment - <your full name>`.
   Attach or link everything listed in `submission/README.md`.
6. `make llm-down`.
