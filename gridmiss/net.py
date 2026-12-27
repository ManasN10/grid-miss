"""HTTP with retries. Used by both sources."""

import logging
import random
import time
from collections.abc import Callable
from pathlib import Path

import httpx

log = logging.getLogger(__name__)
RETRY_STATUS = {408, 429, 500, 502, 503, 504}
ATTEMPTS = 5


class FetchError(RuntimeError):
    """A request failed for good. The message never contains the API key."""


def with_retry[T](
    call: Callable[[], T], what: str, sleep: Callable[[float], None] = time.sleep
) -> T:
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return call()
        except httpx.HTTPStatusError as e:
            code = e.response.status_code
            if code not in RETRY_STATUS or attempt == ATTEMPTS:
                raise FetchError(f"{what}: HTTP {code} after {attempt} tries") from None
            wait = float(e.response.headers.get("retry-after") or 2**attempt)
        except httpx.TransportError as e:
            if attempt == ATTEMPTS:
                raise FetchError(f"{what}: {type(e).__name__} after {attempt} tries") from None
            wait = 2.0**attempt
        log.warning("%s: retry %d in %.0fs", what, attempt, wait)
        sleep(min(wait, 60) + random.random())
    raise AssertionError("unreachable")


def download(client: httpx.Client, url: str, dest: Path) -> Path:
    """Stream to a temporary name, then rename, so a cut-off never looks finished."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")

    def go() -> None:
        with client.stream("GET", url) as r:
            r.raise_for_status()
            with part.open("wb") as f:
                for chunk in r.iter_bytes(1 << 20):
                    f.write(chunk)

    with_retry(go, dest.name)
    part.replace(dest)
    return dest
