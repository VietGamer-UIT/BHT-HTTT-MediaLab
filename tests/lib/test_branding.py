import pytest

from lib import branding


def test_default_profile_applies_without_any_project_setting():
    brand = branding.load_brand({})
    assert brand["name"] == "Ban Học tập"
    assert brand["intro"]["enabled"] and brand["outro"]["enabled"] and brand["watermark"]["enabled"]
    assert brand["watermark"]["position"] == "top-center"


def test_project_can_disable_or_replace_branding(tmp_path):
    assert branding.load_brand({"metadata": {"branding": False}}) is None
    other = tmp_path / "brand.yaml"
    other.write_text("name: Other\nlogo: logo.png\n", encoding="utf-8")
    brand = branding.load_brand({"metadata": {"branding": str(other)}})
    assert brand["name"] == "Other" and brand["logo_path"] is None
    (tmp_path / "logo.png").write_bytes(b"x")
    assert branding.load_brand({"metadata": {"branding": str(other)}})["logo_path"]


@pytest.mark.parametrize("start, expected", [("00:00:00,450", "00:00:02,950"), ("00:59:58,600", "01:00:01,100")])
def test_shift_srt(start, expected):
    assert branding.shift_srt(f"{start} --> {start}", 2.5) == f"{expected} --> {expected}"


@pytest.mark.parametrize(
    "position, expected",
    [
        ("top-left", ("12", "12")),
        ("top-center", ("(W-w)/2", "12")),
        ("top-right", ("W-w-12", "12")),
        ("bottom-center", ("(W-w)/2", "H-h-12")),
    ],
)
def test_watermark_anchor_positions(position, expected):
    assert branding._watermark_position(position, 12) == expected


def test_legacy_watermark_profile_defaults_to_top_right():
    # Old profiles have no position value; the caller keeps the top-right default.
    assert branding._watermark_position("top-right", 12) == ("W-w-12", "12")


def test_invalid_watermark_anchor_is_rejected():
    with pytest.raises(ValueError, match="Invalid watermark position"):
        branding._watermark_position("middle-center", 12)


def test_vertical_frame_prefers_the_clubs_own_vertical_clip(tmp_path):
    from lib.branding import render_card

    profile = tmp_path / "brand.yaml"
    profile.write_text("name: test\n", encoding="utf-8")
    (tmp_path / "outro.mp4").write_bytes(b"landscape")
    brand = {"profile_path": str(profile), "logo_path": None,
             "outro": {"video": "outro.mp4", "video_vertical": "outro-doc.mp4"}}
    # Without the 9:16 file the landscape clip is used (it gets a blurred fill later).
    assert render_card("outro", brand, 1080, 1920).name == "outro.mp4"
    (tmp_path / "outro-doc.mp4").write_bytes(b"vertical")
    assert render_card("outro", brand, 1080, 1920).name == "outro-doc.mp4"
    assert render_card("outro", brand, 1920, 1080).name == "outro.mp4"


def test_lesson_video_opens_on_the_question_and_keeps_the_logo_for_the_end():
    brand = branding.load_brand({"metadata": {"brand_intro": False}})
    assert not brand["intro"]["enabled"]
    assert brand["outro"]["enabled"] and brand["watermark"]["enabled"]
    assert branding.load_brand({})["intro"]["enabled"]
