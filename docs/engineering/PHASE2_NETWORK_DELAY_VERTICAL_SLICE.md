# Phase 2 – Network Delay vertical slice

## Mục tiêu

Bổ sung worked-example có thể tính lại bằng code cho bài toán Transmission Delay / Propagation Delay. Lát cắt này mở rộng lesson contract và Remotion Explainer hiện có; không thay thế lecture-edit, không thêm cloud provider và không tự tải model.

## Provenance và tính đúng

- Input nằm trong `worked_examples[].inputs`; mỗi biến có tên và đơn vị rõ ràng.
- Calculator kiểm tra kiểu, giá trị hữu hạn, dấu và dữ kiện thiếu/thừa; không nhận biểu thức tùy ý, `eval` hoặc `exec`.
- Kết quả tính bằng Decimal; packet bit count không nguyên sẽ bị từ chối, không tự làm tròn.
- Artifact `calculations.json` lưu biến, đơn vị, công thức, thay số, bước giải, kết quả, kiểm tra ngược, giả thiết và provenance `derived_calculation`.
- Fact/source refs của worked example được đưa vào scene plan.
- Lesson có worked example cần cả `script_review.status=approved` và `calculation_review.status=approved` trước khi render.

## Acceptance fixture

`examples/lessons/network-delay-routers.lesson.json` dùng dữ kiện 5 ms, 20 Mbps, 300 km và 3 × 10^8 m/s:

- Propagation Delay = 1 ms.
- Transmission Delay = 4 ms.
- Packet length = 80,000 bit = 10,000 byte = 10 kB (decimal).
- Kiểm tra ngược: 1 ms + 4 ms = 5 ms.
- Quy ước: 1 byte = 8 bit và 1 kB = 1,000 bytes.

Visual cue `network_delay` lấy các giá trị chính calculator tạo ra để render hoạt cảnh hai router và packet. Motion timeline là minh họa riêng từng thành phần, không phải đồng hồ mô phỏng thời gian truyền thực theo mili-giây.

## Chạy local

```powershell
python -m tools.video.bht_explainer_pipeline examples/lessons/network-delay-routers.lesson.json --output out/network-delay.mp4 --artifacts-dir out/network-delay-artifacts --render-runtime remotion
```

Lệnh trên tạo artifact/SRT/render input; lesson mẫu ở trạng thái draft nên chưa render. Người có trách nhiệm phải kiểm tra, cập nhật hai review status sang `approved`, rồi chạy lại với `--render`.

## Trạng thái hiện tại

Tài liệu này mô tả vertical slice Network Delay ban đầu, không còn là danh sách Phase 2 hiện hành. Các phần prompt/document intake, OCR opt-in, local Ollama draft, FIFO/OPT/LRU, Banker simulator, forced-alignment tùy điều kiện local, human review, export package và Windows synthetic render pilot đã được triển khai tiếp trong [tài liệu Phase 2 tổng thể](PHASE2_BHT_PROMPT_TO_VIDEO.md).

Các giới hạn thực tế vẫn áp dụng: OCR/WhisperX/Piper/Ollama chỉ hoạt động khi dependency và model tương ứng đã được cài sẵn; cần BHT reviewer xác nhận nội dung, phép tính, giọng đọc, phụ đề và video thật trước khi phát hành. Tài liệu này được giữ lại làm mô tả riêng cho calculator/visualizer Network Delay.
