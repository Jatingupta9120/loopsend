"""Settings from environment variables. One frozen object, read once."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache


def _list(name: str, default: str) -> tuple[str, ...]:
    return tuple(x.strip().lower() for x in os.environ.get(name, default).split(",") if x.strip())


@dataclass(frozen=True)
class Settings:
    redis_url: str = field(default_factory=lambda: os.environ.get("REDIS_URL", "redis://localhost:6379/0"))
    storage_dir: str = field(default_factory=lambda: os.environ.get("STORAGE_DIR", "/tmp/loopsend"))
    public_base_url: str = field(default_factory=lambda: os.environ.get("PUBLIC_BASE_URL", "http://localhost:8000"))
    signing_key: str = field(default_factory=lambda: os.environ.get("SIGNING_KEY", "dev-only-change-me"))
    file_ttl_s: int = field(default_factory=lambda: int(os.environ.get("FILE_TTL_S", "3600")))
    max_input_bytes: int = field(default_factory=lambda: int(os.environ.get("MAX_INPUT_BYTES", str(50 * 1024 * 1024))))
    max_duration_s: float = field(default_factory=lambda: float(os.environ.get("MAX_DURATION_S", "60")))
    job_timeout_s: int = field(default_factory=lambda: int(os.environ.get("JOB_TIMEOUT_S", "60")))
    rate_limit_per_hour: int = field(default_factory=lambda: int(os.environ.get("RATE_LIMIT_PER_HOUR", "30")))
    cors_origins: tuple[str, ...] = field(default_factory=lambda: _list("CORS_ORIGINS", "http://localhost:3000"))
    # Sites users may submit, and CDNs media may be downloaded from. Subdomains are included.
    allowed_sites: tuple[str, ...] = field(default_factory=lambda: _list(
        "ALLOWED_SITES", "x.com,twitter.com,reddit.com,redd.it,giphy.com,tenor.com,imgur.com,tumblr.com,bsky.app"))
    allowed_media_hosts: tuple[str, ...] = field(default_factory=lambda: _list(
        "ALLOWED_MEDIA_HOSTS", "twimg.com,redd.it,redditmedia.com,giphy.com,tenor.com,imgur.com,tumblr.com,"
        "bsky.app,bsky.network,cdn.bsky.app"))
    disabled_platforms: tuple[str, ...] = field(default_factory=lambda: _list("DISABLED_PLATFORMS", ""))


@lru_cache
def settings() -> Settings:
    return Settings()
