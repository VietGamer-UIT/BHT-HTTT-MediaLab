# Định hướng tạo video giải thích kiến thức cho BHT MediaLab

**Mục tiêu:** tạo video lý thuyết, hướng dẫn giải bài tập và giải thích nguyên lý theo cách trình bày thống nhất của BHT. Đây là hướng phát triển sau khi nhóm đã thử nghiệm quy trình hậu kỳ video có sẵn.

**Tình trạng:** đã có quy trình và bộ kết nối kết xuất ở mức thử nghiệm. Chưa có video bài học thật của BHT được kết xuất, xem và duyệt đầy đủ trên máy mục tiêu; chưa thể coi là quy trình phát hành chính thức.

## 1. Các thành phần hiện có

- Quy trình `bht-explainer` gồm các bước nghiên cứu, đề xuất, viết lời giảng, chia cảnh, chuẩn bị tài nguyên, biên tập, kết xuất và đóng gói.
- Bộ quy tắc hình ảnh `bht-educational-motion`.
- Khuôn dạng đầu vào tại `schemas/artifacts/bht-lesson.schema.json`.
- Ba khuôn hình Remotion cho video dọc 9:16, ngang 16:9 và vuông 1:1.
- Chương trình `tools/video/bht_lesson.py` nhận tệp bài học JSON và chuyển thành dữ liệu kết xuất.
- Chương trình `tools/video/bht_explainer_pipeline.py` kiểm tra nguồn, dữ kiện, biểu đồ và tệp kết quả.
- Giọng đọc do thành viên cung cấp, Piper tiếng Việt cài trên máy hoặc bản xem trước không lời.
- Phụ đề và báo cáo kiểm tra chất lượng.

Bộ kết nối BHT hiện chỉ hỗ trợ Remotion. Không tự chuyển sang HyperFrames, FFmpeg hoặc dịch vụ trên mạng khi Remotion chưa sẵn sàng.

## 2. Các dạng video BHT cần làm

| Dạng video | Nội dung | Cách trình bày nên thử |
|---|---|---|
| Tổng quan lý thuyết | Khái niệm và các phần có trong đề thi | Video dài, trình bày theo từng chủ đề |
| Giải dạng bài | Cách nhận diện dạng, phân tích đề và giải từng bước | Video ngắn 3–5 phút |
| Giải thích nguyên lý | Mô tả một cơ chế, thuật toán hoặc quy trình | Hình động, sơ đồ và ví dụ |
| Giải đề | Đọc đề, chọn hướng giải, trình bày phép tính và kết luận | Màn hình hoặc trang chiếu kết hợp làm nổi bật từng bước |

Không cần dùng hình động cho mọi cảnh. Khi giảng một công thức hoặc đoạn mã, hãy làm rõ phần người học cần nhìn; đừng để chuyển động làm chậm việc theo dõi.

## 3. Đích đến: nhập một đề bài, nhận một video hoàn chỉnh

Mục tiêu dài hạn là để người dùng nhập một đề bài bằng ngôn ngữ tự nhiên. MediaLab sẽ tạo lời giảng, hình minh họa, sơ đồ, lời đọc tiếng Việt, phụ đề và video hoàn chỉnh mang nhận diện BHT HTTT.

Ví dụ đề bài dùng để kiểm tra:

> Một gói tin có chiều dài L được truyền trên đường liên kết giữa 2 router có tốc độ truyền R = 20 Mbps, khoảng cách giữa 2 Router d = 300 km và tốc độ lan truyền là s = 3 × 10^8 m/s. Biết tổng thời gian trễ là 5 ms, hỏi gói tin có kích thước là bao nhiêu? Giả sử bỏ qua độ trễ xử lý và độ trễ xếp hàng.

Kết quả dùng để đối chiếu lời giải:

- Độ trễ lan truyền: 300.000 / (3 × 10^8) = 0,001 giây = 1 ms.
- Độ trễ truyền: 5 ms − 1 ms = 4 ms.
- Kích thước gói tin: 20.000.000 × 0,004 = 80.000 bit = 10.000 byte, tức 10 kB theo hệ thập phân.

