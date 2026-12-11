import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from lecture import analyze, cuts, join, project as project_module, render, server, stages, verify
from lecture.project import FPS, Project, frames_of, keep_ranges, keeps_from_cuts, speed_of, speed_up, to_output

VOICE, ROOM = -20.0, -65.0


def level(*spans, total):
    """50 ms loudness track with speech in the given (start, end) seconds."""
    result = np.full(int(total * 20), ROOM)
    for a, b in spans:
        result[int(a * 20): int(b * 20)] = VOICE
    return result


def words(text, start, end):
    parts = text.split()
    step = (end - start) / len(parts)
    return [{"w": " " + p, "s": round(start + i * step, 2), "e": round(start + (i + 1) * step, 2), "p": 1}
            for i, p in enumerate(parts)]


def test_timeline_merges_overlapping_cuts_and_maps_times():
    keeps = keep_ranges(100 * FPS, [(10, 20), (15, 30), (95, 100)])
    assert keeps == [(0, 10 * FPS), (30 * FPS, 95 * FPS)]
    assert to_output(keeps, 5) == 5
    assert to_output(keeps, 25) == 10  # inside a cut: the join
    assert to_output(keeps, 40) == 20


def test_parts_cover_every_frame_once():
    keeps = [(0, 100_000), (100_500, 100_510)] + [(200_000 + i * 100, 200_050 + i * 100) for i in range(90)]
    parts = render.plan_parts(keeps)
    assert sum(b - a for p in parts for a, b, _ in p) == sum(b - a for a, b in keeps)
    assert all(sum(map(project_module.frames_of, p)) <= render.PART_FRAMES for p in parts)


def test_fast_stretches_keep_every_later_moment_in_place():
    keeps = project_module.speed_up([(0, 1000), (2000, 30_000)], [(100, 500), (900, 2100), (3000, 29_000)])
    length = sum(map(project_module.frames_of, keeps))
    assert [k[2] for k in keeps] == [1, 8, 1, 8, 8, 1, 8, 1]
    assert sum(project_module.frames_of(k) for p in render.plan_parts(keeps) for k in p) == length
    assert to_output(keeps, 100 / FPS) == pytest.approx(100 / FPS)
    assert to_output(keeps, 500 / FPS) == pytest.approx(150 / FPS)
    assert to_output(keeps, 29_999 / FPS) == pytest.approx((length - 1) / FPS)



def test_speed_controls_support_x2_x4_x8_and_legacy_fast_defaults_to_x8():
    keeps = speed_up(
        [(0, 1200)],
        [(100, 200, 2), (300, 500, 4), (700, 900, 8), (1000, 1050)],
    )
    assert keeps == [
        (0, 100, 1), (100, 200, 2), (200, 300, 1), (300, 500, 4),
        (500, 700, 1), (700, 900, 8), (900, 1000, 1), (1000, 1050, 8),
        (1050, 1200, 1),
    ]
    assert [speed_of(k) for k in keeps] == [1, 2, 1, 4, 1, 8, 1, 8, 1]
    assert frames_of((100, 200, 2)) == 50
    assert frames_of((300, 500, 4)) == 50
    assert frames_of((700, 900, 8)) == 25
    assert frames_of((1000, 1050, 8)) == 7
    assert to_output(keeps, 150 / FPS) == pytest.approx(125 / FPS)
    assert to_output(keeps, 400 / FPS) == pytest.approx(275 / FPS)


def test_keep_action_overrides_cut_and_speed_is_segment_local():
    keeps = keeps_from_cuts(100, [
        {"start": 10 / FPS, "end": 20 / FPS, "enabled": True, "action": "cut"},
        {"start": 15 / FPS, "end": 17 / FPS, "enabled": True, "action": "keep"},
        {"start": 30 / FPS, "end": 40 / FPS, "enabled": True, "action": "fast", "speed": 2},
        {"start": 40 / FPS, "end": 50 / FPS, "enabled": True, "action": "fast"},
        {"start": 60 / FPS, "end": 70 / FPS, "enabled": False, "action": "cut"},
    ])
    assert keeps == [
        (0, 10, 1), (15, 17, 1), (20, 30, 1),
        (30, 40, 2), (40, 50, 8), (50, 100, 1),
    ]


