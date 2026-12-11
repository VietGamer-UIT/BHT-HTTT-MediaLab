from pathlib import Path

import lecture.join as join_module
from lecture.join import output_size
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



def test_output_profile_uses_the_repository_lecture_package():
    expected = Path(__file__).resolve().parents[2] / "lecture" / "join.py"
    assert Path(join_module.__file__).resolve() == expected


def test_image_only_sources_can_select_a_duration_weighted_canvas():
    images = [
        {"kind": "image", "orientation": "portrait", "seconds": 5},
        {"kind": "image", "orientation": "landscape", "seconds": 5},
    ]
    assert output_size(images, "auto") == (1920, 1080)


def test_auto_output_profile_prefers_landscape_for_equal_orientation_durations():
    portrait_landscape = [
        {"kind": "video", "orientation": "portrait", "seconds": 60},
        {"kind": "video", "orientation": "landscape", "seconds": 60},
    ]
    landscape_square = [
        {"kind": "video", "orientation": "landscape", "seconds": 60},
        {"kind": "video", "orientation": "square", "seconds": 60},
    ]
    portrait_square = [
        {"kind": "video", "orientation": "portrait", "seconds": 60},
        {"kind": "video", "orientation": "square", "seconds": 60},
    ]
    assert output_size(portrait_landscape, "auto") == (1920, 1080)
    assert output_size(landscape_square, "auto") == (1920, 1080)
    assert output_size(portrait_square, "auto") == (1080, 1920)