Video cần giải thích ý nghĩa các đại lượng, phân biệt hai loại độ trễ, trình bày công thức, thay số có đơn vị, nêu đáp án và kiểm tra lại kết quả. Không chỉ đọc lại đề rồi hiện đáp số.

Để đạt được mục tiêu này, quy trình cần có các bước:

1. Hiểu đề bài và xác định kiến thức cần giải thích.
2. Lập lời giảng theo từng bước; kiểm tra phép tính và đơn vị.
3. Chọn sơ đồ, biểu đồ hoặc hình động phù hợp với nội dung.
4. Chia cảnh và xác định lời đọc, phụ đề, thời lượng.
5. Áp dụng logo, màu sắc, kiểu chữ và đoạn mở đầu/kết thúc của BHT.
6. Kết xuất video và kiểm tra hình, tiếng, phụ đề.
7. Đưa bản xem trước cho người duyệt học thuật và người phụ trách truyền thông.

Đây là mục tiêu cần xây dựng và thử nghiệm, chưa phải chức năng hiện có. Bản hiện tại vẫn cần tệp bài học JSON có cấu trúc và người duyệt nội dung.

## 4. Ngôn ngữ hình ảnh và nhận diện

### Khung hình

- 9:16, mục tiêu 1080×1920, 30 hình/giây cho nội dung xem trên điện thoại.
- 16:9, mục tiêu 1920×1080 cho bài giảng dài, trang chiếu ngang, mã nguồn và sơ đồ rộng.
- 1:1, mục tiêu 1080×1080 khi kênh đăng yêu cầu.

Giữ nội dung quan trọng cách mép khung và vùng giao diện của nền tảng. Không thu nhỏ một trang chiếu ngang vào khung dọc nếu chữ không còn đọc được.

### Màu và chữ

Bộ quy tắc hình ảnh hiện khai báo nhóm màu ngà, xanh đậm, xanh sáng và cam. Cấu hình nhận diện chính thức nằm tại `assets/branding/ban-hoc-tap-httt/brand.yaml`; không tự thay bằng màu hoặc logo từ thương hiệu khác.

Kiểu chữ cần hiển thị đầy đủ dấu tiếng Việt và ký tự toán học. Bố cục nên có khoảng trống để đọc, tiêu đề rõ và số liệu không bị phụ đề che.

BHT đã có mẫu trang chiếu. Khi dựng video, dùng mẫu đã được cung cấp; không tự tạo thêm bộ mẫu khác nếu không có yêu cầu.

### Logo, đoạn mở đầu và đoạn kết

- Dùng đúng `logo.png` và cấu hình nhận diện của BHT.
- Giữ logo trong vùng an toàn, không che công thức, biểu đồ hoặc phụ đề.
- Cấu hình hiện tại dùng `intro.mp4` cho cả đoạn mở đầu và đoạn kết.
- Nếu muốn đoạn kết khác đoạn mở đầu, BHT cần cung cấp tệp đã được duyệt; sau đó người phụ trách kỹ thuật mới cập nhật cấu hình và kiểm tra kết xuất.
- Không tự tạo logo mới để thay tài nguyên chính thức.

## 5. Nội dung và dữ kiện

Tệp bài học cần có tiêu đề, đối tượng học, mục tiêu, lời giảng, các phần của bài, dữ kiện, nguồn, biểu đồ, tài nguyên và lựa chọn giọng đọc.

- Mỗi dữ kiện cần ghi nguồn hoặc đánh dấu rõ là ví dụ minh họa.
- Số liệu biểu đồ phải lấy từ dữ liệu đầu vào.
- Không tự tạo số liệu, công thức, dẫn chứng hoặc đáp án.
- Khi nguồn không đủ, ghi phần cần người giảng hoặc giảng viên xác minh.
- Lời giải và kết luận học thuật phải được người có chuyên môn duyệt trước khi kết xuất.
- Ảnh, video, nhạc, kiểu chữ và trang chiếu đều cần kiểm tra quyền sử dụng.

