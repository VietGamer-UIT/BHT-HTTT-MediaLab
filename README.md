# MediaLab

MediaLab là bộ công cụ hỗ trợ Ban Học tập – Khoa Hệ thống Thông tin, Trường Đại học Công nghệ Thông tin làm video. Trước mắt, thành viên Ban Truyền thông dùng chương trình để nhận tư liệu từ người giảng, biên tập, kiểm tra và đóng gói video.

**Tình trạng:** bản thử nghiệm nội bộ. Đã dựng thử ba video Hệ điều hành Chương 8 trên một máy Windows (RTX 4060). Chưa nghiệm thu với bài giảng thật được BHT cho phép sử dụng.

## Mở MediaLab

Trên Windows, chỉ cần `git clone` repo rồi bấm đúp `MediaLab.cmd`. Lần đầu chương trình tự cài đặt một lần: cài Python riêng cho repo, thư viện Python, thư viện Remotion và trình duyệt nền để dựng video (cần Node.js 20 trở lên). Những lần sau mở thẳng ứng dụng. Sau đó trình duyệt mở `http://127.0.0.1:8760`, nơi bạn tạo project, chọn **Biên tập video** hoặc **Video giải bài**, theo dõi nhật ký, hủy hoặc chạy tiếp, và mở trang duyệt của từng project. Mỗi lần chỉ chạy một việc nặng. Dữ liệu project nằm ở `%USERPROFILE%\MediaLab`.

Muốn kiểm tra máy trước khi dùng, chạy `powershell -ExecutionPolicy Bypass -File scripts\windows\kiem-tra-may.ps1`. Script chỉ đọc thông tin và lưu kết quả vào `kiem-tra-may.txt`.

Các quyết định kiến trúc ghi ở `docs/QUYET_DINH_KIEN_TRUC.md`.

## MediaLab hiện làm được gì?

### 1. Biên tập video có sẵn — `lecture-edit`

Đây là phần cần ưu tiên đưa vào sử dụng trước. Người vận hành đưa một video hoặc thư mục tư liệu vào MediaLab. Chương trình kiểm tra tệp, phân tích lời nói, đề xuất đoạn cần cắt, mở giao diện để người vận hành duyệt, kết xuất video và tạo gói bàn giao.

Các bước chính:

1. Nhận video, ảnh và tài liệu đi kèm; kiểm tra định dạng, thời lượng, kích thước khung hình và âm thanh.
2. Sắp xếp thứ tự tệp. Nếu có nhiều video, xác nhận chúng thuộc cùng một bài hoặc một chương.
3. Chọn quy trình và tỷ lệ khung hình: tự chọn, 16:9, 9:16 hoặc 1:1.
4. Phiên âm bằng Whisper nếu mô hình đã được cài trên máy.
5. Kiểm tra bản chép lời và các đề xuất cắt. Người vận hành quyết định giữ, cắt hoặc tua nhanh từng đoạn.
6. Rà soát quyền sử dụng và thông tin riêng tư.
7. Kết xuất, kiểm tra video, phụ đề và âm thanh.
8. Duyệt từng video ngắn, ảnh thu nhỏ và gói bàn giao.

Trang duyệt chạy trong trình duyệt trên chính máy đó, chia thành bảy bước: Chọn video, Máy phân tích, Xem chỗ cắt, Che riêng tư, Xem bản dựng, Clip ngắn, Gói đăng. Máy tự làm phần nặng và dừng ở bước cần người xem.

Những khoảng dừng để đọc trang chiếu, xem công thức, theo dõi hình động hoặc nghe giải thích phải được giữ. Đoạn im lặng dài trong bài giảng được đưa ra để người vận hành xem lại, không tự động coi là phần thừa. Khi tua nhanh, hình ảnh được giữ nhưng âm thanh của đoạn đó không được giữ theo cách kết xuất hiện tại.

### 2. Tạo video giải thích — `bht-explainer`

Quy trình này nhận một câu hỏi, đề bài hoặc tài liệu và dựng video giải thích theo khuôn BHT: câu hỏi mở đầu, giải thích từng bước, ví dụ, mẹo nhớ, tóm tắt. Mặc định khung dọc 9:16 cho TikTok và Reels; chọn ngang 16:9 khi đăng YouTube. Nó chạy riêng, không thay đổi `lecture-edit`.

