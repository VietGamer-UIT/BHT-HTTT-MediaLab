# Khắc phục sự cố thường gặp

Tài liệu này dành cho thành viên sử dụng BHT MediaLab trên Windows 10/11 x64. Trước khi thử lại, giữ nguyên thư mục video gốc và không xóa `projects/` vì đây là nơi lưu tiến trình.

## Cài đặt không hoàn tất

- Kiểm tra còn ít nhất 6 GB trống và kết nối Internet.
- Lần đầu mở `MediaLab.cmd`, để cửa sổ cài đặt chạy tới dòng **Xong**. Nếu lỗi tải, kiểm tra mạng rồi bấm đúp lại `MediaLab.cmd`; script được thiết kế để tiếp tục cài các phần còn thiếu.
- Không xóa `.venv`, `.tools` hoặc `projects/` để thử chữa lỗi. Nếu cần gửi log cho maintainer, che tên người dùng Windows và đường dẫn cá nhân trước khi chia sẻ.
- Nếu Windows chặn file vừa tải, chỉ tiếp tục khi ZIP được tải từ repository BHT chính thức và bạn đã kiểm tra đúng nguồn tải.

## Trang duyệt không mở hoặc mất kết nối

- Không đóng cửa sổ lệnh của `MediaLab.cmd` trong lúc xử lý.
- Xem dòng **Trang duyệt:** trong cửa sổ lệnh và mở đúng địa chỉ `http://127.0.0.1:<cổng>` được in ra. Cổng có thể thay đổi nếu cổng mặc định đang bận.
- Nếu lỡ đóng trình duyệt, mở lại địa chỉ được in trong cửa sổ lệnh. Nếu đã đóng cả cửa sổ lệnh, mở lại `MediaLab.cmd`; project đã lưu vẫn còn trong danh sách.
- Chỉ truy cập trang duyệt trên chính máy đang xử lý; không gửi địa chỉ local cho người khác.

## Máy chậm, thiếu RAM hoặc không có GPU NVIDIA

- Đóng các ứng dụng nặng khác trong lúc phân tích/render; tránh chạy nhiều phiên MediaLab cùng lúc.
- Máy không có GPU NVIDIA vẫn có thể dùng đường xử lý CPU, nhưng phân tích có thể chậm hơn đáng kể.
- Có thể đặt `LECTURE_WHISPER_SIZE=small` trong file `.env` ở thư mục dự án để giảm mức model phiên âm; chất lượng nhận dạng có thể giảm.
- Không cài driver GPU hoặc tải model khác chỉ để xử lý một lần chạy bị chậm. Nhờ maintainer kiểm tra log nếu CPU/GPU không được nhận diện đúng.

## Lỗi FFmpeg hoặc bộ mã hóa video

- Chạy `.venv\Scripts\python.exe -m lecture doctor` khi cài đặt đã hoàn tất để kiểm tra công cụ.
- Nếu encoder phần cứng lỗi, tạo hoặc sửa `.env` ở thư mục gốc với dòng `LECTURE_ENCODER=x264` để dùng CPU.
- Nếu `doctor` báo thiếu FFmpeg, gửi nguyên thông báo lỗi cho maintainer; không tải các bản FFmpeg từ trang không rõ nguồn.
- Dự án có fallback x264. Việc dùng x264 có thể render chậm hơn nhưng không cần encoder NVIDIA/AMD.

## Lọc ồn hoặc phụ đề có vấn đề

- Có thể đặt `LECTURE_DENOISER=ffmpeg` trong `.env` để dùng bộ lọc nhẹ hơn; chất lượng lọc có thể thấp hơn.
- Phụ đề được tạo tự động. Mở `video.srt` trong thư mục `renders/package/` bằng Notepad hoặc trình soạn thảo văn bản UTF-8.
- Khi sửa, chỉ sửa dòng chữ; giữ nguyên số thứ tự và timestamp dạng `HH:MM:SS,mmm --> HH:MM:SS,mmm`. Không xóa dòng phân cách giữa các cue.
- Đặc biệt kiểm tra tên giảng viên, thuật ngữ, từ tiếng Anh, công thức và các đoạn có âm thanh nhỏ.

## Video/ảnh bị bỏ qua hoặc ghép sai thứ tự

- Ở bước Chọn video, xem danh sách file bị bỏ qua và lý do. File hỏng hoặc định dạng không đọc được cần xuất lại từ thiết bị quay.
- Nếu thứ tự theo thời gian quay không đúng, đánh số đầu tên của tất cả file hoặc sửa thứ tự ngay trong trang Chọn video.
- Video không có âm thanh có thể không phù hợp với bước phiên âm; không giả định công cụ sẽ tự khôi phục được track âm thanh bị thiếu.
- Đường dẫn tiếng Việt, khoảng trắng và dấu ngoặc được hỗ trợ theo luồng gọi có đặt trong dấu ngoặc kép. Không đổi tên hoặc di chuyển thư mục nguồn giữa các bước đang chạy.

## Thiếu dung lượng khi phân tích hoặc render

- Setup cần ít nhất 6 GB trống. Khi xử lý video, pipeline còn cần dung lượng tạm phụ thuộc kích thước nguồn; có thể cần khoảng ba lần dung lượng file nguồn cộng thêm khoảng 3 GB.
- Dọn dung lượng ở nơi khác trước khi chạy lại. Không xóa `projects/<slug>/work` hoặc artifacts của project đang cần tiếp tục.

## Thiếu logo, intro hoặc outro

- Bản BHT yêu cầu profile và asset chính thức trong `assets/branding/ban-hoc-tap-httt/`.
- Nếu thông báo thiếu `logo.png`, `intro.mp4`, `brand.yaml` hoặc outro, dừng render và báo maintainer. Không thay bằng logo tự vẽ hoặc bỏ phần nhận diện để chạy tiếp.

## Khi gửi báo lỗi

Gửi command đã chạy, bước đang đứng, nội dung lỗi và ảnh chụp đã che dữ liệu cá nhân. Không gửi video bài giảng, audio, ảnh khuôn mặt, transcript, `.env`, token hoặc toàn bộ thư mục `projects/` lên GitHub.