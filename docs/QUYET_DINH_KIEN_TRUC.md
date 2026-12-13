# Nhật ký quyết định kiến trúc MediaLab

Mỗi mục ghi: đã quyết gì, vì sao, căn cứ là gì, và điều gì chưa kiểm chứng. Mục mới thêm ở cuối.

Trạng thái kiểm thử dùng năm nhãn: ĐẠT, LỖI, BỊ CHẶN, CHƯA CHẠY, ĐÃ LÀM NHƯNG CHƯA KIỂM CHỨNG.

## Q1 (13/12/2026) Giữ repo hiện tại, không viết lại lịch sử

- **Quyết định:** làm tiếp trên `VietGamer-UIT/BHT-HTTT-MediaLab`. Không xóa repo, không tạo repo mới, không force push.
- **Lý do:** `main` vừa được gộp gọn bằng squash ở PR #24, #25, #26. Repo khoảng 2.400 tệp, 95 MB, CI chạy được cả Ubuntu lẫn Windows. Viết lại lịch sử là thao tác không đảo ngược được mà không đem lại gì cho người dùng.
- **Còn lại:** nhánh `feat/medialab-production-workflows` vẫn còn trên GitHub. Chỉ xóa khi Việt đồng ý.

## Q2 Một ứng dụng chung, backend tự điều phối việc

- **Quyết định:** thêm gói `medialab/` gồm một ứng dụng FastAPI chạy ở `127.0.0.1:8760`. Ứng dụng giữ danh sách project và việc trong SQLite (`~/MediaLab/medialab.db`), chạy từng việc một bằng tiến trình con của các lệnh đã có (`python -m lecture run`, `python -m tools.video.bht_prompt_to_video`), ghi log riêng cho từng việc, cho hủy và chạy lại. Trang duyệt cũ của từng quy trình được mở từ ứng dụng này.
- **Lý do:** OpenMontage điều phối bằng AI agent trong phiên lập trình; người dùng BHT cần một chương trình tự chạy mà không cần phiên Claude nào mở. Hai quy trình đã có máy trạng thái riêng ghi xuống đĩa (`lecture/stages.py`, các tệp duyệt của `bht_review_server`), nên lớp chung chỉ cần quản lý project, hàng đợi và tiến trình, không ép hai quy trình thành một pipeline.
- **Chạy từng việc một:** máy 16 GB RAM, 8 GB VRAM không nên giữ hai mô hình nặng cùng lúc (Whisper và Remotion, hay Whisper và Ollama).
- **Khôi phục:** đóng ứng dụng giữa chừng thì việc đang chạy được đánh dấu "Bị ngắt". Bấm "Chạy tiếp" sẽ gọi lại lệnh cũ; lệnh đọc trạng thái các bước đã xong nên không làm lại từ đầu.
- **Kiểm thử:** hàng đợi, hủy, lỗi, khôi phục sau khi tắt, dựng lệnh: ĐẠT (5 test trong `tests/medialab/test_jobs.py`, chạy trên Linux). API: test có trong `tests/medialab/test_app.py`, chạy trên CI. Chạy trên Windows thật: CHƯA CHẠY.

## Q3 Bộ dựng: giữ Remotion cho video giải bài, FFmpeg cho biên tập; chưa dùng fframes

- **Quyết định:** không đổi bộ dựng trong đợt này. `bht-explainer` tiếp tục dùng Remotion qua `--render-runtime`, `lecture-edit` dùng FFmpeg.
- **Lý do:** các cảnh giải bài (độ trễ mạng, thay trang, Banker) đã được viết và kiểm thử bằng Remotion. Con số nhanh hơn khoảng 30 lần của fframes là benchmark của tác giả, chưa đo trên cảnh BHT. Thời gian dựng hiện chưa phải điểm nghẽn đã đo được.
- **Việc tiếp:** dựng thử một cảnh BHT bằng fframes, đo thời gian và RAM trên cùng máy với Remotion, rồi mới quyết. Phải kiểm tra yêu cầu FFmpeg, LLVM/libclang, Vulkan trên Windows trước. Trạng thái: CHƯA CHẠY.

## Q4 Giấy phép Remotion cần được làm rõ trước khi phân phối

