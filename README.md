# MediaLab

**Công cụ biên tập video học thuật và nội dung truyền thông cho Ban Học tập Khoa Hệ thống Thông tin, UIT.**

MediaLab là bộ công cụ biên tập video học thuật và nội dung truyền thông của Ban Học tập Khoa Hệ thống Thông tin, UIT. Thành viên đưa footage, ảnh và tài liệu kịch bản vào một thư mục; MediaLab phân loại nguồn, đọc tài liệu, phiên âm tiếng Việt có glossary chuyên ngành, đề xuất cắt, dựng đúng tỷ lệ, áp dụng nhận diện BHT, chọn thumbnail từ cảnh trong video và tạo gói xuất bản để duyệt.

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

1. **Nhận file:** đọc tài liệu kịch bản, kiểm tra danh sách media, xác nhận file nguồn/bản xuất, sắp xếp thứ tự, chọn loại nội dung và tỷ lệ đầu ra, xác nhận quyền đăng.
2. **Phân tích:** tạo bản phiên âm và nhận diện hoạt động trên màn hình.
3. **Duyệt xử lý:** với từng đoạn, chọn giữ nguyên x1, cắt bỏ hoặc tua nhanh x2/x4/x8. Dữ liệu cũ `action: fast` không có tốc độ vẫn được hiểu là x8.
4. **Che riêng tư:** chỉ chạy khi thành viên bật tùy chọn. Cần tự kiểm tra cả tên, chat và người tham gia.
5. **Xem bản full:** nghe/xem hết video và xem các cảnh báo của bước kiểm chứng.
6. **Chọn clip và gói đăng:** sửa tiêu đề, mô tả, chapter và tải gói kết quả.

Intro/outro chính thức của Ban Học tập được thêm vào video thành phẩm. Logo mặc định ở chính giữa phía trên với safe zone; video slide có thể tắt watermark để không che nội dung đã có nhận diện. Tỷ lệ đầu ra hỗ trợ tự nhận diện, dọc 9:16, ngang 16:9 và vuông 1:1.

## Định dạng tài liệu kịch bản

MediaLab đọc nội dung văn bản từ `.txt`, `.md`, `.markdown`, `.rst`, `.tex`, `.csv`, `.tsv`, `.json`, `.yaml`, `.yml`, `.srt`, `.vtt`, `.rtf`, `.html`, `.htm`, `.docx`, `.docm`, `.pptx`, `.pptm`, `.odt` và `.pdf` có text layer. Tài liệu được đọc local; macro/script nhúng không được chạy. PDF scan chỉ có ảnh chưa được OCR nên sẽ báo không trích xuất được văn bản. Các định dạng Office cũ như `.doc`, `.ppt`, `.xls` cần lưu lại thành định dạng mới hoặc PDF có text layer.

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
- Phụ đề tự động vẫn có thể sai tên riêng và câu nói. Glossary giữ một số thuật ngữ kỹ thuật theo cách viết chuẩn, nhưng thành viên phải kiểm tra SRT trước khi đăng.

## Giới hạn đã biết

- Pipeline `lecture-edit` hiện ở trạng thái beta/pilot; chất lượng phụ thuộc video nguồn, âm thanh, ánh sáng và cấu hình máy.
- Chưa xác minh trên nhiều thiết bị Windows khác nhau.
- Chưa có kết quả pilot xác nhận chất lượng với video quay bảng/bục giảng thực tế. CI dùng môi trường Ubuntu và fixture video tổng hợp, không thay thế kiểm thử tại lớp.
- Video từ nhiều máy quay hiện được ghép nối tiếp; không đồng bộ nhiều góc quay.
- Chưa hỗ trợ xử lý file ghi âm rời như một track độc lập.
- Tua nhanh đoạn viết giữ hình nhưng không phát âm thanh trong đoạn đó, theo thiết kế hiện tại.

## AI Explainer · beta

MediaLab đã có pipeline `bht-explainer`, playbook `BHT Educational Motion`, lesson schema và adapter local nối `lesson.json` tới Remotion/VideoCompose. Hệ thống hỗ trợ composition dọc 9:16, ngang 16:9 và vuông 1:1; biểu đồ được dựng từ dữ liệu có nguồn; voice có thể là audio thành viên cung cấp, Piper tiếng Việt chạy local hoặc silent preview.

Ví dụ chạy trên máy đã cài MediaLab, Remotion composer, FFmpeg và Piper nếu chọn TTS:

```powershell
python -m tools.video.bht_lesson .\lesson.json --output .\renders\lesson.mp4 --srt .\renders\lesson.srt --write-inputs .\renders\render-inputs.json --render
```

Với `voice_mode: local_piper`, MediaLab mặc định dùng voice tiếng Việt đã khai báo trong BHT brand profile; có thể override bằng `voice_model` tiếng Việt `vi_VN-...` đã cài. Không có fallback sang voice cloud/English. Caption timing từ script là ước lượng và phải được đồng bộ, soát nội dung trước khi đăng.

Đây là workflow beta: pipeline, Remotion composition, adapter và regression tests đã được thêm; vẫn cần kiểm tra render thực tế trên Windows/RTX 4060, xác nhận font/asset BHT và duyệt một video bài học thật trước khi gọi là production-ready. Xem [định hướng và trạng thái AI Explainer](docs/DINH_HUONG_VIDEO_GIAI_THICH.md).

## Nguồn mã và giấy phép

MediaLab được phát triển dựa trên [OpenMontage](https://github.com/OpenMontageInc/OpenMontage), giữ lại lịch sử và attribution của dự án nguồn. Đây là repository phục vụ BHT, không phải bản phát hành chính thức của OpenMontage. Nội dung README gốc của dự án nguồn được giữ nguyên tại [README_OPENMONTAGE.md](README_OPENMONTAGE.md).

Mã nguồn được phân phối theo [GNU AGPL-3.0](LICENSE). Khi phân phối bản sửa đổi hoặc cung cấp dịch vụ qua mạng, cần tuân thủ các nghĩa vụ của giấy phép. Tài liệu và kiến trúc gốc OpenMontage vẫn được giữ trong repository.

## Dành cho người phát triển

- [Agent guide](AGENT_GUIDE.md) và [Project context](PROJECT_CONTEXT.md) mô tả kiến trúc nền.
- [Upstream sync policy](docs/UPSTREAM_SYNC.md) giải thích cách theo dõi cập nhật OpenMontage mà không tự ghi vào `main`.
- CI chạy lint và test suite trên GitHub Actions với Python 3.11 và FFmpeg trên Ubuntu.
