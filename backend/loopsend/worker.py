"""The job: resolve media, download it safely, convert it, store it, publish the link.

Run workers with:  rq worker convert --url $REDIS_URL
"""
from __future__ import annotations

import logging
import tempfile
import time
from pathlib import Path

import httpx
from redis import Redis

from . import fetch, jobs
from .config import settings
from .extractors import ExtractionError, Extractor, default_chain, run_chain
from .guard import Blocked
from .models import Profile, Status
from .storage import LocalStorage, Storage, default_storage
from .transcode import RECIPES, TranscodeError, convert

log = logging.getLogger("loopsend.worker")
USER_ERRORS = (Blocked, ExtractionError, TranscodeError, fetch.TooLarge)


def process(jid: str, url: str, profile: str, *, redis: Redis | None = None, chain: list[Extractor] | None = None,
            storage: Storage | None = None) -> None:
    r = redis or Redis.from_url(settings().redis_url)
    store = storage or default_storage()
    prof = Profile(profile)
    t0 = time.monotonic()
    try:
        jobs.update(r, jid, status=Status.fetching)
        media = run_chain(url, chain or default_chain(), settings().disabled_platforms)
        if media.duration and media.duration > settings().max_duration_s:
            raise ExtractionError(f"that clip is {media.duration:.0f} s; the limit is {settings().max_duration_s:.0f} s")
        jobs.update(r, jid, platform=media.platform, thumbnail=media.thumbnail)
        with tempfile.TemporaryDirectory(prefix="loopsend-") as tmp:
            src = Path(tmp) / "source"
            fetch.download(media.media_url, src, media.headers)
            jobs.update(r, jid, status=Status.converting)
            out, info = convert(src, Path(tmp), jid, prof)
            name = store.put(out, f"{jid}.{RECIPES[prof].ext}")
        jobs.update(r, jid, status=Status.ready, duration=round(info["duration"], 2), size_bytes=info["size_bytes"],
                    file_url=store.url(name))
        log.info("job %s ready platform=%s profile=%s %.1fs", jid, media.platform, prof, time.monotonic() - t0)
    except httpx.HTTPError as e:
        jobs.update(r, jid, status=Status.failed, error="could not download the media from that site; try again later")
        log.info("job %s failed (network): %s", jid, e)
    except USER_ERRORS as e:
        jobs.update(r, jid, status=Status.failed, error=str(e))
        log.info("job %s failed (user error): %s", jid, e)
    except Exception:
        jobs.update(r, jid, status=Status.failed, error="something went wrong on our side; please try again")
        log.exception("job %s crashed", jid)
    finally:
        if isinstance(store, LocalStorage):
            store.sweep()
