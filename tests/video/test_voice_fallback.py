from tools.video import bht_lesson


def test_a_broken_voice_gives_a_captions_only_draft_not_a_crash(monkeypatch, tmp_path):
    calls = []

    def broken(*args, **kwargs):
        calls.append(kwargs["engine"])
        raise RuntimeError("model hỏng")

    monkeypatch.setattr(bht_lesson, "synthesize_sections", broken)
    lesson = {"voice_mode": "local_tts", "sections": [{"narration": "Xin chào các bạn."}]}
    result = bht_lesson._prepare_voice(lesson, tmp_path)
    assert result == (None, None, None)
    assert calls == ["vieneu", "vieneu"]  # same voice twice, never another voice
    assert lesson["voice_mode"] == "silent"
