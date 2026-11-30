"""Zero-cost edge API: resolves links, never stores anything, proxies only signed URLs."""
import pytest
from fastapi.testclient import TestClient

from loopsend import edge
from loopsend.models import Media


@pytest.fixture
def client(public_dns, monkeypatch):
    return TestClient(edge.create_edge_app())


def fake_chain(media):
    class One:
        name = "one"

        def matches(self, u):
            return True

        def resolve(self, u):
            return media
    return lambda: [One()]


def test_cors_friendly_cdn_is_fetched_directly(client, monkeypatch):
    m = Media(platform="giphy", kind="gif", media_url="https://media.giphy.com/media/abc/giphy.mp4", duration=3)
    monkeypatch.setattr(edge, "default_chain", fake_chain(m))
    body = client.post("/v1/resolve", json={"url": "https://giphy.com/gifs/x-abc"}).json()
    assert body["proxied"] is False and body["download_url"] == m.media_url


def test_cdn_needing_referer_goes_through_signed_proxy(client, monkeypatch):
    m = Media(platform="tumblr", media_url="https://va.media.tumblr.com/a.mp4", headers={"Referer": "https://x"})
    monkeypatch.setattr(edge, "default_chain", fake_chain(m))
    body = client.post("/v1/resolve", json={"url": "https://tumblr.com/post/1"}).json()
    assert body["proxied"] is True and body["download_url"].startswith("/v1/proxy?")


def test_proxy_refuses_unsigned_or_forged_urls(client):
    assert client.get("/v1/proxy", params={"u": "https://video.twimg.com/a.mp4", "e": 9999999999,
                                           "s": "forged"}).status_code == 403


def test_too_long_clip_and_unsupported_site(client, monkeypatch):
    m = Media(platform="x", media_url="https://video.twimg.com/a.mp4", duration=500)
    monkeypatch.setattr(edge, "default_chain", fake_chain(m))
    assert client.post("/v1/resolve", json={"url": "https://x.com/a/status/1"}).status_code == 422
    assert client.post("/v1/resolve", json={"url": "https://evil.example/a"}).status_code == 400
