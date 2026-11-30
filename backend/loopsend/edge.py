"""Zero-cost mode: a tiny stateless API that only answers "what media is in this link?".

The browser downloads the media straight from the platform's CDN (Giphy, X, Imgur and Reddit
all send CORS headers) and converts it locally with ffmpeg.wasm. For CDNs without CORS, the
response carries a signed, short-lived proxy URL served by /v1/proxy with a hard size cap.

Runs as one Vercel Python function (see backend/api/index.py). No Redis, no queue, no storage.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import time
from urllib.parse import urlencode, urlsplit

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, HttpUrl

from . import __version__, fetch, guard
from .config import settings
from .extractors import ExtractionError, default_chain, run_chain

# Media CDNs verified to send Access-Control-Allow-Origin, so browsers can fetch them directly.
CORS_OK = ("giphy.com", "twimg.com", "imgur.com", "redd.it", "redditmedia.com", "tenor.com")
PROXY_TTL_S = 600


class EdgeRequest(BaseModel):
    url: HttpUrl


class EdgeMedia(BaseModel):
    platform: str
    kind: str
    download_url: str            # where the browser fetches the bytes from
    proxied: bool
    duration: float | None = None
    width: int | None = None
    height: int | None = None
    thumbnail: str | None = None
    title: str | None = None
    source: str


def _sig(u: str, e: int) -> str:
    return hmac.new(settings().signing_key.encode(), f"{u}|{e}".encode(), hashlib.sha256).hexdigest()[:32]


def proxy_url(media_url: str) -> str:
    e = int(time.time()) + PROXY_TTL_S
    return f"/v1/proxy?{urlencode({'u': media_url, 'e': e, 's': _sig(media_url, e)})}"


def needs_proxy(media_url: str, headers: dict[str, str]) -> bool:
    host = urlsplit(media_url).hostname or ""
    return bool(headers.get("Referer") or headers.get("referer")) or not guard.host_matches(host, CORS_OK)


def create_edge_app() -> FastAPI:
    app = FastAPI(title="Loopsend edge API", version=__version__)
    app.add_middleware(CORSMiddleware, allow_origins=list(settings().cors_origins), allow_methods=["GET", "POST"],
                       allow_headers=["content-type"])

    @app.get("/healthz")
    def healthz() -> dict:
        return {"ok": True, "version": __version__, "mode": "edge"}

    @app.post("/v1/resolve", response_model=EdgeMedia)
    def resolve(body: EdgeRequest) -> EdgeMedia:
        url = str(body.url)
        try:
            guard.check(url)
            media = run_chain(url, default_chain(), settings().disabled_platforms)
            guard.check(media.media_url, media=True)
        except guard.Blocked as e:
            raise HTTPException(400, str(e)) from e
        except ExtractionError as e:
            raise HTTPException(422, str(e)) from e
        except httpx.HTTPError as e:
            raise HTTPException(502, "could not reach that site; try again later") from e
        if media.duration and media.duration > settings().max_duration_s:
            raise HTTPException(422, f"that clip is {media.duration:.0f} s; the limit is "
                                     f"{settings().max_duration_s:.0f} s")
        proxied = needs_proxy(media.media_url, media.headers)
        return EdgeMedia(platform=media.platform, kind=media.kind, proxied=proxied, source=guard.canonical(url),
                         download_url=proxy_url(media.media_url) if proxied else media.media_url,
                         duration=media.duration, width=media.width, height=media.height,
                         thumbnail=media.thumbnail, title=media.title)

    @app.get("/v1/proxy")
    def proxy(u: str, e: int, s: str) -> StreamingResponse:
        """Streams only URLs this API resolved (HMAC-signed, 10 min), only from allowlisted CDNs."""
        if e < time.time() or not hmac.compare_digest(_sig(u, e), s):
            raise HTTPException(403, "this link has expired")
        cap = int(os.environ.get("PROXY_MAX_BYTES", str(4 * 1024 * 1024)))
        c = fetch.client()
        try:
            r = fetch._follow(c, "GET", u, media=True)
            r.raise_for_status()
        except (guard.Blocked, httpx.HTTPError) as err:
            c.close()
            raise HTTPException(502, "could not fetch that media") from err
        if int(r.headers.get("content-length") or 0) > cap:
            r.close()
            c.close()
            raise HTTPException(413, "that file is too large for the free proxy")

        def body():
            sent = 0
            try:
                for chunk in r.iter_bytes(64 * 1024):
                    sent += len(chunk)
                    if sent > cap:
                        return
                    yield chunk
            finally:
                r.close()
                c.close()
        return StreamingResponse(body(), media_type=r.headers.get("content-type", "application/octet-stream"),
                                 headers={"Cache-Control": "private, max-age=600"})

    return app
