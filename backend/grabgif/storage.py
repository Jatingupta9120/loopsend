"""Temporary file storage. Local disk for development; S3-compatible (Cloudflare R2) in production.
Every link handed to users is signed and expires with the file."""
from __future__ import annotations

import hashlib
import hmac
import mimetypes
import shutil
import time
from pathlib import Path
from typing import Protocol

from .config import settings

mimetypes.add_type("image/webp", ".webp")


class Storage(Protocol):
    def put(self, src: Path, name: str) -> str: ...

    def url(self, name: str) -> str: ...


def sign(name: str, expires: int) -> str:
    msg = f"{name}:{expires}".encode()
    return hmac.new(settings().signing_key.encode(), msg, hashlib.sha256).hexdigest()[:32]


def verify(name: str, expires: int, sig: str) -> bool:
    return expires >= int(time.time()) and hmac.compare_digest(sign(name, expires), sig)


class LocalStorage:
    def __init__(self, root: str | None = None):
        self.root = Path(root or settings().storage_dir) / "files"
        self.root.mkdir(parents=True, exist_ok=True)

    def path(self, name: str) -> Path:
        p = (self.root / name).resolve()
        if p.parent != self.root.resolve():
            raise ValueError("bad file name")
        return p

    def put(self, src: Path, name: str) -> str:
        shutil.move(str(src), self.path(name))
        return name

    def url(self, name: str) -> str:
        expires = int(time.time()) + settings().file_ttl_s
        return f"{settings().public_base_url}/f/{name}?e={expires}&s={sign(name, expires)}"

    def sweep(self, older_than_s: int | None = None) -> int:
        """Delete files past their lifetime. Called by the worker; cheap enough to run often."""
        cutoff = time.time() - (older_than_s or settings().file_ttl_s)
        n = 0
        for f in self.root.iterdir():
            if f.is_file() and f.stat().st_mtime < cutoff:
                f.unlink(missing_ok=True)
                n += 1
        return n


class S3Storage:
    """Cloudflare R2 or any S3 API. Set a 1-hour lifecycle rule on the bucket for deletion."""

    def __init__(self, bucket: str, endpoint_url: str | None = None):
        import boto3

        self.bucket, self.s3 = bucket, boto3.client("s3", endpoint_url=endpoint_url)

    def put(self, src: Path, name: str) -> str:
        ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
        self.s3.upload_file(str(src), self.bucket, name, ExtraArgs={"ContentType": ctype})
        src.unlink(missing_ok=True)
        return name

    def url(self, name: str) -> str:
        return self.s3.generate_presigned_url("get_object", Params={"Bucket": self.bucket, "Key": name},
                                              ExpiresIn=settings().file_ttl_s)


def default_storage() -> Storage:
    import os

    if os.environ.get("S3_BUCKET"):
        return S3Storage(os.environ["S3_BUCKET"], os.environ.get("S3_ENDPOINT_URL"))
    return LocalStorage()
