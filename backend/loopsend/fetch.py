"""Downloads with every redirect re-checked by the guard and a hard size cap."""
from __future__ import annotations

from pathlib import Path

import httpx

from . import guard
from .config import settings

UA = "Mozilla/5.0 (compatible; Loopsend/0.1; +https://github.com/Jatingupta9120/loopsend)"
MAX_REDIRECTS = 5


class TooLarge(ValueError):
    pass


def client() -> httpx.Client:
    return httpx.Client(timeout=httpx.Timeout(15.0, read=30.0), follow_redirects=False, headers={"User-Agent": UA})


def _follow(c: httpx.Client, method: str, url: str, *, media: bool, **kw) -> httpx.Response:
    for _ in range(MAX_REDIRECTS + 1):
        guard.check(url, media=media)
        req = c.build_request(method, url, **kw)
        r = c.send(req, stream=True)
        if r.is_redirect:
            url = str(r.next_request.url) if r.next_request else r.headers["location"]
            r.close()
            continue
        return r
    raise guard.Blocked("too many redirects")


def get_text(url: str, max_bytes: int = 2_000_000) -> str:
    with client() as c:
        r = _follow(c, "GET", url, media=False)
        try:
            r.raise_for_status()
            body = b""
            for chunk in r.iter_bytes():
                body += chunk
                if len(body) > max_bytes:
                    break
            return body.decode(r.encoding or "utf-8", errors="replace")
        finally:
            r.close()


def download(url: str, dest: Path, headers: dict[str, str] | None = None) -> int:
    """Stream a media file to dest. Returns bytes written. Stops at the size cap."""
    limit = settings().max_input_bytes
    with client() as c:
        r = _follow(c, "GET", url, media=True, headers=headers or {})
        try:
            r.raise_for_status()
            if int(r.headers.get("content-length") or 0) > limit:
                raise TooLarge("that file is too large")
            n = 0
            with dest.open("wb") as f:
                for chunk in r.iter_bytes(64 * 1024):
                    n += len(chunk)
                    if n > limit:
                        raise TooLarge("that file is too large")
                    f.write(chunk)
            return n
        finally:
            r.close()
