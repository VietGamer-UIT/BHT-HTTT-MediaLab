# Định hướng video giải thích kiến thức cho BHT MediaLab

**Mục tiêu:** tạo video lý thuyết, hướng dẫn giải bài tập và giải thích nguyên lý theo cách trình bày thống nhất của BHT. Workflow này phục vụ giai đoạn sau khi nhóm đã pilot xong quy trình hậu kỳ video source.

**Trạng thái:** đã có pipeline và adapter beta. Chưa có video bài học BHT được render, xem và ký duyệt đầy đủ trên máy mục tiêu; chưa xem là quy trình phát hành chính thức.

## 1. Các thành phần hiện có

- Pipeline `bht-explainer` với các bước nghiên cứu, đề xuất, viết lời giảng, chia cảnh, chuẩn bị asset, biên tập, render và xuất bản.
- Playbook `bht-educational-motion`.
- Lesson schema tại `schemas/artifacts/bht-lesson.schema.json`.
- Ba Remotion composition: dọc 9:16, ngang 16:9 và vuông 1:1.
- Adapter `tools/video/bht_lesson.py` nhận lesson JSON và chuyển thành dữ liệu render.
- Pipeline runner `tools/video/bht_explainer_pipeline.py` kiểm tra nguồn, dữ kiện, biểu đồ và artifact.
- Giọng đọc do thành viên cung cấp, Piper tiếng Việt local hoặc silent preview.
- Subtitle và báo cáo QA.

Hiện adapter BHT chỉ hỗ trợ Remotion. Không tự đổi sang HyperFrames, FFmpeg hoặc dịch vụ cloud khi Remotion không sẵn sàng.

## 2. Loại video BHT cần làm

| Dạng video | Nội dung | Hình thức nên thử |
|---|---|---|
| Tổng quan lý thuyết | Khái niệm và các phần có trong đề thi | Video dài, trình bày theo từng chủ đề |
| Giải dạng bài | Cách nhận diện dạng, phân tích đề và giải từng bước | Video ngắn 3–5 phút |
| Giải thích nguyên lý | Mô tả một cơ chế, thuật toán hoặc quy trình | Motion graphics, sơ đồ và ví dụ |
| Giải đề | Đọc đề, chọn hướng giải, trình bày phép tính và kết luận | Màn hình/slide kết hợp highlight từng bước |

Không cần dùng animation cho mọi cảnh. Khi giảng một công thức hoặc đoạn code, hãy làm rõ đúng phần người học cần nhìn; đừng để chuyển động làm chậm việc theo dõi.

## 3. Ngôn ngữ hình ảnh và nhận diện

### Khung hình

- 9:16, mục tiêu 1080×1920, 30 fps cho nội dung thiết kế để xem trên điện thoại.
- 16:9, mục tiêu 1920×1080 cho bài giảng dài, slide ngang, code và sơ đồ rộng.
- 1:1, mục tiêu 1080×1080 khi kênh đăng yêu cầu.

Giữ nội dung quan trọng cách mép khung và các vùng giao diện của nền tảng. Không thu nhỏ một slide ngang vào khung dọc nếu chữ không còn đọc được.

### Màu và chữ

Playbook hiện khai báo nhóm màu ivory, navy, cyan và orange. Brand profile chính thức nằm tại `assets/branding/ban-hoc-tap-httt/brand.yaml`; không tự thay bằng màu hoặc logo từ thương hiệu khác.

Font cần hỗ trợ đầy đủ dấu tiếng Việt và ký tự toán học. Bố cục nên có khoảng trống để đọc, tiêu đề rõ và số liệu không bị phụ đề che.

### Logo, intro và outro

- Dùng đúng `logo.png` và brand profile của BHT.
- Giữ logo trong vùng an toàn, không che công thức, biểu đồ hoặc phụ đề.
- Profile hiện dùng `intro.mp4` cho cả intro và outro. Repository chưa có file outro riêng.
- Nếu muốn đoạn kết khác đoạn mở đầu, BHT cần cung cấp outro chính thức; sau đó maintainer mới cập nhật profile và test render.
- Không tạo logo mới để thay asset chính thức.

## 4. Nội dung và dữ kiện

