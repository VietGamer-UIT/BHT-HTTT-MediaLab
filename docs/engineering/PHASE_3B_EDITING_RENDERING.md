# Phase 3B — Biên tập, render và kiểm tra chất lượng media

**Trạng thái:** đã tích hợp trong main; workflow vẫn ở Beta cho đến khi pilot footage thật và người duyệt xác nhận.

## 1. Kiến trúc

Phase 3B mở rộng workflow lecture hiện có, không tạo thêm một ứng dụng biên tập độc lập.

- `lecture.cuts`: đề xuất đoạn im lặng, lời nói và hoạt động hình ảnh.
- `lecture.project`: timeline theo frame nguồn, vùng giữ lại, tốc độ phát và wrapper FFmpeg/FFprobe.
- `lecture.join`: chuẩn hóa nhiều nguồn, thứ tự file và canvas theo tỷ lệ.
- `lecture.render`: render video, audio, subtitle và branding.
- `lecture.publish`: đề xuất clip ngắn, render dọc, thumbnail và package.
- `lecture.verify`: decode, hình đen, giữ lời nói và duration QA.
- `lecture.stages` cùng `lecture/review.html`: checkpoint và giao diện duyệt local.
- `lecture.media_manifest`: ghi trạng thái stage và tham chiếu artifact.

FFmpeg xử lý media, timeline và audio. Remotion được gọi trong các thành phần brand/composition phù hợp. Render chạy local; workflow không cần API trả phí hoặc cloud renderer.

## 2. Cách chạy

Cài requirements lecture, FFmpeg/FFprobe và dependencies của Remotion composer theo hướng dẫn cài đặt. Kiểm tra môi trường:

```powershell
python -m lecture doctor
```

Chạy tới checkpoint tiếp theo, không mở trình duyệt:

```powershell
python -m lecture run "E:\BHT\recording.mp4" --workflow talking-head
python -m lecture run "E:\BHT\lecture-folder" --workflow lecture
python -m lecture run "E:\BHT\long-recording.mp4" --workflow clip-factory
python -m lecture run "E:\BHT\event-folder" --workflow hybrid-event
```

Mở giao diện review:

```powershell
python -m lecture edit "E:\BHT\recording.mp4" --workflow lecture
```

Các workflow: talking-head, lecture, clip-factory và hybrid-event. Hybrid event vẫn cần pilot nhiều nguồn thật.

## 3. Checkpoint và duyệt

Chuỗi stage thông thường:

`ingest → analyze → cuts → privacy → render → clips → package`

Các bước cắt, privacy, render, clip và package có checkpoint chờ con người. `approve` chỉ duyệt bước đang chờ; `reopen` mở lại bước đó để sửa. Danh sách đã được review không bị ghi đè khi project chạy tiếp.

Mọi đề xuất cắt có thời điểm, hành động, lý do, confidence heuristic và trạng thái review. Confidence không phải xác suất đã hiệu chỉnh. Lời nói, phần đọc slide, công thức, code, animation và giải thích học thuật phải được bảo vệ. Đề xuất lặp câu, CTA hoặc footage có thể không liên quan chỉ ở trạng thái review.

## 4. Quy tắc bảo toàn bài giảng

1. Không cắt đoạn im lặng nếu có lời nói chồng lên khoảng đó.
2. Giữ vùng đệm quanh lời nói khi xử lý khoảng lặng.
3. Với slide, ưu tiên giữ khoảng đọc và animation.
4. Khoảng lặng dài được đưa ra để Operator đánh giá.
5. Không mặc định câu lặp là lỗi; người giảng có thể lặp để nhấn mạnh.
6. Footage presenter im lặng có thể được đề xuất rút ngắn, nhưng không tự duyệt.

Phân loại visual activity dựa trên chênh lệch frame, không phải mô hình hiểu nội dung slide.

## 5. Timeline và nguồn

Contract kiểm tra timeline yêu cầu thời gian hữu hạn, không âm, tăng dần, nằm trong giới hạn source và không làm đảo thứ tự. Manifest ánh xạ phần timeline đầu ra về khoảng thời gian của file nguồn.

Nhiều video được nối theo thứ tự Operator chọn. Đây không phải đồng bộ multicamera. Source khác kích thước hoặc tỷ lệ được chuẩn hóa về canvas đầu ra.

## 6. Tỷ lệ đầu ra

| Profile | Kích thước |
|---|---:|
| Dọc 9:16 | 1080×1920 |
| Ngang 16:9 | 1920×1080 |
| Vuông 1:1 | 1080×1080 |
| Auto | Chọn theo tổng thời lượng từng hướng |

Auto dùng thời lượng video hoặc thời gian giữ ảnh để tính profile, không dựa vào số lượng file. Bài giảng slide ưu tiên ngang để tránh chữ và công thức quá nhỏ. Profile Operator chọn rõ sẽ ghi đè lựa chọn Auto. Source khác tỷ lệ được fit/pad, không crop.

## 7. Render và QA

Render có timeout cho subprocess, ghi progress theo stage/part và dọn file tạm khi thất bại. Sau render, output được probe lại.

Kiểm tra gồm:
- File tồn tại, có kích thước và decode được từ đầu đến cuối.
- Có stream hình/tiếng, duration và độ phân giải đúng profile.
- Phát hiện đoạn đen và chênh lệch thời lượng stream.
- Kiểm tra lời nói có bị mất do cắt hay không.
- Kiểm tra cue SRT.
- Thumbnail candidate có độ tương phản, nét và không phải khung hình đen.
- Clip ngắn được kiểm tra riêng về duration, tỷ lệ, stream, subtitle và decode.

Thumbnail được đề xuất, không tự duyệt. Không có QA tự động nào thay thế việc xem và nghe toàn bộ bản xuất.

## 8. Giới hạn

- Không đo chất lượng học thuật.
- Không bảo đảm slide, chart hoặc code đọc được trên điện thoại.
- Không phục hồi được tiếng nói hỏng nặng.
- Shorts được đề xuất bằng heuristic.
- Privacy mask không bảo đảm ẩn danh.
- Chưa có benchmark Windows/NVIDIA đầy đủ.
