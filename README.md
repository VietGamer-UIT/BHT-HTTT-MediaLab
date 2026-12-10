# BHT-HTTT-MediaLab

**Công cụ biên tập video học thuật và nội dung truyền thông cho Ban Học tập Khoa Hệ thống Thông tin, UIT.**

BHT MediaLab nhận video hoặc thư mục footage (có thể kèm ảnh và kịch bản `.docx`), sau đó hỗ trợ sắp xếp nguồn, phiên âm tiếng Việt, xử lý khoảng lặng, thêm nhận diện Ban Học tập và tạo gói video để thành viên tự đăng. Kịch bản DOCX được đọc và lưu local làm ngữ cảnh tham chiếu; chưa tự động sửa ASR theo kịch bản.

> **Trạng thái:** bản pilot nội bộ. Mã nguồn có kiểm thử tự động, nhưng chưa được xác minh trên nhiều máy Windows và chưa có kết luận từ pilot với video quay bảng/bục giảng thực tế.

## Dành cho thành viên Ban Học tập

- [Hướng dẫn cài đặt và sử dụng cho người mới](.github/README.md)
- [Cách khắc phục lỗi thường gặp](docs/KHAC_PHUC_SU_CO.md)
- [Checklist trước khi đăng video](docs/CHECKLIST_TRUOC_KHI_DANG.md)
- [Kế hoạch pilot nội bộ](docs/PILOT_NOI_BO.md)

Thành viên thông thường **không cần biết Git, không cần terminal và không cần tài khoản GitHub**. Chỉ cần tải ZIP, cài bằng `setup.cmd`, rồi kéo thư mục video vào `edit.cmd`.

## Cài đặt nhanh

1. Trên GitHub, chọn **Code → Download ZIP** rồi giải nén.
2. Kiểm tra ổ đĩa còn ít nhất **6 GB trống** và có kết nối Internet.
3. Chạy `setup.cmd`, chờ tới dòng **Xong**. Lần đầu sẽ tải Python riêng cho dự án, thư viện, FFmpeg nếu máy chưa có và model cần thiết cho phiên âm. Dung lượng tải thực tế phụ thuộc môi trường.
4. Kéo thư mục chứa video/ảnh vào `edit.cmd`.

Chi tiết từng bước và cách xử lý lỗi nằm trong các tài liệu dành cho thành viên ở phía trên.

## Quy trình dựng video

Pipeline `lecture-edit` chạy trên máy Windows của thành viên. Trang duyệt local mở tại địa chỉ `127.0.0.1`; cửa sổ lệnh cần tiếp tục chạy trong lúc xử lý.

1. **Nhận file:** đọc kịch bản DOCX nếu có, kiểm tra danh sách media, xác nhận file nguồn/bản xuất, sắp xếp thứ tự, chọn loại video, khai báo thuật ngữ và xác nhận quyền đăng.
2. **Phân tích:** tạo bản phiên âm và nhận diện hoạt động trên màn hình.
3. **Duyệt xử lý:** với từng đoạn, chọn giữ nguyên x1, cắt bỏ hoặc tua nhanh x2/x4/x8. Dữ liệu cũ `action: fast` không có tốc độ vẫn được hiểu là x8.
4. **Che riêng tư:** chỉ chạy khi thành viên bật tùy chọn. Cần tự kiểm tra cả tên, chat và người tham gia.
5. **Xem bản full:** nghe/xem hết video và xem các cảnh báo của bước kiểm chứng.
6. **Chọn clip và gói đăng:** sửa tiêu đề, mô tả, chapter và tải gói kết quả.

Intro và outro chính thức của Ban Học tập được thêm bắt buộc vào video thành phẩm của pipeline này. Thành viên có thể chọn vị trí logo; video slide mặc định không chèn thêm watermark vì slide có thể đã có logo.

## Kết quả

Đầu ra nằm trong `projects/<ten-du-an>/renders/package/`:

