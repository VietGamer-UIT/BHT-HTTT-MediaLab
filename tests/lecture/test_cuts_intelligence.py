import numpy as np

from lecture.analyze import quiet_level
from lecture.cuts import propose


def _words(text: str, start: float) -> list[dict]:
    parts = text.split()
    rows = []
    cursor = start
    for index, part in enumerate(parts):
        token = part + ("." if index == len(parts) - 1 else " ")
        rows.append({"w": token, "s": cursor, "e": cursor + 0.25, "p": 0.95})
        cursor += 0.3
    return rows


def test_slide_motion_during_silence_is_kept_instead_of_compressed():
    levels = np.array([-80.0] * 300, dtype=np.float32)
    changed = [0.0] + [0.08] * 7

    cuts = propose(levels, [], changed, step=2.0, gentle=True, preserve_motion=True)

    assert any(c["action"] == "keep" and "animation" in c["reason"].lower() for c in cuts)


def test_static_slide_silence_without_motion_is_preserved_for_reading():
    levels = np.array([-80.0] * 300, dtype=np.float32)

    cuts = propose(levels, [], [0.0] * 8, step=2.0, gentle=True, preserve_motion=True)

    assert any(
        c["kind"] == "silence"
        and c["action"] == "keep"
        and c["proposal_action"] == "preserve_explanation"
        and c["review_status"] == "pending"
        for c in cuts
    )


def test_long_slide_silence_is_review_only_and_defaults_to_keep():
    levels = np.full(1600, -80.0, dtype=np.float32)
    cuts = propose(levels, [], [0.0] * 41, step=2.0, gentle=True, preserve_motion=True)

    long_silence = [cut for cut in cuts if cut["evidence"].get("review_hint") == "possible_disconnect_or_reading_pause"]
    assert len(long_silence) == 1
    assert long_silence[0]["action"] == "keep"
    assert long_silence[0]["proposal_action"] == "review"
    assert long_silence[0]["review_status"] == "pending"
    assert long_silence[0]["enabled"] is True
    assert "Mặc định giữ nguyên" in long_silence[0]["reason"]


def test_continuous_presenter_audio_does_not_generate_silence_edits_on_static_slide():
    levels = np.full(400, -26.0, dtype=np.float32)
    words = _words("The presenter explains the formula step by step", 1.0)

    cuts = propose(levels, words, [0.0] * 11, step=2.0, gentle=True, preserve_motion=True)

    assert not [cut for cut in cuts if cut["kind"] in {"silence", "waiting"}]


def test_repeated_sentences_are_suggested_but_disabled_by_default():
    phrase = "The editor should keep source footage intact"
    words = _words(phrase, 2.0) + _words(phrase, 30.0)

    cuts = propose(np.array([-20.0] * 1000, dtype=np.float32), words, [0.0] * 26, step=2.0)

    retakes = [c for c in cuts if c["kind"] == "retake"]
    assert retakes
    assert all(c["enabled"] is False for c in retakes)


def test_repeated_cta_is_suggested_but_not_auto_cut():
    words = _words("Please follow the channel for more lessons", 2.0)
    words += _words("Please follow the channel for more lessons", 30.0)

    cuts = propose(np.array([-20.0] * 1000, dtype=np.float32), words, [0.0] * 26, step=2.0)

    cta = [c for c in cuts if c["kind"] == "cta"]
    assert len(cta) == 1
    assert cta[0]["enabled"] is False



def test_quiet_level_detects_constant_digital_silence_without_marking_loud_audio_silent():
    silence = np.full(300, -80.0, dtype=np.float32)
    loud_room_tone = np.full(300, -30.0, dtype=np.float32)

    assert quiet_level(silence) > float(silence.max())
    assert quiet_level(loud_room_tone) < float(loud_room_tone.min())
