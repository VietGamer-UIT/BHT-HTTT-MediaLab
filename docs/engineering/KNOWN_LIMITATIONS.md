# Những giới hạn hiện tại của MediaLab

**Ngày rà soát:** 11/12/2026  
**Main:** `d27a4836f636474b809e0579ef72dacdfac086f4`  
**CI:** [run 48826207197](https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab/actions/runs/48826207197) — thành công, 3.190 pass, 17 skip, 14 subtests pass.

## 1. Trạng thái phát hành

- Phase 2, 3A, 3B, 4A, 4B và Phase 5 đã có trên main.
- Phase 5A–5E được tích hợp qua PR #13–#17; tài liệu bàn giao qua PR #20.
- CI xanh chưa thay thế việc chạy pilot trên Windows, dùng footage thật và người vận hành sign-off.
- PR #6 đóng nhưng không merge; sidecar-audio/resource-profile của branch đó chưa thuộc phạm vi main.

## 2. Hệ điều hành và tài nguyên

- Chưa có kiểm thử end-to-end đầy đủ trên các máy Windows 10/11 của BHT.
- CI chạy trên Ubuntu nên không chứng minh CUDA, NVENC, font Windows, Piper local hoặc khả năng đọc trên điện thoại.
- NVENC chỉ dùng khi probe encoder thực tế thành công. Nếu không, renderer có thể dùng x264 CPU; chưa có benchmark cho từng máy.
- Phân tích lecture có thể dùng Whisper large-v3-turbo mặc định, khá nặng. Model không được tải ngầm.
- Model nhỏ hơn có thể giảm tài nguyên nhưng làm sai thuật ngữ chuyên ngành tiếng Việt. Cần thử trên máy đích.

## 3. Ingest và đồng bộ nguồn

- PDF hỗ trợ trích xuất lớp văn bản. PDF scan cần nhập lại text hoặc một quy trình OCR riêng đã được duyệt.
- Video có nhiều source được nối theo thứ tự Operator chọn; không đồng bộ đa camera.
- MediaLab chặn hoặc cảnh báo video không có audio stream theo workflow lecture; chưa tự đồng bộ audio rời với hình.
- Workspace và manifest lưu local. Cơ chế resume chưa bao phủ mọi bước sau khi chương trình bị ngắt; render lỗi có thể phải chạy lại từ artifact hợp lệ.
- Source gốc không bị sửa.

## 4. Biên tập và giữ nội dung học thuật

- Talking-head, lecture và Clip Factory vẫn ở Beta; hybrid event ở mức prototype/beta.
- Đề xuất cắt khoảng lặng dựa trên heuristic. Điểm confidence không phải xác suất đã hiệu chỉnh.
- Với slide, khoảng lặng đọc slide và animation được giữ mặc định. Đoạn tĩnh dài đưa ra để người dùng review.
- Fixture giả không chứng minh người học đọc được công thức, chart, code hoặc chữ nhỏ của slide thật.
- Khi tăng tốc một đoạn, renderer giữ hình nhưng không giữ audio của đoạn đó.
- Che thông tin cá nhân chỉ là hỗ trợ; cần xem hết video để phát hiện tên, chat, khuôn mặt, mã số sinh viên và notification.

## 5. Audio và phụ đề

- Lọc ồn, compression và normalization chỉ cải thiện nhiễu vừa phải; không sửa được audio mất tiếng, clipping nặng hoặc thu quá xa.
- QA kiểm tra peak PCM và metadata stream là dấu hiệu cảnh báo, không phải đo chất lượng nghe hoặc đồng bộ miệng.
- Glossary chỉ xử lý alias đã khai báo.
- Timestamp ASR là mốc ước lượng, chưa forced-align và chưa được người xác minh tự động.
- Tên người, môn học, dấu tiếng Việt, số, công thức và thuật ngữ tiếng Anh phải được sửa thủ công.

## 6. Clip ngắn

- Clip Factory dựa trên từ khóa và tính liên tục timeline, không hiểu ngữ nghĩa đầy đủ.
- Khi transcript thiếu confidence, hệ thống không tự đề xuất clip; Operator chọn mốc bằng tay.
- 9:16 dùng fit/pad, không crop source. Vẫn cần xem trên điện thoại để kiểm tra chữ và phụ đề.
- QA clip không thể tự kết luận một lời giải có đủ đề, các bước và kết luận hay chưa.

## 7. BHT Explainer

- Đầu vào là lesson JSON có cấu trúc; chưa phải công cụ tự đọc tài liệu rồi viết bài giảng.
- Adapter BHT hiện chỉ hỗ trợ Remotion.
- Bar/line chart hiện từ chối giá trị âm; trục X line chart dùng vị trí số; table/flow có thể chuyển thành text-card fallback.
- Voice hỗ trợ audio cung cấp sẵn, Piper tiếng Việt local hoặc silent preview.
- Caption timing ước lượng từ script/audio; chưa có forced alignment.
- QA máy không thay thế duyệt học thuật.

## 8. Chức năng chưa có

- Academic Assistant/RAG.
- Tự OCR tài liệu scan.
- Forced alignment.
- Đồng bộ nhiều camera hoặc audio rời.
- Cloud rendering mặc định.
- Tự đăng YouTube/Facebook/TikTok hoặc website BHT.
- Website bài tập TOEIC, QR điểm danh, đăng ký thi thử và quản lý danh mục sách.

## 9. Điều kiện trước production

Chạy pilot A–F trên máy Windows thật, ghi thông số, xem toàn bộ output trên Windows và ít nhất một điện thoại, có Trainer/academic reviewer và Operator ký duyệt. Không tự điền số benchmark ước lượng.
