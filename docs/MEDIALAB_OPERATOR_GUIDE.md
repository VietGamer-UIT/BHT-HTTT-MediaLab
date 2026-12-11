# MediaLab — Hướng dẫn Operator Ban Truyền thông

**Dành cho:** Operator nhận source từ Ban Học tập và thực hiện hậu kỳ bằng giao diện local.  
**Không yêu cầu:** Git, Python, terminal, GitHub account hoặc tự viết lệnh.

> Tài liệu này mô tả Phase 5 candidate. Trước khi các PR Phase 5 được duyệt/merge và có sign-off pilot, chỉ dùng bản candidate trong môi trường kiểm thử được kiểm soát.

## 1. Chuẩn bị máy lần đầu

1. Tải gói MediaLab nội bộ đã được Ban kỹ thuật phê duyệt và giải nén vào thư mục cố định.
2. Đảm bảo ổ đĩa còn tối thiểu 6 GB trống và có Internet khi cài lần đầu.
3. Mở thư mục MediaLab, chạy `setup.cmd` bằng cách nhấp đúp và chờ thông báo **Xong**. Script cài Python riêng cho dự án, thư viện cần thiết và FFmpeg nếu máy chưa có.
4. `setup.cmd` **không tự tải Whisper model lớn hoặc cài CUDA**. Khi model chưa có, Operator liên hệ người phụ trách kỹ thuật để chọn model/device và chủ động cài qua quy trình được phê duyệt. Không tự cài model lớn trên máy yếu.
5. Sau khi cài xong, thành viên thông thường không cần mở terminal hoặc GitHub.

## 2. Nhận folder từ Trainer

- Sao chép folder bàn giao vào ổ làm việc của Ban Truyền thông; giữ nguyên source folder và tạo bản sao lưu theo quy định nội bộ.
- Xác nhận folder chỉ chứa một bài/chương hoặc một nhóm phần đã được Trainer xác nhận thuộc cùng bài học.
- Kiểm tra file nguồn, PowerPoint/PDF, thứ tự phần, glossary và người chịu trách nhiệm.
- Xác nhận consent của người xuất hiện/được ghi âm và quyền sử dụng slide, ảnh, âm thanh, nhạc, code hoặc tài liệu bên thứ ba.
- Không đưa video, audio, transcript hay thông tin cá nhân lên repository công khai.

## 3. Mở project

1. Kéo folder source và thả vào `edit.cmd`; hoặc nhấp đúp `edit.cmd`, kéo folder vào cửa sổ hiện ra và nhấn Enter.
2. Trang review mở trên chính máy Operator tại địa chỉ loopback `127.0.0.1`. Giữ cửa sổ MediaLab đang chạy trong suốt quá trình.
3. Nếu chương trình bị đóng, mở lại bằng cách đưa đúng folder đó vào `edit.cmd` để tiếp tục project local.
4. Nếu setup chưa hoàn tất, chạy lại `setup.cmd`. Nếu lỗi media/model, ghi lại thông báo và chuyển cho người phụ trách kỹ thuật; không tự sửa project JSON.

## 4. Ingest — kiểm tra nguồn trước khi ghép

Ở bước Nhận file:

- Kiểm tra tên file, thumbnail/preview, thời lượng, độ phân giải, orientation, frame rate và codec hình/tiếng.
- Sắp xếp thứ tự file bằng các nút lên/xuống; không dựa hoàn toàn vào timestamp của filesystem.
- Bỏ chọn bản export, clip cũ hoặc file không thuộc bài học. File bị nhận diện heuristic có thể vẫn là source đúng, vì vậy kiểm tra thumbnail trước khi bỏ.
- Nếu có nhiều video, chỉ xác nhận nhóm nguồn sau khi Trainer/đầu mối xác nhận chúng thuộc cùng bài/chương và thứ tự đã được kiểm tra. Không ghép các buổi học khác nhau.
- Với workflow bài giảng, video không có audio stream cần được loại hoặc ghi lại có micro. MediaLab không tự đồng bộ audio rời.
- Chọn loại nội dung phù hợp (lecture/slides, talking-head, Clip Factory hoặc hybrid event), logo/branding và tỷ lệ đầu ra.

### Chọn tỷ lệ đầu ra

- **Auto:** chọn tỷ lệ theo tổng thời lượng portrait, landscape và square. UI hiển thị tỷ lệ đầu ra dự kiến, lý do chọn, preview và cảnh báo mixed source.
- **Dọc 9:16:** dành cho nội dung thiết kế dọc/Shorts.
- **Ngang 16:9:** dành cho bài giảng màn hình/slide ngang.
- **Vuông 1:1:** chỉ dùng khi kênh xuất bản cần định dạng vuông.

Nguồn khác tỷ lệ được fit và padding, không crop để ép vừa canvas. Xem preview để chắc chắn chữ, công thức, sơ đồ và biểu đồ vẫn đọc được.

## 5. Phân tích và transcript

