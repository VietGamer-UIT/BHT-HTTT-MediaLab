# Kế hoạch pilot nội bộ BHT MediaLab

## Mục tiêu

Kiểm tra khả năng cài đặt và sử dụng của thành viên không chuyên trên máy Windows thật; xác nhận các bước nhận file, phân tích, duyệt cắt, che riêng tư, render và đóng gói; ghi nhận lỗi trước khi triển khai rộng.

Pilot không thay thế kiểm thử bảo mật/quyền riêng tư và không được dùng để tuyên bố hỗ trợ mọi thiết bị.

## Phạm vi thử nghiệm

Chọn 1–2 thành viên, ưu tiên hai bối cảnh nguồn khác nhau:

1. **Bản ghi Teams/screen recording ngắn:** kiểm tra âm thanh, slide, phụ đề, ghép file và bước duyệt.
2. **Video sinh viên đứng trình bày trước bảng hoặc quay màn hình slide:** chỉ dùng khi người trình bày và người có thể nhận diện đã đồng ý; kiểm tra logo, vùng viết, chữ trên slide, ánh sáng, tiếng vọng và hành vi tua nhanh khi viết.

Nếu chưa có footage được phép sử dụng, hoãn tình huống thứ hai; không dùng video cá nhân hoặc video lấy từ lớp khác làm dữ liệu thử.

## Chuẩn bị

- [ ] Xác định thành viên và máy thử (Windows 10/11 x64).
- [ ] Ghi CPU, RAM, GPU, dung lượng trống và phiên bản Windows.
- [ ] Tạo một bản sao video test ngắn, không chứa dữ liệu không liên quan.
- [ ] Xác nhận quyền dùng dữ liệu thử và nơi lưu file local; không mặc định có giảng viên trong video.
- [ ] Tải ZIP từ repository chính thức; không yêu cầu thành viên cài Git/GitHub hoặc tự sửa code.

## Kịch bản thử

1. Thành viên tải ZIP, giải nén và chạy `setup.cmd`; ghi thời gian cài, lỗi và dung lượng tải.
2. Kéo thư mục video vào `edit.cmd`; xác nhận trang duyệt local mở được.
3. Kiểm tra DOCX có được đọc, file nguồn/bản export có được phân loại đúng, thứ tự ghép, ảnh tĩnh và file bị bỏ qua.
4. Chạy phân tích; ghi CPU/RAM/GPU và thời gian thực tế.
5. Duyệt một số đoạn ở các lựa chọn giữ nguyên x1, cắt bỏ, tua x2/x4/x8. Xác nhận đoạn viết không bị xóa và đoạn có lời giảng không bị mất.
6. Kiểm tra intro/outro BHT, watermark và lựa chọn logo theo board/paper/slides.
7. Nếu bật che riêng tư, xem lại khuôn mặt, tên, chat và danh sách người tham gia.
8. Xem hết bản full, đọc SRT, kiểm tra thumbnail và package.
9. Thử đóng rồi mở lại trình duyệt; thử chạy lại đúng thư mục để kiểm tra resume.

## Phiếu ghi nhận

| Trường | Ghi nhận |
|---|---|
| Mã phiên pilot (không dùng tên người) |  |
| Hệ điều hành / CPU / RAM / GPU |  |
| Dung lượng trống trước khi chạy |  |
| Nguồn video (Teams / bảng / bục giảng) |  |
| Thời lượng, độ phân giải, codec |  |
| Thời gian setup / phân tích / render |  |
| Lỗi theo từng bước và cách khắc phục |  |
| Tình trạng phụ đề / logo / intro-outro |  |
| Mức dễ sử dụng (1–5) và góp ý |  |

## Quy tắc dữ liệu

- Video gốc, audio, transcript và package chỉ lưu trên máy pilot hoặc nơi nội bộ đã được cho phép.
- Không upload recording, khuôn mặt, tên, email, mã số sinh viên, file `projects/`, model hoặc cache lên GitHub.
- Log và screenshot trước khi chia sẻ phải che đường dẫn người dùng Windows, tên lớp/người, URL họp, khuôn mặt và nội dung riêng tư.
- Nếu phát hiện lộ dữ liệu, mất nội dung bài giảng hoặc sai đồng ý đăng, dừng pilot và báo người phụ trách; không tiếp tục xuất bản.

## Tiêu chí kết thúc pilot

- Thành viên tự cài và chạy được theo hướng dẫn hoặc có lỗi cài đặt tái hiện được.
- Có thể hoàn thành một video test và tìm đúng package đầu ra.
- Không phát hiện lỗi nghiêm trọng làm mất lời giảng, sai timeline hoặc bỏ qua consent gate.
- Các lỗi còn lại được ghi thành issue/PR có người phụ trách và mức độ ưu tiên.
- Leader/Truyền thông review kết quả trước khi quyết định mở rộng.