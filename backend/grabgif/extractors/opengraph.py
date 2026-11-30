"""Generic fallback: read og:video / twitter:player:stream / og:image (.gif) from the page."""
from __future__ import annotations

import html
import re
from urllib.parse import urljoin, urlsplit

import httpx

from .. import fetch
from ..guard import host_matches
from ..models import Media
from .base import ExtractionError, NotFound

META = re.compile(r"<meta\s+[^>]*?(?:property|name)\s*=\s*[\"']([^\"']+)[\"'][^>]*?content\s*=\s*[\"']([^\"']*)[\"']",
                  re.IGNORECASE)
META_REV = re.compile(r"<meta\s+[^>]*?content\s*=\s*[\"']([^\"']*)[\"'][^>]*?(?:property|name)\s*=\s*[\"']([^\"']+)[\"']",
                      re.IGNORECASE)
VIDEO_KEYS = ("og:video:secure_url", "og:video:url", "og:video", "twitter:player:stream")


def parse_meta(page: str) -> dict[str, str]:
    tags: dict[str, str] = {}
    for k, v in META.findall(page):
        tags.setdefault(k.lower(), html.unescape(v))
    for v, k in META_REV.findall(page):
        tags.setdefault(k.lower(), html.unescape(v))
    return tags


def media_from_meta(url: str, tags: dict[str, str], platform: str) -> Media:
    for k in VIDEO_KEYS:
        if tags.get(k):
            return Media(platform=platform, kind="video", media_url=urljoin(url, tags[k]),
                         thumbnail=tags.get("og:image"), title=tags.get("og:title"))
    img = tags.get("og:image", "")
    if img.lower().split("?")[0].endswith(".gif"):
        return Media(platform=platform, kind="gif", media_url=urljoin(url, img), title=tags.get("og:title"))
    raise NotFound("no GIF or video in that page's preview tags")


class OpenGraph:
    name = "opengraph"
    sites: tuple[str, ...] = ()          # empty = any allowlisted site (used as the last fallback)
    platform = "web"

    def matches(self, url: str) -> bool:
        return not self.sites or host_matches(urlsplit(url).hostname or "", self.sites)

    def resolve(self, url: str) -> Media:
        try:
            page = fetch.get_text(url)
        except httpx.HTTPStatusError as e:
            code = e.response.status_code
            if code in (404, 410):
                raise ExtractionError("that post does not exist or was deleted") from e
            raise NotFound(f"the page answered {code}") from e
        except httpx.TransportError as e:
            raise NotFound("could not reach that page") from e
        return media_from_meta(url, parse_meta(page), self.platform)
