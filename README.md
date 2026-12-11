# MediaLab

MediaLab là bộ công cụ hậu kỳ video phục vụ Ban Học tập – Khoa Hệ thống Thông tin, UIT. Giai đoạn sử dụng đầu tiên dành cho thành viên Ban Truyền thông: nhận video do Trainer bàn giao, rà soát nội dung, biên tập, xuất bản nháp và đóng gói file.

Repository: https://github.com/VietGamer-UIT/BHT-HTTT-MediaLab

**Trạng thái:** Beta / pilot nội bộ có kiểm soát. Phase 5 đã được tích hợp vào `main`; hệ thống chưa được nghiệm thu trên nhiều máy Windows và chưa có xác nhận chất lượng từ một đợt pilot đầy đủ.

## MediaLab hiện có những workflow nào?

### 1. Biên tập video có sẵn — `lecture-edit`

Đây là workflow nên dùng trước. Operator đưa một video hoặc thư mục source vào MediaLab. Công cụ kiểm tra file, phân tích tiếng nói, tạo đề xuất cắt, mở giao diện để người dùng duyệt, render và tạo gói đầu ra.

Các bước chính:

1. Nhận video, ảnh và tài liệu đi kèm; kiểm tra codec, thời lượng, khung hình và audio.
2. Sắp xếp thứ tự source. Nếu có nhiều video, xác nhận chúng thuộc cùng một bài/chương.
3. Chọn workflow và tỷ lệ đầu ra: Auto, 16:9, 9:16 hoặc 1:1.
4. Phân tích tiếng nói bằng mô hình Whisper local đã cài trên máy.
5. Xem lại transcript và đề xuất cắt. Người dùng quyết định giữ, cắt hoặc tua nhanh từng đoạn.
6. Rà soát quyền riêng tư và logo.
7. Render, kiểm tra file, phụ đề và âm thanh.
8. Duyệt từng clip ngắn, thumbnail và gói đầu ra.

Các khoảng dừng để đọc slide, xem công thức, theo dõi animation hoặc nghe giải thích phải được giữ. Đoạn im lặng dài trong bài giảng được đưa ra để người dùng xem lại, không tự động xem là phần thừa. Khi tua nhanh, hình ảnh được giữ nhưng âm thanh của đoạn đó không được giữ theo cách render hiện tại.

### 2. Tạo video giải thích — `bht-explainer`

Workflow này dành cho giai đoạn tiếp theo: video giảng lý thuyết, giải bài tập hoặc giải thích nguyên lý theo một bộ nhận diện thống nhất.

Đầu vào hiện tại là lesson JSON có cấu trúc, gồm lời thuyết minh, mục tiêu học tập, dữ kiện, nguồn tham khảo, biểu đồ, tài sản hình ảnh và lựa chọn giọng đọc. Pipeline kiểm tra dữ liệu rồi dựng các cảnh bằng Remotion.

Hiện tại workflow này:

- Hỗ trợ tỷ lệ 9:16, 16:9 và 1:1.
- Dùng audio do thành viên cung cấp, giọng Piper tiếng Việt chạy local hoặc bản xem trước không lời.
- Yêu cầu duyệt nội dung trước khi render.
- Dùng số liệu biểu đồ từ dữ liệu đầu vào; không tự tạo số liệu hoặc nguồn.
- Chỉ có adapter render BHT cho Remotion. HyperFrames và FFmpeg chưa phải adapter thay thế của workflow này.

MediaLab chưa tự đọc một giáo trình bất kỳ rồi tạo ra bài giảng đã được xác minh. Người soạn vẫn phải chuẩn bị và duyệt lesson JSON.

## Cài đặt trên Windows

Yêu cầu ban đầu: Windows 10/11 64-bit, ít nhất 6 GB dung lượng trống và Internet để tải công cụ cần thiết.