def test_conflicting_overlapping_fast_speeds_are_rejected():
    with pytest.raises(ValueError, match="chồng lấn"):
        speed_up([(0, 100)], [(10, 60, 2), (50, 80, 4)])



def test_project_keeps_reads_legacy_fast_artifacts_as_x8(recording):
    recording.save("cuts", {"cuts": [
        {"start": 1, "end": 2, "enabled": True, "action": "fast"},
        {"start": 4, "end": 5, "enabled": True, "action": "fast", "speed": 2},
    ]})
    kept = recording.keeps()
    assert speed_of(next(k for k in kept if k[0] == 30)) == 8
    assert speed_of(next(k for k in kept if k[0] == 120)) == 2


def test_subtitles_follow_multiple_speed_sections_and_intro_offset():
    keeps = [(0, 30, 1), (30, 60, 2), (60, 90, 4), (90, 120, 1)]
    said = (
        words("Bài đầu.", 0.1, 0.8)
        + words("Viết nhanh.", 1.1, 1.4)
        + words("Số liệu.", 1.6, 1.7)
        + words("Kết thúc.", 3.1, 3.5)
    )
    cues = render.subtitle_cues(said, keeps, 2.0)
    assert [cue["text"] for cue in cues] == ["Bài đầu.", "Kết thúc."]
    assert cues[0]["start"] == pytest.approx(2.1, abs=0.05)
    assert cues[1]["start"] == pytest.approx(3.85, abs=0.05)


def test_cuts_remove_dead_air_and_trouble_but_not_teaching():
    track = level((0, 5), (80, 90), (91, 95), (120, 140), total=150)
    said = (words("Hôm nay chúng ta học về khóa chính.", 0, 5)
            + words("Khóa ngoại trỏ tới khóa chính của bảng khác và dùng để liên kết các bảng.", 80, 90)
            + words("Mạng bị lag để mình chia sẻ lại màn hình.", 91, 95)
            + words("Câu lệnh tiếp theo.", 120, 140))
    still = [0.0] * 75
    found = cuts.propose(track, said, still, 2.0)
    enabled = [(c["start"], c["end"], c["kind"]) for c in found if c["enabled"]]
    assert (5.4, 79.6, "waiting") in enabled
    assert any(k == "technical" and 90.9 <= a and b <= 95.2 for a, b, k in enabled)
    assert not any(a < 89.9 and b > 80.1 for a, b, _ in enabled)


def test_for_you_is_not_mistaken_for_waiting():
    said = words("Mình sẽ giải đáp cho các bạn.", 0, 4) + words("Các bạn đợi mình xíu nha.", 10, 13)
    texts = [c["text"] for c in cuts.propose(level((0, 4), (10, 13), total=14), said, [0.0] * 7, 2.0) if c["text"]]
    assert texts == ["Các bạn đợi mình xíu nha."]


def test_gentle_mode_never_cuts_words():
    track = level((0, 5), (8, 12), (30, 40), total=40)
    said = words("Hôm nay học khóa chính.", 0, 5) + words("Các bạn nghe rõ không?", 8, 12) + words("Ta tiếp tục.", 30, 40)
    found = [c for c in cuts.propose(track, said, [0.0] * 20, 2.0, gentle=True) if c["enabled"]]
    assert [(c["start"], c["end"]) for c in found] == [(12.6, 29.4)]


def test_silence_with_screen_activity_is_sped_up_not_removed():
    track = level((0, 5), (60, 90), total=90)
    moving = [0.05] * 45
    silent = [c for c in cuts.propose(track, words("a b", 0, 5) + words("c d", 60, 90), moving, 2.0) if c["start"] == 5.4]
    assert silent and silent[0]["action"] == "fast"


