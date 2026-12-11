# MediaLab — Hướng dẫn sử dụng BHT

**Phạm vi:** Windows 10/11, sử dụng thông qua script `setup.cmd` / `edit.cmd` và giao diện review local.  
**Người dùng:** Trainer Ban Học tập và Operator Ban Truyền thông.  
**Trạng thái:** Beta / controlled pilot; không phải xác nhận production-ready.

## Chọn hướng dẫn

- **Trainer — ghi hình và bàn giao:** [TRAINER_QUICKSTART_BHT.md](TRAINER_QUICKSTART_BHT.md). Hướng dẫn chuẩn bị slide, quay màn hình 16:9/9:16, thu micro, chia phần và đặt tên file.
- **Media Operator — hậu kỳ và xuất bản:** [MEDIALAB_OPERATOR_GUIDE.md](MEDIALAB_OPERATOR_GUIDE.md). Hướng dẫn nhận folder, kiểm tra source, duyệt edit, audio/subtitle, full render, Shorts, QA và package.

Thành viên thông thường không cần biết Git, Python hoặc terminal.

## Cài đặt nhanh

1. Lấy gói MediaLab đã được Ban kỹ thuật phê duyệt và giải nén vào thư mục cố định.
2. Đảm bảo máy Windows 64-bit có tối thiểu 6 GB ổ trống và Internet trong lần cài đầu.
3. Nhấp đúp `setup.cmd` và chờ thông báo **Xong**.
4. Script cài Python 3.12 riêng cho project, thư viện và FFmpeg nếu máy chưa có. Script không tự tải Whisper model lớn và không tự cài CUDA.
5. Operator kéo folder source vào `edit.cmd` để mở trang review local.

Nếu model chưa được cài hoặc máy không đủ tài nguyên, liên hệ người phụ trách kỹ thuật để chọn model/device. Không tự tải model lớn trên máy yếu.

## Quy tắc vận hành

- Một folder source nên đại diện cho một bài/chương hoặc một nhóm phần đã xác nhận thuộc cùng bài học.
- Nhiều file phải được sắp xếp thủ công và xác nhận cùng bài/chương trước khi nối. Audio rời chưa được tự đồng bộ.
- Giữ nguyên source. Không trộn source với bản export cũ hoặc bản Shorts.
- Xác nhận consent/quyền sử dụng trước khi render phục vụ đăng.
- Auto orientation dựa trên tổng thời lượng từng orientation; nguồn khác tỷ lệ được fit/pad, không crop. Operator phải kiểm tra preview.
- Lời nói, khoảng đọc slide, animation, công thức và code không được cắt chỉ vì im lặng. Khoảng lặng dài cần review.
- Tua nhanh đoạn chỉ giữ hình, không giữ âm thanh.
- SRT timestamps là ước lượng từ ASR cho đến khi người duyệt nghe/xem và xác minh.
- Đề xuất Shorts là heuristic; phải kiểm tra ngữ cảnh và QA riêng từng clip.
- Không có tự động đăng bài. Người được phân quyền thực hiện sau khi sign-off.

## Pilot và nghiệm thu

Dùng [Phase 5 Pilot Acceptance Plan](engineering/PHASE_5_PILOT_ACCEPTANCE.md) để chạy các tình huống A–F, ghi thời gian ingest/transcription/render, RAM/VRAM, dung lượng workspace, encoder thực tế, lỗi silence, transcript, audio/subtitle sync và playback trên Windows/mobile.

**Không ghi số benchmark ước lượng.** Khi chưa chạy trên máy thật, điền `NOT MEASURED`. Không commit footage, audio, transcript cá nhân hoặc dữ liệu lớp học lên repository công khai.

## Tài liệu kỹ thuật

- [Known limitations](engineering/KNOWN_LIMITATIONS.md)
- [Production readiness](engineering/PRODUCTION_READINESS.md)
- [Final test report](engineering/FINAL_TEST_REPORT.md)
- [Phase 5 pilot acceptance](engineering/PHASE_5_PILOT_ACCEPTANCE.md)
- [Checklist trước khi đăng](CHECKLIST_TRUOC_KHI_DANG.md)

GitHub CI xanh không có nghĩa video đã đạt chất lượng thực tế. Mỗi output vẫn cần được kiểm tra toàn bộ, được người có chuyên môn duyệt nội dung và được Operator xác nhận trước khi bàn giao đăng.
