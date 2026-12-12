# MediaLab

MediaLab là bộ công cụ hỗ trợ Ban Học tập – Khoa Hệ thống Thông tin, Trường Đại học Công nghệ Thông tin làm video. Trước mắt, thành viên Ban Truyền thông dùng chương trình để nhận tư liệu từ người giảng, biên tập, kiểm tra và đóng gói video.

**Tình trạng:** bản thử nghiệm nội bộ. Phase 5 đã có trong nhánh `main`, nhưng MediaLab chưa được chạy thử đầy đủ trên máy Windows của các thành viên và chưa có bài giảng thật được BHT cho phép sử dụng để nghiệm thu.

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

Những khoảng dừng để đọc trang chiếu, xem công thức, theo dõi hình động hoặc nghe giải thích phải được giữ. Đoạn im lặng dài trong bài giảng được đưa ra để người vận hành xem lại, không tự động coi là phần thừa. Khi tua nhanh, hình ảnh được giữ nhưng âm thanh của đoạn đó không được giữ theo cách kết xuất hiện tại.

### 2. Tạo video giải thích — `bht-explainer`

Phase 2 bổ sung quy trình nhập đề bài/tài liệu tại máy để tạo **lesson draft có truy xuất nguồn**, chuẩn bị cảnh, duyệt nội dung, kết xuất bằng Remotion và đóng gói bàn giao. Đây là quy trình riêng, không thay thế hoặc sửa `lecture-edit`.

**Đầu vào được hỗ trợ**

- Prompt văn bản và tài liệu có lớp văn bản như PDF, DOCX/DOCM, PPTX/PPTM, ODT, TXT, Markdown, RST, TeX, CSV/TSV, JSON, YAML, SRT/VTT, RTF và HTML thông qua bộ trích xuất hiện có.
- Mỗi nguồn được ghi nhận bằng source ID và locator trang/slide khi có. Tài liệu gốc không được sao chép vào export bundle.
- OCR cho ảnh và scanned PDF là opt-in bằng `--ocr`; yêu cầu Tesseract, Vietnamese/English traineddata và Poppler đã cài sẵn. Scanned PDF chỉ xử lý tối đa 10 trang đầu. Không tự tải binary hoặc model.

**Sinh bản nháp và xử lý nội dung**

- Không dùng local Ollama thì hệ thống tạo scaffold có liên kết nguồn, không giả nhận đó là lời giảng hoàn chỉnh.
- Có thể bật `--use-ollama` để tạo lời giảng nháp bằng model đã cài sẵn. Ollama chỉ được gọi qua loopback; không pull model, không truy cập endpoint remote và không có cloud fallback. Nội dung model tạo luôn cần người kiểm tra.
- Các worked example Network Delay, FIFO/OPT/LRU và Banker được tính bằng Python deterministic engine. Remotion chỉ hiển thị kết quả đã tính; script và phép tính có hai bước duyệt riêng.
- Giọng mặc định là Piper tiếng Việt theo BHT brand profile và phải được cài sẵn. Không có model/CLI thì pipeline dừng; chỉ dùng `--voice-mode silent` khi chủ đích tạo video không lời.
- WhisperX alignment tiếng Việt chạy offline là tùy chọn khi thư viện và model đã cache. Nếu không có, phụ đề giữ timing ước lượng và ghi rõ giới hạn; người duyệt vẫn phải nghe/xem và sửa phụ đề.

**Review, render và export**

- Review UI chỉ bind `127.0.0.1`, hiển thị lesson, nguồn, phép tính, scene plan, QA, video preview và SRT.
- Script và calculation approval phải được ghi nhận trước khi render. Sau render, người duyệt phải hoàn thành checklist final review; trạng thái cuối gắn SHA-256 của lesson và MP4.
- Machine QA dùng FFprobe và FFmpeg full decode, kiểm tra stream, độ phân giải, thời lượng, âm thanh và phụ đề. Machine QA không thay thế review học thuật hoặc xem hết video.
- Export bundle gồm MP4, thumbnail, lesson, nguồn, phép tính, scene plan, captions/SRT, QA, manifest, review, metadata và SHA-256 inventory. Không copy tài liệu nguồn, không tự upload hoặc publish.

**Lệnh bắt đầu trên Windows**

```powershell
python -m tools.video.bht_prompt_to_video --prompt "Giải thích chủ đề cần dạy" --input "D:\\BHT\\lesson.pdf" --input "D:\\BHT\\slides.pptx" --output "D:\\BHT\\lesson.mp4" --artifacts-dir "D:\\BHT\\artifacts"
```

Muốn dùng model Ollama đã cài sẵn, thêm `--use-ollama --ollama-model qwen3:4b`. Muốn OCR tài liệu scan, thêm `--ocr`. Chỉ bỏ lời đọc khi chủ đích bằng `--voice-mode silent`.

Sau khi chỉnh và duyệt lesson tại review UI, kết xuất bằng lệnh:

```powershell
python -m tools.video.bht_explainer_pipeline "D:\\BHT\\artifacts\\lesson.json" --output "D:\\BHT\\lesson.mp4" --artifacts-dir "D:\\BHT\\artifacts" --render-runtime remotion --render
```

Mở review UI bằng `python -m tools.video.bht_review_server --lesson "D:\\BHT\\artifacts\\lesson.json" --artifacts-dir "D:\\BHT\\artifacts"`; tạo bundle sau final review bằng `python -m tools.video.bht_export --artifacts-dir "D:\\BHT\\artifacts" --video "D:\\BHT\\lesson.mp4"`.

Pipeline không tự tạo kiến thức có nguồn đáng tin cậy từ một câu lệnh bất kỳ. Người soạn vẫn chịu trách nhiệm xác minh fact, nguồn, công thức, thuật ngữ, quyền sử dụng, narration và timing phụ đề; chỉ người có trách nhiệm mới được duyệt bản cuối.
## Cài đặt trên Windows