def test_invented_sentences_in_silence_are_dropped():
    track = level((0, 5), total=30)
    real, fake = words("Cảm ơn các bạn.", 0, 5), words("Hãy subscribe cho kênh La La School.", 20, 24)
    assert analyze.drop_invented(real + fake, track) == real
    glued = [{**w, "s": 5, "e": 5} for w in fake]
    assert analyze.drop_invented(real + glued, track) == real
    spoken = words("Hãy subscribe cho kênh Ghiền Mì Gõ để không bỏ lỡ những video hấp dẫn chúc các bạn thi tốt", 0, 5)
    assert "".join(w["w"] for w in analyze.drop_invented(spoken, track)).strip() == "chúc các bạn thi tốt"


def test_subtitles_drop_cut_words_and_never_overlap():
    said = words("một hai ba bốn năm", 0, 5) + words(" ".join(["chữ"] * 60) + ".", 20, 38)
    cues = render.subtitle_cues(said, keep_ranges(40 * FPS, [(5, 20)]), 2.5)
    assert cues[0]["start"] == 2.5
    assert sum(len(c["text"].split()) for c in cues) == 65
    assert all(a["end"] <= b["start"] for a, b in zip(cues, cues[1:]))
    assert all(len(c["text"].split()) > 5 for c in cues[1:])
    assert all(len(line) <= 45 for c in cues for line in c["text"].split("\n"))


def test_tile_stays_masked_while_the_face_is_briefly_lost():
    face = {"x": 0.8, "y": 0.1, "w": 0.05, "h": 0.12}
    faces = [{**face, "t": t} for t in (0, 2, 4, 100, 102)]
    masks = analyze.face_tiles(faces, 200, 16 / 9)
    assert len(masks) == 1 and masks[0]["start"] == 0 and masks[0]["end"] == 106
    assert masks[0]["x"] < 0.8 and masks[0]["x"] + masks[0]["w"] > 0.85


@pytest.fixture
def recording(tmp_path, monkeypatch):
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg is not installed")
    monkeypatch.setattr(project_module, "PROJECTS_DIR", tmp_path / "projects")
    monkeypatch.setenv("LECTURE_ENCODER", "x264")
    source = tmp_path / "Bài giảng 1.mp4"
    subprocess.run([
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=15:d=12", "-f", "lavfi", "-i",
        "sine=440:d=12", "-c:v", "libx264", "-g", "150", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(source),
    ], check=True)
    made = Project.create(source)
    assert made.slug == "bai-giang-1"
    made.save("options", {"hide": True, "consent": True, "branding": False})
    return made


def test_gate_needs_consent_and_order(recording):
    assert stages.advance(recording, print) == "ingest"
    recording.save("options", {"hide": False})
    with pytest.raises(ValueError, match="đồng ý"):
        stages.approve(recording, "ingest")
    with pytest.raises(ValueError, match="lượt"):
        stages.approve(recording, "render")


def test_every_kind_of_video_gets_the_intro_but_slides_get_no_logo(recording):
    made = {k: stages.clean(recording, "options", {"type": k, "cards": False, "branding": False})
            for k in ("board", "paper", "slides", "other")}
    assert all(m["cards"] is True for m in made.values())
    assert all("branding" not in m for m in made.values())
    assert [k for k, m in made.items() if not m["logo"]] == ["slides"]


@pytest.fixture(autouse=True)
def no_download(monkeypatch):
    """Tests stay offline: the ffmpeg fallback cleans the voice."""
    monkeypatch.setattr("lecture.voice.denoiser", lambda: None)


