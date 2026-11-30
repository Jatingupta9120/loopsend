"""ffmpeg profiles. Each profile is a recipe plus a size target; if the first pass is too
large, the next rung of the ladder (smaller width, higher CRF) is tried."""
from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .models import Profile


class TranscodeError(RuntimeError):
    pass


@dataclass(frozen=True)
class Rung:
    width: int
    crf: int
    fps: int = 30


@dataclass(frozen=True)
class Recipe:
    ext: str
    max_bytes: int
    ladder: tuple[Rung, ...]
    max_seconds: float


RECIPES: dict[Profile, Recipe] = {
    Profile.whatsapp: Recipe("mp4", 8 * 1024 * 1024, (Rung(640, 24), Rung(480, 28), Rung(360, 32, 24)), 60),
    Profile.video: Recipe("mp4", 16 * 1024 * 1024, (Rung(720, 23), Rung(540, 27), Rung(480, 31)), 60),
    Profile.gif: Recipe("gif", 8 * 1024 * 1024, (Rung(480, 0, 15), Rung(360, 0, 12), Rung(280, 0, 10)), 15),
    # WhatsApp animated sticker: 512x512 WebP, small file, short loop
    Profile.sticker: Recipe("webp", 500 * 1024, (Rung(512, 60, 15), Rung(512, 45, 12), Rung(512, 30, 10)), 6),
}


def ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if not exe:
        raise TranscodeError("ffmpeg is not installed")
    return exe


def probe(path: Path) -> dict:
    exe = shutil.which("ffprobe")
    if not exe:
        raise TranscodeError("ffprobe is not installed")
    out = subprocess.run([exe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
                         capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=30, check=False)
    if out.returncode:
        raise TranscodeError("that file is not a playable video or GIF")
    data = json.loads(out.stdout)
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    if not v:
        raise TranscodeError("no video stream in that file")
    return {"duration": float(data.get("format", {}).get("duration") or v.get("duration") or 0),
            "width": int(v.get("width") or 0), "height": int(v.get("height") or 0),
            "has_audio": any(s.get("codec_type") == "audio" for s in data.get("streams", []))}


def _args(profile: Profile, rung: Rung, src: Path, dst: Path, seconds: float, has_audio: bool) -> list[str]:
    head = [ffmpeg(), "-nostdin", "-y", "-hide_banner", "-loglevel", "error", "-t", f"{seconds:.2f}", "-i", str(src)]
    even = f"scale='min({rung.width},iw)':-2:flags=lanczos"
    if profile is Profile.whatsapp:
        return head + ["-vf", f"{even},fps={rung.fps},format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
                       "-crf", str(rung.crf), "-profile:v", "main", "-an", "-movflags", "+faststart", str(dst)]
    if profile is Profile.video:
        audio = ["-c:a", "aac", "-b:a", "128k"] if has_audio else ["-an"]
        return head + ["-vf", f"{even},fps={rung.fps},format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
                       "-crf", str(rung.crf), *audio, "-movflags", "+faststart", str(dst)]
    if profile is Profile.gif:
        graph = (f"fps={rung.fps},scale={rung.width}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128"
                 f"[p];[b][p]paletteuse=dither=bayer:bayer_scale=4")
        return head + ["-filter_complex", graph, "-loop", "0", str(dst)]
    if profile is Profile.sticker:
        fit = (f"fps={rung.fps},scale=512:512:force_original_aspect_ratio=decrease:flags=lanczos,"
               f"pad=512:512:(ow-iw)/2:(oh-ih)/2:color=0x00000000,format=yuva420p")
        return head + ["-vf", fit, "-c:v", "libwebp_anim", "-quality", str(rung.crf), "-compression_level", "4",
                       "-loop", "0", "-an", str(dst)]
    raise TranscodeError(f"unknown profile {profile}")


def convert(src: Path, dst_dir: Path, stem: str, profile: Profile) -> tuple[Path, dict]:
    """Convert src with the profile's ladder until the result fits. Returns (path, info)."""
    recipe = RECIPES[profile]
    info = probe(src)
    seconds = min(info["duration"] or recipe.max_seconds, recipe.max_seconds)
    dst = dst_dir / f"{stem}.{recipe.ext}"
    for rung in recipe.ladder:
        r = subprocess.run(_args(profile, rung, src, dst, seconds, info["has_audio"]), capture_output=True, text=True,
                           stdin=subprocess.DEVNULL, timeout=120, check=False)
        if r.returncode:
            raise TranscodeError("conversion failed: " + (r.stderr.strip().splitlines() or ["unknown error"])[-1][:200])
        if dst.stat().st_size <= recipe.max_bytes:
            break
    else:
        raise TranscodeError("could not make the file small enough; try a shorter clip")
    out = probe(dst) if recipe.ext != "webp" else {"duration": seconds, "width": 512, "height": 512}
    return dst, {**out, "size_bytes": dst.stat().st_size, "trimmed": seconds < (info["duration"] or 0) - 0.05}
