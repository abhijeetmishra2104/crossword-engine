# Model server

One open-weights model behind an OpenAI-compatible URL, on Modal. It sleeps when idle and costs
nothing while asleep. The creator and the player both call it.

| | |
|---|---|
| Model | `cyankiwi/gemma-4-26B-A4B-it-AWQ-4bit` (Google Gemma 4 26B-A4B, 4-bit, Apache 2.0, not gated) |
| Revision | `5c5db8a7aeabb70b27923ef56536aa5343ecbb5b` |
| Server | vLLM 0.35.0, context 8192 tokens, reasoning output off |
| GPU | A10G, 24 GB (the cheaper L4 had no free capacity on 2026-12-31) |
| Served name | `crossword-llm` |

## Deploy

The project's own workspace is `mishrabhijeet2104`. **A reviewer uses their own workspace instead:**
run `modal token new`, then leave out the first line below or put your own profile name in it.

```
export MODAL_PROFILE=mishrabhijeet2104
modal secret create crossword-llm VLLM_API_KEY=$(openssl rand -hex 24)   # once
modal run infra/modal_llm.py::download                                   # once, CPU only
make llm-up                         # or: uv run modal deploy infra/modal_llm.py
```

The secret's value cannot be read back from Modal. To change it, repeat the command with `--force`,
deploy again and update the settings file.

Put the printed URL and the key in `~/.config/crossword-engine/env` (mode 600, never in git):

```
LLM_BASE_URL=https://<printed-host>/v1
LLM_API_KEY=<the secret value>
LLM_MODEL=crossword-llm
XWORD_GPU_USD_PER_HOUR=1.31
MODAL_PROFILE=<your profile>
```

Then check it: `uv run python scripts/llm_smoke.py`.

If Modal has no free GPU, requests queue. Queueing is free. Add `--wait-minutes 90` to wait longer.
Any HTTP client must follow redirects: Modal answers a request that takes over 150 seconds, such as
one that waits for a cold start, with a 303 to a URL that holds the answer.

## Stop

```
make llm-down                       # or: uv run modal app stop crossword-llm
```

Not needed to save money between sittings: the container stops by itself 3 minutes after the last
request.

## Spend

About **$1.31 an hour while awake**, nothing while asleep: A10G $0.99, 4 CPU cores $0.19, 16 GiB of
memory $0.13 (`modal billing rates`, 2026-12-31).

- `modal billing summary`: dollars used this month
- `modal app list` and `modal container list`: what is deployed, what is running now
- the usage page: https://modal.com/settings/usage

`tests/infra/test_modal_file.py` fails if anyone keeps a container warm, allows a second one or picks
a bigger GPU.

## Use Ollama instead

No Modal account needed. Slower, and the answers will differ from the recorded runs.

```
ollama pull qwen2.5:7b
export LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=qwen2.5:7b LLM_API_KEY=ollama
```
