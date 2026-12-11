# Phase 4B — Tích hợp hệ thống và bàn giao

**Trạng thái:** Phase 4B và Phase 5 đã tích hợp vào main. Toàn bộ sản phẩm vẫn Beta / pilot nội bộ có kiểm soát.

**Main được kiểm tra:** `d27a4836f636474b809e0579ef72dacdfac086f4`.  
**CI mới nhất:** [run 48826207197](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48826207197).

## 1. Nguyên tắc tích hợp

MediaLab giữ workflow lecture hiện có và mở rộng theo từng lớp. Không tạo một pipeline song song để làm lại chức năng đã có.

| Năng lực | Thành phần dùng chung | lecture-edit | BHT Explainer |
|---|---|---|---|
| Ingest | lecture.media_inspection, lecture.media_pipeline, lecture.ingest | Nhận media/tài liệu | Đầu vào trực tiếp là lesson JSON |
| Transcript | tools.analysis.transcriber, lecture.analyze | Whisper local | Script đã chuẩn bị; adapter không gọi ASR |
| Subtitle | lecture.media_pipeline, lecture.render, tools.subtitle | SRT/VTT theo ASR | SRT tiếng Việt, timing ước lượng |
| Audio/TTS | lecture.voice, lecture.render, Piper | Làm sạch audio nguồn | Audio cung cấp sẵn, Piper tiếng Việt hoặc silent |
| Branding | lib.branding, BHT profile | Intro/outro/watermark | BHT educational theme |
| Render | lecture.render, video_compose, Remotion | FFmpeg timeline + Remotion brand | BHT Remotion composition |
| Thumbnail/QA | lecture.thumbnail, lecture.verify, lecture.publish | Candidate, decode, duration | FFprobe, decode và SRT QA |
| Manifest | lecture.job_manifest, lecture.media_manifest | Local project manifest | Job manifest và lesson artifacts |
| Human approval | lecture.stages, review UI, script_review | Duyệt từng stage | Duyệt script trước render, duyệt video sau render |

Các workflow có semantics khác nhau. Không gộp timeline lecture, lesson schema và caption model chỉ để giảm số module.

## 2. Luồng vận hành

Workflow biên tập:

`ingest → analyze → cuts → privacy → render → clips → package`

Workflow video giải thích:

`research → proposal → script → scene_plan → assets → edit → compose → publish`

Đây là các stage có checkpoint. Người viết nội dung không tự biến trạng thái draft thành approved nếu chưa có người duyệt.

## 3. Các chế độ lecture-edit

- **Talking-head:** phân tích transcript, đề xuất cắt, privacy, branding, subtitle và QA. Beta.
- **Lecture/slides:** giữ khoảng đọc slide, lời giảng, công thức, code và animation. Beta.
- **Clip Factory:** giữ timeline video dài; Operator duyệt mốc clip ngắn. Gợi ý dựa trên từ khóa/timeline, không phải hiểu ngữ nghĩa. Beta.
- **Hybrid event:** nhận nhiều nguồn theo thứ tự người dùng, chuẩn hóa tỷ lệ và package. Prototype/Beta, cần test nhiều nguồn thật.

## 4. Vai trò trong BHT Explainer

| Vai trò | Đầu ra | Không được làm |
|---|---|---|
| Executive Producer | Phạm vi, stage, checkpoint và log quyết định | Tự duyệt phát hành |
| Research Director | Danh sách nguồn và dữ kiện chưa rõ | Tạo citation không có thật |
| Script Director | Mục tiêu, lời giảng và cue | Tự đánh dấu human-approved |
| Scene Director | Scene plan và cue hình | Tự tạo dữ liệu chart |
| Asset Director | Asset local, nguồn và quyền sử dụng | Che giấu chi phí hoặc provider |
| Edit Director | Timeline và cue đã duyệt | Ghi đè quyết định được duyệt |
| Compose Director | Runtime, payload và output QA | Tự đổi renderer |
| Publish Director | Package và yêu cầu duyệt cuối | Upload hoặc tự phê duyệt |

Mỗi artifact cần có người chịu trách nhiệm sửa. Khi nội dung upstream thay đổi, các bước downstream có thể phải duyệt lại.

## 5. Academic Assistant

Academic Assistant/RAG chưa được triển khai. Việc trích xuất DOCX/PPTX/PDF hiện có chỉ là nền tảng đọc tài liệu; không phải dịch vụ hỏi đáp có citation hoặc tự kiểm chứng kiến thức.

Nếu BHT làm feature này sau, cần chốt nguồn tài liệu được phép dùng, page/slide locator, quyền truy cập, giới hạn file và quy trình từ chối khi không có bằng chứng. Không tự đưa feature vào scope hiện tại.

## 6. Trạng thái Phase 5

PR #13–#17 chứa các thay đổi 5A–5E; PR #20 chứa handover và pilot plan; PR #21 cập nhật trạng thái sau merge. Các thay đổi này đã có trên main.

- Auto orientation: chọn profile theo tổng thời lượng và có override.
- Long-form ingest: đọc metadata stream, xác nhận các file cùng bài và cảnh báo thiếu audio.
- Slide preservation: khoảng lặng dài ở lecture được giữ để review.
- Audio/subtitle QA: kiểm tra PCM peak, timing stream và provenance timestamp.
- Shorts: 9:16 fit/pad không crop, per-clip QA và fallback thủ công khi transcript confidence thấp.
- Handover: có hướng dẫn Trainer, Operator và kế hoạch pilot.

PR #6 đóng nhưng không merge. Không tính các thay đổi candidate riêng của branch đó vào phạm vi đã tích hợp.

## 7. Bằng chứng hiện tại

CI mới nhất chạy trên main commit được ghi ở đầu tài liệu: 3.190 test pass, 17 skip, 14 subtests pass. Chi tiết nằm ở [Báo cáo kiểm thử](FINAL_TEST_REPORT.md).

Chưa có pilot đầy đủ trên Windows với video BHT thật, tiếng micro, playback điện thoại và chữ ký Trainer/Operator. Mọi con số hiệu năng chưa đo phải để `NOT MEASURED`.

Không có tự động đăng bài hoặc cloud upload. Export vẫn ở local; người được phân quyền tự đăng sau khi duyệt.