Trong ứng dụng, chọn **Video giải bài**, gõ câu hỏi ngắn (ví dụ "Thrashing là gì, vì sao máy chậm?"), chọn khung dọc hoặc ngang rồi bấm tạo. Nếu máy có Ollama (khuyên dùng `qwen3:8b`), mô hình trên máy tự viết kịch bản theo khuôn BHT, rồi MediaLab đọc lời, dựng hình và xuất bản nháp MP4. Video này là bản nháp: người soạn vẫn phải xem hết và kiểm tra nội dung trước khi đăng.

Hình ảnh trong video: nền xanh đậm có lưới, chữ và công thức chuyển động, biểu đồ có cột nổi bật, bảng thuật toán tự trượt cột khi chuỗi dài, và linh vật MediaLab (bé tròn kiểu kawaii có khối như 3D, đội mũ cử nhân) đổi động tác theo từng cảnh. Logo BHT nằm giữa phía trên; nội dung luôn bắt đầu bên dưới logo. Phụ đề hiện trọn câu trong khung an toàn.

**Đầu vào**

- Đề bài gõ trực tiếp và tài liệu có chữ: PDF, Word, PowerPoint, ODT, TXT, Markdown, RST, TeX, CSV, TSV, JSON, YAML, phụ đề SRT/VTT, RTF, HTML.
- Mỗi ý lấy từ tài liệu được ghi kèm tên tệp và số trang hoặc số slide. Tài liệu gốc không bị chép vào gói bàn giao.
- Ảnh chụp và PDF quét chỉ đọc được khi thêm `--ocr` và máy đã cài Tesseract (dữ liệu tiếng Việt, tiếng Anh) cùng Poppler. Với PDF quét, chương trình chỉ đọc 10 trang đầu. Chương trình không tự tải phần mềm hay mô hình.

**Bản nháp**

