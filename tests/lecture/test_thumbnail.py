import numpy as np

from lecture.thumbnail import score_frame


def test_thumbnail_score_rejects_black_blank_and_underexposed_frames():
    assert score_frame(np.zeros((360, 640, 3), dtype=np.uint8)) is None
    assert score_frame(np.full((360, 640, 3), 120, dtype=np.uint8)) is None


def test_thumbnail_score_prefers_clear_contrasty_content():
    frame = np.zeros((360, 640, 3), dtype=np.uint8)
    frame[:, ::2] = 235
    score = score_frame(frame)

    assert score is not None
    assert score > 20
