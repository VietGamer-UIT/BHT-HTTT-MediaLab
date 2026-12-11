# MediaLab

**Công cụ biên tập video học thuật và nội dung truyền thông cho Ban Học tập Khoa Hệ thống Thông tin, UIT.**

MediaLab là bộ công cụ biên tập video học thuật và nội dung truyền thông của Ban Học tập Khoa Hệ thống Thông tin, UIT. Thành viên đưa footage, ảnh và tài liệu kịch bản vào một thư mục; MediaLab phân loại nguồn, đọc tài liệu, phiên âm tiếng Việt có glossary chuyên ngành, đề xuất cắt, dựng đúng tỷ lệ, áp dụng nhận diện BHT, chọn thumbnail từ cảnh trong video và tạo gói xuất bản để duyệt.

> **Trạng thái:** Beta / controlled pilot. Phase 2–4B đã có trên `main`. Phase 5A–5E đang được phát triển trên các PR xếp tầng; các thay đổi này chưa được xem là tính năng phát hành cho tới khi CI và owner review hoàn tất. GitHub CI xanh không thay thế pilot Windows và review nội dung thật.

## Dành cho thành viên Ban Học tập

- [Hướng dẫn Trainer ghi hình và bàn giao](docs/TRAINER_QUICKSTART_BHT.md)
- [Hướng dẫn Operator Ban Truyền thông](docs/MEDIALAB_OPERATOR_GUIDE.md)
- [Hướng dẫn cài đặt nhanh](.github/README.md)
- [Khắc phục lỗi thường gặp](docs/KHAC_PHUC_SU_CO.md)
- [Checklist trước khi đăng video](docs/CHECKLIST_TRUOC_KHI_DANG.md)
- [Phase 5 — Pilot acceptance plan](docs/engineering/PHASE_5_PILOT_ACCEPTANCE.md)

Thành viên thông thường **không cần biết Git, không cần terminal và không cần tài khoản GitHub**. Chỉ cần tải ZIP, cài bằng `setup.cmd`, rồi kéo thư mục video vào `edit.cmd`.

## Cài đặt nhanh

1. Trên GitHub, chọn **Code → Download ZIP** rồi giải nén.
2. Kiểm tra ổ đĩa còn ít nhất **6 GB trống** và có kết nối Internet.
3. Chạy `setup.cmd`, chờ tới dòng **Xong**. Script cài Python riêng cho dự án, thư viện và FFmpeg nếu máy chưa có. Script **không tự tải Whisper model lớn hoặc CUDA**; model chỉ được cài chủ động sau khi Operator/người phụ trách kỹ thuật đánh giá cấu hình.
4. Kéo thư mục chứa video/ảnh vào `edit.cmd`.

Chi tiết từng bước và cách xử lý lỗi nằm trong các tài liệu dành cho thành viên ở phía trên.

## Quy trình dựng video

Pipeline `lecture-edit` chạy trên máy Windows của thành viên. Trang duyệt local mở tại địa chỉ `127.0.0.1`; cửa sổ lệnh cần tiếp tục chạy trong lúc xử lý.

1. **Nhận file:** kiểm tra thời lượng, độ phân giải, orientation, frame rate, codec và audio stream; xác nhận consent/quyền sử dụng; sắp xếp source thủ công. Nhiều video chỉ được ghép sau khi Operator xác nhận thuộc cùng bài/chương. Không tự đồng bộ audio rời.
2. **Chọn profile:** Auto chọn theo tổng thời lượng orientation; UI hiển thị lý do, preview và padding warning. Explicit 9:16 / 16:9 / 1:1 luôn ưu tiên hơn Auto.
3. **Phân tích:** local Whisper tạo transcript; timestamp phụ đề là ước lượng và cần người kiểm tra. Thời gian xử lý/RAM/VRAM phải benchmark trên máy thật.
4. **Duyệt edit:** giữ lời nói, thời gian đọc slide và animation; khoảng lặng dài là review, không tự động cắt. Tua nhanh x2/x4/x8 không giữ âm thanh đoạn được tua nhanh.
5. **Privacy và audio:** kiểm tra mask, âm lượng, clipping risk, audio/video metadata và phụ đề.
6. **Render full:** xem toàn bộ video, kiểm tra slide, công thức, code, audio, SRT và QA.
7. **Shorts/đóng gói:** đề xuất Shorts chỉ dựa trên heuristic từ khóa + mạch timestamp; kiểm tra ngữ cảnh/câu mở đầu/kết luận, sửa mốc và duyệt QA riêng từng clip.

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
- Nhiều source video được nối theo thứ tự Operator, không phải multicamera sync. Không ghép các buổi học khác nhau và không tự đồng bộ file ghi âm rời.
- Whisper/ASR và transcript timestamps vẫn có thể sai; glossary chỉ chuẩn hóa alias được khai báo. Forced alignment chưa được tích hợp.
- Lọc nhiễu/normalize không thể phục hồi bản thu hỏng nghiêm trọng.
- Shorts dựa trên heuristic, không hiểu ngữ nghĩa hoàn chỉnh; transcript yếu cần chọn thủ công.
- Tua nhanh giữ hình nhưng bỏ âm thanh đoạn tua nhanh.
- Phase 5 real-world pilot (Windows, microphone, RAM/VRAM, NVENC, mobile readability) chưa được nghiệm thu.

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
