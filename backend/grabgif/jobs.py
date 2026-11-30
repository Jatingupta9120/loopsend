"""Job state lives in Redis under job:<id>. The id is a hash of the canonical link and the
profile, so the same request from any user maps to the same job and the same cached file."""
from __future__ import annotations

import hashlib
import json

from redis import Redis

from .config import settings
from .guard import canonical
from .models import JobView, Profile, Status

FAILED_TTL_S = 60          # let people retry a failed link after a minute


def job_id(url: str, profile: Profile) -> str:
    return "j_" + hashlib.sha256(f"{canonical(url)}|{profile.value}".encode()).hexdigest()[:16]


def key(jid: str) -> str:
    return f"job:{jid}"


def load(r: Redis, jid: str) -> JobView | None:
    raw = r.get(key(jid))
    return JobView.model_validate_json(raw) if raw else None


def save(r: Redis, view: JobView) -> None:
    ttl = FAILED_TTL_S if view.status is Status.failed else settings().file_ttl_s
    r.set(key(view.job), view.model_dump_json(), ex=ttl)


def update(r: Redis, jid: str, **changes) -> JobView:
    view = load(r, jid) or JobView(job=jid, status=Status.queued)
    view = view.model_copy(update=changes)
    save(r, view)
    return view


def claim(r: Redis, jid: str, source: str) -> bool:
    """Create the job if nobody else has. Returns True if this caller should enqueue it."""
    fresh = JobView(job=jid, status=Status.queued, source=source)
    return bool(r.set(key(jid), fresh.model_dump_json(), ex=settings().file_ttl_s, nx=True))


def dumps(view: JobView) -> str:
    return json.dumps(view.model_dump(mode="json"))