def test_render_matches_the_cut_list_and_hides_the_mask(recording, monkeypatch, tmp_path):
    monkeypatch.setattr(render, "scan", lambda *_: (np.zeros(0), []))
    recording.save("cuts", {"cuts": [
        {"start": 2, "end": 5.5, "enabled": True, "action": "cut"},
        {"start": 8, "end": 9, "enabled": False, "action": "cut"},
        {"start": 0.5, "end": 1.5, "enabled": True, "action": "fast", "speed": 2},
        {"start": 9.2, "end": 11.6, "enabled": True, "action": "fast", "speed": 4},
    ]})
    recording.save("masks", {"masks": [{"x": 0.5, "y": 0, "w": 0.5, "h": 0.5, "start": 0, "end": 12, "enabled": True}]})
    recording.save("transcript", {"words": words("một hai ba.", 6, 9)})
    recording.work.mkdir()
    render.render(recording, print, _brand_loader=lambda: None)
    report = recording.load("report")
    assert report["problems"] == [] and report["duration"] == pytest.approx(6.2, abs=0.1)
    assert report["resolution"] == "1920x1080"
    assert report["fps"] == pytest.approx(FPS, abs=0.01)
    assert any("Resolution" in item["text"] for item in report["checks"])
    assert any("FPS" in item["text"] for item in report["checks"])
    assert any("SRT hợp lệ" in item["text"] for item in report["checks"])
    # The checks must also catch a bad video: cut a word out and drop the sound.
    recording.save("transcript", {"words": words("một hai ba.", 6, 9) + words("mất rồi.", 3, 4)})
    final = recording.renders / "final.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(final), "-af", "volume=0", "-c:v", "copy", str(tmp_path / "m.mp4")], check=True)
    original = final.read_bytes()
    final.write_bytes((tmp_path / "m.mp4").read_bytes())
    failed = " ".join(c["text"] for c in verify.verify(recording, recording.keeps(), {}, print) if not c["ok"])
    assert "0/3 từ" in failed and "mất rồi" in failed
    final.write_bytes(original)
    assert recording.load("cues")["cues"][0]["start"] == pytest.approx(2.0, abs=0.05)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "4", "-i", str(recording.renders / "final.mp4"), "-frames:v", "1",
                          "-vf", "scale=64:36", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    frame = np.frombuffer(raw, np.uint8).reshape(36, 64)
    assert frame[2:15, 35:62].max() < 24 < frame[2:15, 2:30].max()



def test_srt_validator_rejects_invalid_and_out_of_range_cues(tmp_path):
    subtitle = tmp_path / "bad.srt"
    subtitle.write_text(
        """1
00:00:02,000 --> 00:00:01,000
Subtitle with reversed times
""",
        encoding="utf-8",
    )
    valid, message = render._validate_srt(subtitle, 10.0, expected_speech=True)
    assert not valid and "timestamp không hợp lệ" in message

    subtitle.write_text(
        """1
00:00:09,000 --> 00:00:11,000
Subtitle beyond video
""",
        encoding="utf-8",
    )
    valid, message = render._validate_srt(subtitle, 10.0, expected_speech=True)
    assert not valid and "vượt thời lượng video" in message


