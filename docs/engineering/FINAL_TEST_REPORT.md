# Báo cáo kiểm thử và nghiệm thu MediaLab

**Ngày báo cáo:** 11/12/2026  
**Phân loại:** Beta / pilot nội bộ có kiểm soát — chưa sẵn sàng production.  
**Commit main được kiểm tra:** `d27a4836f636474b809e0579ef72dacdfac086f4`.  
**CI mới nhất:** [run 48826207197](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48826207197) — thành công.

## 1. Kết quả CI trên main

Run 48826207197 chạy trên đúng commit main được ghi ở trên.

| Hạng mục | Kết quả |
|---|---:|
| Test pass | **3.190** |
| Test skip | 17 |
| Subtests pass | 14 |
| Test fail | 0 |
| Thời gian full suite | 147,82 giây |

Các bước compile Python, kiểm tra YAML/JSON, JavaScript review page, cài Remotion, TypeScript, Ruff/Mypy, regression test và full test suite đều hoàn tất thành công.

### 17 test bị skip

Các test skip không được tính là pass:

| Số lượng | Lý do |
|---:|---|
| 1 | Playwright chưa được cài |
| 1 | So sánh tài liệu Kling live cần bật biến môi trường riêng |
| 1 | Thiếu file golden scenario |
| 5 | Không có footage kiểm thử cho Phase 2 |
| 2 | Không có diagram renderer |
| 2 | Kiểm thử HyperFrames là opt-in |
| 1 | Live API test có thể phát sinh chi phí và đang tắt mặc định |
| 4 | Thiếu package tùy chọn bs4 |

## 2. Trạng thái merge

Phase 5A–5E (PR #13–#17) và gói bàn giao Trainer/Operator (PR #20) đã được merge. PR #21 cập nhật báo cáo trạng thái sau tích hợp.

PR #6 đã đóng nhưng không merge vì branch bị lệch nhiều so với main. Phần sidecar-audio và resource-profile chỉ có ở candidate đó không được xem là tính năng trên main.

## 3. Phạm vi test hiện có

| Khu vực | Test tự động đã có | Phần còn cần pilot |
|---|---|---|
| Tỷ lệ Auto | Chọn theo thời lượng, fit/pad, override | Dễ đọc trên video thật |
| Ingest dài | Metadata stream, thứ tự nguồn, guard audio | Video 20–30 phút và nhiều Trainer |
| Slide | Giữ thời gian đọc, synthetic fixture | Công thức, animation và Teams reconnect |
| Audio/phụ đề | Peak PCM, stream timing, provenance timestamp | Chất lượng mic và độ chính xác tiếng Việt |
| Shorts | 9:16 no-crop, safe zone, clip QA | Ngữ nghĩa, công thức trọn vẹn, xem trên điện thoại |
| BHT Explainer | Schema, source refs, chart, renderer, voice | Một bài học thật và sign-off học thuật |

## 4. Nghiệm thu thực tế

Các hạng mục sau chưa được chạy trong lượt bàn giao này:

| Hạng mục | Tình trạng |
|---|---|
| Cài mới Windows 10/11 | CHƯA CHẠY |
| Video bài giảng ngang 20–30 phút | CHƯA CHẠY |
| Video bài giảng dọc 20–30 phút | CHƯA CHẠY |
| Source nhiều Trainer | CHƯA CHẠY |
| Công thức, animation và Teams pause | CHƯA CHẠY |
| Micro có tiếng quạt/nhiễu nền | CHƯA CHẠY |
| Render CPU/x264 khi không có GPU | CHƯA CHẠY |
| RAM/VRAM cao nhất | CHƯA ĐO |
| Dung lượng workspace | CHƯA ĐO |
| Thời gian ingest, transcription, render | CHƯA ĐO |
| Độ chính xác transcript tiếng Việt | CHƯA ĐO |
| Đồng bộ audio và phụ đề theo cảm nhận | CHƯA XÁC MINH |
| Playback trên Windows và điện thoại | CHƯA CHẠY |

Dùng [Kế hoạch nghiệm thu pilot Phase 5](PHASE_5_PILOT_ACCEPTANCE.md) cho kịch bản A–F. Chỉ điền số liệu khi đã đo trên máy thật; nếu chưa chạy, ghi `NOT MEASURED`.

## 5. Quyết định nghiệm thu

- CI xanh chứng minh các test tự động đã chạy thành công, không chứng minh chất lượng học thuật.
- Fixture FFmpeg chỉ kiểm tra các thuộc tính xác định như tỷ lệ, padding và stream; không chứng minh slide thật dễ đọc.
- Người duyệt vẫn phải kiểm tra câu nói, phụ đề, công thức, clip, quyền sử dụng, consent, privacy và playback.
- MediaLab không tự upload hoặc đăng bài.

Giữ trạng thái **Beta / pilot nội bộ có kiểm soát** cho đến khi chạy xong A–F và có người phụ trách ký duyệt.

