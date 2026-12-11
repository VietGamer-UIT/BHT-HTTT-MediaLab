from pathlib import Path

import lecture.join as join_module
from lecture.join import output_size, resolve_output_profile
from lecture.render import _output_size


def test_explicit_output_profiles_are_standard_full_hd_canvases():
    clips = [{"kind": "video", "orientation": "portrait", "seconds": 60}]
    assert output_size(clips, "vertical") == (1080, 1920)
    assert output_size(clips, "landscape") == (1920, 1080)
    assert output_size(clips, "square") == (1080, 1080)


def test_auto_output_profile_uses_duration_weighted_source_orientation():
    items = [
        {"kind": "video", "orientation": "portrait", "seconds": 61},
        {"kind": "video", "orientation": "portrait", "seconds": 58},
        {"kind": "video", "orientation": "landscape", "seconds": 8},
    ]
    assert output_size(items, "auto") == (1080, 1920)


def test_screen_recording_landscape_profile_is_preserved():
    items = [{"kind": "video", "orientation": "landscape", "seconds": 350}]
    assert output_size(items, "auto") == (1920, 1080)
    assert _output_size({"width": 1920, "height": 1080}) == (1920, 1080)


def test_square_footage_stays_square_in_auto_profile():
    items = [{"kind": "video", "orientation": "square", "seconds": 90}]
    assert output_size(items, "auto") == (1080, 1080)
    assert _output_size({"width": 1080, "height": 1080}) == (1080, 1080)




def test_auto_portrait_slide_recordings_select_vertical_canvas():
    items = [{"kind": "video", "orientation": "portrait", "width": 1080, "height": 1920, "seconds": 120}]
    assert output_size(items, "auto", "slides") == (1080, 1920)


def test_auto_landscape_slide_recordings_select_landscape_canvas():
    items = [{"kind": "video", "orientation": "landscape", "width": 1920, "height": 1080, "seconds": 120}]
    assert output_size(items, "auto", "slides") == (1920, 1080)


def test_auto_square_slide_recordings_select_square_canvas():
    items = [{"kind": "video", "orientation": "square", "width": 1080, "height": 1080, "seconds": 120}]
    assert output_size(items, "auto", "slides") == (1080, 1080)


def test_mixed_auto_profile_uses_total_source_duration_and_warns_operator():
    items = [
        {"id": "p1", "kind": "video", "name": "portrait.mp4", "orientation": "portrait", "width": 1080, "height": 1920, "seconds": 120},
        {"id": "l1", "kind": "video", "name": "landscape.mp4", "orientation": "landscape", "width": 1920, "height": 1080, "seconds": 60},
        {"id": "s1", "kind": "video", "name": "square.mp4", "orientation": "square", "width": 1080, "height": 1080, "seconds": 30},
    ]
    profile = resolve_output_profile(items, "auto", "slides")
    assert (profile["width"], profile["height"]) == (1080, 1920)
    assert profile["duration_by_orientation"] == {"portrait": 120.0, "landscape": 60.0, "square": 30.0}
    assert profile["mixed_orientations"] is True
    assert profile["padding_required"] is True
    assert "không crop" in " ".join(profile["warnings"])


def test_explicit_profile_overrides_auto_orientation_for_slides():
    portrait = [{"kind": "video", "orientation": "portrait", "width": 1080, "height": 1920, "seconds": 120}]
    assert output_size(portrait, "landscape", "slides") == (1920, 1080)
    assert output_size(portrait, "square", "slides") == (1080, 1080)


def test_padding_metadata_flags_sources_that_do_not_match_output_canvas():
    items = [
        {"id": "wide", "orientation": "landscape", "width": 1920, "height": 1080, "seconds": 90},
        {"id": "portrait", "orientation": "portrait", "width": 1080, "height": 1920, "seconds": 30},
    ]
    profile = resolve_output_profile(items, "landscape")
    assert profile["layout_policy"] == "fit_pad_no_crop"
    assert profile["padding_source_ids"] == ["portrait"]
    assert profile["source_layouts"][0]["padding_required"] is False
    assert profile["source_layouts"][1]["fit_policy"] == "scale_down_and_pad"


def test_output_profile_handles_unknown_or_nonfinite_durations_safely():
    items = [
        {"kind": "video", "orientation": "portrait", "seconds": float("nan")},
        {"kind": "video", "orientation": "landscape", "seconds": -10},
    ]
    assert output_size(items, "auto") == (1920, 1080)


def test_output_profile_uses_the_repository_lecture_package():
    expected = Path(__file__).resolve().parents[2] / "lecture" / "join.py"
    assert Path(join_module.__file__).resolve() == expected
