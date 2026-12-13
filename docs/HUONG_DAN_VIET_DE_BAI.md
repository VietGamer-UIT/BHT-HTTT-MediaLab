# Hướng dẫn viết đề bài và lời dặn cho MediaLab

MediaLab làm video tốt hay không phụ thuộc nhiều vào thứ bạn đưa vào. Tài liệu này chỉ cách viết đề bài cho video giải bài và cách chuẩn bị kịch bản, thuật ngữ cho video biên tập.

## 1. Video biên tập từ video có sẵn

### Kịch bản

Nếu có kịch bản, slide ghi chú hoặc dàn ý, đặt tệp vào cùng thư mục với video trước khi tạo project biên tập trong MediaLab. MediaLab đọc tệp `.docx`, `.pdf`, `.txt` để hiểu nội dung và viết phụ đề đúng thuật ngữ. Không có kịch bản thì máy vẫn làm được, chỉ là phụ đề dễ sai từ chuyên ngành hơn.

Kịch bản không cần khớp từng chữ với lời nói. Dàn ý theo thứ tự bài giảng là đủ.

### Ô "Tên môn, tên riêng, thuật ngữ"

Ở bước Chọn video có ô này. Ghi các từ máy dễ nghe nhầm, cách nhau bằng dấu phẩy:

```text
Hệ điều hành, bộ nhớ ảo, Banker, FIFO, LRU, deadlock, Nguyễn Văn A
```

Nên ghi: tên môn, tên giảng viên hoặc người trình bày, tên thuật toán, từ tiếng Anh giữ nguyên trong bài, chữ viết tắt như CSDL, ĐSTT. Không cần ghi từ thông thường.

### Đặt tên tệp

Nếu bài có nhiều đoạn quay, đánh số đầu tên tệp theo thứ tự muốn nối: `01-mo-dau.mp4`, `02-khoa-chinh.mp4`. Máy sắp theo thời gian quay, nhưng số đầu tên giúp bạn kiểm tra nhanh ở bước Chọn video.

## 2. Video giải bài

Video giải bài cần PR #25. Lệnh chạy:

```powershell
python -m tools.video.bht_prompt_to_video --prompt "ĐỀ BÀI Ở ĐÂY" --input "D:\BHT\slide-chuong-1.pdf" --output "D:\BHT\video.mp4" --artifacts-dir "D:\BHT\tep-lam-viec"
```

`--prompt` là đề bài. `--input` là tài liệu đi kèm, ghi bao nhiêu tệp cũng được, mỗi tệp một lần `--input`. Muốn video ngang thì thêm `--profile landscape_16_9`.

### Một đề bài tốt có gì

1. **Môn và khóa**: "Nhập môn mạng máy tính, K20".
2. **Loại video**: giải dạng bài 3 đến 5 phút, hay tổng quan lý thuyết.
3. **Đề đầy đủ**: chép nguyên đề, đủ số liệu và đơn vị, đúng như sinh viên nhận trong đề thi.
4. **Giả thiết**: phần nào được bỏ qua, ví dụ "bỏ qua độ trễ xử lý và xếp hàng".
5. **Đáp án nếu đã có**: để máy đối chiếu. Máy tính ra kết quả khác thì người duyệt biết mà xem lại.
6. **Điều muốn nhấn mạnh**: lỗi sinh viên hay mắc, cách đổi đơn vị, mẹo nhận dạng bài.

Ví dụ:

```text
Môn Nhập môn mạng máy tính, K20. Video giải dạng bài 3 đến 5 phút.
Đề: Một gói tin có chiều dài L được truyền trên đường liên kết giữa 2 router
có tốc độ truyền R = 20 Mbps, khoảng cách giữa 2 router d = 300 km, tốc độ
lan truyền s = 3 × 10^8 m/s. Biết tổng thời gian trễ là 5 ms, hỏi gói tin có
kích thước bao nhiêu? Bỏ qua độ trễ xử lý và độ trễ xếp hàng.
Đáp án: 80 000 bit (10 kB, với 1 kB = 1 000 byte).
Nhấn mạnh: phân biệt độ trễ truyền với độ trễ lan truyền, đổi km sang m.
```

Đề viết thiếu như "giải bài độ trễ mạng" thì máy không biết số liệu nào. Người soạn sẽ phải điền lại gần hết.

### Máy viết được tới đâu

Không bật Ollama, máy chỉ tạo khung bài: mỗi phần là một đoạn trích từ đề bài hoặc tài liệu, kèm nguồn. Người soạn viết lại thành lời giảng trên trang duyệt hoặc trong tệp `lesson.json`.

Bật `--use-ollama` (máy phải cài sẵn Ollama và mô hình), máy viết lời giảng nháp và tự điền dữ kiện nếu đề thuộc một trong ba dạng dưới đây. Lời giảng nháp vẫn phải được người duyệt đọc kỹ.

| Dạng | Môn | Dữ kiện cần có trong đề |
|---|---|---|
| Độ trễ truyền và lan truyền | Nhập môn mạng máy tính | Tổng độ trễ, tốc độ truyền, khoảng cách, tốc độ lan truyền |
| Thay trang FIFO, OPT, LRU | Hệ điều hành | Chuỗi tham chiếu trang, số khung trang |
| Giải thuật Banker | Hệ điều hành | Ma trận Allocation, Max, vector Available, yêu cầu cấp phát nếu có |

Khi tệp bài học có dữ kiện của ba dạng này, chương trình tính từng bước có đơn vị và phép thử lại; khuôn video chỉ hiển thị kết quả đó. Muốn điền dữ kiện bằng tay, xem mẫu `examples/lessons/network-delay-routers.lesson.json`.

Các dạng khác (truy vấn SQL, ma trận, tích phân, đoạn mã) vẫn dựng được video, nhưng không có phép tính kiểm chứng. Người duyệt phải tự tính lại từng bước trước khi duyệt.

### Tài liệu đính kèm

- Dùng slide, giáo trình, đề cương của môn. MediaLab ghi lại tệp và số trang cho từng ý lấy từ tài liệu, để người duyệt mở đúng chỗ kiểm tra.
- Tệp PDF quét (chỉ có ảnh) cần thêm `--ocr` và máy phải cài sẵn Tesseract. Mỗi lần chỉ đọc 10 trang đầu, nên cắt riêng phần cần dùng.
- Chỉ đính kèm tài liệu Ban được phép dùng. Tài liệu gốc không bị chép vào gói đăng.

### Sau khi máy dựng bản nháp

Mở trang duyệt bài giải, đọc lời giảng như đang nói cho một bạn năm nhất nghe. Sửa câu khó hiểu, thuật ngữ sai, cách đọc số. Người duyệt học thuật duyệt riêng lời giảng và phép tính, rồi mới dựng video. Dựng xong phải xem hết video mới duyệt bản cuối.