- **Căn cứ:** tệp LICENSE.md của gói `remotion` 4.0.545 cho phép dùng miễn phí với cá nhân, công ty tối đa 3 nhân viên, tổ chức phi lợi nhuận, và người đang đánh giá chưa dùng thương mại. Văn bản không nhắc tới trường đại học hay ban sinh viên.
- **Hệ quả:** không tự khẳng định Ban Học tập thuộc diện miễn phí. Trước khi phát hành nội bộ cho các thành viên, Việt cần hỏi Remotion bằng văn bản. Nếu câu trả lời là không, phương án thay là bộ dựng khác (fframes hoặc dựng SVG bằng Python rồi ghép bằng FFmpeg), vì logic bài học đã tách khỏi bộ dựng.
- **Chưa kiểm:** giấy phép fframes (Việt ghi MIT, chưa đọc tệp gốc), giấy phép mô hình Piper `vi_VN-vais1000-medium`, phông chữ, codec.

## Q5 Video chỉ từ một câu đề cần mô hình viết chạy trên máy

- **Quyết định:** không giả lập nội dung. Khi chỉ có đề mà không bật Ollama, chương trình chỉ tạo khung bài và dừng ở bước duyệt, như hiện tại. Ba dạng bài có bộ tính bằng Python vẫn ra số đúng.
- **Lý do:** yêu cầu không bịa công thức, số liệu, nguồn. Không có mô hình viết thì không có lời giảng đáng tin.
- **Việc tiếp:** đo Qwen3 4B qua Ollama trên máy Việt; thêm bước kiểm chứng tự động cho từng ý trước khi cho dựng.

## Q6 VA2A

Ghi chú các vòng trước không có tên hay địa chỉ repo VA2A, nên chưa xác minh được và chưa nghiên cứu. Cần Việt gửi đường dẫn.

## Q7 Mascot

Chưa làm trong đợt này. Sẽ làm bản đề xuất SVG có các biểu cảm, chỉ dùng chính thức sau khi Việt duyệt.

## Q8 outro.mp4

Việt có `outro.mp4` trên máy, chưa có trên GitHub. Script kiểm tra máy báo có hay không ở `assets/branding/ban-hoc-tap-httt/`. Chưa nối vào khâu dựng.

## Q9 (13/12/2026) Giao diện ứng dụng chung theo đúng bản demo đã duyệt

- **Quyết định:** `medialab/hub.html` dùng nguyên CSS, đầu trang, nút Sáng/Tối/Hệ thống và chân trang của bản demo Việt đã duyệt (artifact "MediaLab giao diện mới"). Phần giữa nối với backend thật: kéo thả tệp, tiến trình, nhật ký, mở trang duyệt. Bỏ dữ liệu mẫu của demo.
- **Kéo thả:** trình duyệt không cho biết đường dẫn tệp, nên tệp được chép vào `~/MediaLab/projects/<id>/input` qua localhost, không gửi ra mạng.

## Q10 (13/12/2026) Kết quả kiểm tra máy Việt và bộ mã hóa video

- Máy: Ryzen 7 7735HS 16 luồng, RAM 15,2 GB (lúc đo chỉ trống 2,5 GB), RTX 4060 Laptop 8 GB với driver 566.26, Vulkan 1.3, Node 24, Ollama có qwen3 4b và 8b, chưa có Rust, LLVM, Tesseract.
- FFmpeg 8.1.2: `libx264` và `h264_amf` dùng được; `h264_nvenc`, `hevc_nvenc` có tên nhưng chạy lỗi. Khả năng cao là driver 566.26 cũ hơn mức FFmpeg 8 cần cho NVENC; chưa kiểm chứng. Cập nhật driver NVIDIA là thay đổi trên máy Việt, chỉ làm khi Việt muốn.
- **Quyết định:** giữ cách chọn bộ mã hóa hiện tại (doctor đang chọn `h264_amf`), dự phòng `libx264`. Mặc định Ollama dùng `qwen3:4b` vì RAM trống thấp.

## Q11. Mặc định máy có GPU (13/12/2026)

