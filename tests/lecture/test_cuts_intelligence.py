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

    preserved = next(c for c in cuts if c["action"] == "keep" and "animation" in c["reason"].lower())
    assert preserved["proposal_action"] == "preserve_animation"
    assert preserved["review_status"] == "pending"
    assert preserved["confidence"] >= 0.9
    assert preserved["source_evidence"]["source"] == "audio_and_screen_activity"
    assert preserved["source_evidence"]["motion_preserved_by_pipeline"] is True


def test_silent_pauses_without_motion_remain_cut_candidates():
    levels = np.array([-80.0] * 300, dtype=np.float32)

    cuts = propose(levels, [], [0.0] * 8, step=2.0, gentle=True, preserve_motion=True)

    candidate = next(c for c in cuts if c["kind"] == "silence" and c["action"] == "cut")
    assert candidate["proposal_action"] == "cut_candidate"
    assert candidate["review_status"] == "pending"
    assert candidate["source_evidence"]["audio_state"] == "silence"
    assert candidate["source_evidence"]["screen_activity_ratio"] == 0.0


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