def test_render_uses_the_real_bht_brand_profile_once(recording, monkeypatch):
    monkeypatch.setattr(render, "scan", lambda *_: (np.zeros(0), []))
    recording.save("options", {
        "type": "board",
        "logo": "top-right",
        "cards": False,
        "branding": False,
        "consent": True,
    })
    recording.save("cuts", {"cuts": []})
    recording.save("masks", {"masks": []})
    recording.save("transcript", {"words": words("Bài học thử nghiệm.", 6, 9)})

    render.render(recording, print)

    report = recording.load("report")
    assert report["duration"] == pytest.approx(20.0, abs=0.15)
    assert not any("Thời lượng lệch" in item for item in report["problems"])
    assert recording.load("cues")["offset"] == pytest.approx(4.0)
    assert recording.load("cues")["cues"][0]["start"] == pytest.approx(10.0, abs=0.05)
    assert (recording.renders / "final.mp4").is_file()
    assert (recording.renders / "final.srt").is_file()
    # Verify the generated subtitle file is UTF-8 and preserves Vietnamese diacritics.
    subtitle_text = (recording.renders / "final.srt").read_text(encoding="utf-8")
    assert "Bài học thử nghiệm." in subtitle_text
    assert report["resolution"] == "1920x1080"
    assert report["fps"] == pytest.approx(FPS, abs=0.01)
    assert not any("FPS không hợp lệ" in item for item in report["problems"])

    # Full FFmpeg render -> package -> schema-validated manifest. The runner
    # uses synthetic media; this does not claim Windows/NVIDIA hardware coverage.
    from lecture import publish

    recording.save("clips", {"clips": []})
    recording.save("publish", {
        "title": "BHT video test",
        "description": "Synthetic local render used to verify the delivery contract.",
        "hashtags": [],
        "chapters": [],
        "thumbnail_time": 9.0,
        "thumbnail_candidates": [],
    })
    folder = publish.build_package(recording, print)
    import json
    manifest_path = folder / "media-manifest.json"
    manifest_text = manifest_path.read_text(encoding="utf-8")
    manifest = json.loads(manifest_text)

    assert manifest["job"]["pipeline"] == "lecture-edit"
    assert manifest["job"]["job_id"]
    assert manifest["render"]["video_codec"]
    assert manifest["render"]["has_audio"] is True
    assert manifest["transcription"]["timing"]["status"] == "model_estimated"
    assert manifest["approval"]["human_review_required"] is True
    assert manifest["approval"]["publication_status"] == "not_published_human_review_required"
    assert manifest["approval"]["external_publication_performed"] is False
    assert {asset["path"] for asset in manifest["assets"]} >= {"video.mp4", "video.srt", "thumbnail.jpg"}
    video_asset = next(asset for asset in manifest["assets"] if asset["path"] == "video.mp4")
    import hashlib
    assert video_asset["sha256"] == hashlib.sha256((folder / "video.mp4").read_bytes()).hexdigest()
    assert str(recording.source) not in manifest_text
    assert "Bài học thử nghiệm." not in manifest_text


def test_a_messy_folder_becomes_one_recording(tmp_path, monkeypatch):
    raw = tmp_path / "Video thô 'bài 1'"
    raw.mkdir()

    def clip(name, color, tone, *extra, size="640x360"):
        sound = ["-f", "lavfi", "-i", f"sine=f={tone}:d=3"] if tone else []
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color={color}:s={size}:r=25:d=3", *sound, *extra, str(raw / name)], check=True)

    clip("zz.mov", "red", 400, "-metadata", "creation_time=2026-12-20T01:00:00Z")
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=523:d=8", "-c:a", "pcm_s16le", str(raw / "licensed-music.wav")], check=True)
    clip("VID_20261220_090000.mkv", "green", 0, size="360x640")
    clip("aa.avi", "blue", 500, "-af", "volume=-30dB")
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=white:s=900x900", "-frames:v", "1", str(raw / "anh.png")], check=True)
    shutil.copy(raw / "zz.mov", raw / "zz (1).mov")
    (raw / "hong.mp4").write_bytes(b"not a video")
    monkeypatch.setattr("lecture.project.PROJECTS_DIR", tmp_path / "projects")
    project = Project.create(raw)
    source = project.load("source")
    assert len(source["items"]) == 4 and len(source["skipped"]) == 2
    assert len(source["audio_assets"]) == 1
    assert source["audio_assets"][0]["name"] == "licensed-music.wav"
    assert source["audio_assets"][0]["codec"] == "pcm_s16le"
    ids = {Path(i["name"]).suffix: i["id"] for i in source["items"]}
    order = [{"id": ids[s], "enabled": s != ".avi"} for s in (".mov", ".png", ".mkv", ".avi")]
    project.save("options", stages.clean(project, "options", {"order": order}))
    project.save("script", {"text": "Keep source footage and B-roll terms.", "documents": []})
    join.join(project, print)
    assert project.load("script")["text"] == "Keep source footage and B-roll terms."
    joined = project.load("source")
    assert joined["duration"] == pytest.approx(11, abs=0.1) and joined["still"] == [[3, 8], [8, 11]]
    for at, rgb in ((1.5, (254, 0, 0)), (5, (255, 255, 255)), (9.5, (0, 127, 0))):
        pixel = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(at), "-i", str(project.source), "-frames:v", "1", "-vf",
                                "crop=2:2", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout[:3]
        assert [v > 90 for v in pixel] == [v > 90 for v in rgb]  # same clip; its exposure is evened out
    cut = {"start": 2, "end": 9, "enabled": True}
    assert [(c["start"], c["end"]) for c in join.spare([cut], joined["still"])] == [(2, 3)]
    # Adding a clip later asks for the order again.
    clip("them.mp4", "gray", 300)
    assert len(Project.create(raw).load("source")["items"]) == 5


