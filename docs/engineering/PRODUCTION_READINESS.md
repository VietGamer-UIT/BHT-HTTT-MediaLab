# Đánh giá mức độ sẵn sàng phát hành MediaLab

**Trạng thái: Beta / pilot nội bộ có kiểm soát.**

**Quyết định:** CHƯA SẴN SÀNG PRODUCTION. CI xanh là bằng chứng test tự động, không phải xác nhận Windows, chất lượng học thuật hoặc người vận hành đã ký duyệt.

**Main:** `d27a4836f636474b809e0579ef72dacdfac086f4`.  
**CI:** [run 48826207197](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48826207197) — 3.190 passed, 17 skipped, 14 subtests passed.

## 1. Bảng đánh giá

| Khu vực | Bằng chứng | Việc còn thiếu | Trạng thái |
|---|---|---|---|
| Kiến trúc | lecture, pipeline, manifest, FFmpeg, Remotion và approval gate đã có | Không cần tạo editor thứ hai | Beta |
| Cài đặt | setup.cmd tạo Python 3.12 riêng, cài dependency và FFmpeg nếu thiếu | Cần thử cài mới trên nhiều máy Windows | Beta |
| Model/tài nguyên | Model và CUDA không tải ngầm; encoder được probe | Chưa đo RAM/VRAM và tốc độ | Chưa xác minh |
| Auto orientation | Auto theo thời lượng, override và fit/pad | Chưa kiểm tra độ đọc với slide thật | Beta |
| Long-form ingest | Metadata stream, xác nhận cùng bài và guard audio | Chưa pilot source 20–30 phút/nhiều Trainer | Beta |
| Giữ slide | Khoảng lặng dài đưa ra review, giữ animation và thời gian đọc | Cần kiểm tra công thức và Teams pause | Beta |
| Audio/subtitle QA | PCM peak, metadata stream và timestamp provenance | Chưa kiểm tra sync và tiếng Việt bằng người nghe | Beta |
| Shorts | 9:16 fit/pad không crop, clip QA và manual fallback | Chưa kiểm tra ngữ cảnh và mobile | Beta |
| Privacy | Loopback, consent và người duyệt | Cần threat model và kiểm tra toàn video | Beta |
| Error handling | Per-input error, timeout, manifest và checkpoint một số bước | Resume chưa bao phủ mọi stage | Beta |
| Tài liệu | Có hướng dẫn Trainer/Operator và pilot plan | Chưa field-test | Beta |
| Windows/mobile | Có script cài và UI local | Chưa nghiệm thu trên nhiều máy và điện thoại | Chưa xác minh |
| Human approval | Có stage gate và checklist | Cần ký duyệt mỗi bản phát hành | Bắt buộc |

## 2. Điều kiện để rời Beta

1. Cài mới Windows 10/11 và chạy lại setup; kiểm tra khi setup bị gián đoạn.
2. Chọn model/device đúng cấu hình; không tải model lớn hoặc CUDA ngoài quyết định của maintainer.
3. Chạy các tình huống A–F trong [kế hoạch pilot](PHASE_5_PILOT_ACCEPTANCE.md).
4. Ghi thời gian ingest, phiên âm, render, RAM/VRAM, workspace và encoder thực tế.
5. Kiểm tra decode, duration, tỷ lệ, audio, subtitle, privacy, brand, thumbnail và manifest.
6. Trainer/academic reviewer duyệt nội dung, tên môn, công thức và đáp án.
7. Operator xem toàn bộ video trên Windows và ít nhất một điện thoại; xem từng Shorts riêng.
8. Lưu log đã che dữ liệu cá nhân, commit/hash, QA manifest và chữ ký duyệt.
9. Tiếp tục publish thủ công; không bật auto-upload trong phạm vi này.

## 3. Hướng dẫn theo cấu hình máy

| Loại máy | Cách xử lý |
|---|---|
| RAM thấp / chỉ CPU | Ingest và review trước; hỏi maintainer trước khi chọn model; thử x264 với video ngắn |
| CPU đủ RAM | Thử model Whisper nhỏ hơn trên đoạn tiếng Việt có thuật ngữ; ghi độ chính xác |
| NVIDIA GPU | Chỉ cài CUDA khi chọn opt-in; dùng NVENC sau khi probe thành công |
| Chưa cài model | Không tự tải; dùng transcript do người duyệt cung cấp nếu workflow hỗ trợ |
| Không có Internet | Dùng dependency/model đã cài; setup lần đầu hoặc cài model cần mạng |

Model nhỏ có thể giảm tài nguyên nhưng độ chính xác tên riêng/thuật ngữ có thể giảm. Không ghi thông số RAM/VRAM tối thiểu nếu chưa đo.

## 4. Bảo mật và dữ liệu

- Source, audio, transcript và project workspace là dữ liệu nội bộ.
- Credential chỉ lưu trong file .env local đã được ignore.
- Giữ source gốc; backup riêng với bản render.
- Xác nhận quyền sử dụng giọng nói, người xuất hiện, slide, ảnh, font, code và audio.
- Review server chỉ dành cho loopback. Không mở tunnel công khai hoặc LAN.
- Che privacy không bảo đảm ẩn danh.
- Không tự động upload hoặc đăng bài.

Giữ phân loại **Beta / pilot nội bộ có kiểm soát** cho đến khi các tình huống A–F hoàn thành và nhóm ký duyệt.
