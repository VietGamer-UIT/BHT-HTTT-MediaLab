# MediaLab

MediaLab là ứng dụng làm video của Ban Học tập Khoa Hệ thống Thông tin, Trường Đại học Công nghệ Thông tin, ĐHQG-HCM. Ứng dụng chạy hoàn toàn trên máy của bạn, dùng phần mềm và mô hình miễn phí, không cần tài khoản hay API key. Video, kịch bản và tài liệu không bị gửi đi đâu.

MediaLab làm hai loại video, cùng một bộ nhận diện BHT (logo, intro, outro, màu, giọng đọc, linh vật):

- **Video lý thuyết dài:** bạn có sẵn video quay bài giảng hoặc quay màn hình. MediaLab phiên âm, đề xuất chỗ cắt, thêm phụ đề, logo, intro, outro rồi xuất video hoàn chỉnh.
- **Series video ngắn 3 đến 5 phút:** bạn gõ một câu hỏi hoặc đưa đề bài, tài liệu. MediaLab viết kịch bản, tính lời giải nếu có số liệu, đọc bằng giọng nam tiếng Việt và dựng video. Mặc định khung dọc 9:16 cho TikTok, Reels; chọn 16:9 khi đăng YouTube. Video mở thẳng vào câu hỏi, logo của Ban chạy ở cuối video.

## Cài và mở trên Windows

Bạn cần Windows 10 hoặc 11 bản 64-bit, Git, khoảng 10 GB ổ đĩa trống và mạng Internet ở lần đầu. Không cần cài sẵn Python, Node.js hay FFmpeg.

Mở Command Prompt ở thư mục muốn lưu rồi chạy:

```bat
git clone https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab.git && cd BHT-HTTT-MediaLab && MediaLab.cmd
```

Lần sau chỉ cần bấm đúp `MediaLab.cmd`.

Mỗi lần mở, `MediaLab.cmd` tự lấy bản mới nhất trên GitHub nếu máy có mạng và repo được clone bằng `git`. Bản clone trước ngày 15/12/2026 chưa có phần tự cập nhật này, nên cần cập nhật tay một lần: đóng cửa sổ đen của MediaLab, mở Command Prompt trong thư mục `BHT-HTTT-MediaLab`, chạy `git pull` rồi bấm đúp `MediaLab.cmd`. Ai tải repo dạng ZIP thì tải lại ZIP mới. Lỡ sửa file trong repo thì MediaLab bỏ qua bước cập nhật và chạy bản đang có; chạy `git checkout -- .` để trả các file về như cũ.

Trong lúc dựng video, MediaLab giữ cho Windows không tự ngủ, nhưng gập màn hình laptop thì máy vẫn có thể ngủ. Nên cắm sạc và để máy mở khi dựng.

Lần đầu, `MediaLab.cmd` tự cài mọi thứ vào ngay trong thư mục repo (`.venv` và `.tools`), không đụng tới phần mềm khác trên máy:

- Python 3.12 riêng cho MediaLab và các thư viện cần dùng.
- FFmpeg và Node.js bản chạy tại chỗ, nếu máy chưa có.
- Giọng đọc VieNeu-TTS (khoảng 600 MB) và trình duyệt nền để dựng video.
- Thư viện tăng tốc phiên âm, chỉ khi máy có card NVIDIA.

Bước này tải vài GB nên có thể mất từ mười phút tới hơn một tiếng, tùy mạng. Nếu bị ngắt giữa chừng, bấm đúp `MediaLab.cmd` lần nữa để cài tiếp. Cài xong, trình duyệt tự mở `http://127.0.0.1:8760`. Cửa sổ đen phải để mở trong lúc dùng; đóng nó là tắt MediaLab.

Muốn xem máy có đủ cấu hình không trước khi cài, chạy `powershell -ExecutionPolicy Bypass -File scripts\windows\kiem-tra-may.ps1`. Script chỉ đọc thông tin máy.

## Có cần Ollama không?