Chương trình kiểm tra cấu trúc và liên kết nguồn; nó không phải công cụ tự xác minh đáp án hoặc tự chấm độ đúng của bài giảng.

## 6. Giọng đọc và phụ đề

Các chế độ giọng đọc hiện có:

- Âm thanh đã thu sẵn và được cung cấp trong tệp bài học.
- Piper chạy trên máy với mô hình tiếng Việt.
- Bản xem trước không lời để kiểm tra bố cục.

Không tự chuyển sang giọng tiếng Anh hoặc dịch vụ đọc chữ trên mạng. Thời lượng phụ đề được ước lượng từ lời giảng hoặc âm thanh; phải nghe lại để chỉnh mốc thời gian. Người duyệt cần kiểm tra dấu tiếng Việt, tên môn, thuật ngữ, số liệu, công thức và cách đọc từ tiếng Anh.

## 7. Các bước thực hiện

1. Nhận đề bài, tài liệu nguồn, đáp án và mục tiêu học tập.
2. Soạn tệp bài học JSON hoặc chuyển nội dung đã được duyệt sang cấu trúc này.
3. Kiểm tra nguồn, dữ kiện, tài nguyên và quyền sử dụng.
4. Viết lời giảng và gửi người phụ trách học thuật duyệt.
5. Chia cảnh, chọn cách minh họa và xác định thời điểm xuất hiện của biểu đồ/sơ đồ.
6. Kiểm tra kế hoạch cảnh, kiểu chữ, logo và vùng an toàn.
7. Chạy bước chuẩn bị; kiểm tra tệp bài học, kế hoạch cảnh, phụ đề và dữ liệu kết xuất.
8. Chỉ kết xuất khi lời giảng đã được duyệt.
9. Xem toàn bộ video, nghe âm thanh, sửa phụ đề và kiểm tra trên điện thoại.
10. Gửi người phụ trách nội dung và truyền thông xác nhận bản cuối.

Ví dụ lệnh chuẩn bị:

```powershell
python -m tools.video.bht_explainer_pipeline .\lessons\lesson.json --output .\renders\lesson.mp4 --artifacts-dir .\projects\lesson-001 --render-runtime remotion
```

Lệnh trên kiểm tra và chuẩn bị các tệp; chưa kết xuất video. Chỉ thêm `--render` sau khi lời giảng đã được duyệt và người vận hành đã kiểm tra các tệp chuẩn bị.

## 8. Tiêu chí xem xét video mẫu

- Người học hiểu đúng một mục tiêu của bài sau khi xem.
- Công thức, các bước giải, mã nguồn và số liệu khớp với tài liệu.
- Mỗi cảnh đủ thời gian đọc; không chuyển cảnh quá nhanh.
- Lời đọc và phụ đề khớp nhau sau khi người xem kiểm tra.
- Đồ họa giúp thấy được mối quan hệ hoặc bước giải, không chỉ để trang trí.
- Logo, đoạn mở đầu/kết thúc và kiểu chữ đúng nhận diện BHT.
- Âm thanh rõ và đọc đúng thuật ngữ.
- Video xem được trên điện thoại ở kích thước thông thường.

## 9. Phần chưa thực hiện

- Tự tìm kiếm trên mạng hoặc đọc giáo trình để viết bài giảng.
- Trợ lý học tập dùng RAG.
- Tự chấm đáp án hoặc kết luận bài giải đúng.
- Kết xuất trên dịch vụ đám mây, dùng giọng đọc trả phí hoặc tự tải video lên mạng.
- Bộ kết nối BHT cho HyperFrames và FFmpeg.
- Đồng bộ phụ đề chính xác đến từng từ.

Nên bắt đầu bằng một bài cụ thể có tài liệu và lời giải được duyệt. Sau khi có video mẫu và phản hồi của người học, nhóm mới nên chốt cách trình bày dùng chung cho các môn.
