"""The model client: any OpenAI-compatible server, a cache keyed by the exact request, and a fake."""

import hashlib
import json
import sqlite3
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Literal, Protocol

import httpx

from xword import budget
from xword.config import Settings, get_settings

RETRY_WAITS_S = (2, 8, 30)
TIMEOUT_S = 180  # the first call may wait for a cold GPU


class LLMError(RuntimeError):
    """The model gave no usable answer to one request."""


class LLMSetupError(LLMError):
    """The server refused the key, the model name or the address, so every request would fail."""


class LLM(Protocol):
    model: str

    def chat(self, messages: list[dict], *, max_tokens: int = 512, temperature: float = 0.0,
             seed: int = 0, json_schema: dict | None = None) -> str: ...

    def chat_json(self, messages: list[dict], *, json_schema: dict, max_tokens: int = 512,
                  temperature: float = 0.0, seed: int = 0) -> dict: ...

    def map_json(self, batch: list[list[dict]], *, json_schema: dict, max_tokens: int = 512,
                 temperature: float = 0.0, seed: int = 0) -> list[dict | None]: ...


def _parse(text: str, json_schema: dict) -> dict:
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("the answer is not a JSON object")
    missing = [key for key in json_schema.get("required", []) if key not in data]
    if missing:
        raise ValueError(f"the answer is missing {', '.join(missing)}")
    return data


class _JsonCalls:
    """chat_json and map_json, built on whatever chat() a subclass provides."""

    concurrency = 1

    def chat(self, messages: list[dict], *, max_tokens: int = 512, temperature: float = 0.0,
             seed: int = 0, json_schema: dict | None = None) -> str:
        raise NotImplementedError

    def chat_json(self, messages: list[dict], *, json_schema: dict, max_tokens: int = 512,
                  temperature: float = 0.0, seed: int = 0) -> dict:
        def ask(conversation: list[dict]) -> str:
            return self.chat(conversation, max_tokens=max_tokens, temperature=temperature,
                             seed=seed, json_schema=json_schema)

        text = ask(messages)
        try:
            return _parse(text, json_schema)
        except ValueError as error:
            complaint = f"That was not valid: {error}. Answer again with only the JSON object."
        text = ask([*messages, {"role": "assistant", "content": text},
                    {"role": "user", "content": complaint}])
        try:
            return _parse(text, json_schema)
        except ValueError as error:
            raise LLMError(f"no valid JSON after a retry: {error}") from error

    def map_json(self, batch: list[list[dict]], *, json_schema: dict, max_tokens: int = 512,
                 temperature: float = 0.0, seed: int = 0) -> list[dict | None]:
        """Answers in input order, None where a request failed. Errors that would hit every
        request stop the batch and are raised; answers already received stay in the cache."""
        stopped = threading.Event()

        def one(messages: list[dict]) -> dict | None:
            if stopped.is_set():
                return None  # never returned to the caller: the error that stopped us is raised
            try:
                return self.chat_json(messages, json_schema=json_schema, max_tokens=max_tokens,
                                      temperature=temperature, seed=seed)
            except (LLMSetupError, budget.BudgetExceeded):
                stopped.set()
                raise
            except LLMError:
                return None

        with ThreadPoolExecutor(max_workers=self.concurrency) as pool:
            futures = [pool.submit(one, messages) for messages in batch]
        return [future.result() for future in futures]


class ResponseCache:
    """Answers in SQLite, shared by threads and by worktrees."""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path, timeout=30, check_same_thread=False)
        with self._db:
            self._db.execute("CREATE TABLE IF NOT EXISTS llm (key TEXT PRIMARY KEY, value TEXT)")

    def get(self, key: str) -> str | None:
        with self._lock:
            row = self._db.execute("SELECT value FROM llm WHERE key = ?", (key,)).fetchone()
        return row[0] if row else None

    def put(self, key: str, value: str) -> None:
        with self._lock, self._db:
            self._db.execute("INSERT OR REPLACE INTO llm VALUES (?, ?)", (key, value))


