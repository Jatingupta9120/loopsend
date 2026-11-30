import os
import shutil
import socket
import subprocess
from pathlib import Path

import pytest

os.environ.setdefault("LOOPSEND_NO_APP", "1")
os.environ.setdefault("SIGNING_KEY", "test-key")


@pytest.fixture
def public_dns(monkeypatch):
    """Make every allowlisted host resolve to a public address, without network access."""
    def fake(host, *a, **k):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0))]
    monkeypatch.setattr(socket, "getaddrinfo", fake)


@pytest.fixture(scope="session")
def sample_video(tmp_path_factory) -> Path:
    """A 3-second 1280x720 test clip with audio, made by ffmpeg."""
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg not installed")
    p = tmp_path_factory.mktemp("media") / "sample.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=3",
                    "-f", "lavfi", "-i", "sine=f=440:d=3", "-c:v", "libx264", "-c:a", "aac", "-shortest", str(p)],
                   check=True)
    return p
