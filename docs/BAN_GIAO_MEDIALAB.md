# Bàn giao MediaLab cho Ban Học tập

Tài liệu này dành cho thành viên Ban Học tập Khoa Hệ thống Thông tin nhận lại MediaLab. Đọc xong, bạn biết repo có những gì, ai phụ trách việc gì, một video đi qua những bước nào và việc nào còn dang dở.

## 1. MediaLab là gì

MediaLab là công cụ làm video của Ban Học tập. Mã nguồn phát triển tiếp từ [OpenMontage](https://github.com/calesthio/OpenMontage) và giữ giấy phép AGPL-3.0 của dự án gốc. Mọi bước đều chạy trên máy người dùng: video, kịch bản và tài liệu không được gửi lên dịch vụ nào.

MediaLab có hai quy trình:

- **Biên tập video có sẵn** (`lecture-edit`): nhận video đã quay, đề xuất chỗ cắt, che thông tin riêng tư, dựng bản hoàn chỉnh có logo, intro, outro, phụ đề, rồi xuất gói đăng.
- **Tạo video giải bài** (`bht-explainer`): nhận một câu hỏi ngắn, đề bài hoặc tài liệu, tính lời giải khi có số liệu, rồi dựng video giải thích theo khuôn BHT với giọng nam đọc tiếng Việt, linh vật MediaLab và phụ đề. Mặc định khung dọc 9:16.

Cả hai quy trình mở từ một ứng dụng chung: bấm đúp `MediaLab.cmd`, trình duyệt mở `http://127.0.0.1:8760`.

## 2. Trong repo có gì

| Thư mục hoặc tệp | Dùng để làm gì |
|---|---|
| `MediaLab.cmd` | Thao tác duy nhất: lần đầu tự cài đặt, sau đó mở ứng dụng tại `http://127.0.0.1:8760` |
| `scripts/windows/` | `setup.cmd` cài lại từ đầu, `kiem-tra-may.ps1` xem cấu hình máy, `dung-series-ch8.cmd` dựng ba video mẫu |
| `lecture/` | Quy trình biên tập video có sẵn. `review.html` là trang duyệt, `server.py` là máy chủ chạy tại máy |
| `tools/video/` | Quy trình tạo video giải bài: đọc tài liệu, tính lời giải, dựng, kiểm tra và đóng gói |
| `remotion-composer/` | Khuôn hình video giải bài viết bằng Remotion |
| `assets/branding/ban-hoc-tap-httt/` | Logo, video intro và tệp `brand.yaml` cấu hình nhận diện |
| `pipeline_defs/`, `styles/`, `schemas/` | Khai báo các bước, phong cách hình ảnh và cấu trúc tệp bài học |
| `tests/`, `.github/workflows/` | Kiểm thử tự động và cấu hình CI chạy trên GitHub |
| `docs/` | Hướng dẫn cho người giảng, người vận hành và người phụ trách kỹ thuật |

## 3. Ai làm việc gì

| Vai trò | Việc chính |
|---|---|
| Người giảng | Quay video hoặc soạn đề bài, gửi kèm slide, kịch bản và giấy đồng ý đăng |
| Người vận hành | Chạy MediaLab, duyệt từng bước trên trang duyệt, xuất gói đăng |
| Người duyệt học thuật | Kiểm tra nội dung, công thức, phép tính và thuật ngữ trước khi đăng |
| Người phụ trách kỹ thuật | Cài máy, sửa lỗi, xem và gộp PR, cập nhật tài liệu |

Một người có thể giữ nhiều vai trò. Riêng việc duyệt học thuật nên giao cho người không trực tiếp dựng video đó, để có thêm một người đọc lại.

## 4. Sơ đồ use case

Hai quy trình có người dùng và việc khác nhau nên được vẽ thành hai sơ đồ. Mũi tên liền nối vai trò với việc họ làm. Mũi tên đứt nét có nhãn "bao gồm" là việc máy tự làm bên trong một việc khác.

### Biên tập video có sẵn

```mermaid
flowchart LR
  subgraph NG[" "]
    direction TB
    KT((Người phụ trách<br/>kỹ thuật))
    GV((Người giảng))
    VH((Người vận hành))
    DH((Người duyệt<br/>học thuật))
  end

  subgraph BT["MediaLab: biên tập video có sẵn"]
    direction TB
    U0([Kiểm tra máy trước khi chạy])
    U1([Gửi video, slide và kịch bản])
    U2([Chọn kiểu video, khung hình, mức cắt])
    U3([Phân tích lời nói và hình ảnh])
    U4([Xem và sửa chỗ cắt])
    U5([Che thông tin riêng tư])
    U6([Xem bản dựng])
    U7([Kiểm tra video tự động])
    U8([Chọn clip ngắn])
    U9([Xuất gói đăng])
  end

  KT --> U0
  GV --> U1
  VH --> U2
  VH --> U4
  VH --> U5
  VH --> U6
  VH --> U8
  VH --> U9
  DH --> U4
  DH --> U6
  U2 -.->|bao gồm| U3
  U6 -.->|bao gồm| U7
  style NG fill:none,stroke:none
```

### Tạo video giải bài

```mermaid
flowchart LR
  subgraph NG[" "]
    direction TB
    NS((Người soạn))
    DH((Người duyệt<br/>học thuật))
    VH((Người vận hành))
  end

  subgraph GB["MediaLab: tạo video giải bài"]
    direction TB
    G1([Nhập đề bài và tài liệu])
    G2([Tính lời giải từng bước])
    G3([Viết lại lời giảng])
    G4([Duyệt lời giảng])
    G5([Duyệt phép tính])
    G6([Dựng video giải bài])
    G7([Kiểm tra video tự động])
    G8([Duyệt bản cuối])
    G9([Đóng gói bàn giao])
  end

  NS --> G1
  NS --> G3
  DH --> G4
  DH --> G5
  DH --> G8
  VH --> G6
  VH --> G9
  G1 -.->|bao gồm| G2
  G6 -.->|bao gồm| G7
  style NG fill:none,stroke:none
```

## 5. Sơ đồ sequence: biên tập video có sẵn

Sơ đồ đi theo đúng bảy bước trên trang duyệt: Chọn video, Máy phân tích, Xem chỗ cắt, Che riêng tư, Xem bản dựng, Clip ngắn, Gói đăng.

```mermaid
sequenceDiagram
  autonumber
  actor VH as Người vận hành
  actor DH as Người duyệt học thuật
  participant CMD as MediaLab
  participant WEB as Trang duyệt
  participant SV as Máy chủ tại máy (127.0.0.1)
  participant XL as Bộ xử lý lecture-edit
  participant CC as FFmpeg và Whisper

  VH->>CMD: Kéo video hoặc thư mục tư liệu vào
  CMD->>XL: Tạo dự án, đọc thông tin từng tệp
  CMD->>SV: Mở máy chủ duyệt
  SV-->>WEB: Mở trang ở bước Chọn video
  VH->>WEB: Chọn kiểu video, khung hình, mức cắt, xác nhận được phép đăng
  WEB->>SV: Lưu lựa chọn và bấm Bắt đầu phân tích
  SV->>XL: Chạy tới bước cần người xem tiếp theo
  XL->>CC: Nối video, tách tiếng, phiên âm, xem hình
  loop Mỗi 1,5 giây khi máy đang làm
    WEB->>SV: Hỏi tiến độ
    SV-->>WEB: Phần trăm và dòng đang chạy
  end
  XL-->>SV: Đề xuất chỗ cắt, dừng chờ người xem
  SV-->>WEB: Hiện bước Xem chỗ cắt
  VH->>WEB: Nghe từng đoạn, chọn Giữ, Bỏ hoặc Tua nhanh
  DH->>WEB: Xem lại các đoạn bị bỏ có mất ý nào không
  WEB->>SV: Đồng ý chỗ cắt
  opt Đã bật Che mặt người tham gia
    SV-->>WEB: Hiện bước Che riêng tư
    VH->>WEB: Sửa ô che mặt, vẽ thêm ô che tên
    WEB->>SV: Duyệt vùng che và dựng video
  end
  SV->>XL: Dựng video
  XL->>CC: Ghép đoạn giữ lại, chèn intro, logo, outro, phụ đề
  XL->>CC: Kiểm tra thời lượng, âm thanh, hình đen, phụ đề
  SV-->>WEB: Hiện bước Xem bản dựng và kết quả kiểm tra
  alt Bản dựng chưa ổn
    VH->>WEB: Sửa phần cắt
    WEB->>SV: Mở lại bước Xem chỗ cắt
  else Bản dựng ổn
    VH->>WEB: Bản dựng ổn
    SV->>XL: Đề xuất clip ngắn và nội dung đăng
    SV-->>WEB: Hiện bước Clip ngắn
    VH->>WEB: Sửa tiêu đề, mốc đầu và cuối từng clip
    WEB->>SV: Dựng clip và gói đăng
    XL->>CC: Cắt clip, chọn ảnh bìa
    SV-->>WEB: Hiện bước Gói đăng
    VH->>WEB: Sửa tiêu đề, mô tả, mục lục, chọn ảnh bìa
    WEB->>SV: Xuất gói đăng
    XL-->>VH: Gói đăng trong thư mục renders/package của dự án
  end
```

MediaLab không tự đăng video. Người phụ trách kênh đăng sau khi đối chiếu [danh sách kiểm tra trước khi đăng](CHECKLIST_TRUOC_KHI_DANG.md).

Máy chủ duyệt chỉ nhận yêu cầu từ chính máy đang chạy. Ở mỗi bước, chỉ bước đang mở mới sửa được; muốn sửa bước đã duyệt thì bấm nút "Sửa ..." để mở lại bước đó.

## 6. Sơ đồ sequence: tạo video giải bài

Quy trình này cần PR #25. Lệnh chạy cụ thể nằm trong README và [hướng dẫn viết đề bài](HUONG_DAN_VIET_DE_BAI.md).

```mermaid
sequenceDiagram
  autonumber
  actor NS as Người soạn
  actor DH as Người duyệt học thuật
  participant NB as Nhập đề bài (bht_prompt_to_video)
  participant TT as Bộ tính lời giải
  participant DB as Trang duyệt bài giải
  participant DV as Dựng video (bht_explainer_pipeline)
  participant RM as Remotion và FFmpeg
  participant DG as Đóng gói (bht_export)

  NS->>NB: Đề bài, slide hoặc giáo trình
  NB->>NB: Đọc chữ trong tài liệu, ghi lại nguồn và số trang
  alt Đã cài Ollama và chủ động bật
    NB->>NB: Viết lời giảng nháp, điền dữ kiện nếu là dạng bài máy tính được
  else Không bật Ollama
    NB->>NB: Tạo khung bài từ các đoạn trích, kèm nguồn
  end
  opt Bài có dữ kiện độ trễ mạng, thay trang hoặc Banker
    NB->>TT: Dữ kiện của bài
    TT-->>NB: Lời giải từng bước, có đơn vị và phép thử lại
  end
  NB-->>DB: Tệp bài học lesson.json và kế hoạch cảnh
  NS->>DB: Viết lại lời giảng, sửa thuật ngữ, cách đọc
  DH->>DB: Duyệt lời giảng
  DH->>DB: Duyệt phép tính
  NS->>DV: Dựng video từ bài đã duyệt
  DV->>RM: Cảnh, lời đọc VieNeu-TTS, phụ đề, linh vật, logo, intro, outro
  RM-->>DV: Video MP4
  DV->>DV: Kiểm tra hình, tiếng, thời lượng, phụ đề
  DH->>DB: Xem hết video, đánh dấu đủ bảy mục duyệt bản cuối
  DB->>DB: Ghi mã băm của bài học và video vừa duyệt
  NS->>DG: Đóng gói
  DG-->>NS: Video, ảnh bìa, phụ đề, nguồn, phép tính, báo cáo kiểm tra
```

Nếu tệp video bị thay sau lần kiểm tra tự động, trang duyệt không cho duyệt bản cuối; phải dựng và kiểm tra lại.

Chương trình tính chính xác ba dạng bài: độ trễ trong mạng máy tính, thay trang FIFO, OPT, LRU và giải thuật Banker. Các dạng khác vẫn dựng được, nhưng không có phép tính kiểm chứng, người duyệt phải tự tính lại. Không bật Ollama thì máy chỉ tạo khung bài, lời giảng do người soạn viết.

## 7. Cách làm việc với repo

1. Tạo nhánh mới từ `main` cho mỗi việc, đặt tên theo việc, ví dụ `fix/phu-de-lech` hoặc `feature/khuon-video-giai-bai`.
2. Chạy kiểm thử trước khi đẩy lên: `make lint`, `make test-regressions`, `make test`.
3. Mở PR, viết mô tả bằng tiếng Việt: trước khi sửa ra sao, sau khi sửa ra sao, đã kiểm tra bằng cách nào.
4. Chờ CI chạy xong và có người duyệt rồi mới gộp.
5. Gộp bằng **Squash and merge**. Mỗi PR thành một commit trên `main`, nên lịch sử dễ đọc và dễ quay lại khi cần.

Không đẩy thẳng lên `main`, không xóa nhánh của người khác, không ghi đè lịch sử bằng `force push`.

## 8. Việc còn dang dở

- MediaLab chưa chạy thử đầy đủ trên máy Windows của thành viên và chưa nghiệm thu với một bài giảng thật được phép dùng.
- Trang duyệt bài giải riêng (`bht_review_server`) vẫn dùng giao diện cũ, chưa theo giao diện của ứng dụng chung.
- Video kết `outro.mp4` chưa có trong repo. Chép tệp vào `assets/branding/ban-hoc-tap-httt/`; khi thiếu, MediaLab dùng lại intro.
- Kịch bản viết từ câu hỏi ngắn phụ thuộc chất lượng mô hình Ollama trên máy. Cần thử thêm nhiều môn để chỉnh khuôn kịch bản.
- Giọng VieNeu-TTS chạy bằng CPU, mỗi câu mất khoảng nửa thời lượng câu đó. Lần dựng sau dùng lại câu đã đọc nên nhanh hơn.
- Linh vật MediaLab có sáu động tác. Nếu Ban muốn nhân vật khác, thay `remotion-composer/src/components/BhtMascot.tsx`.

## 9. Liên hệ

Người thực hiện: Đoàn Hoàng Việt (Việt Gamer).

- Portfolio: <https://viet-gamer.vercel.app>
- LinkedIn: <https://www.linkedin.com/in/vietgamervg>
- GitHub: <https://github.com/VietGamer-UIT>
- Facebook: <https://www.facebook.com/VietGamerVG>
- Email: skyvdygaming@gmail.com
