"""yt-dlp: covers X, Reddit, Imgur, Tumblr, Bluesky and hundreds more. Metadata only;
the download itself goes through fetch.download so the guard and size cap still apply."""
from __future__ import annotations

from urllib.parse import urlsplit

from ..guard import host_matches
from ..models import Media
from .base import ExtractionError, NotFound

PLATFORMS = {"x.com": "x", "twitter.com": "x", "reddit.com": "reddit", "redd.it": "reddit", "imgur.com": "imgur",
             "tumblr.com": "tumblr", "bsky.app": "bluesky"}
USER_SAFE = ("private", "protected", "login", "not available", "suspended", "deleted", "age", "unavailable")


def _platform(url: str) -> str:
    host = urlsplit(url).hostname or ""
    return next((v for k, v in PLATFORMS.items() if host_matches(host, (k,))), "web")


def _has_video(f: dict) -> bool:
    """"none" means audio only. A missing codec means unknown (X animated GIFs), so trust a video extension."""
    codec = f.get("vcodec")
    if codec is None:
        return f.get("ext") in ("mp4", "webm", "mov", "gif")
    return codec != "none"


def _is_silent(f: dict) -> bool:
    return f.get("acodec") == "none" or "/tweet_video/" in f["url"]      # X keeps its GIFs under tweet_video


def pick_format(info: dict) -> dict | None:
    """Prefer a direct (non-HLS) MP4 with video, at most 720p, highest quality under that."""
    fmts = [f for f in info.get("formats") or [] if f.get("url") and _has_video(f)]
    direct = [f for f in fmts if (f.get("protocol") or "https").startswith("http") and f.get("ext") == "mp4"]
    pool = direct or fmts
    capped = [f for f in pool if (f.get("height") or 0) <= 720] or pool
    return max(capped, key=lambda f: ((f.get("height") or 0), (f.get("tbr") or 0)), default=None)


class YtDlpExtractor:
    name = "ytdlp"

    def matches(self, url: str) -> bool:
        return True

    def resolve(self, url: str) -> Media:
        import yt_dlp

        opts = {"quiet": True, "no_warnings": True, "skip_download": True, "noplaylist": True,
                "socket_timeout": 15, "extractor_retries": 1, "cachedir": False}
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
        except yt_dlp.utils.DownloadError as e:
            msg = str(e).lower()
            if any(w in msg for w in USER_SAFE):
                raise ExtractionError("that post is private, deleted or needs a login") from e
            raise NotFound("yt-dlp found no media") from e
        if info.get("_type") == "playlist":                 # threads with several videos: take the first
            entries = [e for e in info.get("entries") or [] if e]
            if not entries:
                raise NotFound("no media in that post")
            info = entries[0]
        fmt = pick_format(info)
        if not fmt:
            raise NotFound("no video format found")
        return Media(platform=_platform(url), kind="gif" if _is_silent(fmt) else "video",
                     media_url=fmt["url"], duration=info.get("duration"), width=fmt.get("width"),
                     height=fmt.get("height"), thumbnail=info.get("thumbnail"), title=info.get("title"),
                     headers={k: v for k, v in (fmt.get("http_headers") or {}).items() if k.lower() in
                              ("user-agent", "referer", "accept")})