- Không bật Ollama, máy chỉ tạo khung bài gồm các đoạn trích kèm nguồn. Người soạn phải viết lại thành lời giảng.
- Thêm `--use-ollama` để mô hình Ollama đã cài trên máy viết lời giảng nháp. Chương trình chỉ gọi Ollama trên chính máy đó, không tải mô hình, không gọi dịch vụ trên mạng. Lời giảng nháp luôn cần người đọc lại.
- Ba dạng bài được tính chính xác bằng Python: độ trễ trong mạng máy tính, thay trang FIFO, OPT, LRU và giải thuật Banker. Remotion chỉ hiển thị kết quả đã tính. Lời giảng và phép tính được duyệt riêng.
- Giọng đọc mặc định là giọng nam Hải Đăng của [VieNeu-TTS](https://github.com/pnnbao97/VieNeu-TTS) (Apache-2.0, chạy bằng CPU, không cần API). `MediaLab.cmd` cài thư viện và tải model (khoảng 600 MB) ở lần mở đầu. Thuật ngữ tiếng Anh được đọc nguyên văn; cách đọc ký hiệu như Δ hay FIFO khai báo trong `assets/branding/ban-hoc-tap-httt/pronunciation.yaml`. Giọng Piper cũ vẫn dùng được với `--voice-mode local_piper`; `--voice-mode silent` cho video không lời.
- Khi có giọng đọc, máy đo thời lượng từng câu nên phụ đề và cảnh khớp với lời theo từng câu.
- Nếu đã cài WhisperX và mô hình căn chỉnh tiếng Việt, phụ đề được khớp theo từng từ. Nếu chưa, phụ đề dùng thời gian ước lượng; người duyệt vẫn phải nghe và sửa.

**Duyệt, dựng và đóng gói**

- Trang duyệt chỉ mở trên máy đang chạy (127.0.0.1). Trang hiện bài học, nguồn, phép tính, kế hoạch cảnh, kết quả kiểm tra, video xem trước và phụ đề.
- Phải duyệt lời giảng và phép tính trước khi dựng. Dựng xong, người duyệt xem hết video và đánh dấu đủ bảy mục duyệt bản cuối. Chương trình ghi mã băm SHA-256 của bài học và video đã duyệt; tệp đổi sau đó thì phải duyệt lại.
- Máy kiểm tra video bằng FFprobe và giải mã toàn bộ bằng FFmpeg: luồng hình, độ phân giải, thời lượng, âm thanh, phụ đề. Bước này không thay việc duyệt học thuật hay xem hết video.
- Gói bàn giao gồm video MP4, ảnh bìa, bài học, nguồn, phép tính, kế hoạch cảnh, phụ đề, báo cáo kiểm tra, kết quả duyệt và danh sách mã băm. Chương trình không tự đăng video.

**Lệnh trên Windows**

```powershell
python -m tools.video.bht_prompt_to_video --prompt "Giải thích chủ đề cần dạy" --input "D:\BHT\lesson.pdf" --input "D:\BHT\slides.pptx" --output "D:\BHT\lesson.mp4" --artifacts-dir "D:\BHT\artifacts"
```

Muốn dùng Ollama, thêm `--use-ollama --ollama-model qwen3:8b`. Muốn dựng luôn bản nháp MP4, thêm `--render`. Khung ngang: `--profile landscape_16_9`. Muốn đọc tài liệu quét, thêm `--ocr`. Muốn video không lời, thêm `--voice-mode silent`.

Dựng lại ba video mẫu Hệ điều hành Chương 8 (dọc mặc định, thêm `ngang` để dựng khung ngang):

```bat
scripts\windows\dung-series-ch8.cmd
scripts\windows\dung-series-ch8.cmd ngang
```

Mở trang duyệt:

```powershell
python -m tools.video.bht_review_server --lesson "D:\BHT\artifacts\lesson.json" --artifacts-dir "D:\BHT\artifacts"
```

Dựng video sau khi đã duyệt lời giảng và phép tính:

```powershell
python -m tools.video.bht_explainer_pipeline "D:\BHT\artifacts\lesson.json" --output "D:\BHT\lesson.mp4" --artifacts-dir "D:\BHT\artifacts" --render-runtime remotion --render
```

Đóng gói sau khi duyệt bản cuối:

```powershell
python -m tools.video.bht_export --artifacts-dir "D:\BHT\artifacts" --video "D:\BHT\lesson.mp4"
```

Chương trình không tự biết kiến thức nào đúng. Người soạn chịu trách nhiệm kiểm tra dữ kiện, nguồn, công thức, thuật ngữ, quyền sử dụng, lời đọc và phụ đề. Chỉ người được giao duyệt mới duyệt bản cuối.

## Cài đặt trên Windows

Yêu cầu ban đầu: Windows 10/11 64-bit, ít nhất 6 GB dung lượng trống và có Internet trong lần cài đầu.

1. Tải mã nguồn hoặc gói MediaLab do người phụ trách kỹ thuật cung cấp.
2. Giải nén vào thư mục cố định.
3. Bấm đúp `MediaLab.cmd`. Lần đầu nó cài đặt rồi tự mở ứng dụng.
4. Tệp cài đặt tạo môi trường Python 3.12 riêng cho dự án, cài thư viện của quy trình biên tập và tải FFmpeg nếu máy chưa có.
5. Chương trình không tự tải mô hình Whisper lớn và không tự cài CUDA. Việc cài mô hình hoặc CUDA cần được người phụ trách kỹ thuật thống nhất trước.

Mọi việc (biên tập video, video giải bài) làm trong ứng dụng ở `http://127.0.0.1:8760`. Muốn cài lại từ đầu, chạy `scripts\windows\setup.cmd`. Giao diện chỉ chạy trên máy người vận hành; không đưa giao diện này ra Internet hoặc mạng nội bộ.

## Gói bàn giao

Gói video thường nằm trong thư mục dự án:

`projects/<project-id>/renders/package/`

Các thành phần có thể gồm video MP4, phụ đề SRT, ảnh thu nhỏ, nội dung đăng nháp, các video ngắn đã chọn và tệp ghi nhận kết quả kiểm tra. Tên tệp có thể thay đổi theo phiên bản chương trình; hãy dùng đường dẫn hiển thị trong giao diện.

## Sơ đồ Use Case

Sơ đồ dưới đây mô tả các chức năng hiện thuộc MediaLab. Website BHT, hệ thống đăng bài và quy trình thi thử không nằm trong repository này.

```mermaid
flowchart LR
  Trainer((Người giảng))
  Operator((Người vận hành))
  Reviewer((Người duyệt học thuật))
  Maintainer((Người phụ trách kỹ thuật))

  subgraph System["MediaLab"]
    UC1([Bàn giao video và tài liệu])
    UC2([Kiểm tra và sắp xếp tư liệu])
    UC3([Chọn quy trình và tỷ lệ video])
    UC4([Phiên âm và tạo phụ đề])
    UC5([Duyệt đề xuất biên tập])
    UC6([Rà soát thông tin riêng tư])
    UC7([Kết xuất video và kiểm tra chất lượng])
    UC8([Chọn video ngắn và ảnh thu nhỏ])
    UC9([Đóng gói tệp bàn giao])
    UC10([Nhập đề bài và tài liệu, tạo bản nháp])
    UC11([Kiểm tra nguồn, dữ kiện và phép tính])
    UC12([Duyệt lời giảng và phép tính])
    UC13([Dựng video giải thích và kiểm tra tự động])
    UC14([Kiểm tra máy và khắc phục lỗi])
  end

  Trainer --> UC1
  Trainer --> UC10
  Operator --> UC2
  Operator --> UC3
  Operator --> UC4
  Operator --> UC5
  Operator --> UC6
  Operator --> UC7
  Operator --> UC8
  Operator --> UC9
  Operator --> UC10
  Reviewer --> UC5
  Reviewer --> UC7
  Reviewer --> UC11
  Reviewer --> UC12
  Reviewer --> UC13
  Maintainer --> UC14
  UC1 --> UC2
  UC3 --> UC4
  UC4 --> UC5
  UC5 --> UC6
  UC6 --> UC7
  UC7 --> UC8
  UC8 --> UC9
  UC10 --> UC11
  UC11 --> UC12
  UC12 --> UC13
```

## Sơ đồ Sequence

Một dự án có thể đi theo quy trình biên tập video có sẵn hoặc quy trình tạo video giải thích. Hai quy trình có chung nhận diện BHT và một số thành phần kết xuất, nhưng khác nhau về đầu vào và cách kiểm tra nội dung.

```mermaid
sequenceDiagram
  autonumber
  actor Trainer as Người giảng
  actor Operator as Người vận hành
  actor Reviewer as Người duyệt
  participant CMD as MediaLab / CLI
  participant UI as Giao diện duyệt tại máy
  participant Edit as lecture-edit
  participant ASR as Whisper tại máy
  participant Render as FFmpeg / Remotion
  participant Explainer as bht-explainer

  alt Biên tập video có sẵn
    Trainer->>Operator: Bàn giao video, trang chiếu, thứ tự và quyền sử dụng
    Operator->>CMD: Tạo project biên tập với thư mục tư liệu
    CMD->>Edit: python -m lecture edit
    Edit->>Edit: Nhận và kiểm tra thông tin tệp
    Edit-->>UI: Mở dự án và bước cần duyệt
    opt Có mô hình phiên âm đã cài
      Operator->>UI: Chạy phân tích
      UI->>ASR: Gửi âm thanh trên máy
      ASR-->>Edit: Bản chép lời và mốc thời gian
    end
    Edit-->>UI: Đề xuất biên tập và kết quả kiểm tra
    Operator->>UI: Sửa và duyệt dòng thời gian
    Reviewer->>UI: Kiểm tra nội dung, trang chiếu và đoạn bị cắt
    Operator->>UI: Duyệt thông tin riêng tư và logo
    UI->>Edit: Cho phép thực hiện bước tiếp theo
    Edit->>Render: Kết xuất video, phụ đề và nhận diện BHT
    Render-->>Edit: Video và thông tin đầu ra
    Edit->>Edit: Kiểm tra tệp, thời lượng, âm thanh và phụ đề
    Edit-->>UI: Gói bàn giao và các mục cần xem lại
    Operator->>Reviewer: Gửi bản hoàn chỉnh để xem
    Reviewer-->>Operator: Duyệt hoặc yêu cầu sửa
    Note over Operator,Reviewer: Việc đăng bài vẫn do người phụ trách thực hiện bên ngoài MediaLab
  else Tạo video giải thích
    Trainer->>Operator: Bàn giao đề cương, lời giải, tài liệu và nguồn
    Operator->>Explainer: Nhập đề bài và tài liệu bằng dòng lệnh
    Explainer->>Explainer: Đọc tài liệu tại máy, ghi nguồn, tạo bản nháp
    opt Ollama đã được cài và người vận hành chủ động bật
      Explainer->>Explainer: Viết lời giảng nháp bằng mô hình trên máy
    end
    Explainer->>Explainer: Tính lời giải, lập cảnh và phụ đề
    Explainer-->>Operator: Trang duyệt với nguồn, phép tính và kết quả kiểm tra
    Operator->>Reviewer: Gửi bài học và phép tính để duyệt
    Reviewer-->>Operator: Duyệt riêng lời giảng và phép tính
    Operator->>Explainer: Dựng bằng Remotion sau khi được duyệt
    Explainer->>Render: Gửi dữ liệu tới khuôn hình BHT trên Remotion
    Render-->>Explainer: Video đã kết xuất
    Explainer->>Explainer: Kiểm tra bằng FFprobe, giải mã toàn bộ, kiểm tra phụ đề
    Operator->>Reviewer: Nhờ xem hết video và duyệt bản cuối
    Operator->>Explainer: Đóng gói kèm mã băm SHA-256
    Explainer-->>Operator: Video và báo cáo kiểm tra
    Operator->>Reviewer: Gửi toàn bộ video để xác nhận bản cuối
  end
```

## Bộ nhận diện BHT

Tài nguyên đang được cấu hình trong `assets/branding/ban-hoc-tap-httt/`:

- `logo.png`: logo BHT.
- `intro.mp4`: đoạn mở đầu.
- `outro.mp4`: đoạn kết, phát đúng độ dài và âm thanh của tệp. Khi thư mục chưa có tệp này, MediaLab dùng lại `intro.mp4`.
- `brand.yaml`: tên đơn vị, màu sắc, kiểu chữ, giọng đọc, thời lượng và vị trí logo.
- `pronunciation.yaml`: cách đọc ký hiệu và từ viết tắt trong lời thoại.
- `glossary.yaml`: thuật ngữ và cách viết thống nhất.

## Giới hạn cần nhớ

- MediaLab vẫn là bản thử nghiệm nội bộ; chưa được xác nhận sẵn sàng vận hành chính thức.
- Chưa chạy thử đầy đủ trên máy Windows của các thành viên.
- Mô hình Whisper và giọng đọc VieNeu-TTS được tải ở lần cài đầu; mô hình lớn có thể tốn nhiều tài nguyên.
- Kịch bản do Ollama viết có thể sai kiến thức. Video tạo từ câu hỏi ngắn luôn là bản nháp cần người soạn kiểm tra.
- Mốc thời gian phụ đề do nhận dạng giọng nói hoặc ước lượng từ lời giảng cần được người xem kiểm tra và sửa.
- Đề xuất video ngắn dựa trên từ khóa và mốc thời gian, chưa hiểu đầy đủ ngữ cảnh học thuật.
- Tính năng che thông tin chỉ hỗ trợ rà soát, không bảo đảm đã ẩn danh.
- MediaLab không tự đăng YouTube, TikTok, Facebook hoặc website BHT.
- Website BHT và kho tài liệu trực tuyến là hệ thống riêng; chưa được kết nối với MediaLab.

## Tài liệu liên quan

- [Bàn giao MediaLab cho Ban Học tập](docs/BAN_GIAO_MEDIALAB.md): repo có gì, ai làm gì, sơ đồ use case và sequence chi tiết
- [Quy chuẩn video giải bài và video lý thuyết](docs/QUY_CHUAN_VIDEO_BHT.md)
- [Hướng dẫn viết đề bài và lời dặn](docs/HUONG_DAN_VIET_DE_BAI.md)
- [Hướng dẫn người giảng ghi hình và bàn giao](docs/TRAINER_QUICKSTART_BHT.md)
- [Hướng dẫn người vận hành thuộc Ban Truyền thông](docs/MEDIALAB_OPERATOR_GUIDE.md)
- [Hướng dẫn sử dụng](docs/USER_GUIDE_BHT.md)
- [Danh sách kiểm tra trước khi đăng](docs/CHECKLIST_TRUOC_KHI_DANG.md)
- [Quyết định kiến trúc](docs/QUYET_DINH_KIEN_TRUC.md)
- [Khắc phục sự cố](docs/KHAC_PHUC_SU_CO.md)
- [Giới hạn đã biết](docs/engineering/KNOWN_LIMITATIONS.md)
