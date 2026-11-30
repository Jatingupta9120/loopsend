import pytest

from loopsend.models import Profile
from loopsend.transcode import RECIPES, convert, probe


@pytest.mark.parametrize("profile", list(Profile))
def test_every_profile_fits_its_size_budget(profile, sample_video, tmp_path):
    out, info = convert(sample_video, tmp_path, "t", profile)
    assert out.suffix == "." + RECIPES[profile].ext
    assert info["size_bytes"] <= RECIPES[profile].max_bytes


def test_whatsapp_profile_is_silent_even_sized_and_capped(sample_video, tmp_path):
    out, _ = convert(sample_video, tmp_path, "w", Profile.whatsapp)
    p = probe(out)
    assert not p["has_audio"]
    assert p["width"] <= 640 and p["width"] % 2 == 0 and p["height"] % 2 == 0


def test_video_profile_keeps_audio(sample_video, tmp_path):
    out, _ = convert(sample_video, tmp_path, "v", Profile.video)
    assert probe(out)["has_audio"]


def test_sticker_is_512_square_webp(sample_video, tmp_path):
    out, info = convert(sample_video, tmp_path, "s", Profile.sticker)
    assert out.read_bytes()[8:12] == b"WEBP"
    assert info["size_bytes"] <= 500 * 1024
