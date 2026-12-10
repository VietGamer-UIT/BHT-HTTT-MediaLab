# Hướng dẫn cho agent: pipeline lecture-edit

## Khi nào dùng

Người dùng có một bản ghi dài (buổi học do sinh viên trình bày, buổi training, họp Teams/Zoom) hoặc thư mục footage và ảnh, có thể kèm tài liệu kịch bản TXT, Markdown, PDF có text layer, DOCX, PPTX, ODT hoặc định dạng được hỗ trợ, và muốn một video hoàn chỉnh để đăng. Nếu chỉ cần clip theo chủ đề thì dùng `clip-factory`; video một người nói ngắn thì dùng `talking-head`.

`python -m lecture` làm toàn bộ việc dựng. Không tự viết script cắt, che hay render cho pipeline này. Việc của bạn là sửa đề xuất của máy cho tốt hơn, trong lúc một bước đang chờ và trước khi người dùng duyệt.

## Lệnh

Dùng Python trong `.venv`, đặt `PYTHONUTF8=1` trên Windows.

| Lệnh | Tác dụng |
|---|---|
| `python -m lecture doctor` | Kiểm tra máy. Chạy trước video đầu tiên |
| `python -m lecture run FILE_HOẶC_THƯ_MỤC [--name SLUG]` | Chạy tới bước chờ duyệt kế tiếp rồi dừng. Chạy lại được, tự làm tiếp |
| `python -m lecture edit FILE_HOẶC_THƯ_MỤC` | Như trên, kèm trang duyệt trong trình duyệt |
| `python -m lecture approve SLUG BƯỚC` | Ghi nhận người dùng đã duyệt |
| `python -m lecture reopen SLUG BƯỚC` | Quay lại bước đó; các bước sau phải duyệt lại |

Phiên âm và render video dài mất nhiều thời gian, nên chạy nền. Không chạy `run` khi trang duyệt của cùng project đang mở.

Chỉ `approve` sau khi người dùng đã duyệt bước đó trong chat. Chỉ đặt `consent` thành true khi người dùng xác nhận người trình bày và những người có thể nhận diện đã đồng ý cho đăng.

## Các bước

File nằm trong `projects/<slug>/artifacts/`. Chỉ sửa khi bước tương ứng đang chờ, rồi báo cho người dùng đã sửa gì. Thời gian trong bản ghi tính bằng giây của bản gốc; thời gian trong `clips.json` và `publish.json` tính theo `renders/final.mp4`.

| Bước | File | Việc của bạn |
|---|---|---|
| ingest | `options.json`, `source.json`, `script.json` | Kiểm tra nguồn media, tài liệu kịch bản local, file nghi là bản export, tỷ lệ đầu ra và sự đồng ý đăng |
| cuts | `cuts.json` | Xem bên dưới |
| privacy | `masks.json` | Chỉ khi bật `hide`. Giữ người trình bày, che những người khác |
| render | `report.json` | Đọc `checks`. Mục nào không đạt thì xem đúng thời điểm đó và báo lại |
| clips | `clips.json` | 3 đến 5 đoạn trọn ý, dài 30 đến 90 giây, tiêu đề đúng nội dung |
| package | `publish.json` | Tiêu đề, mô tả, chapter, hashtag |

### ingest

Hỏi người dùng rồi ghi vào `options.json`:

- `type`: `board` (quay bảng), `paper` (viết tay trên giấy), `slides` (ghi màn hình), `other`.
- `pace`: `full` không cắt đoạn có lời nói, `tight` cắt cả câu chờ và câu thử mic.
- `logo`: vị trí logo, ví dụ `top-right`; để chuỗi rỗng nếu không chèn. Loại `slides` mặc định không chèn.
- `cards`: intro và outro, mặc định bật cho mọi loại video.
- `hide`: che người tham gia, chỉ bật khi được yêu cầu.
- `terms`: thuật ngữ và tên riêng, để phụ đề viết đúng.

Với thư mục, đọc `script.json` nếu có để nắm bối cảnh; đây là tài liệu tham chiếu, glossary chỉ sửa các alias đã khai báo chính xác, không dùng để tự bịa lời thoại. PDF scan chỉ có ảnh không được OCR; tài liệu Office cũ cần chuyển đổi trước. Đối chiếu `order` với `items` trong `source.json`. Xem thumbnail, file có `include_by_default: false` và lý do phân loại. File nghi là bản export/clip hoặc bản ghép dài chỉ được bật lại sau khi xác nhận đó thật sự là footage nguồn. Tỷ lệ mặc định dựa trên orientation/duration của footage; người dùng có thể chọn 9:16, 16:9 hoặc 1:1. Khi `basis` là ngày file thì thứ tự dễ sai, hãy xem khung hình. Lần quay hỏng thì đặt `enabled: false`.

### cuts

Người dùng muốn giữ gần như toàn bộ buổi học. Chỉ cắt khoảng lặng, lúc chờ và sự cố kỹ thuật. Đoạn im lặng nhưng đang viết có `action: "fast"`, tức là tua nhanh 8 lần. Giữ từ đệm, chuyện bên lề, câu hỏi và phần giảng lại.

Đọc `transcript.json` quanh từng đề xuất. Tắt đoạn cắt nào chạm vào nội dung giảng, ví dụ người trình bày hỏi "các em thấy slide chưa" rồi giải thích luôn slide đó. Thêm đoạn chờ hoặc sự cố mà máy bỏ sót, ghi đủ `kind`, `reason` và `text` trích lời. Cắt ở ranh giới từ. Không chắc thì giữ lại.

Phụ đề lấy từ cùng danh sách từ này. Glossary chỉ chuẩn hóa cụm alias chính xác, giữ timestamp; các từ không chắc chắn phải được người duyệt sửa trong trường `w` của `transcript.json`.

### privacy

Bỏ qua nếu `hide` tắt. Trích khung hình trải đều cả bản ghi, vì bố cục đổi khi có người chia sẻ màn hình. Tìm nhãn tên, danh sách người tham gia, khung chat và chữ viết tắt thay ảnh, những thứ máy không nhận ra. Thêm khung với `x y w h` tính theo tỉ lệ khung hình. Che nhầm người trình bày thì sửa được; để lộ sinh viên mới là lỗi nặng.

### clips và package

Đọc toàn bộ lời giảng, đừng chỉ dựa vào từ khóa máy chọn. Clip mở bằng câu hỏi hoặc luận điểm và dừng khi hết ý. Chapter theo chủ đề thật, chapter đầu ở giây 0. Viết bằng ngôn ngữ của bản ghi, chỉ dùng điều đã được nói, không bịa tên, chức danh hay con số.

## Khi xong

`renders/package/` có `video.mp4`, `video.srt`, `thumbnail.jpg` được chọn từ frame tốt, `noi-dung-dang.txt`, `media-manifest.json` và `clips/` nếu có chọn clip. Người dùng tự đăng, không đăng thay. Nói rõ điều chưa kiểm tra, nhất là phụ đề do máy nghe nên có thể sai.
