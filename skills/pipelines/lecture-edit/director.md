# Hướng dẫn cho agent: pipeline lecture-edit (Phase 3)

## Mục tiêu và ranh giới

Dùng pipeline này để biên tập footage bài giảng, screen recording, slideshow ảnh, voiceover local và BGM có quyền sử dụng thành một package để con người duyệt. Mặc định local-first: faster-whisper, FFmpeg, Pillow/NumPy và brand profile BHT. Không gọi dịch vụ trả phí, không tự tải stock/music, không đăng video thay người dùng.

Không viết script biên tập song song. Entrypoint chính thức là python -m lecture; checkpoint/resume nằm trong lecture.project và lecture.stages.

## Lệnh và resource profile

~~~powershell
python -m lecture doctor --profile low
python -m lecture run "D:\BHT\input\session" --profile low
python -m lecture edit "D:\BHT\input\session" --profile low
python -m lecture approve <project-id> <checkpoint>
python -m lecture reopen <project-id> <checkpoint>
~~~

Profile low dùng Whisper small, CPU-only, 2 threads và chunk 180s; balanced dùng medium/auto/4 threads; quality dùng large-v3-turbo/auto/8 threads. Concurrency ASR mặc định bằng 1. Không ép CUDA. Model local có thể cần tải trong lần chạy đầu; không chuyển sang cloud khi thiếu model. Đọc docs/engineering/PHASE_3_VIDEO_EDITING.md để cài dependencies và kiểm tra Windows.

## Logical workflow và checkpoint thật

12 hoạt động sản phẩm được ánh xạ lên 7 checkpoint đã tồn tại:
- ingest: nguồn, tài liệu, profile, thứ tự, voiceover/BGM, quyền sử dụng và consent.
- analyze: inspect/ffprobe, transcription, glossary, screen activity, face sampling, plan proposals.
- cuts: duyệt proposal, giữ/tắt/tua nhanh và mốc thời gian.
- privacy: duyệt mask nếu người dùng bật.
- render: compose FFmpeg/branding/subtitle/audio, QA và watch-through.
- clips: duyệt clips gợi ý.
- package: title/caption/chapter/thumbnail và export manifest.
Không đổi tên checkpoint hoặc tái tạo state machine khác nếu không có migration plan.

## Ingest policy

- Video footage/screen recording: lấy từ formats được FFprobe hỗ trợ trong inventory.
- Ảnh JPG/PNG/WebP/BMP/HEIC: ảnh trong folder chỉ có ảnh cũng dựng thành slideshow, mặc định 5 giây/ảnh.
- Audio WAV/MP3/M4A/AAC/FLAC/OGG/OPUS/WMA: inventory riêng. Chọn voiceover và BGM độc lập; không dùng cùng một file cho cả hai.
- TXT/MD/PDF có text layer/DOCX/PPTX/ODT/RTF: đọc text làm context/glossary, không giả định đó là lời thoại thực tế.
- PPTX chưa được render native transitions. Khi cần giữ transition/animation, yêu cầu screen recording hoặc ảnh/PDF đã export.

Luôn yêu cầu người dùng xác nhận consent trước publish. Khi chọn audio sidecar, phải ghi nhận user attestation về quyền sử dụng; đây không phải copyright detection. Không ghi source absolute path hay audio payload vào manifest.

## Intelligent cuts

Đọc cuts.json cùng transcript.json và source_evidence:
- Im lặng + screen activity/animation: preserve animation hoặc shorten; không cắt mù.
- Im lặng không hoạt động: chỉ là cut candidate.
- Viết bảng/giải công thức là visual activity; nếu uncertain giữ lại.
- Technical/waiting phrases có thể đề xuất, nhưng câu dài/không chắc phải review.
- Lặp câu và CTA luôn để disabled/review.
- Confidence là heuristic, không phải xác suất calibrated.

Không tự động bật tất cả cut candidate. Chọn action keep, cut, fast và kiểm tra mốc giây khớp bản gốc. Sau khi sửa phải nghe/xem lại đoạn trước và sau.

## Transcription/subtitles

Ngôn ngữ mặc định vi. Giữ tiếng Việt có dấu. Glossary chỉ thay thế alias chính xác đã cấu hình, không fuzzy-complete chuyên ngành. Những từ có probability thấp có trong transcript_review.json.

Manifest phải gọi timing là model_estimated trừ khi người dùng đã tự hiệu chỉnh. Không gọi đây là word-level forced alignment. Không tự tạo voiceover nếu chưa được yêu cầu; nếu có voiceover audio, cần rights confirmation. Piper local chỉ dùng khi pipeline narration workflow được yêu cầu và model tiếng Việt có sẵn.

## Render và QA

- Dùng BHT brand YAML làm nguồn một sự thật; không hardcode logo/colors ở skill.
- Auto profile cân nhắc thời lượng; nếu landscape và portrait hòa thời lượng thì ưu tiên landscape để bảo toàn slide/screen recording. Không đổi output profile khi chưa có review.
- BGM có gain giới hạn, limiter và rights attestation; không tải nhạc.
- Kiểm tra FFprobe streams/duration/resolution/FPS/audio, SRT timestamps, speech coverage, black/corrupt frames, thumbnail fallback và package checksums.
- QA pass không thay thế watch-through của con người.

## Recovery và approval

Artifact job là artifacts/job_manifest.json; delivery manifest là artifacts/media_manifest.json và renders/package/media-manifest.json. Khi stage lỗi, đọc exception tại local UI/CLI và structured event error type; không đoán hoặc swallow exception. Transcription chunk đã xong được giữ lại để resume. FFmpeg output dùng partial file trước replace. Sau khi đổi lựa chọn ở checkpoint cũ, dùng reopen để các stage sau phải duyệt lại.

Không gọi approve trừ khi người dùng đã duyệt rõ checkpoint tương ứng. package chỉ tạo handoff folder. Trạng thái manifest luôn not_published_human_review_required; chỉ người dùng mới tự đăng sau review.