class HttpLLM(_JsonCalls):
    def __init__(self, settings: Settings, model: str, *,
                 transport: httpx.BaseTransport | None = None,
                 sleep: Callable[[float], None] = time.sleep):
        self.model = model
        self.concurrency = settings.concurrency
        self._url = f"{settings.llm_base_url}/chat/completions"
        self._sleep = sleep
        self._cache = None if settings.no_cache else ResponseCache(settings.cache_dir / "llm.sqlite")
        # Modal answers a request that runs past 150 s with a 303 to the address of its result.
        self._http = httpx.Client(
            headers={"Authorization": f"Bearer {settings.llm_api_key}"},
            timeout=TIMEOUT_S, follow_redirects=True, transport=transport,
        )

    def chat(self, messages: list[dict], *, max_tokens: int = 512, temperature: float = 0.0,
             seed: int = 0, json_schema: dict | None = None) -> str:
        request = [self.model, messages, max_tokens, temperature, seed, json_schema]
        key = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()
        if self._cache and (hit := self._cache.get(key)) is not None:
            return hit
        body = {"model": self.model, "messages": messages, "max_tokens": max_tokens,
                "temperature": temperature, "seed": seed}
        if json_schema is not None:
            body["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "out", "schema": json_schema, "strict": True},
            }
        text = self._request(body)
        if self._cache:
            self._cache.put(key, text)
        return text

    def _request(self, body: dict) -> str:
        """One answer from the server, retrying what may pass: timeouts, 429 and 5xx."""
        problem = ""
        for wait in (*RETRY_WAITS_S, None):
            try:
                response = self._post(body)
            except httpx.TransportError as error:
                problem = f"{type(error).__name__}: {error}"
            else:
                if response.is_success:
                    return self._content(response)
                problem = f"HTTP {response.status_code}: {response.text[:300]}"
                if response.status_code in (401, 403, 404):
                    raise LLMSetupError(f"{self._url} refused the request: {problem}")
                if response.status_code != 429 and response.status_code < 500:
                    raise LLMError(problem)
            if wait is not None:
                self._sleep(wait)
        raise LLMError(f"gave up after {len(RETRY_WAITS_S) + 1} tries: {problem}")

    def _post(self, body: dict) -> httpx.Response:
        budget.check()
        start = time.time()
        try:
            return self._http.post(self._url, json=body)
        finally:
            if budget.on_modal():
                budget.record(start, time.time())

    @staticmethod
    def _content(response: httpx.Response) -> str:
        try:
            return response.json()["choices"][0]["message"]["content"] or ""
        except (ValueError, KeyError, IndexError, TypeError) as error:
            raise LLMError(f"unexpected answer from the server: {response.text[:300]}") from error


class FakeLLM(_JsonCalls):
    """For tests and the demo: handler(messages, json_schema) returns the answer as str or dict."""

    model = "fake"

    def __init__(self, handler: Callable[[list[dict], dict | None], str | dict]):
        self._handler = handler
        self.calls = 0

    def chat(self, messages: list[dict], *, max_tokens: int = 512, temperature: float = 0.0,
             seed: int = 0, json_schema: dict | None = None) -> str:
        self.calls += 1
        answer = self._handler(messages, json_schema)
        return answer if isinstance(answer, str) else json.dumps(answer)


def get_llm(role: Literal["creator", "player"]) -> LLM:
    settings = get_settings()
    if not (settings.llm_base_url and settings.llm_api_key and settings.llm_model):
        raise LLMError(
            "no model is set up: put LLM_BASE_URL, LLM_API_KEY and LLM_MODEL in the environment, "
            "in .env or in ~/.config/crossword-engine/env (see .env.example)"
        )
    if role == "player":
        return HttpLLM(settings, settings.player_model or settings.llm_model)
    return HttpLLM(settings, settings.llm_model)