Việt chốt: mặc định người dùng có laptop có GPU. `setup.ps1` tự cài thư viện CUDA cho phiên âm khi thấy `nvidia-smi` (tắt bằng `MEDIALAB_INSTALL_CUDA=0`). Xuất video vẫn thử NVENC → AMF → libx264, nên máy có driver NVIDIA cũ như máy Việt vẫn chạy bằng AMF. Marker setup đổi thành `setup-v4-done` để máy đã cài chạy bổ sung một lần.

## Q12. Series Hệ điều hành, Chương 8 Bộ nhớ ảo (13/12/2026)

- Ba bài học `examples/lessons/os-ch8-*.lesson.json` giữ nguyên văn lời thoại trong kịch bản của Việt; thời lượng 4:45, 3:35, 3:55.
- Đáp án do Python tính (`calculate_paging`, `calculate_working_set` mới), Remotion chỉ vẽ lại: FIFO 13, LRU 10, OPT 8; ví dụ 2, 5, 2, 7 có 3 lỗi trang và thay trang 2; WS = {2, 3, 6}, D = 10 > m = 8. Test: `tests/video/test_bht_virtual_memory.py`.
- Cảnh mới: bảng khung trang điền từng cột, sơ đồ luồng (`flow`), cửa sổ Working Set và so sánh D với m. Theme BHT chuyển sang nền navy có lưới theo `brand.yaml`.
- Trạng thái dựng video: NOT RUN (chưa cài thư viện dựng trên máy chủ). Kiểm tra kiểu TypeScript với React/Remotion thật: NOT RUN.

## Q13. Dựng video trên máy chủ đám mây: BLOCKED (13/12/2026)

Máy chủ cài được thư viện Python và `npm ci`, `tsc --noEmit` của remotion-composer đạt. Nhưng mạng máy chủ chặn `remotion.media` (trình duyệt nền của Remotion) và `huggingface.co` (giọng Piper), nên không dựng được video ở đây. Dựng trên máy Việt bằng `scripts\windows\dung-series-ch8.cmd`. `setup.ps1` giờ cài `piper-tts` và tải giọng `vi_VN-vais1000-medium` (khoảng 60 MB) nếu chưa có; marker đổi thành `setup-v4-done`.

## Giọng đọc, linh vật và khung dọc (13/12/2026)

- **Giọng đọc:** chuyển từ Piper (giọng nữ) sang VieNeu-TTS v3 Turbo, giọng nam Hải Đăng. Mã nguồn và model đều Apache-2.0, cho phép dùng thương mại khi ghi công. Chạy ONNX trên CPU, không cần PyTorch hay API. Mỗi câu đọc riêng rồi ghép, nên biết chính xác câu nào bắt đầu lúc nào; phụ đề và cảnh bám theo mốc đó. Câu đã đọc được lưu cache theo mã băm.
- **Linh vật:** MediaLab, một bé tròn kiểu kawaii có khối như 3D (đổ bóng, ánh sáng, mắt to, má hồng), đội mũ cử nhân, vẽ bằng SVG trong Remotion nên không tốn chi phí và hình giống hệt nhau ở mọi video. Bản người que trước đó đã bỏ theo góp ý ngày 13/12/2026. Mỗi cảnh mang một động tác (vẫy tay, chỉ, giảng, suy nghĩ, ăn mừng) do `bht_lesson.py` chọn theo loại cảnh.
- **Bố cục:** `bhtLayout` tính vùng an toàn dưới logo và trên phụ đề cho từng khung hình. Mọi cảnh đặt nội dung trong vùng này nên logo không che chữ.
- **Khung hình:** chỉ giữ dọc 9:16 (mặc định) và ngang 16:9 trong ứng dụng.
- **Câu hỏi ngắn ra video:** Ollama trên máy viết kịch bản theo khuôn năm phần của BHT, rồi dựng thẳng bản nháp MP4. Bản nháp vẫn cần người soạn kiểm tra.
- **Outro:** đoạn kết dùng `outro.mp4` với độ dài và âm thanh của chính tệp, thiếu tệp thì dùng lại intro.
- **Chưa kiểm:** dung lượng model VieNeu tải về lần đầu; dựng thử trên máy không có GPU.