Không bắt buộc. [Ollama](https://ollama.com) là phần mềm chạy mô hình ngôn ngữ trên máy, MediaLab không tự cài nó.

| | Không có Ollama | Có Ollama và mô hình `qwen3:4b` |
|---|---|---|
| Video lý thuyết dài | Dùng đầy đủ | Như bên trái |
| Video ngắn từ câu hỏi | Máy dựng khung bài từ câu hỏi và tài liệu bạn đưa vào. Bạn nên sửa lời giảng trên trang duyệt trước khi dựng bản chính | Mô hình viết lời giảng nháp theo khuôn BHT. Bạn vẫn phải đọc lại |
| Trợ lý chat ở góc phải | Trả lời các câu hỏi thường gặp về cách dùng | Trả lời tự do hơn |

Muốn dùng Ollama: cài Ollama từ trang chủ rồi mở lại MediaLab. Mỗi lần mở, `MediaLab.cmd` tự tải mô hình còn thiếu: `qwen3:4b` soạn lời giảng (khoảng 2,5 GB) và `qwen3-vl:4b-instruct` đọc ảnh đề bài có công thức (khoảng 3,3 GB). Lần đầu chờ tải xong mới vào được app. Nếu Ollama tắt hoặc lỗi giữa chừng, MediaLab tự chuyển sang cách không dùng Ollama, không gọi dịch vụ trả phí nào.

## Làm video

Trong ứng dụng:

1. **Biên tập video:** kéo video quay bài giảng vào khung, chọn tỉ lệ khung hình rồi bấm chạy. Máy làm phần nặng và dừng ở những bước cần người xem: chỗ cắt, thông tin riêng tư, bản dựng, gói đăng.
2. **Video giải bài:** gõ câu hỏi ngắn, ví dụ "Thrashing là gì, vì sao máy chậm?", thêm tài liệu nếu có, chọn dọc hoặc ngang rồi bấm tạo.

### Tài liệu đính kèm

MediaLab đọc được PDF (cả PDF chụp/quét), Word (`.docx`, `.doc`), PowerPoint (`.pptx`, `.ppt`), Excel (`.xlsx`, `.xls`), OpenDocument (`.odt`), `.txt`, `.md` và ảnh (`.png`, `.jpg`). Ảnh và PDF quét được đọc bằng Tesseract, `MediaLab.cmd` tự cài ở lần chạy đầu. Máy có Ollama thì ảnh được đọc bằng mô hình `qwen3-vl:4b-instruct`, đọc được cả công thức. Máy không có Ollama thì dùng Tesseract: đọc chữ tốt nhưng hay sai công thức, nên bạn chép đề thành chữ vào ô đề bài cho chắc. File `.pages`, `.key` của Apple thì xuất ra PDF trước.

### Đã có kịch bản sẵn

Câu hỏi ngắn thì máy phải tự soạn bài, nên kết quả tùy vào máy và mô hình. Muốn chắc ăn, bạn tự viết kịch bản rồi dán vào ô đề bài. MediaLab dựng thẳng ra video, không qua bước AI soạn bài, có Ollama hay không cũng được.

Bấm **Chèn kịch bản mẫu** trên thẻ Video giải bài để xem mẫu, hoặc mở `examples/kich-ban-mau.txt`. Nút **Mẫu hook hài, nhịp nhanh** chèn bài Ma trận chuyển cơ sở viết theo kiểu mở bằng một câu đùa rồi mới vào bài (`examples/hook-hai-nhip-nhanh.txt`). Bài có đồ thị 3D thì xem `examples/tich-phan-kep.txt`. Nút **Mẫu code và ô nhớ** chèn bài struct và union của Nhập môn lập trình, có khung code sáng từng dòng và ô nhớ xếp từng khối (`examples/struct-x-quang-ram.txt`). Quy ước rất ít:

- Dòng đầu `# Tên video`. Dòng `Môn: Hệ điều hành` và `Tập: Tập 1/2 · X-quang RAM` ngay dưới là tùy chọn; tên tập hiện thành nhãn vàng ở cảnh mở đầu.
- Mỗi phần bắt đầu bằng `## Tên phần`. Các dòng thường bên dưới là lời đọc.
- Dòng bắt đầu bằng `- ` là ý hiện trên màn hình, tối đa 8 ý mỗi phần.
- Dòng `Hình: so-do.png` cho phần đó hiện ảnh của bạn. Nhớ đính kèm file ảnh cùng tên.
- Dòng `Đồ thị: ...` cho MediaLab tự vẽ hình ngay trên máy, xem mục dưới.
- Dòng `Hook: Tích phân kép thật ra chỉ là đổ nước vào khuôn?` ở phần đầu cho cảnh mở đầu hiện to câu đó, tên video thu nhỏ bên dưới. Hook chỉ hiện chữ, lời đọc vẫn là các dòng thường; phần đầu không có lời đọc thì MediaLab đọc luôn câu hook.
- Phần đầu có `Hook:` mà thêm dòng `- ` thì thành cảnh kể chuyện cười: câu hook hét to trước, mỗi câu đọc tiếp theo hiện thêm một dòng. Dòng dạng `- Ai: lời nói` thành bong bóng chat, hai người hai bên. Dòng `Dấu: TOANG!` đóng một con dấu đỏ ở câu cuối, màn hình rung một cái.
- Dòng `Bẫy: chỗ hay sai => cách đúng` thêm nhãn BẪY đỏ: chỗ sai bị gạch ngang kèm dấu ✗, cách đúng hiện sau với dấu ✓. Bỏ phần `=> ...` nếu chỉ muốn cảnh báo.
- Dòng `Đố nhanh: câu hỏi` thêm một cảnh đố cuối phần, kèm lời nhắc ghi đáp án ở bình luận. Cảnh này ăn câu đọc cuối cùng của phần, nên câu đó nên là câu đố. Thêm đáp án sau dấu `|`, ví dụ `Đố nhanh: Tốn mấy byte? | A. 7 byte | B. 8 byte | C. 12 byte`, thì đáp án hiện thành nút bấm kèm ô bình luận mẫu.
- Khung code đặt giữa hai dòng ` ``` `. Dòng mở ghi ngôn ngữ, tên file và dấu ✓ hoặc ✗ nếu muốn chấm đúng sai, ví dụ ` ```cpp B.cpp ✗`. Thụt lề giữ nguyên. Đặt dấu `>` ở đầu dòng nào thì dòng đó sáng lên lần lượt theo từng câu đọc. Mỗi phần tối đa hai khung để so sánh, mỗi khung 10 dòng, mỗi dòng dưới 48 ký tự.
- Dòng `Ô nhớ: int a 4 | đệm 4 | double b 8` vẽ dãy ô byte, hàng 8 ô. Mỗi câu đọc thả thêm một khối; khối tên bắt đầu bằng "đệm" có sọc vàng. Khi phần có cả khung code đánh dấu `>`, dòng của biến sáng cùng lúc với khối của biến đó.
- Dòng `Số: sizeof(B) = 24 byte ✗` hiện con số chốt thật to, xanh khi có ✓, đỏ khi có ✗.
- Dòng `Tập sau: Thực chiến | Lỗi cú pháp hay quên | Truyền struct vào hàm` thêm thẻ giới thiệu tập sau ở cuối, ăn câu đọc cuối cùng của phần.

Hình đổi theo từng câu đọc: mỗi câu hiện thêm một ý, khung hình nảy và nghiêng nhẹ khi sang câu mới, thanh tiến độ trên đầu cho biết đang ở phần mấy. Giữa hai cảnh có một vệt màu quét ngang che chỗ cắt, cảnh mới phóng vào. Câu hook bung từng chữ. Linh vật giơ bảng BẪY! khi có bẫy và cầm máy ảnh ở phần tóm tắt cuối. Muốn video có nhịp thì viết câu ngắn, mỗi câu một ý.

Phần đầu hiện thành màn tiêu đề, phần cuối có ý thì thành phần tóm tắt. Bạn cũng có thể lưu kịch bản ra file `.txt` rồi đính kèm thay vì dán. Ai quen JSON thì đính kèm file `.lesson.json` theo `schemas/artifacts/bht-lesson.schema.json`, xem mẫu trong `examples/lessons/`.

#### Dòng Đồ thị

Bài Toán toàn công thức thì khó hình dung. Thêm một dòng `Đồ thị:` vào phần nào, MediaLab vẽ hình vào giữa màn hình của phần đó, không cần vẽ tay hay chụp ảnh. Công thức gõ như dòng ý: `x^2`, `căn(...)`, `<=`, `pi`, các hàm `sin`, `cos`, `tan`, `exp`, `ln`. Nhiều thứ trên cùng một hình thì cách nhau bằng dấu chấm phẩy.

| Muốn vẽ | Viết | Ra |
| --- | --- | --- |
| Đường cong | `Đồ thị: y = x^2 - 1; y = 2x + 2, x từ -3 đến 3` | Hai đường trên mặt phẳng, vẽ dần ra |
| Miền phẳng | `Đồ thị: x^2 + y^2 <= 4; y >= x` | Phần thỏa mọi bất đẳng thức được tô màu |
| Mặt cong 3D | `Đồ thị: y = 3 + x^2 + z^2; y = căn(x^2 + z^2) - 1; x^2 + z^2 <= 4` | Các mặt dạng lưới, xoay chậm, chỉ vẽ trên miền đã cho |

Biểu thức có hai biến bên phải dấu bằng thì là mặt 3D, một biến thì là đường cong. Không ghi khoảng thì trục chạy từ -3 đến 3. Phần chỉ có lời đọc và dòng Đồ thị thì hình chiếm cả khung; phần có thêm ý thì ý nằm trên, hình nằm dưới. Mỗi phần một dòng Đồ thị. Dòng viết sai thì MediaLab báo ngay tên phần, trước khi dựng.

Bài đã chạy xong có nút **Tải kịch bản**. File `.lesson.json` này gửi cho bạn khác, bạn đó đính kèm vào thẻ Video giải bài là dựng ra đúng video ấy, không cần AI. Máy nào soạn bài không ổn thì nhờ máy khác soạn rồi gửi kịch bản qua.

Giọng đọc luôn là VieNeu-TTS. Nếu giọng đọc không chạy được trên máy, MediaLab vẫn dựng một bản nháp chỉ có phụ đề và ghi rõ trong nhật ký. Bấm đúp `MediaLab.cmd` để cài lại giọng đọc rồi dựng lại.

Mỗi lần máy chạy một việc nặng. Dự án lưu ở `%USERPROFILE%\MediaLab`. Video tạo ra là bản nháp: người soạn kiểm tra kiến thức, công thức, phụ đề, và người được giao duyệt xem hết trước khi đăng. MediaLab không tự đăng lên mạng xã hội.

Ba dạng bài được tính đáp án bằng Python nên số liệu trong video luôn khớp lời giải: độ trễ trong mạng máy tính, thay trang (FIFO, LRU, OPT, Working Set) và giải thuật Banker. Bài mẫu nằm ở `examples/lessons/`.

## Khi gặp lỗi

- Trợ lý chat báo "App đang chạy là bản cũ", hoặc bấm `MediaLab.cmd` thì báo một cửa sổ MediaLab bản cũ vẫn đang chạy: đóng cửa sổ đen cũ rồi bấm đúp `MediaLab.cmd`.
- Muốn cài lại từ đầu: xóa thư mục `.venv` rồi bấm đúp `MediaLab.cmd`.
- Các lỗi khác: xem [Khắc phục sự cố](docs/KHAC_PHUC_SU_CO.md).

## Tài liệu

- [Hướng dẫn cho thành viên](.github/MEMBER_GUIDE.md)
- [Bàn giao cho người phụ trách kỹ thuật](docs/BAN_GIAO_MEDIALAB.md): repo có gì, ai làm gì, sơ đồ quy trình
- [Quy chuẩn video BHT](docs/QUY_CHUAN_VIDEO_BHT.md)
- [Cách viết đề bài và lời dặn](docs/HUONG_DAN_VIET_DE_BAI.md)
- [Người giảng ghi hình và bàn giao](docs/TRAINER_QUICKSTART_BHT.md)
- [Người vận hành](docs/MEDIALAB_OPERATOR_GUIDE.md)
- [Danh sách kiểm tra trước khi đăng](docs/CHECKLIST_TRUOC_KHI_DANG.md)
- [Giới hạn đã biết](docs/engineering/KNOWN_LIMITATIONS.md)

Ai quen dòng lệnh có thể xem `.venv\Scripts\python.exe -m tools.video.bht_prompt_to_video --help` và `.venv\Scripts\python.exe -m lecture --help`.

## Giấy phép

MediaLab phát triển tiếp từ [OpenMontage](https://github.com/calesthio/OpenMontage) và giữ giấy phép AGPL-3.0 (xem `LICENSE`). Các thành phần chính đều miễn phí cho Ban Học tập: VieNeu-TTS (Apache-2.0), Whisper (MIT), FFmpeg, Remotion (miễn phí cho tổ chức phi lợi nhuận, không giới hạn số người). Mô hình chạy qua Ollama mang giấy phép riêng; `qwen3` dùng Apache-2.0.

Thực hiện: Đoàn Hoàng Việt · [Portfolio](https://viet-gamer.vercel.app) · [LinkedIn](https://www.linkedin.com/in/vietgamervg) · [GitHub](https://github.com/VietGamer-UIT) · [Facebook](https://www.facebook.com/VietGamerVG) · skyvdygaming@gmail.com
