# Phase 5 — Kế hoạch nghiệm thu pilot trên máy thật

**Phân loại:** Beta / pilot nội bộ có kiểm soát.  
**Đây là kế hoạch test, không phải báo cáo rằng các tình huống đã hoàn thành.**

## 1. Điều kiện pilot

- Chọn một máy Windows 10/11 và ghi phiên bản hệ điều hành, CPU, RAM, GPU/driver, dung lượng trống, FFmpeg, Python và phiên bản model.
- Giữ source gốc ở chế độ chỉ đọc.
- Chỉ dùng footage đã có consent và quyền sử dụng.
- Lưu dữ liệu trong thư mục local riêng, giới hạn người truy cập.
- Chạy từ project sạch; ghi lại thao tác thủ công, lần thử lại, lỗi và quyết định của Operator.
- Không cài model lớn hoặc CUDA nếu chưa có người phụ trách phê duyệt tài nguyên.
- Chỉ đo NVENC khi encoder probe của MediaLab xác nhận dùng được. Nếu không, ghi encoder thực tế là x264/CPU.
- Tách thời gian tải model với thời gian phiên âm; ghi cold-start và warm-start riêng.

## 2. Các tình huống bắt buộc

| Mã | Đầu vào | Nội dung cần kiểm tra |
|---|---|---|
| A | Screen recording 20–30 phút, ngang 16:9, lời giảng cùng file | Ingest dài, transcript, tỷ lệ và audio/subtitle sync |
| B | Screen recording 20–30 phút, dọc 9:16, lời giảng cùng file | Auto chọn dọc, chữ vẫn đọc được |
| C | Một bài/chương có từ hai Trainer, nhiều file có thứ tự | Sắp xếp file, xác nhận cùng bài và bàn giao liên tục |
| D | Slide tĩnh, animation, công thức, sơ đồ, code và đoạn giải thích dài | Không cắt lời giảng, thời gian đọc slide hoặc animation |
| E | Micro ở mức trung bình, có quạt/nhiễu nền | Độ rõ, clipping, âm lượng và lúc nào cần thu lại |
| F | Máy không có GPU/NVENC hoặc đã tắt GPU | Render CPU/x264 và QA output |

Với tình huống C, thêm một test âm: đưa hai buổi học không liên quan vào cùng nơi nhận file. Operator phải từ chối ghép chúng vào một project lecture.

## 3. Phiếu ghi nhận

Điền một bộ thông tin cho mỗi máy và từng tình huống.

| Hạng mục | Giá trị cần ghi |
|---|---|
| Máy | Tên máy test, Windows edition/build, CPU, RAM, GPU/driver |
| Phần mềm | Commit MediaLab, Python, FFmpeg, model Whisper, device và encoder |
| Source | Mã tình huống, số file, thời lượng, độ phân giải, FPS, codec, audio stream, dung lượng |
| Ingest | Giờ bắt đầu/kết thúc, thời gian, lỗi và file bị bỏ qua |
| Transcription | Thời gian load model, thời gian phiên âm, số phút audio, ngôn ngữ và số chunk |
| Tài nguyên | RAM hệ thống cao nhất, RAM tiến trình, VRAM, CPU/GPU và dung lượng trống |
| Workspace | Dung lượng trước/sau ingest, analyze, render và package |
| Render | Thời gian, codec/profile, độ phân giải, encoder và kết quả QA |
| Review | Số lần sửa transcript, quyết định cắt, privacy, subtitle và thao tác thủ công |
| Playback | Kết quả trên Windows và Android/iOS, sync và lỗi decode |
| Duyệt | Trainer/academic reviewer, Operator, consent, ngày và quyết định |

Chưa đo thì ghi `NOT MEASURED`. Không điền thời gian hoặc RAM/VRAM dựa trên ước lượng.

## 4. Kiểm tra chi tiết

### Khoảng lặng và quyết định biên tập

Đánh nhãn từng đề xuất được review:

- `KEEP_REQUIRED`: lời giảng, đọc slide, công thức, animation, hướng dẫn hoặc khoảng dừng có chủ đích.
- `SAFE_TO_CUT`: khoảng thừa/đứt quãng đã được người duyệt xác nhận.
- `FAST_WITHOUT_AUDIO`: chỉ dùng khi không mất lời quan trọng và người duyệt chấp nhận việc bỏ âm thanh.
- `REVIEW_UNCERTAIN`: chưa rõ, ví dụ nghi ngờ Teams bị disconnect.

Báo tỷ lệ false-positive và false-negative kèm số lượng và mẫu số. Không nêu phần trăm nếu không có denominator.

### Transcript và phụ đề tiếng Việt

- Chuẩn bị transcript tham chiếu thủ công cho đoạn 3–5 phút mỗi tình huống.
- Đưa vào transcript tên môn, thuật ngữ, tên riêng, số, nhãn công thức và từ tiếng Anh.
- Nếu nhóm dùng WER/CER, ghi riêng cách chuẩn hóa và tokenizer tiếng Việt.
- So timestamp phụ đề với thời điểm lời nói thật; ghi độ lệch trung bình và lớn nhất.
- Phân biệt ASR ước lượng với caption đã được người kiểm tra.
- Soát dấu, dấu câu, xuống dòng, tốc độ đọc và safe zone trên mobile.

### Slide, audio và clip ngắn

- Đọc công thức, sơ đồ, bảng, code và terminal ở độ phân giải gốc và trên điện thoại.
- Nghe tiếng quạt, tiếng rè, pumping, clipping, đầu/cuối câu và thay đổi âm lượng giữa Trainer.
- Kiểm tra thời điểm bắt đầu/kết thúc audio/video và nghe/xem để phát hiện lệch sync.
- Mỗi Shorts phải có câu mở đầu và kết luận đủ ngữ cảnh; xem công thức, lời giải và subtitle riêng.
- Phát toàn bộ MP4 trên Windows và ít nhất một thiết bị mobile.

## 5. Điều kiện PASS / HOLD

Một tình huống chỉ PASS khi:

1. Ingest đủ source, không ghép nhầm buổi học và không làm thay đổi file gốc.
2. Profile tỷ lệ đúng; không crop mất nội dung.
3. MP4 decode và phát hết; duration và stream phù hợp.
4. Không mất lời giảng, thời gian đọc slide, animation, công thức, code hoặc kết luận.
5. Phụ đề được người kiểm tra tiếng Việt và timing.
6. Audio đủ rõ; bản thu hỏng nặng phải thu lại.
7. Shorts (nếu có) được duyệt riêng, không tự publish.
8. Trainer và Operator ký xác nhận.

Đánh dấu HOLD nếu thiếu bằng chứng, có check thất bại hoặc người duyệt chưa chắc nội dung học thuật. Không lấy điểm trung bình để bỏ qua một lỗi nghiêm trọng.

## 6. Test synthetic và nghiệm thu thực tế

Fixture FFmpeg có thể kiểm tra tỷ lệ, padding, stream và timing cơ bản. Nó không chứng minh:

- Slide thật đọc được.
- Animation hoặc công thức được giữ đúng ý.
- Micro phòng học nghe tự nhiên.
- Transcript tiếng Việt đúng với môn cụ thể.
- Teams reconnect không làm mất nội dung.
- Driver Windows, NVENC, VRAM, font và playback điện thoại hoạt động tốt.
- Operator mới có thể tự làm việc mà không cần hỗ trợ kỹ thuật.

Chỉ sau khi hoàn thành A–F và có sign-off, nhóm mới cân nhắc mở rộng phạm vi sử dụng.
