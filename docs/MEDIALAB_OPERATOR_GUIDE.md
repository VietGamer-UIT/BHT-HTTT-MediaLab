# Hướng dẫn người vận hành thuộc Ban Truyền thông

**Đối tượng:** thành viên Ban Truyền thông nhận video từ người giảng và hậu kỳ bằng MediaLab.
**Không yêu cầu:** biết Git, Python hoặc tự viết lệnh.

**Tình trạng:** bản thử nghiệm nội bộ có kiểm soát. Các thay đổi Phase 5 đã có trong nhánh `main`; chưa có xác nhận để sử dụng đại trà.

## 1. Chuẩn bị máy

1. Nhận gói MediaLab từ người phụ trách kỹ thuật và giải nén vào thư mục cố định.
2. Kiểm tra dung lượng ổ đĩa còn ít nhất 6 GB. Khi kết xuất, dung lượng cần có thể cao hơn nhiều tùy tư liệu.
3. Chạy `setup.cmd` và chờ đến khi có thông báo hoàn tất.
4. Chương trình cài Python 3.12 riêng cho dự án, thư viện của quy trình biên tập và FFmpeg nếu máy chưa có.
5. Chương trình không tự tải mô hình Whisper lớn và không tự cài CUDA. Hãy thống nhất mô hình và cách chạy với người phụ trách kỹ thuật.

Sau khi cài đặt, thành viên vận hành thông thường không cần mở terminal hoặc GitHub.

## 2. Nhận tư liệu từ người giảng

- Sao chép thư mục bàn giao vào ổ làm việc nội bộ; giữ bản gốc ở vị trí riêng.
- Xác nhận các tệp thuộc cùng một bài hoặc một chương và đã có thứ tự.
- Kiểm tra trang chiếu, ghi chú, thuật ngữ và người phụ trách.
- Xác nhận sự đồng ý của người xuất hiện/được ghi âm và quyền sử dụng trang chiếu, ảnh, âm thanh, nhạc, mã nguồn, kiểu chữ và tài liệu bên thứ ba.
- Không đưa video, âm thanh, bản chép lời hoặc thông tin cá nhân lên repository công khai.

Không ghép các buổi học khác nhau vào một dự án. MediaLab không đồng bộ nhiều camera và không tự ghép âm thanh rời với video.

## 3. Mở dự án

1. Kéo thư mục tư liệu vào `edit.cmd`, hoặc mở `edit.cmd` rồi nhập đường dẫn.
2. MediaLab mở trang duyệt trên chính máy người vận hành.
3. Giữ cửa sổ lệnh đang chạy trong suốt quá trình.
4. Nếu đóng trình duyệt, mở lại địa chỉ loopback được in ra trong cửa sổ lệnh.
5. Nếu đóng cả chương trình, mở lại đúng thư mục để tiếp tục dự án trên máy.

Không chia sẻ địa chỉ trang duyệt cho máy khác và không mở cổng ra Internet hoặc mạng nội bộ.

## 4. Nhận tệp và chọn quy trình

Ở bước nhận tệp, kiểm tra:

- Tên tệp, hình xem trước, thời lượng, độ phân giải và tỷ lệ khung hình.
- Tốc độ khung hình, định dạng hình/tiếng và luồng âm thanh.
- Thứ tự tư liệu, tệp bị bỏ qua và lý do.
- Nhóm video có thuộc cùng một bài hoặc một chương hay không.
- Sự đồng ý của người xuất hiện và quyền sử dụng.
- Loại nội dung: người trình bày, bài giảng/trang chiếu, video dài cần chia đoạn hoặc sự kiện nhiều tư liệu.

Nếu video bài giảng không có âm thanh, dừng để xử lý tư liệu. Âm thanh rời chưa được tự đồng bộ.

### Chọn tỷ lệ đầu ra

| Lựa chọn | Khi nên dùng |
|---|---|
| Tự chọn | Để MediaLab chọn theo tổng thời lượng tư liệu |
| 16:9 | Bài giảng, trang chiếu, mã nguồn và sơ đồ rộng |
| 9:16 | Video thiết kế cho điện thoại hoặc video ngắn |
| 1:1 | Kênh đăng yêu cầu khung vuông |

Nguồn khác tỷ lệ được căn và thêm viền vào khung đầu ra; hệ thống không tự cắt để ép nội dung. Hãy kiểm tra bản xem trước, đặc biệt với trang chiếu và công thức.

## 5. Phân tích và bản chép lời

