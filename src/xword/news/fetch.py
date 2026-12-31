"""A polite downloader: one request a second per host, few retries, every page kept on disk."""

import hashlib
import os
import time
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from xword.config import get_settings

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36"
)
TIMEOUT_S = 20.0
RETRIES = 2
GAP_S = 1.0


class FetchError(RuntimeError):
    """A page could not be downloaded."""


def write_text(path: Path, text: str) -> None:
    """Write in one step, because every worktree shares the cache folder."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    partial.write_text(text, encoding="utf-8")
    partial.replace(path)


class Downloader:
    def __init__(
        self,
        cache_dir: Path | None = None,
        *,
        refresh: bool = False,
        transport: httpx.BaseTransport | None = None,
        gap_s: float = GAP_S,
    ):
        self.folder = (cache_dir or get_settings().cache_dir) / "html"
        self.refresh = refresh
        self.gap_s = gap_s
        self._last: dict[str, float] = {}
        self._client = httpx.Client(
            headers={"User-Agent": USER_AGENT, "Accept-Language": "en-IN,en;q=0.9"},
            timeout=TIMEOUT_S,
            follow_redirects=True,
            transport=transport,
        )

    def path_for(self, url: str) -> Path:
        return self.folder / f"{hashlib.sha1(url.encode()).hexdigest()}.html"

    def get(self, url: str, *, cached: bool = True) -> str:
        """The page body. `cached=False` is for listings, which grow during the day."""
        path = self.path_for(url)
        if cached and not self.refresh and path.is_file():
            return path.read_text(encoding="utf-8")
        body = self._download(url)
        if cached:
            write_text(path, body)
        return body

    def _wait_turn(self, host: str) -> None:
        if host in self._last:
            time.sleep(max(0.0, self._last[host] + self.gap_s - time.monotonic()))
        self._last[host] = time.monotonic()

    def _download(self, url: str) -> str:
        problem = ""
        for attempt in range(RETRIES + 1):
            if attempt:
                time.sleep(self.gap_s * 2**attempt)
            self._wait_turn(urlsplit(url).netloc)
            try:
                response = self._client.get(url)
            except httpx.TransportError as error:
                problem = repr(error)
                continue
            if response.is_success:
                return response.text
            problem = f"HTTP {response.status_code}"
            if response.status_code != 429 and response.status_code < 500:
                break  # asking again will not change the answer
        raise FetchError(f"{url}: {problem}")
