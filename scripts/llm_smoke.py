"""Check the model server end to end and print how fast it is.

    uv run python scripts/llm_smoke.py

Reads LLM_BASE_URL, LLM_API_KEY and LLM_MODEL from the environment or, failing that, from
~/.config/crossword-engine/env. Exits non-zero if any step fails. Does not import xword.
"""

import argparse
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

import httpx

ENV_FILE = Path.home() / ".config" / "crossword-engine" / "env"
STOP_USD = 28.50
FIRST_MONTH = (2026, 12)
DEFAULT_WAIT_MINUTES = 15
ANSWER_SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string"}, "confidence": {"type": "number"}},
    "required": ["answer", "confidence"],
    "additionalProperties": False,
}


def read_settings() -> dict[str, str]:
    values: dict[str, str] = {}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text().splitlines():
            key, equals, value = line.strip().partition("=")
            if equals and not key.startswith("#"):
                values[key] = value
    return {**values, **os.environ}


def months_so_far(today: date) -> list[str]:
    year, month = FIRST_MONTH
    months = []
    while (year, month) <= (today.year, today.month):
        months.append(f"{year}-{month:02d}")
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return months


def metered_cost(settings: dict[str, str]) -> float:
    """Dollars used by the whole project, as Modal reports them."""
    total = 0.0
    for month in months_so_far(date.today()):
        result = subprocess.run(
            ["modal", "billing", "summary", "--for", month, "--json"],
            env=settings, capture_output=True, text=True, check=True, timeout=60,
        )  # fmt: skip
        total += float(json.loads(result.stdout)["metered_cost"])
    return total


def record(settings: dict[str, str], start: float, end: float) -> None:
    """Tell the shared spending guard that the GPU was awake during this run."""
    default = Path.home() / ".cache" / "crossword-engine"
    folder = Path(settings.get("XWORD_CACHE_DIR") or default).expanduser()
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "gpu_ledger.jsonl").open("a") as ledger:
        ledger.write(json.dumps({"start": start, "end": end}) + "\n")


def wait_until_ready(client: httpx.Client, limit_s: float) -> float:
    """Seconds until the server answered. Includes any time spent queueing for a free GPU."""
    start = time.monotonic()
    while True:
        try:
            # Modal holds a request for 150 s and then redirects. Holding on keeps our place in
            # the GPU queue; not following the redirects keeps the limit honest.
            response = client.get("models", follow_redirects=False, timeout=170)
            if response.status_code == 200:
                return time.monotonic() - start
            if response.status_code in (401, 403, 404):
                response.raise_for_status()
            problem = f"HTTP {response.status_code}"
        except httpx.TransportError as error:
            problem = type(error).__name__
        if time.monotonic() - start > limit_s:
            raise TimeoutError(f"the server was not ready after {limit_s:.0f} s: {problem}")
        time.sleep(3)


def ask(client: httpx.Client, model: str, prompt: str, *, max_tokens: int = 128,
        schema: dict | None = None) -> tuple[str, int]:  # fmt: skip
    """One request at temperature 0 and seed 0. Returns the reply and its token count."""
    body: dict = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0,
        "seed": 0,
    }
    if schema:
        body["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": "reply", "schema": schema, "strict": True},
        }
    response = client.post("chat/completions", json=body)
    response.raise_for_status()
    data = response.json()
    text = data["choices"][0]["message"]["content"]
    if not text:
        raise ValueError("the reply was empty")
    return text, data["usage"]["completion_tokens"]


def run_checks(client: httpx.Client, model: str, wait_s: float) -> None:
    print(f"OK   ready after {wait_until_ready(client, wait_s):.0f} s", flush=True)

    clue = "Write one crossword clue for the answer MONSOON. Reply with the clue only."
    reply, _ = ask(client, model, clue)
    print(f"OK   chat: {reply.strip()!r}", flush=True)

    question = "Which city hosts India's parliament? Give the answer and your confidence, 0 to 1."
    reply, _ = ask(client, model, question, schema=ANSWER_SCHEMA)
    data = json.loads(reply)
    confidence = data["confidence"]
    if set(data) != {"answer", "confidence"} or not isinstance(data["answer"], str):
        raise ValueError(f"the reply does not match the schema: {data}")
    if isinstance(confidence, bool) or not isinstance(confidence, int | float):
        raise ValueError(f"the reply does not match the schema: {data}")
    print(f"OK   JSON schema: {data}", flush=True)

    story = "In four sentences, describe a last-over finish in a cricket match."
    same = ask(client, model, story)[0] == ask(client, model, story)[0]
    print(f"OK   temperature 0 repeated exactly: {'yes' if same else 'NO'}", flush=True)

    words = ("RIVER", "BUDGET", "WICKET", "CINEMA", "TEMPLE", "MARKET", "SATELLITE", "ELECTION")
    prompts = [
        f"Write crossword clue set number {n + 1} for {word}: three clues, one per line."
        for n in range(4)
        for word in words
    ]
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=8) as pool:
        tokens = sum(count for _, count in pool.map(lambda p: ask(client, model, p), prompts))
    seconds = time.monotonic() - start
    print(
        f"OK   throughput: {tokens / seconds:.0f} output tokens/second "
        f"({len(prompts)} requests, 8 at a time, {tokens} tokens in {seconds:.1f} s)",
        flush=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Check the model server end to end.")
    parser.add_argument(
        "--wait-minutes", type=float, default=DEFAULT_WAIT_MINUTES,
        help="how long to wait for a GPU and a cold start (queueing for a GPU is free)",
    )  # fmt: skip
    wait_minutes = parser.parse_args().wait_minutes
    settings = read_settings()
    missing = [k for k in ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL") if not settings.get(k)]
    if missing:
        print(f"FAIL missing settings: {', '.join(missing)}")
        return 1
    base_url = settings["LLM_BASE_URL"].rstrip("/") + "/"
    on_modal = (urlparse(base_url).hostname or "").endswith(".modal.run")

    if on_modal:
        try:
            cost = metered_cost(settings)
        except Exception as error:
            print(f"FAIL could not read Modal billing, so not calling the model: {error}")
            return 1
        print(f"OK   Modal metered cost so far: ${cost:.2f}", flush=True)
        if cost >= STOP_USD:
            print(f"FAIL at or past the ${STOP_USD:.2f} stop line, not calling the model")
            return 1

    start = time.time()
    try:
        # Modal answers a slow request with a 303 to a waiting URL, so redirects must be followed.
        with httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {settings['LLM_API_KEY']}"},
            timeout=httpx.Timeout(300, connect=30),
            follow_redirects=True,
        ) as client:
            run_checks(client, settings["LLM_MODEL"], wait_minutes * 60)
    except Exception as error:
        print(f"FAIL {type(error).__name__}: {error}")
        return 1
    finally:
        if on_modal:
            record(settings, start, time.time())
    print("All steps OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