Quy trình biên tập dùng mô hình Whisper tại máy nếu mô hình đã được cài. Mô hình lớn có thể cần nhiều RAM, bộ nhớ đồ họa và dung lượng. Không tự cài mô hình lớn trên máy yếu.

Bản chép lời có thể sai dấu, tên riêng, con số, công thức và thuật ngữ. Danh sách thuật ngữ chỉ thay các cách viết đã được khai báo rõ; không tự sửa những câu mà hệ thống không chắc.

Mốc thời gian do nhận dạng tiếng nói tạo ra chỉ là tham khảo. Người duyệt phải nghe và xem lại phụ đề trước khi xuất bản.

## 6. Duyệt đề xuất biên tập

Xem từng đề xuất trong ngữ cảnh trước và sau nó.

- Giữ lời giảng, công thức, mã nguồn, ví dụ và phần kết luận.
- Với trang chiếu tĩnh, giữ đủ thời gian để người học đọc.
- Không xóa hình động hoặc bước giải chỉ vì có khoảng lặng.
- Khoảng lặng dài trong bài giảng được đưa ra để người vận hành xem lại; không tự động cắt.
- Chỉ cắt khi chắc chắn đoạn đó không chứa nội dung cần thiết.
- Khi tua nhanh, hình được giữ nhưng âm thanh của đoạn tua không được giữ.

Điểm tin cậy của đề xuất là điểm tính theo quy tắc, không phải xác suất đã được hiệu chỉnh. Người vận hành chịu trách nhiệm với quyết định giữ hoặc cắt.

## 7. Thông tin riêng tư và nhận diện BHT

Nếu bật chức năng che thông tin, kiểm tra toàn bộ video: khuôn mặt, tên, danh sách người tham gia, cửa sổ trò chuyện, thư điện tử và thông báo trên màn hình. Che tự động không đồng nghĩa với đã ẩn danh.

Logo BHT, đoạn mở đầu và đoạn kết phải dùng tài nguyên chính thức trong `assets/branding/ban-hoc-tap-httt/`. Cấu hình hiện tại dùng `intro.mp4` cho cả đầu và cuối video; chưa có đoạn kết riêng. Nếu thiếu tài nguyên bắt buộc, dừng kết xuất và báo người phụ trách kỹ thuật, không thay bằng logo tự tạo.

## 8. Kết xuất, kiểm tra và đóng gói

Sau khi duyệt các bước:

1. Kết xuất bản đầy đủ.
2. Kiểm tra video mở và phát được từ đầu đến cuối, đúng tỷ lệ và thời lượng.
3. Nghe âm thanh, kiểm tra tiếng vỡ, tiếng rè và những đoạn mất lời.
4. Đọc hết tệp SRT, sửa tên riêng, thuật ngữ, số liệu và dấu tiếng Việt.
5. Kiểm tra đoạn mở đầu/kết thúc, logo, vùng đặt phụ đề và các đoạn chuyển cảnh.
6. Nếu tạo video ngắn, xem từng đoạn riêng: câu mở đầu, câu kết, lời giải, ngữ cảnh, tỷ lệ và phụ đề.
7. Kiểm tra ảnh thu nhỏ và các tệp trong gói bàn giao.

Gợi ý video ngắn dựa trên từ khóa và mốc thời gian. Khi bản chép lời thiếu hoặc độ tin cậy thấp, người vận hành phải tự chọn mốc. Không coi gợi ý tự động là kết luận rằng đoạn video đã đủ ý nghĩa.

## 9. Bàn giao và đăng bài

Gửi gói bàn giao cho người duyệt nội dung và người phụ trách truyền thông. Chỉ đăng sau khi đã có xác nhận quyền sử dụng, duyệt học thuật và duyệt bản xuất.

MediaLab không tự đăng lên YouTube, Facebook, TikTok hoặc website BHT. Sau khi đăng, lưu đường dẫn và phiên bản video theo quy định của Ban.

## 10. Khi gặp lỗi

- Chạy `python -m lecture doctor` nếu người phụ trách kỹ thuật hướng dẫn.
- Ghi lại bước gặp lỗi, thông báo và phiên bản MediaLab.
- Che tên tài khoản Windows, đường dẫn cá nhân và dữ liệu lớp học trước khi gửi nhật ký.
- Không gửi video, âm thanh, bản chép lời, tệp `.env`, mã truy cập hoặc toàn bộ thư mục `projects/` lên GitHub.

Dùng [Kế hoạch thử nghiệm nội bộ](PILOT_NOI_BO.md) để ghi nhận kết quả trên máy thật và [Danh sách kiểm tra trước khi đăng](CHECKLIST_TRUOC_KHI_DANG.md) cho mỗi video.
