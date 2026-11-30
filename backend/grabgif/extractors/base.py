"""Extractor chain: each platform is one adapter behind the same interface.

The chain tries adapters in order; the first whose matches() is true and whose resolve()
returns Media wins. NotFound moves on to the next adapter; any other error stops the chain.
"""
from __future__ import annotations

from typing import Protocol

from ..models import Media


class NotFound(LookupError):
    """This adapter could not find media at the link; try the next one."""


class ExtractionError(RuntimeError):
    """The post exists but cannot be fetched (private, deleted, blocked). Message is user-safe."""


class Extractor(Protocol):
    name: str

    def matches(self, url: str) -> bool: ...

    def resolve(self, url: str) -> Media: ...


def run_chain(url: str, chain: list[Extractor], disabled: tuple[str, ...] = ()) -> Media:
    last: Exception | None = None
    for ex in chain:
        if ex.name in disabled or not ex.matches(url):
            continue
        try:
            return ex.resolve(url)
        except NotFound as e:
            last = e
    raise ExtractionError(str(last) if last else "no GIF or video found at that link")
