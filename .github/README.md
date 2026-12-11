# MediaLab — Hướng dẫn nhanh cho thành viên BHT

MediaLab hỗ trợ Ban Học tập và Ban Truyền thông biên tập bài giảng, video màn hình và Shorts. Thành viên thông thường **không cần Git, Python, terminal hoặc tài khoản GitHub** để sử dụng. Video và project được xử lý local trên máy Operator; công cụ không tự đăng nội dung lên mạng xã hội.

> **Trạng thái:** Beta / controlled pilot. Phase 5 đang được review theo các PR riêng. Hướng dẫn này mô tả quy trình dự kiến của Phase 5 candidate; chỉ dùng các tính năng mới sau khi bản được owner phê duyệt và merge.

## Bạn thuộc nhóm nào?

- Trainer Ban Học tập: xem [Hướng dẫn ghi hình và bàn giao](../docs/TRAINER_QUICKSTART_BHT.md).
- Operator Ban Truyền thông: xem [Hướng dẫn Operator](../docs/MEDIALAB_OPERATOR_GUIDE.md).
- Checklist nghiệm thu: xem [Phase 5 Pilot Acceptance Plan](../docs/engineering/PHASE_5_PILOT_ACCEPTANCE.md).

## Cài đặt trên Windows

Yêu cầu: Windows 10/11 64-bit, tối thiểu 6 GB dung lượng trống và Internet trong lần cài đầu.

1. Tải gói MediaLab do Ban kỹ thuật phê duyệt và giải nén vào thư mục cố định.
2. Mở folder vừa giải nén, nhấp đúp `setup.cmd`.
3. Chờ thông báo **Xong**. Script cài Python 3.12 riêng cho dự án, thư viện Python và FFmpeg nếu máy chưa có.
4. `setup.cmd` **không tự tải Whisper model lớn và không tự cài CUDA**. Nếu máy chưa được cấu hình model, liên hệ người phụ trách kỹ thuật; không tự tải model lớn trên máy yếu.
5. Sau khi cài thành công, không cần chạy lại mỗi lần làm video.

Nếu cài đặt bị gián đoạn, giữ nguyên thư mục và chạy lại `setup.cmd`. Không xóa `.venv` hoặc `.tools` khi đang xử lý project.

## Mở một bài giảng

1. Tạo một folder chỉ chứa source của một bài/chương đã được Trainer xác nhận.
2. Đặt tên file theo thứ tự, ví dụ `01_Khai-niem.mp4`, `02_Vi-du.mp4`, `03_Bai-tap.mp4`.
3. Để video, slide PowerPoint/PDF có text layer và ghi chú thuật ngữ trong cùng folder.
4. Kéo folder đó thả lên `edit.cmd`. Có thể kéo một video đơn lẻ nếu chỉ có một source.
5. Trình duyệt mở trang review local trên chính máy Operator. Giữ cửa sổ MediaLab đang chạy cho tới khi kết thúc.

Nếu chương trình bị đóng, kéo lại đúng folder vào `edit.cmd` để mở project local. Không tạo một folder khác cho cùng công việc đang chạy.

## Các bước trên giao diện

1. **Nhận file:** kiểm tra preview, duration, resolution, orientation, frame rate, codec và audio. Sắp xếp thủ công thứ tự source. Xác nhận consent và quyền sử dụng.
2. **Xác nhận nhóm file:** nếu có nhiều video, chỉ xác nhận khi tất cả thuộc cùng một bài/chương và đã kiểm tra thứ tự. Không ghép hai buổi học không liên quan. Video bài giảng không có audio stream phải được xử lý trước; audio rời chưa được tự đồng bộ.
3. **Chọn tỷ lệ:** Auto dựa trên tổng thời lượng từng orientation và hiển thị lý do, warning và preview. Có thể chọn rõ dọc 9:16, ngang 16:9 hoặc vuông 1:1. Nguồn khác tỷ lệ được fit/pad, không crop.
4. **Phân tích:** local Whisper tạo transcript. Model cần có sẵn; không tự tải ngầm. Timestamp phụ đề là ước lượng, chưa phải human-verified.
5. **Duyệt cắt:** nghe và xem đoạn trước/sau. Giữ lời nói, thời gian đọc slide, công thức, animation và giải thích. Khoảng lặng dài chỉ là đề xuất review. Tua nhanh không giữ âm thanh của đoạn đó.
6. **Privacy/audio/subtitle:** kiểm tra thông tin cá nhân, clipping risk, audio/video timing metadata, dấu tiếng Việt, tên riêng và thuật ngữ.
7. **Render:** xem toàn bộ video, không chỉ xem preview ngắn.
8. **Shorts:** đề xuất theo heuristic từ khóa và mạch timestamp, không phải hiểu ngữ nghĩa. Kiểm tra ngữ cảnh, công thức/lời giải, câu mở đầu/kết luận và từng clip.
9. **Đóng gói:** kiểm tra MP4, SRT, thumbnail, nội dung đăng, manifest và QA. Người được phân quyền đăng thủ công sau khi có sign-off.

## Kết quả

Package thường nằm tại `projects/<ten-project>/renders/package/`:

| File | Mục đích |
|---|---|
| `video.mp4` | Bài giảng hoàn chỉnh |
| `video.srt` | Phụ đề tiếng Việt |
| `thumbnail.jpg` | Thumbnail cần duyệt |
| `noi-dung-dang.txt` | Tiêu đề, mô tả, chapter, hashtag |
| `clips/` | Shorts dọc 9:16 nếu có tạo |

## Lưu ý quan trọng

- Giữ nguyên video nguồn; MediaLab không thay thế bản lưu trữ.
- Không commit hoặc gửi source, audio, transcript hay nội dung lớp học lên repo công khai.
- Consent/quyền sử dụng phải được xác nhận trước khi đăng.
- Lọc nhiễu chỉ cải thiện vừa phải; không thể khôi phục bản thu hỏng nặng.
- Không có benchmark thời gian/RAM/VRAM chung cho mọi máy. Ghi số đo thực tế trong pilot.
- CI xanh chỉ xác nhận các kiểm thử tự động trong môi trường CI; không thay thế việc xem video thật trên Windows và điện thoại.

Khi gặp lỗi, giữ nguyên project và source, ghi lại stage/thông báo rồi chuyển cho người phụ trách kỹ thuật. Không cần mở GitHub hoặc terminal để báo lỗi.
