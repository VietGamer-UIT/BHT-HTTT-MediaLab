# MediaLab

MediaLab là công cụ biên tập video học thuật và nội dung truyền thông của Ban Học tập Khoa Hệ thống Thông tin, UIT. Bạn đưa footage, ảnh và tài liệu kịch bản vào một thư mục; duyệt nguồn, xem đề xuất cắt và xuất bản sau khi kiểm tra.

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
2. Chép footage nguồn, ảnh và tài liệu kịch bản vào thư mục. Hỗ trợ TXT, Markdown, PDF có text layer, DOCX, PPTX, ODT, RTF, HTML, SRT/VTT, CSV/TSV, JSON và YAML. Không đặt bản render cũ trong cùng thư mục nguồn; `renders/`, `exports/`, `package/` và thư mục đầu ra sẽ bị bỏ qua.
3. Kéo cả thư mục thả vào `edit.cmd`. Nếu chỉ có một video thì kéo thẳng file đó.

Trình duyệt sẽ mở trang duyệt. Máy làm xong mỗi bước thì dừng lại chờ bạn xem:

1. **Nhận file.** Công cụ đọc tài liệu kịch bản để hiển thị ngữ cảnh, phân loại file có thể là bản export/clip và tắt chúng mặc định. Bạn xem thumbnail, bật lại file nếu cần, sắp xếp thứ tự, chọn loại nội dung, tỷ lệ đầu ra, mức cắt và vị trí logo. Người trình bày/người xuất hiện phải đồng ý cho đăng.
2. **Phân tích.** Máy nghe và xem toàn bộ video. Bước này lâu nhất: máy không có GPU NVIDIA có thể mất gần bằng thời lượng video.
3. **Duyệt cắt.** Nghe thử từng đoạn máy định cắt. Bỏ dấu đoạn nào muốn giữ, hoặc đổi giữa cắt bỏ và tua nhanh.
4. **Che riêng tư.** Chỉ có khi bạn chọn che người tham gia ở bước 1.
5. **Xem bản full.** Đọc kết quả kiểm chứng và xem hết video trước khi duyệt.
6. **Chọn clip.** Giữ lại những đoạn ngắn đáng đăng riêng.
7. **Gói đăng.** Sửa tiêu đề, mô tả và mốc thời gian.

Lỡ đóng cửa sổ thì thả lại đúng thư mục đó vào `edit.cmd` để làm tiếp.

### Tài liệu kịch bản và phân loại nguồn

Các tài liệu được hỗ trợ sẽ được đọc local và hiển thị tại bước Nhận file. Nội dung là ngữ cảnh tham chiếu cho ASR/biên tập; glossary BHT có thể chuẩn hóa các alias thuật ngữ được khai báo rõ. PDF scan chỉ có ảnh không được OCR tự động, và thành viên vẫn phải kiểm tra phụ đề.

File nằm dưới `renders/`, `exports/`, `package/` và các thư mục đầu ra tương tự sẽ không được nhập. Tên có dấu hiệu `final`, `render`, `export`, `clip`, `short`, `reel`, `k1` hoặc `k2` sẽ bị tắt mặc định. Trong một nhóm có ít nhất ba video, một file khác tỷ lệ và dài bất thường cũng có thể bị tắt mặc định. Mọi file vẫn hiện để người dùng kiểm tra và bật lại; phân loại dựa trên heuristic, không thay thế xem thumbnail.

PDF scan không có text layer sẽ được cảnh báo. Các định dạng Office cũ như `.doc`, `.ppt`, `.xls` cần lưu thành DOCX/PPTX hoặc PDF có text layer.

### Tỷ lệ đầu ra và thương hiệu

Chọn `Tự nhận diện`, `Dọc 9:16`, `Ngang 16:9` hoặc `Vuông 1:1`. Chế độ tự nhận diện dựa trên tỷ lệ và thời lượng footage. Logo BHT mặc định ở chính giữa phía trên trong safe zone; slide có thể bỏ watermark nếu logo đã có sẵn. Intro/outro thương hiệu được thêm trong bản dựng cuối.

### Thứ tự ghép

Máy xếp video theo giờ quay. Muốn chắc chắn thì đánh số ở đầu **tất cả** tên file, ví dụ `1 mo dau.mp4`, `2 ly thuyet.mov`, `3 so do.png`. Mỗi ảnh hiện 5 giây.

### Logo, intro và outro

Video thành phẩm luôn có intro và outro chính thức của Ban Học tập; người dùng không thể tắt hai phần này trong quy trình thông thường. Logo tùy loại video: quay bảng hoặc viết tay mặc định nằm ở góc phải trên; trình chiếu slide mặc định không chèn thêm logo vì slide có thể đã có sẵn. Ở bước Nhận file, bạn chỉ chọn vị trí logo.

### Cách máy cắt

