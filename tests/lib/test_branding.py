import pytest

from lib import branding


def test_default_profile_applies_without_any_project_setting():
    brand = branding.load_brand({})
    assert brand["name"] == "Ban Học tập"
    assert brand["intro"]["enabled"] and brand["outro"]["enabled"] and brand["watermark"]["enabled"]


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
