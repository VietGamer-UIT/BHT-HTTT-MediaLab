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

Trang duyệt chạy trong trình duyệt trên chính máy đó, chia thành bảy bước: Chọn video, Máy phân tích, Xem chỗ cắt, Che riêng tư, Xem bản dựng, Clip ngắn, Gói đăng. Máy tự làm phần nặng và dừng ở bước cần người xem.

Những khoảng dừng để đọc trang chiếu, xem công thức, theo dõi hình động hoặc nghe giải thích phải được giữ. Đoạn im lặng dài trong bài giảng được đưa ra để người vận hành xem lại, không tự động coi là phần thừa. Khi tua nhanh, hình ảnh được giữ nhưng âm thanh của đoạn đó không được giữ theo cách kết xuất hiện tại.

### 2. Tạo video giải thích — `bht-explainer`

Đây là hướng phát triển tiếp theo: tạo video giảng lý thuyết, giải bài tập hoặc giải thích nguyên lý theo nhận diện của BHT HTTT.

Hiện tại, đầu vào vẫn là tệp bài học JSON đã được chuẩn bị, gồm lời giảng, mục tiêu học tập, dữ kiện, nguồn tham khảo, biểu đồ, tài nguyên hình ảnh và cách đọc. Chương trình kiểm tra dữ liệu rồi dựng cảnh bằng Remotion.

Bản hiện tại:

- Hỗ trợ tỷ lệ 9:16, 16:9 và 1:1.
- Dùng âm thanh do thành viên cung cấp, giọng Piper tiếng Việt cài trên máy hoặc bản xem trước không lời.
- Yêu cầu người có trách nhiệm duyệt lời giảng trước khi kết xuất.
- Lấy số liệu biểu đồ từ dữ liệu đầu vào, không tự tạo số liệu hoặc nguồn.
- Chỉ có bộ kết xuất BHT dành cho Remotion; chưa có bộ thay thế bằng HyperFrames hoặc FFmpeg.

MediaLab chưa thể nhận một câu lệnh bất kỳ rồi tự tạo ngay một bài giảng hoàn chỉnh. Người soạn vẫn phải chuẩn bị tệp bài học có cấu trúc và duyệt nội dung.

## Mục tiêu phát triển tiếp theo

Mục tiêu là nhập một đề bài bằng văn bản rồi nhận được video hoàn chỉnh mang nhận diện BHT HTTT. Video cần có lời giải thích từng bước, công thức hoặc sơ đồ phù hợp, lời đọc tiếng Việt, phụ đề, logo, đoạn mở đầu và đoạn kết.

Ví dụ bài toán dùng để kiểm tra sau này là bài tính độ trễ truyền và độ trễ lan truyền trong mạng máy tính. Với dữ kiện tốc độ truyền 20 Mbps, khoảng cách 300 km, tốc độ lan truyền (3 × 10^8) m/s và tổng độ trễ 5 ms, kết quả cần trình bày là độ trễ lan truyền 1 ms, độ trễ truyền 4 ms và kích thước gói tin 80.000 bit, tương đương 10 kB.

Một video đạt yêu cầu phải giải thích ý nghĩa đại lượng, nêu công thức, thay số có đơn vị, trình bày đáp án và kiểm tra kết quả. Đây là mục tiêu cần xây dựng và kiểm thử, chưa phải chức năng đã hoàn thành.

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
    UC10([Chuẩn bị tệp bài học])
    UC11([Kiểm tra nguồn và dữ kiện])
    UC12([Duyệt lời giảng])
    UC13([Dựng video giải thích bằng Remotion])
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
    Operator->>Explainer: Chuẩn bị tệp bài học JSON
    Explainer->>Explainer: Kiểm tra cấu trúc, nguồn, dữ kiện và biểu đồ
    Explainer-->>Operator: Kế hoạch cảnh, phụ đề và báo cáo chuẩn bị
    Operator->>Reviewer: Gửi lời giảng và kế hoạch cảnh
    Reviewer-->>Operator: Duyệt nội dung
    Operator->>Explainer: Chạy kết xuất với lời giảng đã duyệt
    Explainer->>Render: Gửi dữ liệu tới khuôn hình BHT trên Remotion
    Render-->>Explainer: Video đã kết xuất
    Explainer->>Explainer: Kiểm tra tệp, thời lượng và phụ đề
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

- [Bàn giao MediaLab cho Ban Học tập](docs/BAN_GIAO_MEDIALAB.md): repo có gì, ai làm gì, sơ đồ use case và sequence chi tiết
- [Quy chuẩn video giải bài và video lý thuyết](docs/QUY_CHUAN_VIDEO_BHT.md)
- [Hướng dẫn viết đề bài và lời dặn](docs/HUONG_DAN_VIET_DE_BAI.md)
- [Hướng dẫn người giảng ghi hình và bàn giao](docs/TRAINER_QUICKSTART_BHT.md)
- [Hướng dẫn người vận hành thuộc Ban Truyền thông](docs/MEDIALAB_OPERATOR_GUIDE.md)
- [Hướng dẫn sử dụng](docs/USER_GUIDE_BHT.md)
- [Danh sách kiểm tra trước khi đăng](docs/CHECKLIST_TRUOC_KHI_DANG.md)
- [Kế hoạch thử nghiệm nội bộ](docs/PILOT_NOI_BO.md)
- [Thông tin dự án dành cho ChatGPT và thành viên mới](docs/BHT_CONTEXT.md)
- [Báo cáo kiểm tra repository](docs/BAO_CAO_AUDIT_MEDIALAB.md)
- [Đánh giá mức độ sẵn sàng](docs/engineering/PRODUCTION_READINESS.md)
- [Báo cáo kiểm thử](docs/engineering/FINAL_TEST_REPORT.md)