- Giai đoạn phân tích dùng local faster-whisper theo model đã cấu hình. Mặc định code hiện tại chọn `large-v3-turbo`; model phải được cài sẵn và không tự tải ngầm.
- Kết quả ASR có thể sai dấu tiếng Việt, tên riêng, số, công thức và thuật ngữ chuyên ngành. Glossary chỉ chuẩn hóa các alias đã khai báo; không tự suy diễn nội dung không chắc chắn.
- Timestamp của phụ đề dựa trên word timestamps của ASR, được đánh dấu **ước lượng**, không tự nhận đã xác minh bởi con người.
- Không dùng bản transcript confidence thấp để tự động tạo Shorts. Khi UI cảnh báo, hãy tự chọn khoảng thời gian từ player và yêu cầu người có chuyên môn nghe lại.
- Thời gian ingest, transcription, render, RAM/VRAM và dung lượng workspace phải được ghi trong pilot; không lấy số benchmark từ máy khác thay cho máy đang dùng.

## 6. Duyệt edit decisions

- Nghe/xem từng đề xuất cùng ngữ cảnh trước và sau nó.
- Giữ nguyên lời nói, nội dung công thức, ví dụ, code, bảng biểu và phần giải thích học thuật.
- Với slide tĩnh, giữ khoảng lặng cần thiết để người học đọc. Với animation, không cắt các bước xuất hiện nội dung.
- Khoảng lặng dài là đề xuất review, không tự kết luận là phần thừa hoặc mất kết nối.
- Chỉ cắt khi nội dung thực sự không cần; Operator có thể giữ, cắt hoặc tua nhanh theo lựa chọn UI.
- Tua nhanh giữ hình nhưng **không giữ âm thanh của đoạn được tua nhanh** theo hành vi renderer hiện tại. Nếu tiếng nói quan trọng xuất hiện ở đoạn đó, không tua nhanh.
- Nếu nghi Teams mất kết nối, giữ source và đánh dấu để đầu mối học thuật xác nhận.

## 7. Privacy, audio và phụ đề

- Bật che riêng tư chỉ khi cần; kiểm tra lại toàn bộ video vì mask có thể bỏ sót khuôn mặt nhỏ, tên, chat hoặc thông tin trên màn hình.
- Xem báo cáo QA âm thanh: loudness normalization, sample peak/clipping risk, chênh lệch thời lượng/mốc bắt đầu stream hình và tiếng. Các kiểm tra metadata không thay thế việc nghe để đánh giá sync cảm nhận.
- Lọc nhiễu/chuẩn hóa không thể phục hồi bản thu hỏng nghiêm trọng. Nếu giọng bị méo, quá nhỏ, rè nặng hoặc mất chữ, yêu cầu Trainer thu lại.
- Mở file SRT, soát dấu tiếng Việt, tên riêng, thuật ngữ, con số và thời điểm hiển thị. Chỉ đánh dấu đã xác minh sau khi người duyệt thực sự xem/nghe và sửa nội dung.
- So sánh các nguồn âm lượng khác nhau và nghe đoạn chuyển giữa các Trainer. Giọng cần tự nhiên, không bị pumping hoặc cắt mất âm đầu/cuối.

## 8. Render full lecture và QA

- Chỉ render sau khi ingest, consent, thứ tự source và các quyết định edit đã được duyệt.
- Xem toàn bộ MP4 từ đầu đến cuối; kiểm tra intro/outro, logo, tỷ lệ, slide readability, audio, subtitles, black frames, duration và thông báo QA.
- Kiểm tra MP4 bằng trình phát Windows và ít nhất một thiết bị di động.
- Nếu một check thất bại, mở lại project, sửa nguồn/đoạn tương ứng và render/QA lại. Không xóa source để làm cho project nhẹ hơn.

## 9. Shorts / Clip Factory

- Đề xuất clip từ khóa và tính liên tục transcript là heuristic, không phải hiểu ngữ nghĩa hoàn chỉnh.
- Mỗi clip phải có ý nghĩa độc lập; xem cả câu mở đầu, ví dụ, công thức/lời giải và câu kết. Sửa tiêu đề, điểm đầu/cuối hoặc thêm clip thủ công.
- QA riêng từng clip gồm file size, duration, 1080×1920, A/V stream-duration delta, subtitle source, full decode, black intervals và ranh giới câu khi transcript có dữ liệu phù hợp.
- Bố cục 9:16 fit/pad source trong media window, không crop. Vẫn cần kiểm tra thực tế rằng chữ slide và công thức đủ lớn trên smartphone.
- Không đăng clip nếu còn cắt giữa câu, thiếu ngữ cảnh hoặc chưa được giảng viên/Trainer kiểm tra nội dung.

## 10. Đóng gói và bàn giao

1. Chọn thumbnail và kiểm tra nội dung đăng: tiêu đề, mô tả, chapter, hashtag.
2. Mở thư mục package trong project, kiểm tra tối thiểu `video.mp4`, `video.srt`, `thumbnail.jpg`, `noi-dung-dang.txt`, manifest/QA và thư mục clips nếu có.
3. Lưu output vào nơi lưu trữ được Ban phê duyệt; bàn giao link nội bộ hoặc bản sao output cho đầu mối Ban Học tập.
4. Ghi lại ai đã duyệt nội dung, phụ đề, quyền sử dụng, privacy và bản render cuối.
5. MediaLab **không tự đăng** lên nền tảng. Việc đăng do người được phân quyền thực hiện sau khi đủ sign-off.

## Khi có lỗi

Giữ nguyên folder nguồn và project. Chụp/ghi lại thông báo lỗi, tên stage và tên file liên quan; không gửi transcript/footage riêng tư lên GitHub Issues. Chuyển log đã lọc thông tin cá nhân cho người phụ trách kỹ thuật. Không xóa workspace đang cần tiếp tục xử lý.