1. Tải mã nguồn hoặc gói MediaLab đã được Ban kỹ thuật duyệt.
2. Giải nén vào thư mục cố định.
3. Chạy `setup.cmd` và chờ thông báo hoàn tất.
4. `setup.cmd` tạo môi trường Python 3.12 riêng cho dự án, cài thư viện của workflow lecture và tải FFmpeg nếu máy chưa có.
5. Script không tự tải mô hình Whisper lớn và không tự cài CUDA. Việc cài model hoặc CUDA cần được người phụ trách kỹ thuật thống nhất trước.

Để mở một project, kéo video hoặc thư mục source vào `edit.cmd`. Giao diện review chạy trên chính máy Operator tại địa chỉ loopback; không đưa giao diện này ra Internet hoặc mạng LAN.

## Gói đầu ra

Gói biên tập nằm trong thư mục project, thường ở:

`projects/<project-id>/renders/package/`

Các thành phần có thể gồm:

- `video.mp4`: video đã render.
- `video.srt`: phụ đề.
- `thumbnail.jpg`: thumbnail được đề xuất.
- `noi-dung-dang.txt`: tiêu đề, mô tả và nội dung đăng nháp.
- `clips/`: các clip ngắn đã được chọn và render.
- Manifest/QA: thông tin file, timeline và kết quả kiểm tra.

Tên file có thể thay đổi theo phiên bản workflow và trạng thái project. Hãy dùng đường dẫn được hiển thị trong giao diện.

## Sơ đồ Use Case

Sơ đồ dưới đây mô tả các chức năng đang thuộc phạm vi MediaLab. Website BHT, hệ thống đăng bài và quy trình thi thử TOEIC không nằm trong repository này.

```mermaid
flowchart LR
  Trainer((Trainer))
  Operator((Operator Ban Truyền thông))
  Reviewer((Người duyệt học thuật))
  Maintainer((Người phụ trách kỹ thuật))

  subgraph System["MediaLab"]
    UC1([Bàn giao video và tài liệu])
    UC2([Kiểm tra và sắp xếp source])
    UC3([Chọn workflow và tỷ lệ video])
    UC4([Phiên âm và tạo phụ đề])
    UC5([Duyệt đề xuất cắt])
    UC6([Rà soát quyền riêng tư])
    UC7([Render video và kiểm tra chất lượng])
    UC8([Chọn clip ngắn và thumbnail])
    UC9([Đóng gói file đầu ra])
    UC10([Chuẩn bị lesson JSON])
    UC11([Kiểm tra nguồn và dữ kiện])
    UC12([Duyệt lời giảng])
    UC13([Dựng video giải thích bằng Remotion])
    UC14([Kiểm tra môi trường và khắc phục lỗi])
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

Một project có thể đi theo workflow biên tập video có sẵn hoặc workflow tạo video giải thích. Hai workflow dùng chung thương hiệu và một số thành phần render, nhưng không dùng chung đầu vào hay bộ kiểm tra nội dung.

```mermaid
sequenceDiagram
  autonumber
  actor Trainer
  actor Operator as Operator Truyền thông
  actor Reviewer as Người duyệt
  participant CMD as edit.cmd / CLI
  participant UI as Giao diện review local
  participant Edit as lecture-edit
  participant ASR as Whisper local
  participant Render as FFmpeg / Remotion
  participant Explainer as bht-explainer

  alt Biên tập video source
    Trainer->>Operator: Bàn giao video, slide, thứ tự và quyền sử dụng
    Operator->>CMD: Mở edit.cmd với folder source
    CMD->>Edit: python -m lecture edit
    Edit->>Edit: Ingest và kiểm tra metadata
    Edit-->>UI: Mở project và bước cần duyệt
    opt Có model phiên âm local
      Operator->>UI: Chạy phân tích
      UI->>ASR: Gửi audio local
      ASR-->>Edit: Transcript và timestamp
    end
    Edit-->>UI: Đề xuất cắt và thông tin QA
    Operator->>UI: Sửa và duyệt timeline
    Reviewer->>UI: Kiểm tra nội dung, slide và đoạn bị cắt
    Operator->>UI: Duyệt privacy và lựa chọn logo
    UI->>Edit: Cho phép chạy bước kế tiếp
    Edit->>Render: Render timeline, phụ đề và nhận diện BHT
    Render-->>Edit: Video và metadata đầu ra
    Edit->>Edit: Decode, stream, thời lượng, audio và subtitle QA
    Edit-->>UI: Package và các mục còn cần người xem
    Operator->>Reviewer: Gửi bản hoàn chỉnh để xem toàn bộ
    Reviewer-->>Operator: Duyệt hoặc yêu cầu sửa
    Note over Operator,Reviewer: Đăng lên nền tảng vẫn là thao tác thủ công ngoài MediaLab
  else Tạo video giải thích
    Trainer->>Operator: Bàn giao đề cương, lời giải, tài liệu và nguồn
    Operator->>Explainer: Chuẩn bị lesson JSON
    Explainer->>Explainer: Kiểm tra schema, nguồn, dữ kiện và biểu đồ
    Explainer-->>Operator: Scene plan, phụ đề và báo cáo chuẩn bị
    Operator->>Reviewer: Gửi lời giảng và scene plan
    Reviewer-->>Operator: Duyệt nội dung
    Operator->>Explainer: Chạy render với script đã duyệt
    Explainer->>Render: Gửi payload tới BHT Remotion composition
    Render-->>Explainer: Video kết xuất
    Explainer->>Explainer: Kiểm tra file, thời lượng và cue phụ đề
    Explainer-->>Operator: Video và báo cáo QA
    Operator->>Reviewer: Xem toàn bộ video và xác nhận bản cuối
  end