def test_hiding_people_is_opt_in(recording, monkeypatch):
    seen = []
    for name in ("_prepare",):
        monkeypatch.setattr(stages, name, lambda project, stage, log: seen.append(stage))
    recording.save("options", {"consent": True})
    recording.save("cuts", {"cuts": []})
    stages.advance(recording, print)
    stages.approve(recording, "ingest")
    assert stages.advance(recording, print) == "cuts"
    stages.approve(recording, "cuts")
    assert stages.advance(recording, print) == "render"



def test_cuts_accept_only_x2_x4_x8_and_keep_legacy_fast_at_x8(recording):
    cleaned = stages.clean(recording, "cuts", {"cuts": [
        {"start": 1, "end": 2, "enabled": True, "action": "fast", "speed": 2},
        {"start": 3, "end": 4, "enabled": True, "action": "fast", "speed": 4},
        {"start": 5, "end": 6, "enabled": True, "action": "fast"},
        {"start": 7, "end": 8, "enabled": True, "action": "keep"},
        {"start": 9, "end": 10, "enabled": True, "action": "cut"},
    ]})
    assert [row.get("speed") for row in cleaned["cuts"][:3]] == [2, 4, 8]
    assert [row["action"] for row in cleaned["cuts"]] == ["fast", "fast", "fast", "keep", "cut"]
    with pytest.raises(ValueError, match="x2, x4 hoặc x8"):
        stages.clean(recording, "cuts", {"cuts": [
            {"start": 1, "end": 2, "enabled": True, "action": "fast", "speed": 3}
        ]})
    with pytest.raises(ValueError, match="chồng lấn"):
        stages.clean(recording, "cuts", {"cuts": [
            {"start": 1, "end": 4, "enabled": True, "action": "fast", "speed": 2},
            {"start": 3, "end": 5, "enabled": True, "action": "fast", "speed": 4},
        ]})


def test_bht_brand_validation_requires_logo_intro_and_outro(tmp_path):
    profile = tmp_path / "brand.yaml"
    logo = tmp_path / "logo.png"
    intro = tmp_path / "intro.mp4"
    outro = tmp_path / "outro.mp4"
    profile.write_text("name: Ban Học tập\n", encoding="utf-8")
    for path in (logo, intro, outro):
        path.write_bytes(b"fixture")
    brand = {
        "name": "Ban Học tập",
        "department": "Khoa Hệ thống Thông tin",
        "profile_path": str(profile),
        "logo_path": str(logo),
        "watermark": {"enabled": True, "opacity": 0.8, "width_ratio": 0.2, "margin_ratio": 0.045},
        "intro": {"enabled": True, "seconds": 4, "video": "intro.mp4"},
        "outro": {"enabled": True, "seconds": 4, "video": "outro.mp4"},
    }
    assert render.validate_bht_brand(brand) is brand
    outro.unlink()
    with pytest.raises(RuntimeError, match="outro"):
        render.validate_bht_brand(brand)


def test_edited_numbers_cannot_reach_ffmpeg_as_text(recording):
    mask = {"x": "0:t=fill,movie=secret", "y": 0, "w": 1, "h": 1, "start": 0, "end": 5}
    with pytest.raises(ValueError):
        stages.clean(recording, "masks", {"masks": [mask]})


