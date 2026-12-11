# Hướng dẫn Operator Ban Truyền thông

**Đối tượng:** thành viên Ban Truyền thông nhận video từ Trainer và hậu kỳ bằng giao diện MediaLab.  
**Không yêu cầu:** biết Git, Python, terminal hoặc tự viết lệnh.

**Trạng thái:** Beta / pilot nội bộ có kiểm soát. Phase 5 đã có trên `main`; chưa có sign-off cho phát hành đại trà.

## 1. Chuẩn bị máy

1. Nhận gói MediaLab từ người phụ trách kỹ thuật và giải nén vào thư mục cố định.
2. Kiểm tra còn ít nhất 6 GB trống. Khi render, dung lượng cần có thể cao hơn nhiều tùy source.
3. Chạy `setup.cmd` và chờ đến khi có thông báo hoàn tất.
4. Script cài Python 3.12 riêng cho dự án, thư viện của workflow lecture và FFmpeg nếu máy chưa có.
5. Script không tự tải model Whisper lớn và không tự cài CUDA. Hãy thống nhất model/device với người phụ trách kỹ thuật.

Sau khi cài đặt, thành viên vận hành thông thường không cần mở terminal hoặc GitHub.

## 2. Nhận source từ Trainer

- Sao chép folder bàn giao vào ổ làm việc nội bộ; giữ bản gốc ở vị trí riêng.
- Xác nhận các file thuộc cùng một bài/chương và đã có thứ tự.
- Kiểm tra slide, glossary, ghi chú và người phụ trách.
- Xác nhận consent của người xuất hiện/được ghi âm và quyền sử dụng slide, ảnh, âm thanh, nhạc, code, font và tài liệu bên thứ ba.
- Không đưa video, audio, transcript hoặc thông tin cá nhân lên repository công khai.

Không ghép các buổi học khác nhau vào một project. MediaLab không đồng bộ nhiều camera và không tự ghép audio rời với video.

## 3. Mở project

1. Kéo folder source vào `edit.cmd`, hoặc chạy `edit.cmd` rồi nhập đường dẫn.
2. MediaLab mở trang review local trên máy Operator.
3. Giữ cửa sổ lệnh đang chạy trong suốt quá trình.
4. Nếu đóng trình duyệt, mở lại địa chỉ loopback được in ra trong cửa sổ lệnh.
5. Nếu đóng cả chương trình, mở lại đúng folder để tiếp tục project local.

Không chia sẻ địa chỉ review cho máy khác và không mở cổng ra Internet/LAN.

## 4. Nhận file và chọn workflow

Ở bước Nhận file, kiểm tra:

- Tên file, thumbnail, thời lượng, độ phân giải và tỷ lệ khung hình.
- Frame rate, codec hình/tiếng và audio stream.
- Thứ tự source, file bị bỏ qua và lý do.
- Nhóm video có thuộc cùng một bài/chương hay không.
- Consent và quyền sử dụng.
- Loại nội dung: lecture/slides, talking-head, Clip Factory hoặc hybrid event.

Nếu video bài giảng không có audio stream, dừng để xử lý source. Audio rời chưa được tự đồng bộ.

### Chọn tỷ lệ đầu ra

| Lựa chọn | Khi nên dùng |
|---|---|
| Auto | Để MediaLab chọn theo tổng thời lượng source thuộc từng hướng |
| 16:9 | Bài giảng, slide, code và sơ đồ rộng |
| 9:16 | Video thiết kế cho điện thoại hoặc Shorts |
| 1:1 | Kênh đăng yêu cầu khung vuông |

Nguồn khác tỷ lệ được fit/pad vào canvas; hệ thống không crop để ép nội dung. Hãy kiểm tra preview, đặc biệt với slide và công thức.

## 5. Phân tích và transcript

Workflow lecture sử dụng đường phiên âm local theo model đã cài. Model lớn có thể cần nhiều RAM/VRAM và dung lượng. Không tự cài model lớn trên máy yếu.

