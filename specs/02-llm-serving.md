# 02 Model server on Modal

**Goal:** one open-weights instruct model behind an OpenAI-compatible URL, running on Modal's free
credit, that shuts itself off when idle. Creator and player both call it.

**Needs:** nothing. **Runs beside:** 01. **Blocks:** 05, 07, 08, 09.

**Owns:** `infra/`, `scripts/llm_smoke.py`, `tests/infra/`. Also writes the shared settings file
`~/.config/crossword-engine/env` (outside git).

## Facts about this machine and account

- `modal` 1.7.1 is installed. The project's workspace is **`mishrabhijeet2104`** (fresh, $30 of
  credit, usage limit $29.50, spend limit $0). The command line also has an older profile,
  `abhijeetmishra2104`, with almost no credit: never use it. Read section 10 of the contracts now.
- **Before anything else:** `modal profile list` must show a profile for the workspace
  `mishrabhijeet2104`. If it does not, stop and ask the owner to run
  `modal token new --profile mishrabhijeet2104` (it opens the browser; they must be signed in to
  that workspace) and then `modal profile activate mishrabhijeet2104`. Do not continue on the old
  profile. Export `MODAL_PROFILE=mishrabhijeet2104` for every command you run.
- **Your allowance: $1.50.** Run `modal billing summary` before you deploy and again when you
  finish, and put both numbers in the handoff.
- Prices from `modal billing rates` on 2026-12-31: L4 $0.74/hour, A10G $0.99/hour, CPU $0.047 per
  core-hour, memory $0.008 per GiB-hour.
- There is no Hugging Face token, so the model must not be gated.
- The API in this spec was true for Modal 1.x. Before writing code, read the current official vLLM
  example (search the Modal docs for "vllm inference example") and follow its shape if names changed.

## Decisions already made

| Question | Answer | Rejected |
|---|---|---|
| Server | vLLM (`vllm serve`), OpenAI-compatible, started inside `@modal.web_server` | Ollama on Modal (slower batching), TGI |
| Model | `Qwen/Qwen2.5-14B-Instruct-AWQ`, revision pinned to a commit hash | gated models (Llama, Gemma) need a token; 70B-class models blow the budget; under-8B models write weak clues |
| Allowed swap | If the docs or the Hub show a clearly better **non-gated, Apache/MIT, 12B to 32B** instruct model that fits the GPU below (for example a newer Qwen 14B), you may use it. Reasoning ("thinking") output must be switched off. Record the reason in the handoff. Spend at most 20 minutes on this. | open-ended model shopping |
| GPU | `L4` (24 GB, $0.74/hour). Only if the model does not fit or throughput is under 100 output tokens/second at 8 parallel requests: `A10G` ($0.99/hour). Nothing else, ever. If neither works, use a smaller model (`Qwen/Qwen2.5-7B-Instruct-AWQ`) on the L4 | L40S and above (at $2 to $4 an hour the $30 is gone in a day of reruns) |
| CPU and memory | request `cpu=4`, `memory=16384`; these are billed too, about $0.32/hour | the defaults of a bigger machine |
| Downloading weights | a separate CPU-only function `download()` fills the volume first (`modal run infra/modal_llm.py::download`), so no GPU minute is spent downloading 10 GB | downloading during the first GPU start |
| Scaling | `min_containers=0`, `max_containers=1`, `scaledown_window=180` seconds, function `timeout=3600` | keeping a container warm |
| Parallelism | `@modal.concurrent(max_inputs=32)`; vLLM batches the requests | one request at a time |
| Context | `--max-model-len 8192` | longer contexts (more memory, slower) |
| Structured output | vLLM guided decoding through `response_format` JSON schema | prompt-only JSON |
| Weights | cached in a Modal Volume `crossword-llm-cache` mounted at the Hugging Face cache path | re-downloading on each cold start |
| Auth | vLLM `--api-key` from Modal Secret `crossword-llm` (`VLLM_API_KEY`), created with a random value | an open endpoint |
| Served name | `--served-model-name crossword-llm` so the code never depends on the Hub id | Hub id as the name |
| App name | `crossword-llm` (the Makefile stops it by this name) | |

## Build steps

