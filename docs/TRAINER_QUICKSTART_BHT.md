# Hướng dẫn Trainer ghi hình và bàn giao

**Đối tượng:** thành viên Ban Học tập phụ trách nội dung, giảng viên hoặc người trình bày.  
**Mục tiêu:** bàn giao đủ video và tài liệu để Ban Truyền thông hậu kỳ mà không làm mất phần kiến thức cần thiết.

Phase 5 đã được tích hợp vào `main`. Các hướng dẫn dưới đây mô tả workflow hiện tại ở trạng thái Beta; trước khi dùng cho video công khai, nhóm vẫn cần chạy pilot và duyệt bản xuất.

## 1. Chuẩn bị bài giảng

- Chia nội dung theo chương, chủ đề hoặc phần do từng Trainer phụ trách.
- Dùng slide có độ tương phản tốt. Chữ, công thức, sơ đồ và code phải đọc được khi xem trên laptop.
- Khi giải bài, để từng bước xuất hiện theo lời giảng. Đừng chuyển slide quá sớm.
- Nói rõ tên môn, tên chương và thứ tự các phần trong buổi ghi hình.
- Không cần bật webcam nếu nội dung được trình bày qua slide hoặc màn hình.
- Không cần tự cắt khoảng lặng trước khi bàn giao. Người học có thể cần thời gian đọc slide hoặc xem cách giải.

## 2. Chọn tỷ lệ khung hình

**16:9 – quay ngang:** phù hợp với bài giảng trên laptop, slide, code, sơ đồ rộng và bảng biểu.

**9:16 – quay dọc:** dùng khi đã thiết kế slide hoặc nội dung theo chiều dọc. Không nên thu nhỏ một slide ngang vào khung dọc vì chữ sẽ khó đọc.

**1:1 – hình vuông:** chỉ chọn khi kênh đăng cần định dạng này.

MediaLab có chế độ Auto, chọn tỷ lệ theo tổng thời lượng source. Nếu thư mục có cả video ngang, dọc và vuông, Operator vẫn phải xem preview để kiểm tra chữ và công thức.

## 3. Thu âm

- Ưu tiên thu giọng nói trong cùng video với hình ảnh.
- Đặt micro gần người nói, tránh chạm dây hoặc cọ vào áo.
- Hạn chế quạt, tiếng gõ bàn phím và tiếng vọng phòng.
- Nói rõ tên môn, thuật ngữ và ký hiệu. Khi có từ tiếng Anh, giữ cách đọc nhất quán.
- Quay thử 20–30 giây và nghe lại trước khi ghi hình dài.
- Nếu tiếng rè, vỡ hoặc quá nhỏ, nên thu lại. Bộ lọc âm thanh không thể phục hồi hoàn toàn bản thu hỏng.

## 4. Đặt tên file

Nếu một chương có nhiều Trainer, mỗi người bàn giao phần mình phụ trách thành một file riêng. Thêm số thứ tự vào đầu tên file.

Ví dụ:

```text
BHT_CSDL_CH02_01_Khai-niem_16x9.mp4
BHT_CSDL_CH02_02_Mo-hinh-quan-he_16x9.mp4
BHT_CSDL_CH02_03_Bai-tap_9x16.mp4
```

Không đưa file của nhiều buổi học khác nhau vào cùng một folder. Không đổi tên hoặc di chuyển source trong khi Operator đang làm project.

## 5. Folder bàn giao

Ví dụ:

```text
BHT_CSDL_CH02/
  01_Khai-niem.mp4
  02_Mo-hinh-quan-he.mp4
  03_Bai-tap.mp4
  slide_CSDL_CH02.pptx
  ghi-chu-thuat-ngu.txt
```

Bàn giao kèm:

- Video nguồn nguyên bản.
- PowerPoint hoặc PDF có lớp văn bản nếu cần đối chiếu công thức, sơ đồ và thuật ngữ.
- Thứ tự các phần và Trainer phụ trách từng phần.
- Glossary hoặc cách viết tên riêng, môn học và thuật ngữ.
- Xác nhận quyền sử dụng slide, ảnh, nhạc, tài liệu và sự đồng ý của người xuất hiện hoặc được ghi âm.

Không để thông báo desktop, email cá nhân, mã số sinh viên, cửa sổ chat hoặc thông tin lớp học không được phép công khai trong bản ghi.

## 6. Trước khi bàn giao

Trainer cần kiểm tra file mở được, tiếng nghe rõ và đúng phần bài học. Giữ lại bản gốc theo quy định của Ban.

**Bàn giao hoàn tất khi:** folder có đủ source, slide/tài liệu cần thiết, thứ tự phần, ghi chú thuật ngữ và xác nhận quyền sử dụng. Ban Truyền thông phụ trách hậu kỳ; người phụ trách học thuật duyệt nội dung trước khi đăng.