Transcript có thể sai dấu, tên riêng, con số, công thức và thuật ngữ. Glossary chỉ thay các alias đã khai báo rõ ràng; không sửa những câu mà hệ thống không chắc.

Timestamp do ASR tạo ra là mốc tham khảo. Người duyệt phải nghe và xem lại phụ đề trước khi xuất bản.

## 6. Duyệt đề xuất biên tập

Xem từng đề xuất trong ngữ cảnh trước và sau nó.

- Giữ lời giảng, công thức, code, ví dụ và phần kết luận.
- Với slide tĩnh, giữ đủ thời gian để người học đọc.
- Không xóa animation hoặc bước giải chỉ vì có khoảng lặng.
- Khoảng lặng dài trong lecture được đưa ra review; không tự động cắt.
- Chỉ cắt khi chắc chắn đoạn đó không chứa nội dung cần thiết.
- Khi tua nhanh, hình được giữ nhưng âm thanh của đoạn tua không được giữ.

Điểm confidence là điểm heuristic, không phải xác suất đã được hiệu chỉnh. Người duyệt chịu trách nhiệm với quyết định giữ/cắt.

## 7. Privacy và nhận diện BHT

Nếu bật che thông tin, kiểm tra toàn bộ timeline: khuôn mặt, tên, danh sách người tham gia, chat, email và thông báo desktop. Che tự động không đồng nghĩa với ẩn danh.

Logo BHT, intro và outro phải dùng asset chính thức trong `assets/branding/ban-hoc-tap-httt/`. Cấu hình hiện tại dùng `intro.mp4` cho cả intro và outro; chưa có outro riêng. Nếu thiếu asset bắt buộc, dừng render và báo maintainer, không thay bằng logo tự tạo.

## 8. Render, QA và đóng gói

Sau khi duyệt các bước:

1. Render bản đầy đủ.
2. Kiểm tra video đọc được từ đầu đến cuối, đúng tỷ lệ và thời lượng.
3. Nghe audio, kiểm tra clipping, tiếng rè và các đoạn mất lời.
4. Đọc hết SRT, sửa tên riêng, thuật ngữ, số liệu và dấu tiếng Việt.
5. Kiểm tra intro/outro, logo, subtitle safe area và các đoạn chuyển cảnh.
6. Nếu tạo Shorts, xem từng clip riêng: câu mở đầu, câu kết, lời giải, ngữ cảnh, tỷ lệ và phụ đề.
7. Kiểm tra thumbnail và file trong package.

Gợi ý Shorts dựa trên từ khóa và timestamp. Khi transcript thiếu hoặc độ tin cậy thấp, Operator phải tự chọn mốc. Không xem gợi ý tự động là kết luận rằng clip đã đủ ngữ nghĩa.

## 9. Bàn giao và đăng bài

Gửi package cho người duyệt nội dung và người phụ trách truyền thông. Chỉ đăng sau khi đã có xác nhận quyền sử dụng, duyệt học thuật và duyệt bản xuất.

MediaLab không tự đăng lên YouTube, Facebook, TikTok hoặc website BHT. Sau khi đăng, lưu URL và phiên bản video theo quy định của Ban.

## 10. Khi gặp lỗi

- Chạy `python -m lecture doctor` nếu người phụ trách kỹ thuật hướng dẫn.
- Ghi lại bước gặp lỗi, thông báo và phiên bản MediaLab.
- Che tên người dùng Windows, đường dẫn cá nhân và dữ liệu lớp học trước khi gửi log.
- Không gửi video, audio, transcript, file `.env`, token hoặc toàn bộ thư mục `projects/` lên GitHub.

Dùng [Kế hoạch pilot nội bộ](PILOT_NOI_BO.md) để ghi nhận kết quả trên máy thật và [Checklist trước khi đăng](CHECKLIST_TRUOC_KHI_DANG.md) cho mỗi video.
