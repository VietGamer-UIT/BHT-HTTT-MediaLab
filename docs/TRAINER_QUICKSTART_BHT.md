# BHT — Hướng dẫn ghi hình dành cho Trainer

**Dành cho:** thành viên Ban Học tập, không cần biết Git, Python hay terminal.  
**Mục tiêu:** bàn giao video nguồn rõ ràng để Ban Truyền thông hậu kỳ mà không mất nội dung học thuật.

> Tài liệu này mô tả quy trình Phase 5 candidate. Các tính năng mới chỉ có trên nhánh/PR Phase 5 cho đến khi được duyệt và merge vào `main`. Không dùng bản candidate để phát hành video công khai khi chưa có sign-off pilot.

## 1. Chuẩn bị nội dung

- Chia bài giảng thành các phần có mục tiêu rõ ràng; mỗi file nên tương ứng một phần/chủ đề hoặc một trainer.
- Dùng slide có độ tương phản tốt, chữ đủ lớn khi xem trên laptop và điện thoại. Tránh nhồi quá nhiều nội dung trên một slide.
- Công thức, sơ đồ, code và bảng biểu cần được hiển thị đủ lâu để người học đọc. Khi giải từng bước, để từng bước xuất hiện đúng lúc; đừng chuyển slide quá nhanh.
- Không cần bật webcam. MediaLab có thể xử lý screen recording kèm tiếng thuyết minh.
- Không cần tự cắt khoảng lặng trước khi bàn giao. Khoảng dừng để đọc công thức, xem sơ đồ hoặc chờ animation có thể là một phần của bài học.

## 2. Chọn khung hình khi quay

**Quay ngang 16:9** khi giảng slide trên laptop/desktop, giải thích code/terminal, bảng biểu rộng hoặc sơ đồ có nhiều nhánh. Chọn vùng ghi hình là toàn bộ slide/cửa sổ cần giảng; tránh để thông báo cá nhân che nội dung.

**Quay dọc 9:16** khi nội dung được thiết kế cho điện thoại hoặc video ngắn dọc. Sắp xếp slide ngay từ đầu theo chiều dọc; không nên chỉ quay dọc một màn hình slide ngang thu nhỏ vì chữ sẽ khó đọc.

**Auto trong MediaLab** chọn orientation dựa trên tổng thời lượng nguồn. Nếu project có cả file ngang, dọc và vuông, hệ thống sẽ cảnh báo và fit/pad các nguồn khác tỷ lệ; hãy xem preview của Operator. Khi một tỷ lệ đầu ra được yêu cầu rõ, Operator có thể chọn thủ công.

## 3. Thu âm micro

- Thu tiếng trong cùng file video screen recording. Đừng bàn giao một file WAV/MP3 rời với kỳ vọng MediaLab tự đồng bộ.
- Đặt micro gần người nói, tránh chạm áo/dây micro; hạn chế quạt, tiếng gõ bàn phím và tiếng vọng phòng.
- Nói rõ, tốc độ vừa phải; phát âm tên môn học, thuật ngữ và ký hiệu một cách nhất quán.
- Kiểm tra thử 20–30 giây trước khi quay dài: tiếng có đủ nghe không, có rè hoặc vỡ tiếng không.
- Không bật micro quá lớn đến mức tín hiệu bị clipping. Lọc nhiễu/chuẩn hóa chỉ cải thiện vừa phải, không thể khôi phục bản thu hỏng nặng.

## 4. Chia phần và đặt tên file

Một chương có nhiều Trainer thì mỗi người quay phần của mình thành file riêng. Ghi rõ thứ tự bằng số ở đầu tên file để Operator dễ sắp xếp.

Ví dụ:

```text
BHT_CSDL_CH02_01_Khai-niem_16x9.mp4
BHT_CSDL_CH02_02_Mo-hinh-quan-he_16x9.mp4
BHT_CSDL_CH02_03_Bai-tap_9x16.mp4
```

Không ghép file của những buổi học khác nhau vào một thư mục bàn giao. Với mỗi file, giữ bản gốc và không đổi tên sau khi đã bàn giao nếu Operator đang làm project.

## 5. Bàn giao thư mục

Tạo một thư mục cho đúng một bài/chương, ví dụ:

```text
BHT_CSDL_CH02/
  01_Khai-niem.mp4
  02_Mo-hinh-quan-he.mp4
  03_Bai-tap.mp4
  slide_CSDL_CH02.pptx
  ghi-chu-thuat-ngu.txt
```

Bàn giao kèm:
- Video nguồn nguyên bản, không nén lại nhiều lần.
- File PowerPoint/PDF có text layer nếu cần đối chiếu slide, công thức hoặc thuật ngữ.
- Thứ tự các phần và tên Trainer phụ trách từng phần.
- Glossary/ghi chú về cách viết tên riêng, môn học, thuật ngữ hoặc ký hiệu ít phổ biến.
- Xác nhận quyền sử dụng slide, ảnh, nhạc và sự đồng ý của người xuất hiện/được ghi âm để đăng.

Không đưa mật khẩu, token, thông tin sinh viên, email riêng, tab trình duyệt cá nhân hoặc nội dung lớp học không được phép công khai vào footage.

## 6. Những việc nên tránh

- Không quay một đoạn dài nhưng không nói rõ phần nào thuộc chương/bài nào.
- Không thay đổi tỷ lệ giữa chừng trong cùng file nếu không cần thiết.
- Không thu audio rời rồi mong hệ thống tự sync.
- Không xóa khoảng lặng, animation hoặc thời gian đọc công thức chỉ để video ngắn hơn.
- Không dùng slide/ảnh/nhạc không rõ quyền sử dụng.
- Không chèn thông báo desktop, thông tin cá nhân hoặc cửa sổ chat vào màn hình quay.
- Không xóa file nguồn sau khi gửi; MediaLab không thay thế bản lưu trữ của Ban Học tập.

**Trainer hoàn tất khi:** folder có đủ video, slide/tài liệu liên quan, thứ tự phần, ghi chú thuật ngữ và xác nhận quyền sử dụng/consent. Phần hậu kỳ và xuất bản do Ban Truyền thông phụ trách.