Lesson JSON cần có tiêu đề, đối tượng học, mục tiêu, lời thuyết minh, các phần của bài, dữ kiện, nguồn, biểu đồ, asset và chế độ giọng đọc.

- Mỗi dữ kiện cần ghi nguồn hoặc đánh dấu rõ là ví dụ minh họa.
- Số liệu biểu đồ phải đến từ dữ liệu đầu vào.
- Không tự tạo band điểm, kết quả thi, công thức, dẫn chứng hoặc đáp án.
- Khi nguồn không đủ, ghi phần cần Trainer/giảng viên xác minh.
- Lời giải và kết luận học thuật phải được người có chuyên môn duyệt trước khi render.
- Ảnh, video, nhạc, font và slide đều cần kiểm tra quyền sử dụng.

Pipeline kiểm tra schema và liên kết nguồn; nó không phải công cụ tự xác minh đáp án hoặc tự chấm độ đúng của bài giảng.

## 5. Giọng đọc và phụ đề

Các chế độ voice hiện có:

- Audio đã thu sẵn và được cung cấp trong lesson.
- Piper chạy local với model tiếng Việt có tên bắt đầu bằng `vi_VN-`.
- Silent preview để xem bố cục trước khi có audio.

Không tự chuyển sang giọng tiếng Anh hoặc cloud TTS. Thời lượng phụ đề được ước lượng từ script/audio; phải nghe lại để chỉnh timing. Người duyệt cần kiểm tra dấu tiếng Việt, tên môn, thuật ngữ, số liệu, công thức và cách đọc từ tiếng Anh.

## 6. Luồng triển khai

1. Nhận đề bài, tài liệu nguồn, đáp án và mục tiêu học tập.
2. Soạn lesson JSON hoặc chuyển nội dung đã được duyệt sang cấu trúc lesson.
3. Kiểm tra nguồn, dữ kiện, asset và quyền sử dụng.
4. Viết lời giảng và gửi người phụ trách học thuật duyệt.
5. Chia cảnh, chọn cách minh họa và xác định cue cho biểu đồ/sơ đồ.
6. Kiểm tra scene plan, font, logo và safe area.
7. Chạy chuẩn bị artifact; kiểm tra file lesson, scene plan, captions và render input.
8. Chỉ chạy render khi script đã được duyệt.
9. Xem toàn bộ video, nghe audio, sửa phụ đề và kiểm tra trên điện thoại.
10. Gửi người phụ trách nội dung và truyền thông ký duyệt bản cuối.

Ví dụ lệnh chuẩn bị:

```powershell
python -m tools.video.bht_explainer_pipeline .\lessons\lesson.json --output .\renders\lesson.mp4 --artifacts-dir .\projects\lesson-001 --render-runtime remotion
```

Lệnh trên kiểm tra và chuẩn bị artifact; thêm `--render` sau khi script đã được duyệt để thực hiện render.

## 7. Tiêu chí xem xét video mẫu

- Người học hiểu đúng một mục tiêu của bài sau khi xem.
- Công thức, bước giải, code và số liệu khớp nguồn.
- Mỗi cảnh đủ thời gian đọc; không chuyển cảnh quá nhanh.
- Lời thuyết minh và subtitle đồng bộ sau khi người xem kiểm tra.
- Đồ họa giúp nhìn ra mối quan hệ hoặc bước giải; không chỉ trang trí.
- Logo, intro/outro và font đúng brand BHT.
- Audio nghe rõ và phát âm đúng thuật ngữ.
- Video xem được trên điện thoại ở kích thước hiển thị thông thường.

## 8. Ngoài phạm vi hiện tại

- Tự động crawl web hoặc giáo trình để viết bài giảng.
- Academic Assistant/RAG.
- Tự chấm đáp án hoặc kết luận bài giải đúng.
- Sinh video cloud, TTS trả phí hoặc upload tự động.
- Adapter BHT cho HyperFrames và FFmpeg.
- Đồng bộ từ cấp từ cho toàn bộ phụ đề.

Cần bắt đầu bằng một bài cụ thể, có tài liệu và lời giải được duyệt. Sau khi có bản mẫu và phản hồi của người học, nhóm mới nên chốt template dùng chung cho các môn.