| File | Công dụng |
|---|---|
| `video.mp4` | Video hoàn chỉnh |
| `video.srt` | Phụ đề tiếng Việt |
| `thumbnail.jpg` | Ảnh bìa |
| `noi-dung-dang.txt` | Tiêu đề, mô tả, chapter và hashtag |
| `clips/` | Clip ngắn nếu thành viên chọn tạo |

Công cụ **không tự đăng** lên YouTube, Facebook hoặc TikTok. Thành viên phải tự đọc phụ đề, xem hết video và thực hiện checklist trước khi đăng.

## Quyền riêng tư và an toàn nội dung

- Video gốc, file phiên âm, project và bản render nằm trong thư mục local `projects/`; không đưa các dữ liệu này lên GitHub.
- Không commit `.env`, token, credential, model, cache, video, audio hoặc dữ liệu cá nhân.
- Việc đưa file vào công cụ **không đồng nghĩa** với việc người trình bày/người xuất hiện đã đồng ý đăng. Người dùng phải xác nhận tại bước Nhận file.
- Che khuôn mặt/tên là tính năng hỗ trợ, không phải bảo đảm ẩn danh tuyệt đối. Thành viên phải xem lại toàn bộ video.
- Phụ đề tự động có thể sai tên riêng, thuật ngữ và tiếng Anh; DOCX hiện mới là ngữ cảnh tham chiếu, chưa thay thế bước kiểm tra phụ đề thủ công.

## Giới hạn đã biết

- Pipeline `lecture-edit` hiện ở trạng thái beta/pilot; chất lượng phụ thuộc video nguồn, âm thanh, ánh sáng và cấu hình máy.
- Chưa xác minh trên nhiều thiết bị Windows khác nhau.
- Chưa có kết quả pilot xác nhận chất lượng với video quay bảng/bục giảng thực tế. CI dùng môi trường Ubuntu và fixture video tổng hợp, không thay thế kiểm thử tại lớp.
- Video từ nhiều máy quay hiện được ghép nối tiếp; không đồng bộ nhiều góc quay.
- Chưa hỗ trợ xử lý file ghi âm rời như một track độc lập.
- Tua nhanh đoạn viết giữ hình nhưng không phát âm thanh trong đoạn đó, theo thiết kế hiện tại.

## Hướng phát triển

- Ổn định trải nghiệm cho thành viên mới và hoàn tất pilot trên các nguồn video thực tế có sự đồng ý.
- Củng cố hướng dẫn xử lý sự cố, checklist xuất bản và cơ chế báo lỗi.
- Định nghĩa riêng một pipeline motion graphics giải thích kiến thức. [Định hướng video giải thích](docs/DINH_HUONG_VIDEO_GIAI_THICH.md) hiện là đặc tả, chưa phải tính năng đã triển khai.

## Nguồn mã và giấy phép

BHT MediaLab được phát triển dựa trên [OpenMontage](https://github.com/OpenMontageInc/OpenMontage), giữ lại lịch sử và attribution của dự án nguồn. Đây là repository phục vụ BHT, không phải bản phát hành chính thức của OpenMontage. Nội dung README gốc của dự án nguồn được giữ nguyên tại [README_OPENMONTAGE.md](README_OPENMONTAGE.md).

Mã nguồn được phân phối theo [GNU AGPL-3.0](LICENSE). Khi phân phối bản sửa đổi hoặc cung cấp dịch vụ qua mạng, cần tuân thủ các nghĩa vụ của giấy phép. Tài liệu và kiến trúc gốc OpenMontage vẫn được giữ trong repository.

## Dành cho người phát triển

- [Agent guide](AGENT_GUIDE.md) và [Project context](PROJECT_CONTEXT.md) mô tả kiến trúc nền.
- [Upstream sync policy](docs/UPSTREAM_SYNC.md) giải thích cách theo dõi cập nhật OpenMontage mà không tự ghi vào `main`.
- CI chạy lint và test suite trên GitHub Actions với Python 3.11 và FFmpeg trên Ubuntu.