def test_review_page_is_local_and_only_edits_the_open_gate(recording):
    stages.advance(recording, print)
    client = TestClient(server.create_app(recording), base_url="http://127.0.0.1:8765")
    assert client.get("/api/state").json()["current"] == "ingest"
    assert client.get("/api/state", headers={"host": "evil.example"}).status_code == 403
    assert client.post("/api/approve/ingest", content="{}", headers={"content-type": "text/plain"}).status_code == 415
    assert client.post("/api/data/cuts", json={"cuts": []}).status_code == 409
    assert client.get("/media/..%2Fproject.json").status_code == 404


def test_cut_proposals_keep_evidence_and_mark_review_status_only_after_approval(recording):
    proposal = {
        "start": 2.0,
        "end": 4.0,
        "enabled": True,
        "action": "cut",
        "kind": "silence",
        "reason": "Khoảng lặng",
        "confidence": 0.82,
        "proposal_action": "cut_candidate",
        "source_evidence": {
            "source": "audio_and_screen_activity",
            "audio_state": "silence",
            "window": [2.0, 4.0],
            "screen_activity_ratio": 0.0,
        },
    }
    pending = stages.clean(recording, "cuts", {"cuts": [proposal]})["cuts"][0]
    assert pending["review_status"] == "pending"
    assert pending["confidence"] == pytest.approx(0.82)
    assert pending["source_evidence"]["window"] == [2.0, 4.0]

    approved = stages.clean(recording, "cuts", {"cuts": [proposal]}, reviewed=True)["cuts"][0]
    assert approved["review_status"] == "approved"

    disabled = {**proposal, "enabled": False}
    rejected = stages.clean(recording, "cuts", {"cuts": [disabled]}, reviewed=True)["cuts"][0]
    assert rejected["review_status"] == "rejected"


def test_cut_cleaner_rejects_invalid_confidence_and_unknown_proposal_actions(recording):
    row = {"start": 1, "end": 2, "enabled": True, "action": "cut", "confidence": 1.5}
    with pytest.raises(ValueError, match="Độ tin cậy"):
        stages.clean(recording, "cuts", {"cuts": [row]})
    row["confidence"] = 0.5
    row["proposal_action"] = "publish"
    with pytest.raises(ValueError, match="proposal_action"):
        stages.clean(recording, "cuts", {"cuts": [row]})


def test_image_only_folder_builds_a_real_ffmpeg_slideshow(tmp_path, monkeypatch):
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg is not installed")
    monkeypatch.setattr(project_module, "PROJECTS_DIR", tmp_path / "projects")
    monkeypatch.setenv("LECTURE_ENCODER", "x264")
    raw = tmp_path / "image-only"
    raw.mkdir()
    subprocess.run([
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=blue:s=360x640",
        "-frames:v", "1", str(raw / "portrait.png"),
    ], check=True)
    subprocess.run([
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=red:s=640x360",
        "-frames:v", "1", str(raw / "landscape.png"),
    ], check=True)

    subprocess.run([
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=660:d=6",
        "-c:a", "pcm_s16le", str(raw / "voiceover.wav"),
    ], check=True)
    project = Project.create(raw)
    source = project.load("source")
    assert [item["kind"] for item in source["items"]] == ["image", "image"]
    assert source["duration"] == pytest.approx(10.0, abs=0.1)
    assert len(source["audio_assets"]) == 1
    voice_id = source["audio_assets"][0]["id"]
    project.save("options", {
        "type": "slides", "output_ratio": "auto",
        "voice_track_id": voice_id, "voice_rights_confirmed": True,
        "order": [{"id": item["id"], "enabled": True} for item in source["items"]],
    })

    join.join(project, print)

    output = project.source
    assert output.is_file()
    info = render.probe(output)
    assert (info["width"], info["height"]) == (1920, 1080)
    assert info["duration"] == pytest.approx(10.0, abs=0.15)
    assert info["audio_codec"] in {"aac", "mp3", "pcm_s16le", "pcm_s24le", "opus", "vorbis"}
    assert project.load("source")["voice_track_id"] == voice_id


