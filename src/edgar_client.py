"""Polite, cached HTTP client for SEC EDGAR.

- Sends the SEC-required User-Agent on every request.
- Throttles to config.MAX_REQUESTS_PER_SECOND.
- Retries 429 / 5xx / connection errors with exponential backoff.
- fetch() caches responses under data/raw/, mirroring the URL path,
  so re-running the pipeline never downloads the same file twice.
"""

import logging
import time
from pathlib import Path
from urllib.parse import urlparse

import requests

from src import config

log = logging.getLogger(__name__)

RETRYABLE_STATUS = {429, 500, 502, 503, 504}


def cache_path_for(url: str, root: Path = config.RAW_DIR) -> Path:
    """Map a URL to a local cache path, e.g.

    https://www.sec.gov/Archives/edgar/full-index/2026/QTR1/form.idx
    -> data/raw/www.sec.gov/Archives/edgar/full-index/2026/QTR1/form.idx
    """
    parsed = urlparse(url)
    path = parsed.path.lstrip("/")
    if not path or path.endswith("/"):
        path += "index.html"
    return root / parsed.netloc / path


class EdgarClient:
    """Rate-limited, retrying, disk-cached client for sec.gov endpoints."""

    def __init__(
        self,
        user_agent: str | None = None,
        max_per_second: float = config.MAX_REQUESTS_PER_SECOND,
        max_retries: int = 5,
        timeout: float = 30.0,
        cache_root: Path = config.RAW_DIR,
    ) -> None:
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": user_agent or config.get_user_agent(),
                "Accept-Encoding": "gzip, deflate",
            }
        )
        self.min_interval = 1.0 / max_per_second
        self.max_retries = max_retries
        self.timeout = timeout
        self.cache_root = cache_root
        self._last_request = 0.0
        self.n_requests = 0
        self.n_cache_hits = 0

    def _throttle(self) -> None:
        """Sleep just long enough to keep requests min_interval apart."""
        wait = self._last_request + self.min_interval - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        self._last_request = time.monotonic()

    
    def get(self, url: str) -> bytes:
        """GET a URL and return the response body. Not cached; prefer fetch()."""
        for attempt in range(self.max_retries + 1):
            self._throttle()
            self.n_requests += 1
            try:
                resp = self.session.get(url, timeout=self.timeout)
            except (requests.ConnectionError, requests.Timeout) as exc:
                reason = type(exc).__name__
                retry_after = None
            else:
                if resp.status_code == 200:
                    return resp.content
                if resp.status_code not in RETRYABLE_STATUS:
                    resp.raise_for_status()  # 403/404 etc.: retrying won't help
                reason = f"HTTP {resp.status_code}"
                retry_after = resp.headers.get("Retry-After")

            if attempt == self.max_retries:
                break
            delay = float(retry_after) if retry_after and retry_after.isdigit() else min(2**attempt, 60)
            log.warning("%s for %s; retry %d/%d in %.0fs", reason, url, attempt + 1, self.max_retries, delay)
            time.sleep(delay)

        raise RuntimeError(f"Giving up on {url} after {self.max_retries} retries ({reason})")

    
    def fetch(self, url: str, dest: Path | None = None) -> Path:
        """Download url to dest (default: cache_path_for(url)) unless it already exists.

        Returns the local path. Writes to a temporary file first and renames it,
        so an interrupted download never leaves a truncated file behind.
        """
        dest = dest or cache_path_for(url, self.cache_root)
        if dest.exists() and dest.stat().st_size > 0:
            self.n_cache_hits += 1
            return dest

        body = self.get(url)
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(dest.name + ".tmp")
        tmp.write_bytes(body)
        tmp.replace(dest)
        return dest