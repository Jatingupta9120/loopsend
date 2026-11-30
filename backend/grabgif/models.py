from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field, HttpUrl


class Profile(StrEnum):
    whatsapp = "whatsapp"   # silent looping MP4, the format WhatsApp handles best
    video = "video"         # MP4 with audio
    gif = "gif"             # real .gif, larger
    sticker = "sticker"     # 512x512 animated WebP for WhatsApp stickers


class Status(StrEnum):
    queued = "queued"
    fetching = "fetching"
    converting = "converting"
    ready = "ready"
    failed = "failed"


class Media(BaseModel):
    """What an extractor found: where the bytes live, plus what we know before downloading."""
    platform: str
    media_url: str
    kind: str = "video"                 # video | gif
    duration: float | None = None
    width: int | None = None
    height: int | None = None
    thumbnail: str | None = None
    title: str | None = None
    headers: dict[str, str] = Field(default_factory=dict)


class ResolveRequest(BaseModel):
    url: HttpUrl
    profile: Profile = Profile.whatsapp


class JobView(BaseModel):
    job: str
    status: Status
    cached: bool = False
    platform: str | None = None
    duration: float | None = None
    size_bytes: int | None = None
    file_url: str | None = None
    thumbnail: str | None = None
    source: str | None = None
    error: str | None = None
