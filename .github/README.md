# BHT MediaLab

Công cụ biên tập video học thuật và nội dung truyền thông của Ban Học tập Khoa Hệ thống Thông tin, UIT. Bạn đưa vào thư mục footage, có thể kèm ảnh và kịch bản `.docx`, rồi duyệt danh sách nguồn trước khi tạo video.

Mọi thứ chạy trên máy bạn, miễn phí, không cần tài khoản hay khóa API.

> **Nguồn:** repo này được xây trên [OpenMontage](https://github.com/OpenMontageInc/OpenMontage), phần mềm mã nguồn mở theo giấy phép AGPL-3.0, và giữ nguyên lịch sử commit gốc. Phần nền là công sức của các tác giả OpenMontage. Từ ngày 10/12/2026, Ban Học tập sửa lại để dùng trong nhóm, thêm thư mục `lecture/`, pipeline `lecture-edit`, bộ nhận diện của ban và bộ cài Windows. Đây không phải bản chính thức của OpenMontage. Tài liệu gốc nằm ở [README.md](../README.md).

## Cài đặt

Máy cần Windows 10 hoặc 11 bản 64-bit, 6 GB trống và có mạng. Không phải cài gì trước, cũng không cần quyền quản trị.

1. Bấm **Code > Download ZIP** ở đầu trang này rồi giải nén.
2. Mở thư mục vừa giải nén, bấm đúp `setup.cmd` và chờ tới dòng "Xong". Lần đầu phải tải khoảng 2 GB.

Nếu Windows hiện bảng "Windows protected your PC", bấm **More info > Run anyway**.

Ai quen dùng Git thì tải bằng lệnh:

```powershell
git clone https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab.git
```

## Dựng một video

1. Tạo một thư mục cho video đó, ví dụ `Giai tich - Chuoi so`.
2. Chép footage nguồn, ảnh và kịch bản `.docx` (nếu có) vào thư mục. Không đặt bản render cũ trong cùng thư mục nguồn; các thư mục `renders/`, `exports/`, `package/` sẽ bị bỏ qua.
3. Kéo cả thư mục thả vào `edit.cmd`. Nếu chỉ có một video thì kéo thẳng file đó.

Trình duyệt sẽ mở trang duyệt. Máy làm xong mỗi bước thì dừng lại chờ bạn xem:

1. **Nhận file.** Công cụ đọc nội dung `.docx` để hiển thị kịch bản tham chiếu, phân loại file có thể là bản export/clip và tắt chúng mặc định. Bạn xem thumbnail, bật lại file nếu cần, sắp xếp thứ tự, chọn loại video, mức cắt và vị trí logo. Người trình bày/người xuất hiện phải đồng ý cho đăng. Nên khai báo thuật ngữ tiếng Anh quan trọng.
2. **Phân tích.** Máy nghe và xem toàn bộ video. Bước này lâu nhất: máy không có GPU NVIDIA có thể mất gần bằng thời lượng video.
3. **Duyệt cắt.** Nghe thử từng đoạn máy định cắt. Bỏ dấu đoạn nào muốn giữ, hoặc đổi giữa cắt bỏ và tua nhanh.
4. **Che riêng tư.** Chỉ có khi bạn chọn che người tham gia ở bước 1.
5. **Xem bản full.** Đọc kết quả kiểm chứng và xem hết video trước khi duyệt.
6. **Chọn clip.** Giữ lại những đoạn ngắn đáng đăng riêng.
7. **Gói đăng.** Sửa tiêu đề, mô tả và mốc thời gian.

Lỡ đóng cửa sổ thì thả lại đúng thư mục đó vào `edit.cmd` để làm tiếp.

### Kịch bản DOCX và phân loại nguồn\n\nFile `.docx` trong thư mục được đọc local (đoạn văn và bảng) và hiển thị tại bước Nhận file. Nội dung này là ngữ cảnh tham chiếu cho người duyệt; phiên bản hiện tại chưa dùng DOCX để tự động viết lại phụ đề.\n\nFile nằm dưới `renders/`, `exports/`, `package/` và các thư mục đầu ra tương tự sẽ không được nhập. Tên có dấu hiệu `final`, `render`, `export`, `clip`, `short`, `reel`, `k1` hoặc `k2` sẽ bị tắt mặc định. Trong một nhóm có ít nhất ba video, một file khác tỷ lệ và dài bất thường cũng có thể bị tắt mặc định. Mọi file vẫn hiện để người dùng kiểm tra và bật lại; phân loại dựa trên heuristic, không thay thế xem thumbnail.\n\n### Thứ tự ghép

Máy xếp video theo giờ quay. Muốn chắc chắn thì đánh số ở đầu **tất cả** tên file, ví dụ `1 mo dau.mp4`, `2 ly thuyet.mov`, `3 so do.png`. Mỗi ảnh hiện 5 giây.

### Logo, intro và outro

Video thành phẩm luôn có intro và outro chính thức của Ban Học tập; người dùng không thể tắt hai phần này trong quy trình thông thường. Logo tùy loại video: quay bảng hoặc viết tay mặc định nằm ở góc phải trên; trình chiếu slide mặc định không chèn thêm logo vì slide có thể đã có sẵn. Ở bước Nhận file, bạn chỉ chọn vị trí logo.

### Cách máy cắt

Mặc định máy giữ mọi đoạn có lời nói và chỉ bỏ khoảng lặng theo mức cắt đã chọn. Lúc người trình bày im lặng viết bài, máy đề xuất tua nhanh x8. Tại bước Duyệt cắt, từng đoạn có thể chọn **Giữ nguyên x1**, **Cắt bỏ**, **Tua nhanh x2**, **Tua nhanh x4** hoặc **Tua nhanh x8**. Đoạn tua nhanh không phát âm thanh; các đoạn tốc độ thường giữ tiếng gốc. Chọn "Cắt gọn" thì máy bỏ thêm khoảng lặng ngắn và những câu như "nghe rõ không".

## Kết quả

Video nằm trong `projects/<tên>/renders/package/`:

| File | Nội dung |
|---|---|
| `video.mp4` | Video hoàn chỉnh |
| `video.srt` | Phụ đề tiếng Việt, tải lên kèm video |
| `clips/` | Clip dọc 9:16, có tiêu đề và phụ đề trên hình |
| `thumbnail.jpg` | Ảnh bìa |
| `noi-dung-dang.txt` | Tiêu đề, mô tả, mốc thời gian, hashtag |

Công cụ không tự đăng bài. Bạn tải các file này lên YouTube, Facebook hoặc TikTok.

Sau khi dựng, máy đọc lại toàn bộ video để tìm file hỏng, hình đen, khoảng lặng dài, câu nói nằm trong đoạn bị cắt và những từ không còn nghe được. Kết quả hiện ở bước Xem bản full, kèm thời điểm cần nghe lại.

## Những điều máy chưa làm được

- Phụ đề do máy nghe nên vẫn sai, nhất là tên riêng và từ tiếng Anh. Hãy đọc lại trước khi đăng.
- Lọc ồn xử lý được tiếng quạt và tiếng rè. Giọng quá nhỏ hoặc vang thì vẫn khó nghe, nên khi quay hãy dùng mic cài áo.
- Quay hỏng rồi quay lại thì máy không biết chọn lần nào. Bạn bỏ dấu file hỏng ở bước Nhận file.
- Nhiều máy quay cùng lúc sẽ bị ghép nối tiếp nhau. File ghi âm rời chưa dùng được.
- Tên và khuôn mặt người tham gia được giữ nguyên, trừ khi bạn chọn che. Khi che, máy có thể sót mặt nhỏ hoặc mờ và không nhận ra tên người.
- Công cụ mới được thử với bản ghi màn hình và buổi học trên Teams, chưa thử với video quay bảng thật.

## Hướng phát triển

Đợt training cuối kỳ 1 (20/12/2026 đến 03/01/2027) cần hai loại video cho mỗi môn: một video dài tổng quan lý thuyết và 2 đến 3 video ngắn từ 3 đến 5 phút để giải dạng bài tập. Bản hiện tại dựng được cả hai từ video quay sẵn.

Bước tiếp theo là tạo video ngắn từ đề bài và lời giải mà không cần quay. Video dạng này dẫn người xem qua từng bước, nói tới số liệu nào thì làm nổi số liệu đó, có thanh tiến trình và phụ đề. Phần này chưa làm.

## Tùy chọn

Tạo file `.env` ở thư mục gốc rồi thêm dòng cần dùng:

| Dòng | Tác dụng |
|---|---|
| `LECTURE_WHISPER_SIZE=small` | Nghe nhanh hơn trên máy yếu, nhưng phụ đề sai nhiều hơn |
| `LECTURE_ENCODER=x264` | Dựng hình bằng CPU khi card đồ họa gây lỗi |
| `LECTURE_DENOISER=ffmpeg` | Lọc ồn nhanh hơn nhưng kém sạch hơn |
| `OPENMONTAGE_MODELS_DIR=D:/Models` | Chuyển các file model khỏi ổ C |

Máy báo lỗi thì chạy lệnh kiểm tra:

```powershell
.venv\Scripts\python.exe -m lecture doctor
```

Nếu dùng Claude Code, mở repo rồi nói: "Làm video từ thư mục này giúp tôi: D:\ghi-hinh\chuoi-so". Claude đọc nội dung bài giảng để đề xuất đoạn cắt và viết mô tả. Bạn vẫn duyệt từng bước.

## Dùng cho nhóm khác

Thư mục `assets/branding/ban-hoc-tap-httt/` chứa tài sản nhận diện chính thức của Ban Học tập Khoa Hệ thống Thông tin. Không sao chép logo hoặc video nhận diện sang video của nhóm khác. Repository này dành riêng cho BHT; việc thay asset phải do maintainer thực hiện, giữ đúng quyền sử dụng và chạy lại kiểm thử branding.

## Giấy phép

Mã nguồn theo [AGPL-3.0](../LICENSE), giống OpenMontage. Bạn được dùng, sửa và chia sẻ, kể cả để kinh doanh. Nếu phát hành bản đã sửa hoặc chạy nó thành dịch vụ qua mạng, bạn phải công khai mã nguồn theo cùng giấy phép.

Phần dựng video bài giảng dùng [FFmpeg](https://ffmpeg.org), [faster-whisper](https://github.com/SYSTRAN/faster-whisper) để làm phụ đề và [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet) để lọc ồn. Một số pipeline khác của OpenMontage dùng [Remotion](https://github.com/remotion-dev/remotion/blob/main/LICENSE.md), có giấy phép riêng và thu phí với công ty từ 4 nhân viên.
