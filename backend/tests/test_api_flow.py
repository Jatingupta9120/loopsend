"""End to end through the API and the worker, with Redis faked and the network replaced by a local file."""
import shutil
from urllib.parse import parse_qs, urlsplit

import fakeredis
import pytest
from fastapi.testclient import TestClient

from loopsend import fetch, worker
from loopsend.api import create_app
from loopsend.models import Media
from loopsend.storage import LocalStorage


class CapturingQueue:
    def __init__(self):
        self.jobs = []

    def enqueue(self, func, *args, **kw):
        self.jobs.append(args)


class LocalClip:
    name = "fake"

    def matches(self, url):
        return True

    def resolve(self, url):
        return Media(platform="x", media_url="https://video.twimg.com/clip.mp4", duration=3)


@pytest.fixture
def env(tmp_path, monkeypatch, public_dns, sample_video):
    monkeypatch.setenv("STORAGE_DIR", str(tmp_path))
    from loopsend import config
    config.settings.cache_clear()
    monkeypatch.setattr(fetch, "download", lambda url, dest, headers=None: shutil.copy(sample_video, dest) and 1)
    r, q = fakeredis.FakeRedis(), CapturingQueue()
    yield TestClient(create_app(redis=r, queue=q)), r, q, LocalStorage(str(tmp_path))
    config.settings.cache_clear()


def test_link_to_whatsapp_file(env):
    client, r, q, store = env
    res = client.post("/v1/resolve", json={"url": "https://twitter.com/a/status/1?s=20"})
    assert res.status_code == 202 and res.json()["status"] == "queued"
    jid, url, profile = q.jobs[0]
    worker.process(jid, url, profile, redis=r, chain=[LocalClip()], storage=store)

    job = client.get(f"/v1/jobs/{jid}").json()
    assert job["status"] == "ready" and job["platform"] == "x" and job["size_bytes"] > 0
    parts = urlsplit(job["file_url"])
    file = client.get(parts.path, params={k: v[0] for k, v in parse_qs(parts.query).items()})
    assert file.status_code == 200 and file.content[4:8] == b"ftyp"

    again = client.post("/v1/resolve", json={"url": "https://x.com/a/status/1"}).json()
    assert again["cached"] is True and len(q.jobs) == 1          # same post, served from cache


def test_tampered_file_link_is_refused(env):
    client, *_ = env
    assert client.get("/f/j_x.mp4", params={"e": 9999999999, "s": "forged"}).status_code == 403


def test_unsupported_site_and_rate_limit(env, monkeypatch):
    client, *_ = env
    assert client.post("/v1/resolve", json={"url": "https://evil.example/a"}).status_code == 400
    from loopsend import config
    monkeypatch.setenv("RATE_LIMIT_PER_HOUR", "2")
    config.settings.cache_clear()
    codes = [client.post("/v1/resolve", json={"url": f"https://x.com/a/status/{i}"}).status_code for i in range(3)]
    assert codes == [202, 202, 429] or codes[-1] == 429


def test_worker_reports_user_safe_failure(env):
    client, r, q, store = env
    client.post("/v1/resolve", json={"url": "https://x.com/a/status/9"})
    jid, url, profile = q.jobs[-1]

    class Private:
        name = "p"

        def matches(self, u):
            return True

        def resolve(self, u):
            from loopsend.extractors import ExtractionError
            raise ExtractionError("that post is private, deleted or needs a login")

    worker.process(jid, url, profile, redis=r, chain=[Private()], storage=store)
    job = client.get(f"/v1/jobs/{jid}").json()
    assert job["status"] == "failed" and "private" in job["error"]
