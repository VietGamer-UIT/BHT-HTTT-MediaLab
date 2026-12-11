# Phase 3A — Nền tảng nhận diện media và tạo manifest

**Trạng thái hiện tại:** phần nền tảng được dùng trong main. Tài liệu này mô tả phạm vi kỹ thuật của Phase 3A, không phải báo cáo nghiệm thu Windows hoặc chất lượng transcript.

## 1. Mục tiêu

Tạo lớp nhận diện media và quản lý job riêng, không thay thế các module lecture cũ. Source được đọc ở chế độ chỉ đọc; hệ thống không chuyển mã, di chuyển, đổi tên hoặc ghi đè file gốc khi kiểm tra.

## 2. Các module chính

- `lecture/media_inspection.py`: phân loại file và đọc metadata bằng FFprobe/Pillow; mỗi file có trạng thái, cảnh báo và lỗi riêng.
- `lecture/job_manifest.py`: tạo job manifest có version, ghi file atomically và kiểm tra đường dẫn artifact.
- `lecture/media_pipeline.py`: xử lý nhiều đầu vào, ghi kết quả trích xuất tài liệu, gọi phiên âm local khi được yêu cầu và tạo SRT/VTT.
- `lecture/ingest.py`: trích xuất văn bản một số định dạng tài liệu mà không chạy macro hoặc script nhúng.
- `schemas/lecture/media_job_manifest.schema.json`: schema của manifest.
- `tests/lecture/test_media_foundation.py`: unit test và fixture media tổng hợp.

## 3. Định dạng nhận đầu vào

Media inspector nhận các nhóm file:

| Nhóm | Định dạng |
|---|---|
| Video | MP4, MOV, MKV, WebM |
| Audio | WAV, MP3, M4A |
| Ảnh | PNG, JPG, JPEG, WebP |
| Tài liệu | PPTX, PDF, DOCX, TXT, Markdown, SRT, VTT |

Ingest văn bản còn hỗ trợ một số định dạng như CSV, TSV, JSON, YAML, RTF, HTML và ODT. PDF chỉ trích xuất text layer; PDF scan hoặc tài liệu chỉ có ảnh được báo để người dùng xử lý riêng. Không tự chạy OCR.

## 4. Phiên âm và phụ đề

Phiên âm không bắt buộc khi tạo media job. Khi bật, pipeline gọi provider faster-whisper local trong tiến trình con có timeout để có thể dừng khi bị treo.

- Ngôn ngữ mặc định của job BHT là tiếng Việt.
- Có thể dùng glossary làm hotword khi script/tài liệu được cung cấp.
- Alias không rõ nghĩa không được tự suy đoán hoặc thay thế.
- SRT/VTT kiểm tra timestamp hợp lệ và ghi UTF-8.
- Dữ liệu speaker chỉ được giữ khi provider thực sự trả về; không tự tạo speaker label.

Ví dụ Python:

```python
from lecture.media_pipeline import run_media_job

manifest = run_media_job(
    ["footage.mp4", "slides.pptx", "script.docx"],
    "projects/media-job-001",
    transcribe=False,
)
```

Đổi `transcribe=True` khi môi trường đã có provider và model được phê duyệt.

## 5. Lỗi và khả năng phục hồi

Mỗi file được kiểm tra độc lập. File thiếu, rỗng, hỏng, không có stream, thiếu FFprobe hoặc timeout được ghi thành lỗi/cảnh báo của file đó. Manifest được lưu trong quá trình chạy để không mất kết quả đã có nếu một đầu vào sau đó gặp lỗi.

Nếu tiến trình bị dừng, manifest cuối cùng vẫn có thể ở trạng thái running. Tự động tiếp tục job từ mọi trạng thái chưa được triển khai; kiểm tra manifest trước khi tạo job thay thế. Source không bị thay đổi.

## 6. Kiểm thử

Test bao phủ phân loại file, file rỗng/hỏng, subtitle tiếng Việt, timestamp sai, kiểm tra manifest, path traversal, cách ly lỗi từng input, timeout, thiếu FFprobe, PDF scan và optional dependency.

Test FFmpeg synthetic chỉ chạy khi FFmpeg/FFprobe có trong môi trường. Nó không chứng minh độ chính xác của model phiên âm hoặc khả năng vận hành trên Windows/NVIDIA.

## 7. Giới hạn

Phase 3A không làm biên tập thông minh, phát hiện im lặng, tối ưu timeline, render thành phẩm, tạo thumbnail hoặc tự đăng bài. Đó là trách nhiệm của các bước sau.

Chưa có bằng chứng cho chất lượng transcript trên từng môn học BHT. Người duyệt vẫn phải sửa tên, số liệu, dấu tiếng Việt và thuật ngữ.
