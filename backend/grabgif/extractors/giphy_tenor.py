"""Giphy and Tenor: fast path without yt-dlp.

Giphy media lives at a predictable URL derived from the GIF id. Tenor pages carry the MP4
in their Open Graph tags, so it reuses the Open Graph parser.
"""
from __future__ import annotations

import re
from urllib.parse import urlsplit

from ..guard import host_matches
from ..models import Media
from .base import NotFound
from .opengraph import OpenGraph

GIPHY_ID = re.compile(r"(?:-|/)([A-Za-z0-9]{8,40})(?:/|$|\.gif|\.mp4|/giphy)")


def giphy_id(url: str) -> str | None:
    path = urlsplit(url).path
    if "/media/" in path:                                   # media.giphy.com/media/<id>/giphy.gif
        parts = [p for p in path.split("/") if p]
        i = parts.index("media")
        return parts[i + 1] if len(parts) > i + 1 else None
    m = GIPHY_ID.search(path.rstrip("/") + "/")             # giphy.com/gifs/<slug>-<id>
    return m.group(1) if m else None


class GiphyExtractor:
    name = "giphy"

    def matches(self, url: str) -> bool:
        return host_matches(urlsplit(url).hostname or "", ("giphy.com",))

    def resolve(self, url: str) -> Media:
        gid = giphy_id(url)
        if not gid:
            raise NotFound("no Giphy id in that link")
        return Media(platform="giphy", kind="gif", media_url=f"https://media.giphy.com/media/{gid}/giphy.mp4",
                     thumbnail=f"https://media.giphy.com/media/{gid}/giphy_s.gif")


class TenorExtractor(OpenGraph):
    name = "tenor"
    sites = ("tenor.com",)
    platform = "tenor"
