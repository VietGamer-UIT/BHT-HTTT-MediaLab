# MediaLab — Hướng dẫn nhanh cho thành viên BHT

MediaLab giúp Ban Truyền thông hậu kỳ video do Ban Học tập bàn giao. Thành viên vận hành thông thường không cần biết Git hoặc Python.

**Trạng thái:** Beta / pilot nội bộ có kiểm soát. Phase 5 đã được merge vào `main`. Việc merge và CI thành công chưa thay thế cho pilot trên máy Windows và xác nhận chất lượng từ người duyệt.

## Bạn thuộc nhóm nào?

- Trainer Ban Học tập: đọc [Hướng dẫn ghi hình và bàn giao](../docs/TRAINER_QUICKSTART_BHT.md).
- Operator Ban Truyền thông: đọc [Hướng dẫn Operator](../docs/MEDIALAB_OPERATOR_GUIDE.md).
- Người duyệt học thuật: dùng [Checklist trước khi đăng](../docs/CHECKLIST_TRUOC_KHI_DANG.md) và xem toàn bộ video.
- Người phụ trách kỹ thuật: xem [Báo cáo audit](../docs/BAO_CAO_AUDIT_MEDIALAB.md).

## Cài đặt trên Windows

Yêu cầu ban đầu: Windows 10/11 64-bit, tối thiểu 6 GB dung lượng trống và Internet trong lần cài đầu.

1. Tải gói MediaLab do người phụ trách kỹ thuật cung cấp.
2. Giải nén vào thư mục cố định.
3. Nhấp đúp `setup.cmd` và chờ thông báo hoàn tất.
4. Script tạo môi trường Python 3.12 riêng, cài thư viện và FFmpeg nếu máy chưa có.
5. Script không tự tải model Whisper lớn hoặc cài CUDA. Hãy hỏi người phụ trách kỹ thuật trước khi cài model.

## Mở một bài giảng

1. Tạo một folder chỉ chứa source của cùng một bài/chương.
2. Đặt tên file theo thứ tự, ví dụ `01_Khai-niem.mp4`, `02_Vi-du.mp4`.
3. Để slide và ghi chú thuật ngữ trong cùng folder nếu có.
4. Kéo folder vào `edit.cmd`.
5. Giữ cửa sổ chương trình mở trong lúc xử lý. Trang review chỉ dành cho máy Operator đang chạy MediaLab.

Trong giao diện, Operator kiểm tra source, duyệt edit, privacy, render, clip ngắn và package. Không bỏ qua bước xem lại toàn bộ video.

## Nguyên tắc sử dụng

- Không ghép hai buổi học khác nhau.
- Không xóa source gốc.
- Không mặc định khoảng lặng là phần thừa; slide, công thức và animation có thể cần thời gian đọc.
- Sửa lại phụ đề tiếng Việt, tên riêng, số liệu và thuật ngữ.
- Kiểm tra consent, bản quyền và dữ liệu riêng tư trước khi xuất bản.
- Không upload footage, transcript, file project hoặc token lên GitHub.
- MediaLab không tự đăng video lên mạng xã hội hay website BHT.

## Tài liệu

- [Trainer Quickstart](../docs/TRAINER_QUICKSTART_BHT.md)
- [Operator Guide](../docs/MEDIALAB_OPERATOR_GUIDE.md)
- [Pilot nội bộ](../docs/PILOT_NOI_BO.md)
- [Kế hoạch nghiệm thu Phase 5](../docs/engineering/PHASE_5_PILOT_ACCEPTANCE.md)
