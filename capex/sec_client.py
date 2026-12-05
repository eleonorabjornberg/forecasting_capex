"""Cached, rate-limited HTTP client for SEC EDGAR.

The SEC asks automated clients to identify themselves in the User-Agent and to stay
under 10 requests per second. The User-Agent comes from the SEC_USER_AGENT environment
variable (or a SEC_USER_AGENT= line in a local .env file) so no contact details live in
the repository. Every response body is cached under data/raw/, keyed by URL path, so a
rerun reads from disk and makes no requests.
"""
from __future__ import annotations

import os
import re
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
MIN_INTERVAL = 1 / 8  # 8 requests/second leaves headroom under the SEC's 10


def _user_agent() -> str:
    ua = os.environ.get("SEC_USER_AGENT", "").strip()
    env = ROOT / ".env"
    if not ua and env.exists():
        for line in env.read_text().splitlines():
            if line.startswith("SEC_USER_AGENT="):
                ua = line.split("=", 1)[1].strip().strip('"')
    if not ua:
        raise SystemExit(
            "Set SEC_USER_AGENT to 'Your Name your@email' (environment variable or .env file). "
            "The SEC rejects requests without a contact in the User-Agent."
        )
    return ua


class SECClient:
    def __init__(self, raw_dir: Path = RAW, offline: bool = False):
        self.raw = raw_dir
        self.offline = offline
        self.network_requests = 0
        self.cache_hits = 0
        self._last = 0.0
        self._session: requests.Session | None = None

    def _cache_path(self, url: str) -> Path:
        path = re.sub(r"^https?://", "", url)
        path = re.sub(r"[?&=]", "_", path)
        return self.raw / path

    def get(self, url: str) -> bytes | None:
        """Return the body for url, from cache if present. None on a 404."""
        p = self._cache_path(url)
        if p.exists():
            self.cache_hits += 1
            body = p.read_bytes()
            return None if body == b"__404__" else body
        if self.offline:
            raise RuntimeError(f"offline and not cached: {url}")
        if self._session is None:
            self._session = requests.Session()
            self._session.headers.update({"User-Agent": _user_agent(), "Accept-Encoding": "gzip, deflate"})
        for attempt in range(5):
            wait = MIN_INTERVAL - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            self.network_requests += 1
            r = self._session.get(url, timeout=60)
            if r.status_code == 200:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(r.content)
                return r.content
            if r.status_code == 404:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"__404__")  # cache misses too, so reruns stay offline
                return None
            if r.status_code in (429, 500, 502, 503):
                time.sleep(2 ** attempt)
                continue
            r.raise_for_status()
        raise RuntimeError(f"giving up on {url} after retries")

    def get_text(self, url: str) -> str | None:
        b = self.get(url)
        return None if b is None else b.decode("latin-1")
