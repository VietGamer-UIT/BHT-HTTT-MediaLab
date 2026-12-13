# MediaLab — Hướng dẫn nhanh cho thành viên BHT

MediaLab giúp Ban Truyền thông hậu kỳ video do Ban Học tập bàn giao. Thành viên vận hành thông thường không cần biết Git, Python hay cách viết lệnh.

**Tình trạng:** bản thử nghiệm nội bộ có kiểm soát. Các thay đổi Phase 5 đã có trong nhánh `main`. Việc kiểm thử tự động thành công chưa thay thế cho việc chạy thử trên máy Windows và xác nhận chất lượng video.

## Bạn thuộc nhóm nào?

- Người giảng: đọc [Hướng dẫn ghi hình và bàn giao](../docs/TRAINER_QUICKSTART_BHT.md).
- Người vận hành thuộc Ban Truyền thông: đọc [Hướng dẫn vận hành](../docs/MEDIALAB_OPERATOR_GUIDE.md).
- Người duyệt học thuật: dùng [Danh sách kiểm tra trước khi đăng](../docs/CHECKLIST_TRUOC_KHI_DANG.md) và xem toàn bộ video.
- Người phụ trách kỹ thuật: xem [Bàn giao MediaLab](../docs/BAN_GIAO_MEDIALAB.md) và [Quyết định kiến trúc](../docs/QUYET_DINH_KIEN_TRUC.md).

## Cài đặt trên Windows

Yêu cầu ban đầu: Windows 10/11 64-bit, tối thiểu 6 GB dung lượng trống và có Internet trong lần cài đầu.

1. Nhận gói MediaLab từ người phụ trách kỹ thuật.
2. Giải nén vào thư mục cố định.
3. Nhấp đúp `MediaLab.cmd`. Lần đầu nó tự cài đặt rồi mở ứng dụng.
4. Chương trình tạo môi trường Python 3.12 riêng, cài thư viện và FFmpeg nếu máy chưa có.
5. Chương trình không tự tải mô hình Whisper lớn hoặc cài CUDA. Hãy hỏi người phụ trách kỹ thuật trước khi cài mô hình.

## Mở một bài giảng

1. Tạo một thư mục chỉ chứa tư liệu của cùng một bài hoặc một chương.
2. Đặt tên tệp theo thứ tự, ví dụ `01_Khai-niem.mp4`, `02_Vi-du.mp4`.
3. Để trang chiếu và ghi chú thuật ngữ trong cùng thư mục nếu có.
4. Trong ứng dụng, chọn **Biên tập video** và chọn thư mục đó.
5. Giữ cửa sổ chương trình mở trong lúc xử lý. Trang duyệt chỉ dành cho máy đang chạy MediaLab.

Trong giao diện, người vận hành kiểm tra tư liệu, duyệt biên tập, rà soát thông tin riêng tư, kết xuất video, kiểm tra từng đoạn ngắn và đóng gói kết quả. Không bỏ qua bước xem lại toàn bộ video.

## Hỏi trợ lý MediaLab

Góc phải dưới của app có nút tròn mang hình linh vật MediaLab. Bấm vào để hỏi cách dùng app. Nếu máy đang chạy Ollama, trợ lý dùng model trên máy để trả lời. Không có Ollama thì trợ lý vẫn trả lời các câu thường gặp có sẵn. Nút luôn nằm ở góc khi bạn cuộn trang, và trang chừa sẵn khoảng trống ở đáy nên nút không che chữ.

## Nguyên tắc sử dụng

- Không ghép hai buổi học khác nhau.
- Không xóa tư liệu gốc.
- Không mặc định khoảng lặng là phần thừa; người học có thể cần thời gian đọc trang chiếu.
- Sửa phụ đề tiếng Việt, tên riêng, số liệu và thuật ngữ.
- Kiểm tra sự đồng ý của người xuất hiện và quyền sử dụng tư liệu trước khi đăng.
- Không đưa video, bản chép lời, dữ liệu dự án hoặc mã truy cập lên GitHub.
- MediaLab không tự đăng video lên mạng xã hội hay website BHT.

## Tài liệu

- [Hướng dẫn người giảng](../docs/TRAINER_QUICKSTART_BHT.md)
- [Hướng dẫn người vận hành](../docs/MEDIALAB_OPERATOR_GUIDE.md)
