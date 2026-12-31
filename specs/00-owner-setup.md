# 00 Owner setup (you, not an agent)

Five minutes now, ten minutes at the end.

## Now, before any agent starts

1. **Cap Modal spend at the $30 credit.** Open modal.com, Settings, Usage and billing.
   - Done on 31 December: the workspace `mishrabhijeet2104` has $30.00 of credit, $0 used, usage
     limit $29.50 and spend limit $0. Leave those two limits exactly as they are.
   - **Still to do, once:** this Mac's `modal` command is signed in to your older workspace
     `abhijeetmishra2104`, which has only about $3.50 of credit left. Point it at the new one:
     ```
     modal token new --profile mishrabhijeet2104     # opens the browser; be signed in to mishrabhijeet2104
     modal profile activate mishrabhijeet2104
     modal profile current                           # must print mishrabhijeet2104
     ```
   - The code has its own stop at $28.50 for the whole project. `make budget` shows where you are;
     `modal billing summary` is Modal's own number. Expected total is about $12.
   - Do not run anything else on that workspace until this is submitted; it draws on the same $30.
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