def test_background_music_requires_rights_confirmation_and_has_safe_gain(recording, tmp_path):
    music = tmp_path / "licensed-bed.wav"
    subprocess.run([
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=440:d=5",
        "-c:a", "pcm_s16le", str(music),
    ], check=True)
    source = recording.load("source")
    source["audio_assets"] = [{
        "id": "a1", "name": music.name, "path": str(music),
        "seconds": 5.0, "bytes": music.stat().st_size, "codec": "pcm_s16le",
    }]
    recording.save("source", source)

    with pytest.raises(ValueError, match="quyền sử dụng"):
        stages.clean(recording, "options", {"music_track_id": "a1"})
    with pytest.raises(ValueError, match="voiceover"):
        stages.clean(recording, "options", {"voice_track_id": "a1"})
    with pytest.raises(ValueError, match="-36 đến -12 dB"):
        stages.clean(recording, "options", {
            "music_track_id": "a1", "music_rights_confirmed": True, "music_gain_db": -3,
        })

    options = stages.clean(recording, "options", {
        "music_track_id": "a1", "music_rights_confirmed": True, "music_gain_db": -24,
    })
    assert options["music_track_id"] == "a1"
    assert options["music_gain_db"] == -24.0
    assert options["music_rights_confirmed"] is True

    with pytest.raises(ValueError, match="đồng thời là voiceover"):
        stages.clean(recording, "options", {
            "voice_track_id": "a1", "voice_rights_confirmed": True,
            "music_track_id": "a1", "music_rights_confirmed": True,
        })


def test_selected_background_music_is_mixed_at_fixed_gain_without_extending_timeline(recording, tmp_path):
    music = tmp_path / "licensed-bed.wav"
    subprocess.run([
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=523:d=8",
        "-c:a", "pcm_s16le", str(music),
    ], check=True)
    source = recording.load("source")
    source["audio_assets"] = [{
        "id": "a1", "name": music.name, "path": str(music),
        "seconds": 8.0, "bytes": music.stat().st_size, "codec": "pcm_s16le",
    }]
    recording.save("source", source)
    recording.save("options", {
        "music_track_id": "a1", "music_gain_db": -24, "music_rights_confirmed": True,
    })
    recording.work.mkdir(parents=True, exist_ok=True)

    mixed = render._cut_audio(recording, [(0, 3 * FPS)], {})

    with wave.open(str(mixed), "rb") as audio:
        assert audio.getframerate() == render.AUDIO_RATE
        assert audio.getnframes() == 3 * render.AUDIO_RATE
        assert audio.getnchannels() == 1
        assert mixed.stat().st_size > 44


def test_failed_stage_can_be_retried_without_resetting_project(recording, monkeypatch):
    import json

    # The ingest gate has already been reviewed; analyze is the next deterministic stage.
    recording.mark("ingest", "completed", approved=True)
    assert stages.current(recording) == "analyze"

    attempts = {"analyze": 0}

    def fail_once(project, stage, log):
        if stage == "analyze":
            attempts["analyze"] += 1
            if attempts["analyze"] == 1:
                raise RuntimeError("synthetic transient media dependency failure")

    monkeypatch.setattr(stages, "_prepare", fail_once)

    with pytest.raises(RuntimeError, match="synthetic transient"):
        stages.advance(recording, lambda _: None)

    assert recording.status("analyze") == "failed"
    assert stages.current(recording) == "analyze"

    event_path = recording.dir / "logs" / "medialab-events.jsonl"
    failed_events = [json.loads(line) for line in event_path.read_text(encoding="utf-8").splitlines()]
    assert any(
        row.get("event") == "stage_failed"
        and row.get("stage") == "analyze"
        and row.get("status") == "failed"
        and row.get("error_type") == "RuntimeError"
        for row in failed_events
    )

    # The dependency is now available. Retry starts at analyze, not at ingest.
    monkeypatch.setattr(stages, "_prepare", lambda project, stage, log: None)
    assert stages.advance(recording, lambda _: None) == "cuts"
    assert attempts["analyze"] == 1
    assert recording.status("analyze") == "completed"
    assert recording.status("cuts") == "awaiting_human"