1. Create the secret once:
   `modal secret create crossword-llm VLLM_API_KEY=$(openssl rand -hex 24)` (skip if it exists; if you
   need the value again, recreate with `--force`).
   The Makefile targets `llm-up` and `llm-down` are owned by spec 01; they read `MODAL_PROFILE`
   from the shared env file through `uv run`, so also `export MODAL_PROFILE=mishrabhijeet2104` in
   your shell and say in `infra/README.md` that a reviewer uses their own workspace instead.
2. Write `infra/modal_llm.py`: image from `debian_slim` with a pinned `vllm` and `hf_transfer`; the
   volume; the function with the settings above; `subprocess.Popen` of `vllm serve <model>
   --revision <hash> --served-model-name crossword-llm --host 0.0.0.0 --port 8000
   --max-model-len 8192 --api-key $VLLM_API_KEY --seed 0`; `startup_timeout` of 15 minutes.
   Put the model id, revision and GPU in constants at the top with a comment giving the reason.
3. `modal run infra/modal_llm.py::download` (CPU only), then `uv run modal deploy infra/modal_llm.py`.
   Note the URL it prints.
4. Write `~/.config/crossword-engine/env` (create the folder; mode 600):
   ```
   LLM_BASE_URL=https://<printed-host>/v1
   LLM_API_KEY=<the secret value>
   LLM_MODEL=crossword-llm
   XWORD_GPU_USD_PER_HOUR=<GPU rate + 4 x CPU rate + 16 x memory rate, rounded up to the cent>
   MODAL_PROFILE=mishrabhijeet2104
   ```
5. Write `scripts/llm_smoke.py` (standard library plus `httpx`, does not import `xword` so it works
   before spec 01 merges). It reads that env file and:
   - first reads `modal billing summary`; if "Metered Cost" is 28.50 or more it exits without
     calling the model,
   - appends its start and end time to `~/.cache/crossword-engine/gpu_ledger.jsonl` as one line
     `{"start": <epoch>, "end": <epoch>}` so the shared spending guard counts this run,
   - waits for `/v1/models` (prints the cold-start seconds),
   - sends one chat request and prints the reply,
   - sends one JSON-schema request (`{"answer": string, "confidence": number}`) and validates it,
   - sends the same request twice at temperature 0, seed 0 and reports whether the replies match,
   - sends 32 short requests 8 at a time and prints output tokens/second,
   - exits non-zero if any step fails.
6. Write `infra/README.md`: how to deploy, stop, check spend (`modal app list`, the Modal usage
   page), what it costs per hour on the chosen GPU, how to point the project at Ollama instead
   (`ollama pull qwen2.5:7b`, set `LLM_BASE_URL=http://localhost:11434/v1`, `LLM_MODEL=qwen2.5:7b`),
   and the pinned model revision.
7. Run the smoke script **once**. If throughput or memory fails, apply the GPU row of the decisions
   table and redeploy. Stop at three deployments; after that report to the owner.
8. Leave the app deployed (it costs nothing while idle) and confirm in the Modal app list that it
   has 0 running containers three minutes after the smoke test.

## Tests

- `tests/infra/test_modal_file.py` (offline): parses `infra/modal_llm.py` as text and asserts it
  contains `min_containers=0`, `max_containers=1`, a `scaledown_window` of 300 or less, a pinned
  `--revision`, `--api-key`, a `gpu=` value that is exactly `"L4"` or `"A10G"`, and none of `L40S`,
  `A100`, `H100`, `H200`, `B200`. This is the cost guard; it
  must stay in the suite.
- `tests/infra/test_llm_live.py` (marked `live`): runs `scripts/llm_smoke.py` and expects exit 0.

## Acceptance

```
uv run python scripts/llm_smoke.py       # every step OK, tokens/second printed
uv run modal app list                    # crossword-llm deployed
uv run pytest -q tests/infra             # cost guard green (run after 01 merges if pytest is not set up yet)
```

If spec 01 has not merged when you finish, `pyproject.toml` does not exist on your branch. Do not
create one. Run tools with `uv run --with modal --with httpx --with pytest ...`.

## Commit batches

1. "Add the Modal model server with a cost guard"
2. "Add the model smoke test and serving notes"
3. "Hand off agent 02" (handoff states: model and revision, GPU, cold-start seconds, tokens/second,
   whether temperature 0 repeated exactly, dollars spent)

Then follow section 9 of the contracts.