```

## Bộ nhận diện BHT

Tài sản đang được cấu hình trong `assets/branding/ban-hoc-tap-httt/`:

- `logo.png`: logo BHT.
- `intro.mp4`: video nhận diện đang được cấu hình cho intro và cả outro.
- `brand.yaml`: màu sắc, font, watermark, thời lượng và giọng đọc mặc định.
- `glossary.yaml`: các thuật ngữ và alias dùng cho xử lý nội dung.

Hiện chưa có file outro riêng; profile dùng cùng `intro.mp4` cho cả đầu và cuối video. Nếu BHT muốn outro có lời cảm ơn hoặc chuyển động riêng, cần cung cấp asset outro và cập nhật brand profile sau khi duyệt.

## Giới hạn cần nhớ

- Beta/controlled pilot; chưa có xác nhận production-ready.
- Chưa nghiệm thu đầy đủ trên máy Windows thực tế của các thành viên.
- Mô hình Whisper và TTS local cần được cài trước; cấu hình model lớn có thể tốn tài nguyên.
- Timestamp phụ đề do ASR hoặc ước lượng từ script cần người nghe/xem và sửa.
- Đề xuất Shorts dựa trên heuristic, không hiểu đầy đủ ngữ cảnh học thuật.
- Tính năng che thông tin là hỗ trợ rà soát, không bảo đảm ẩn danh.
- Không tự đăng YouTube, TikTok, Facebook hoặc website BHT.
- Website BHT và kho tài liệu trực tuyến là hệ thống riêng; chưa có tích hợp trong MediaLab.

## Tài liệu cho thành viên và người phát triển

- [Hướng dẫn Trainer ghi hình và bàn giao](docs/TRAINER_QUICKSTART_BHT.md)
- [Hướng dẫn Operator Ban Truyền thông](docs/MEDIALAB_OPERATOR_GUIDE.md)
- [Hướng dẫn sử dụng](docs/USER_GUIDE_BHT.md)
- [Checklist trước khi đăng](docs/CHECKLIST_TRUOC_KHI_DANG.md)
- [Kế hoạch pilot nội bộ](docs/PILOT_NOI_BO.md)
- [Kế hoạch video CK1 và các hoạt động sắp tới](docs/KE_HOACH_VIDEO_CK1_2026-2027.md)
- [Context dành cho ChatGPT và thành viên mới](docs/BHT_CONTEXT.md)
- [Báo cáo audit repository](docs/BAO_CAO_AUDIT_MEDIALAB.md)
- [Đánh giá mức độ sẵn sàng](docs/engineering/PRODUCTION_READINESS.md)
- [Báo cáo kiểm thử mới nhất](docs/engineering/FINAL_TEST_REPORT.md)

