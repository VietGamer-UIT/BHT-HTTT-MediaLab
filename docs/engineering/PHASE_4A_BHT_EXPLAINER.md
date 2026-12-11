# Phase 4A — BHT Explainer

**Trạng thái:** pipeline và adapter đã có trong main ở mức Beta. Artifact được chuẩn bị hoặc render xong không đồng nghĩa với video đã được giảng viên duyệt.

## 1. Mục tiêu và phần dùng lại

Phase 4A bổ sung workflow cho video giải thích, dùng lại renderer và branding đang có. Không tạo một renderer hoặc định dạng manifest song song.

Các thành phần liên quan:

- `pipeline_defs/bht-explainer.yaml`
- `styles/bht-educational-motion.yaml`
- `skills/pipelines/bht-explainer/`
- `schemas/artifacts/bht-lesson.schema.json`
- `tools/video/bht_lesson.py`
- `tools/video/bht_explainer_pipeline.py`
- Ba BHT composition trong `remotion-composer/src/Root.tsx`
- `tools/video/video_compose.py`
- BHT brand profile, Piper local và manifest utilities.

## 2. Đầu vào lesson JSON

File đầu vào là JSON UTF-8 theo schema BHT. Các trường chính:

| Trường | Mục đích |
|---|---|
| title, language, audience | Tiêu đề, ngôn ngữ và đối tượng học |
| learning_objectives | Mục tiêu học tập |
| output_profile | vertical_9_16, landscape_16_9 hoặc square_1_1 |
| sections | Lời giảng và cue hình ảnh |
| facts | Dữ kiện và nguồn |
| charts, assets, glossary | Biểu đồ, asset và thuật ngữ |
| voice_mode | supplied_audio, local_piper hoặc silent |

Metadata có thể chứa môn học, chủ đề, người soạn, phiên bản và ghi chú. Danh sách sources có ID, tiêu đề, publisher, URL, ngày và vị trí trang/slide. Một tài liệu do người dùng cung cấp có thể không có URL; pipeline không tự tạo URL thay thế.

Fact có thể khai báo source IDs và provenance type: user_supplied, verified_source, illustrative_example, ai_inference hoặc unverified. Hai loại ai_inference và unverified phải có ghi chú để người duyệt xem lại. Section, cue và chart có thể liên kết đến source cụ thể.

Schema từ chối trường không được khai báo. Pipeline kiểm tra ID trùng, source/fact references, kiểu chart, dữ liệu số, URI và ngày. Source phải đến từ lesson do người dùng cung cấp hoặc metadata fact; không tự tạo trích dẫn.

## 3. Kiểm tra lesson và duyệt nội dung

Hàm `validate_lesson_contract()` kiểm tra:

1. Source ID và fact ID không trùng.
2. Mọi tham chiếu source/fact đều tồn tại.
3. Fact gắn nhãn verified_source phải có nguồn.
4. Fact suy luận hoặc chưa xác minh phải có ghi chú.
5. Categories và series của biểu đồ phải khớp; số liệu phải hữu hạn.
6. Bar chart phải có dữ liệu; line chart cần tối thiểu hai điểm hợp lệ; pie chart cần tổng dương và giá trị không âm.
7. Cue biểu đồ phải tham chiếu chart ID hợp lệ.

Lệnh render chỉ chạy khi `script_review.status` là approved. Một lesson draft có thể được kiểm tra và chuẩn bị artifact, nhưng không được chạy renderer qua runner Phase 4A.

Đây là kiểm tra cấu trúc và liên kết nguồn, không phải hệ thống thẩm định nội dung học thuật. Người duyệt phải xác nhận nguồn có thực sự hỗ trợ câu viết.

## 4. Cách chạy

Lệnh chuẩn bị:

```powershell
python -m tools.video.bht_explainer_pipeline .\lessons\lesson.json --output .\renders\lesson.mp4 --artifacts-dir .\projects\lesson-001 --render-runtime remotion
```

Lần chạy này validate và chuẩn bị; chưa render.

Các artifact được tạo gồm:

| Artifact | Nội dung |
|---|---|
| lesson.json | Bản lesson đã được kiểm tra |
| sources.json | Danh sách nguồn và provenance |
| scene-plan.json | Thứ tự cảnh, thời lượng, cue và nguồn |
| captions.json | Cue phụ đề và nguồn timestamp |
| subtitles.vi.srt | Phụ đề tiếng Việt theo câu |
| render-input.json | Payload cho renderer |
| qa-report.json | Kết quả kiểm tra và phần cần người duyệt |
| manifest.json | Trạng thái job và đường dẫn artifact |

Sau khi sửa script và được duyệt, cập nhật `script_review`, chạy lại bước chuẩn bị, xem lại các artifact rồi mới thêm `--render`.

```powershell
python -m tools.video.bht_explainer_pipeline .\lessons\lesson.json --output .\renders\lesson.mp4 --artifacts-dir .\projects\lesson-001 --render-runtime remotion --render
```

Runtime phải được chọn rõ. Adapter hiện chỉ hỗ trợ Remotion; không có fallback tự động sang FFmpeg hoặc HyperFrames.

## 5. Scene plan, dữ kiện và biểu đồ

Scene plan được tạo xác định từ thứ tự `sections[].visual_cues`. Mỗi scene lưu section, thời điểm bắt đầu/kết thúc, lời thuyết minh, loại hình minh họa và tham chiếu fact/source.

Biểu đồ lấy dữ liệu từ lesson JSON. Không dùng ảnh AI để tạo số liệu, trục, nhãn hoặc công thức. Nếu dữ liệu chỉ là ví dụ minh họa, phải ghi rõ trong lesson.

## 6. Voice và phụ đề

- supplied_audio: dùng file voice do người soạn cung cấp.
- local_piper: dùng model tiếng Việt local có tên bắt đầu bằng `vi_VN-`.
- silent: tạo bản xem trước không lời.

Không có cloud TTS mặc định. Nếu chọn Piper mà thiếu CLI hoặc model, preflight dừng và báo lỗi. Hệ thống không tự đổi sang giọng tiếng Anh.

Caption được tính thời lượng theo script/audio. Timestamp là ước lượng, chưa forced-align. Cần nghe lại, sửa tên riêng và thuật ngữ, rồi căn chỉnh với audio thực tế.

## 7. QA và phần chưa làm

QA kiểm tra schema, source refs, file output, duration, subtitle bounds, chart data và render payload. Trạng thái machine QA needs_review không có nghĩa nội dung đúng.

Ngoài phạm vi:
- Academic Assistant/RAG.
- Tự crawl tài liệu.
- Tự viết bài giảng từ mọi DOCX/PDF.
- Tự xác minh đáp án.
- TTS trả phí hoặc video cloud.
- Tự publish.
