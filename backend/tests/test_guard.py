import socket

import pytest

from loopsend import guard


def test_canonical_merges_twitter_aliases_and_drops_tracking():
    a = guard.canonical("https://twitter.com/user/status/123?s=20&t=abc")
    b = guard.canonical("https://mobile.x.com/user/status/123/")
    assert a == b == "https://x.com/user/status/123"


@pytest.mark.parametrize("url,reason", [
    ("ftp://x.com/a", "http"),
    ("https://user:pw@x.com/a", "credentials"),
    ("https://127.0.0.1/a", "IP"),
    ("https://evil.example.com/a", "not supported"),
    ("https://x.com.evil.com/a", "not supported"),
])
def test_rejects_unsafe_links(url, reason, public_dns):
    with pytest.raises(guard.Blocked, match=reason):
        guard.check(url)


def test_accepts_allowlisted_site(public_dns):
    assert guard.check("https://x.com/user/status/1")


def test_blocks_hosts_that_resolve_to_private_addresses(monkeypatch):
    """DNS rebinding style attack: an allowed name pointing inside the network."""
    monkeypatch.setattr(socket, "getaddrinfo",
                        lambda *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.5", 0))])
    with pytest.raises(guard.Blocked, match="not reachable"):
        guard.check("https://x.com/user/status/1")


def test_media_hosts_are_separate_from_submittable_sites(public_dns):
    assert guard.check("https://video.twimg.com/a.mp4", media=True)
    with pytest.raises(guard.Blocked):
        guard.check("https://video.twimg.com/a.mp4")