Yêu cầu ban đầu: Windows 10/11 64-bit, ít nhất 6 GB dung lượng trống và có Internet trong lần cài đầu.

1. Tải mã nguồn hoặc gói MediaLab do người phụ trách kỹ thuật cung cấp.
2. Giải nén vào thư mục cố định.
3. Chạy `setup.cmd` và chờ thông báo hoàn tất.
4. Tệp cài đặt tạo môi trường Python 3.12 riêng cho dự án, cài thư viện của quy trình biên tập và tải FFmpeg nếu máy chưa có.
5. Chương trình không tự tải mô hình Whisper lớn và không tự cài CUDA. Việc cài mô hình hoặc CUDA cần được người phụ trách kỹ thuật thống nhất trước.

Để mở một dự án, kéo video hoặc thư mục tư liệu vào `edit.cmd`. Giao diện duyệt chỉ chạy trên máy người vận hành; không đưa giao diện này ra Internet hoặc mạng nội bộ.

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
    UC10([Nhập prompt và tài liệu tạo lesson draft])
    UC11([Kiểm tra nguồn, dữ kiện và phép tính])
    UC12([Duyệt lời giảng và phép tính])
    UC13([Dựng video giải thích và QA bằng Remotion])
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
  participant CMD as edit.cmd / CLI
  participant UI as Giao diện duyệt tại máy
  participant Edit as lecture-edit
  participant ASR as Whisper tại máy
  participant Render as FFmpeg / Remotion
  participant Explainer as bht-explainer

  alt Biên tập video có sẵn
    Trainer->>Operator: Bàn giao video, trang chiếu, thứ tự và quyền sử dụng
    Operator->>CMD: Mở edit.cmd với thư mục tư liệu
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
    Operator->>Explainer: Nhập prompt/tài liệu bằng CLI
    Explainer->>Explainer: Trích xuất offline, lập source registry và lesson draft
    opt Ollama đã được cài và người vận hành chủ động bật
      Explainer->>Explainer: Tạo narration draft qua loopback local
    end
    Explainer->>Explainer: Tính worked examples, lập cảnh và phụ đề
    Explainer-->>Operator: Review UI, nguồn, phép tính và QA chuẩn bị
    Operator->>Reviewer: Gửi lesson và phép tính để duyệt
    Reviewer-->>Operator: Duyệt riêng script và calculations
    Operator->>Explainer: Render bằng Remotion sau approval
    Explainer->>Render: Gửi dữ liệu tới khuôn hình BHT trên Remotion
    Render-->>Explainer: Video đã kết xuất
    Explainer->>Explainer: FFprobe, full decode và kiểm tra phụ đề
    Operator->>Reviewer: Xem hết video và xác nhận final review
    Operator->>Explainer: Tạo export bundle có SHA-256
    Explainer-->>Operator: Video và báo cáo kiểm tra
    Operator->>Reviewer: Gửi toàn bộ video để xác nhận bản cuối
  end
```

## Bộ nhận diện BHT

Tài nguyên đang được cấu hình trong `assets/branding/ban-hoc-tap-httt/`:

- `logo.png`: logo BHT.
- `intro.mp4`: video nhận diện đang được dùng cho cả đoạn mở đầu và đoạn kết.
- `brand.yaml`: tên đơn vị, màu sắc, kiểu chữ, thời lượng và vị trí logo.
- `glossary.yaml`: thuật ngữ và cách viết thống nhất.

Chưa có tệp đoạn kết riêng. Nếu BHT muốn đoạn kết khác đoạn mở đầu, cần bổ sung video đã được duyệt rồi cập nhật cấu hình.

## Giới hạn cần nhớ

- MediaLab vẫn là bản thử nghiệm nội bộ; chưa được xác nhận sẵn sàng vận hành chính thức.
- Chưa chạy thử đầy đủ trên máy Windows của các thành viên.
- Mô hình Whisper và Piper cần được cài trước; mô hình lớn có thể tốn nhiều tài nguyên.
- Mốc thời gian phụ đề do nhận dạng giọng nói hoặc ước lượng từ lời giảng cần được người xem kiểm tra và sửa.
- Đề xuất video ngắn dựa trên từ khóa và mốc thời gian, chưa hiểu đầy đủ ngữ cảnh học thuật.
- Tính năng che thông tin chỉ hỗ trợ rà soát, không bảo đảm đã ẩn danh.
- MediaLab không tự đăng YouTube, TikTok, Facebook hoặc website BHT.
- Website BHT và kho tài liệu trực tuyến là hệ thống riêng; chưa được kết nối với MediaLab.

## Tài liệu liên quan

- [Hướng dẫn người giảng ghi hình và bàn giao](docs/TRAINER_QUICKSTART_BHT.md)
- [Hướng dẫn người vận hành thuộc Ban Truyền thông](docs/MEDIALAB_OPERATOR_GUIDE.md)
- [Hướng dẫn sử dụng](docs/USER_GUIDE_BHT.md)
- [Danh sách kiểm tra trước khi đăng](docs/CHECKLIST_TRUOC_KHI_DANG.md)
- [Kế hoạch thử nghiệm nội bộ](docs/PILOT_NOI_BO.md)
- [Thông tin dự án dành cho ChatGPT và thành viên mới](docs/BHT_CONTEXT.md)
- [Báo cáo kiểm tra repository](docs/BAO_CAO_AUDIT_MEDIALAB.md)
- [Đánh giá mức độ sẵn sàng](docs/engineering/PRODUCTION_READINESS.md)
- [Báo cáo kiểm thử](docs/engineering/FINAL_TEST_REPORT.md)
