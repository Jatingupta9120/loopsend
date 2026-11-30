import pytest

from loopsend.extractors import ExtractionError, NotFound, run_chain
from loopsend.extractors.giphy_tenor import GiphyExtractor, giphy_id
from loopsend.extractors.opengraph import media_from_meta, parse_meta
from loopsend.extractors.ytdlp import pick_format
from loopsend.models import Media


@pytest.mark.parametrize("url,gid", [
    ("https://giphy.com/gifs/happy-dance-l0MYt5jPR6QX5pnqM", "l0MYt5jPR6QX5pnqM"),
    ("https://media.giphy.com/media/l0MYt5jPR6QX5pnqM/giphy.gif", "l0MYt5jPR6QX5pnqM"),
])
def test_giphy_ids(url, gid):
    assert giphy_id(url) == gid
    assert GiphyExtractor().resolve(url).media_url.endswith(f"/{gid}/giphy.mp4")


def test_opengraph_prefers_video_then_gif_image():
    page = ('<meta property="og:image" content="https://media.tenor.com/a.gif">'
            '<meta content="https://media.tenor.com/a.mp4" property="og:video:secure_url">')
    m = media_from_meta("https://tenor.com/view/x", parse_meta(page), "tenor")
    assert m.media_url == "https://media.tenor.com/a.mp4" and m.kind == "video"
    only_gif = parse_meta('<meta property="og:image" content="https://i.imgur.com/b.gif?x=1">')
    assert media_from_meta("https://imgur.com/b", only_gif, "imgur").kind == "gif"
    with pytest.raises(NotFound):
        media_from_meta("https://x.com/a", parse_meta("<html></html>"), "x")


def test_pick_format_prefers_direct_mp4_up_to_720p():
    fmts = {"formats": [
        {"url": "u1", "vcodec": "avc1", "ext": "mp4", "protocol": "https", "height": 1080},
        {"url": "u2", "vcodec": "avc1", "ext": "mp4", "protocol": "https", "height": 720},
        {"url": "u3", "vcodec": "avc1", "ext": "mp4", "protocol": "m3u8_native", "height": 720},
        {"url": "u4", "vcodec": "none", "ext": "m4a", "protocol": "https"},
    ]}
    assert pick_format(fmts)["url"] == "u2"


class Fake:
    def __init__(self, name, result):
        self.name, self.result, self.calls = name, result, 0

    def matches(self, url):
        return True

    def resolve(self, url):
        self.calls += 1
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def test_chain_falls_through_not_found_and_skips_disabled():
    media = Media(platform="x", media_url="https://video.twimg.com/a.mp4")
    first, second, third = Fake("a", NotFound("no")), Fake("b", media), Fake("c", media)
    assert run_chain("https://x.com/1", [first, second, third]) is media
    assert third.calls == 0
    assert run_chain("https://x.com/1", [second, third], disabled=("b",)) is media and third.calls == 1


def test_chain_reports_user_safe_error_when_nothing_found():
    with pytest.raises(ExtractionError):
        run_chain("https://x.com/1", [Fake("a", NotFound("no media"))])


def test_missing_page_gives_user_safe_message(monkeypatch):
    import httpx

    from loopsend import fetch
    from loopsend.extractors.opengraph import OpenGraph

    def gone(url, max_bytes=0):
        req = httpx.Request("GET", url)
        raise httpx.HTTPStatusError("404", request=req, response=httpx.Response(404, request=req))
    monkeypatch.setattr(fetch, "get_text", gone)
    with pytest.raises(ExtractionError, match="does not exist"):
        OpenGraph().resolve("https://tenor.com/view/missing")


def test_x_animated_gif_with_unknown_codec_is_accepted():
    """Regression: yt-dlp reports vcodec=None for X GIFs."""
    info = {"formats": [{"url": "https://video.twimg.com/tweet_video/abc.mp4", "ext": "mp4", "protocol": "https",
                         "vcodec": None, "acodec": None}]}
    assert pick_format(info)["url"].endswith("abc.mp4")
    assert pick_format({"formats": [{"url": "u", "ext": "m4a", "vcodec": None}]}) is None