Mặc định máy giữ mọi đoạn có lời nói và chỉ bỏ khoảng lặng theo mức cắt đã chọn. Lúc người trình bày im lặng viết bài, máy có thể đề xuất tua nhanh. Với loại slide/screen recording, khoảng lặng có chuyển động của slide/animation được giữ để tránh mất nội dung. Tại bước Duyệt cắt, từng đoạn có thể chọn **Giữ nguyên x1**, **Cắt bỏ**, **Tua nhanh x2**, **Tua nhanh x4** hoặc **Tua nhanh x8**. Đoạn tua nhanh không phát âm thanh; các đoạn tốc độ thường giữ tiếng gốc. Chọn "Cắt gọn" thì máy bỏ thêm khoảng lặng ngắn và những câu như "nghe rõ không".

Các câu bị lặp và CTA có thể bị lặp chỉ được đề xuất ở trạng thái chưa áp dụng; thành viên phải nghe lại và bật cắt thủ công.

## Kết quả

Video nằm trong `projects/<tên>/renders/package/`:

| File | Nội dung |
|---|---|
| `video.mp4` | Video hoàn chỉnh |
| `video.srt` | Phụ đề tiếng Việt, tải lên kèm video |
| `clips/` | Clip dọc 9:16, có tiêu đề và phụ đề trên hình |
| `thumbnail.jpg` | Ảnh bìa chọn từ frame tốt trong video, không phủ khung chữ nhật |
| `noi-dung-dang.txt` | Tiêu đề, mô tả, mốc thời gian, hashtag |

Công cụ không tự đăng bài. Bạn tải các file này lên YouTube, Facebook hoặc TikTok.

Sau khi dựng, máy đọc lại toàn bộ video để tìm file hỏng, hình đen, khoảng lặng dài, câu nói nằm trong đoạn bị cắt và những từ không còn nghe được. Kết quả hiện ở bước Xem bản full, kèm thời điểm cần nghe lại.

## Những điều máy chưa làm được

- Glossary chuẩn hóa các alias rõ ràng như `B-roll`, `jump cut`, `motion graphics`, `voice-over`, `FFmpeg`; những từ không chắc chắn không bị đoán tự động. Vẫn phải đọc lại SRT trước khi đăng.
- Lọc ồn xử lý được tiếng quạt và tiếng rè. Giọng quá nhỏ hoặc vang thì vẫn khó nghe, nên khi quay hãy dùng mic cài áo.
- Quay hỏng rồi quay lại thì máy không biết chọn lần nào. Bạn bỏ dấu file hỏng ở bước Nhận file.
- Nhiều máy quay cùng lúc sẽ bị ghép nối tiếp nhau. File ghi âm rời chưa dùng được.
- Tên và khuôn mặt người tham gia được giữ nguyên, trừ khi bạn chọn che. Khi che, máy có thể sót mặt nhỏ hoặc mờ và không nhận ra tên người.
- Công cụ mới được thử với bản ghi màn hình và buổi học trên Teams, chưa thử với video quay bảng thật.

## AI Explainer · beta

MediaLab hiện có workflow `bht-explainer` để làm video giải thích kiến thức bằng motion graphics, không cần quay người đứng giảng. Thành viên chuẩn bị lesson JSON đã duyệt, dữ liệu/nguồn, hình minh họa được phép sử dụng và audio nếu có.

Lệnh chạy trên máy đã cài dependencies:

```powershell
python -m tools.video.bht_lesson .\lesson.json --output .\renders\lesson.mp4 --srt .\renders\lesson.srt --write-inputs .\renders\render-inputs.json --render
```

Có ba chế độ voice:
- `supplied_audio`: dùng file thu âm đã có, khai báo `voice_path`.
- `local_piper`: tạo voice offline bằng Piper; mặc định dùng voice tiếng Việt trong BHT brand profile. Có thể override bằng `voice_model` khác bắt đầu `vi_VN-`.
- `silent`: chỉ dùng cho preview không lời.

### Cài voice offline Piper (tùy chọn)

Nếu chọn `voice_mode: local_piper`, cài Piper trong đúng virtual environment của MediaLab và tải một voice model tiếng Việt:

```powershell
.venv\Scripts\python.exe -m pip install piper-tts
.venv\Scripts\python.exe -m piper.download_voices --download-dir "$HOME/.piper/models" vi_VN-vais1000-medium
```

Chỉ chọn model có tên bắt đầu bằng `vi_VN-`. MediaLab không tự đổi sang English voice và không gọi cloud TTS. Chất lượng phát âm, tên môn và thuật ngữ phải được nghe kiểm tra.

Output mặc định theo `output_profile`: `vertical_9_16`, `landscape_16_9` hoặc `square_1_1`. Chart phải lấy dữ liệu từ facts có provenance; asset phải có quyền sử dụng. Thời gian phụ đề được ước lượng theo script/voice duration, chưa phải forced alignment, nên thành viên phải đồng bộ và đọc lại trước khi đăng. Video chưa tự động upload.

Workflow hiện ở mức beta; cần chạy và xem hết video trên Windows/RTX 4060, kiểm tra logo/font/subtitle thực tế và duyệt bởi Ban trước khi sử dụng rộng rãi.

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
