# Báo cáo audit repository BHT-HTTT-MediaLab

**Ngày kiểm tra:** 11/12/2026  
**Nhánh:** main  
**Commit được kiểm tra:** d27a4836f636474b809e0579ef72dacdfac086f4  
**Kết quả:** code/CI đang ở mức Beta có thể tổ chức pilot nội bộ; chưa đủ bằng chứng để gọi là production-ready.

## 1. Tóm tắt

MediaLab có hai workflow tách biệt:

1. `lecture-edit`: biên tập video source trên máy local, có giao diện review và checkpoint do người vận hành duyệt.
2. `bht-explainer`: dựng video giải thích từ lesson JSON đã chuẩn bị, kiểm tra nguồn dữ kiện và dùng Remotion để render.

Hướng triển khai phù hợp với nhu cầu hiện tại của BHT là đưa workflow lecture-edit cho Ban Truyền thông chạy pilot trước. BHT Explainer có thể dùng cho giai đoạn tiếp theo khi đã thống nhất format lesson, cách duyệt lời giảng và bộ nhận diện.

## 2. Phạm vi và phương pháp kiểm tra

Đã kiểm kê cây repository, nhóm Markdown, workflow, pipeline manifest, skill directories, branch/PR và CI. Các module chính liên quan đến ingest, project/stage, server review, render, QA, package, setup Windows và BHT lesson adapter đã được đọc để đối chiếu luồng thực thi.

Việc này không đồng nghĩa đã review thủ công từng dòng của toàn bộ mã nguồn kế thừa OpenMontage. Các module/provider không trực tiếp tham gia hai workflow BHT cần được audit sâu riêng trước khi dùng.

## 3. Quy mô repository

| Nhóm | Số lượng ghi nhận |
|---|---:|
| Entry trong cây Git | 2.849 |
| Markdown | 1.140 |
| Python | 704 |
| TypeScript | 19 |
| TSX | 57 |
| JavaScript | 11 |
| JSX | 4 |
| YAML | 28 |
| YML | 4 |
| JSON | 86 |
| Shell | 10 |
| CMD | 2 |
| PowerShell | 1 |

Các số liệu là snapshot của cây main tại thời điểm kiểm tra. Chúng không phải số dòng code hoặc số công cụ runtime đang hoạt động.

## 4. Audit skills và tài liệu agent

Repository có ba lớp tài liệu kiến thức:

| Lớp | Vị trí | Kết quả |
|---|---|---|
| Layer 1 | tools/tool_registry.py | Đăng ký, mô tả capability, provider, phụ thuộc và tool |
| Layer 2 | skills/ | 169 file Markdown hướng dẫn cách OpenMontage dùng tool trong pipeline |
| Layer 3 | .agents/skills/ | 92 skill kỹ thuật |
| Bản Claude | .claude/skills/ | 49 skill |

48 skill cùng tên giữa `.agents/skills` và `.claude/skills` có cùng blob SHA. Cặp video toolkit còn lại khác cách viết tên thư mục (video-toolkit và video_toolkit) nhưng nội dung cũng cùng SHA. Test contract trong repository có kiểm tra skill pointers, reference paths, ví dụ thực thi và tính nhất quán của bản mirror.

Các thư mục skill trên là kiến thức kế thừa từ OpenMontage hoặc tài liệu kỹ thuật dùng chung. Không dịch hoặc viết đè chúng trong đợt bàn giao BHT. Không nên nạp toàn bộ 1.140 file Markdown vào mỗi phiên ChatGPT; chọn đúng skill theo workflow đang sửa.

Một vấn đề nhìn thấy trong skills/INDEX.md là một số ký tự tiếng Anh/Unicode bị lỗi mã hóa hiển thị (ví dụ chuỗi â€ và â†). File này thuộc Layer 2 của OpenMontage nên được ghi nhận nhưng không sửa trong phạm vi hiện tại.

## 5. Workflow và thành phần code BHT

### lecture-edit

Các module chính:

- lecture/__main__.py: CLI edit, run, approve, reopen và doctor.
- lecture/ingest.py, media_inspection.py: kiểm tra media và trích xuất một số tài liệu.
- lecture/project.py, stages.py: workspace, checkpoint và điều phối từng bước.
- lecture/analyze.py, cuts.py: phân tích lời nói, hình ảnh và tạo đề xuất cắt.
- lecture/server.py, review.html: giao diện review local.
- lecture/render.py, join.py, voice.py: ghép nguồn, xử lý tiếng và render.
- lecture/verify.py, thumbnail.py, publish.py: QA, thumbnail, clip ngắn và package.

Chuỗi stage chính: ingest → analyze → cuts → privacy → render → clips → package. Các bước quan trọng yêu cầu người dùng duyệt. Clip Factory giữ timeline nguồn ở bước cắt và chuyển trọng tâm duyệt sang mốc clip.

### BHT Explainer

- pipeline_defs/bht-explainer.yaml: thứ tự stage và skill.
- schemas/artifacts/bht-lesson.schema.json: hợp đồng dữ liệu lesson.
- tools/video/bht_explainer_pipeline.py: kiểm tra dữ kiện, source IDs, tham chiếu, biểu đồ và artifact.
- tools/video/bht_lesson.py: chuyển lesson JSON thành payload cho Remotion.
- remotion-composer: các composition BHT dọc, ngang và vuông.
- styles/bht-educational-motion.yaml: quy tắc hình ảnh.

Lesson cần được chuẩn bị có cấu trúc. Script phải được đánh dấu approved trước khi chạy render. Timestamp phụ đề từ script là ước lượng; không thay cho đồng bộ với audio thực tế.

## 6. Setup và automation

### setup.cmd / setup.ps1 / edit.cmd

- setup.cmd gọi PowerShell setup.ps1.
- setup.ps1 tạo Python 3.12 environment bằng uv, cài requirements-lecture và lấy FFmpeg nếu máy chưa có.
- CUDA chỉ được cài khi có NVIDIA và biến MEDIALAB_INSTALL_CUDA=1.
- Model lớn không tự tải trong bước setup.
- edit.cmd gọi python -m lecture edit và mở giao diện local.

Cài đặt ban đầu cần Internet và tối thiểu 6 GB dung lượng trống. Khi render, lecture/stages.py ước lượng dung lượng cần dựa trên kích thước source (khoảng ba lần file nguồn cộng thêm 3 GB).

### GitHub Actions

- ci.yml chạy trên pull request vào các nhánh tích hợp và trên push main. CI kiểm tra compile Python, YAML/JSON, JavaScript review page, TypeScript của Remotion, lint/type check, regression test và full test suite.
- upstream-sync.yml chạy vào 09:17 thứ Hai theo giờ Việt Nam hoặc khi được chạy thủ công. Workflow kiểm tra file do BHT bảo vệ, dừng khi có thay đổi đụng vào file đó hoặc merge conflict, rồi chỉ mở draft PR. Nó không tự merge vào main.

CI được cấu hình trên Ubuntu. Việc pass không chứng minh CUDA, NVENC, Windows fonts, Piper, tính chính xác của tiếng Việt hay chất lượng video trên điện thoại.

## 7. Git và trạng thái CI

- Các PR từ #1 đến #21 hiện đã đóng.
- PR #13–#17 triển khai Phase 5A–5E và PR #20 bàn giao Trainer/Operator đã được merge.
- PR #21 cập nhật báo cáo trạng thái sau khi merge.
- PR #6 đóng nhưng không merge do branch bị lệch nhiều; phần sidecar-audio/resource-profile riêng của branch đó không được tính là tính năng trên main.
- Main được kiểm tra tại d27a4836f636474b809e0579ef72dacdfac086f4.
- CI run #48826207197 trên commit này đã thành công: 3.190 passed, 17 skipped, 14 subtests passed trong 147,82 giây.

17 test skip không phải test pass. Các lý do bao gồm thiếu Playwright, thiếu fixture video/diagram, hai bài test HyperFrames opt-in, một bài live API có thể tốn phí, thiếu bs4 và kiểm tra tài liệu Kling chỉ chạy khi bật biến môi trường.

Nhánh main chưa được đánh dấu protected trong thông tin branch API tại lúc kiểm tra. Nên bật branch protection, yêu cầu CI pass và review trước khi merge. Không thay đổi cài đặt đó trong đợt tài liệu này.

## 8. Bảo mật và quyền riêng tư

Điểm đang có:

- Media inspection mở source ở chế độ đọc và không sửa file gốc.
- Ingest tài liệu không chạy macro/script nhúng; PDF scan không tự OCR.
- Manifest có kiểm tra đường dẫn và ghi file theo cách an toàn.
- Server review kiểm tra host loopback và yêu cầu JSON cho POST.
- Log sự kiện không ghi nội dung transcript, đường dẫn source hoặc credential.
- Ngân sách mặc định 0 USD; không tự chuyển sang provider trả phí.
- Quy trình đăng bài tách khỏi bước render.

Điểm cần lưu ý:

- Không mở local review server ra LAN hoặc Internet.
- Che mặt/tên chỉ là hỗ trợ, không phải ẩn danh chắc chắn.
- Không commit video, audio, transcript, project data hoặc file .env.
- Cần người duyệt quyền sử dụng đối với giọng nói, người xuất hiện, slide, hình, nhạc, font và tài liệu.

## 9. Những giới hạn ảnh hưởng trực tiếp đến BHT

1. Chưa có pilot đầy đủ trên Windows 10/11 của thành viên BHT.
2. Chưa đo RAM, VRAM, dung lượng workspace, thời gian phân tích và render trên từng cấu hình máy.
3. Mặc định phân tích lecture có thể cần model Whisper lớn; model chưa cài thì cần quyết định kỹ thuật, không tự tải.
4. Source nhiều file được nối theo thứ tự Operator chọn; không đồng bộ nhiều camera hoặc audio rời.
5. ASR tiếng Việt có thể sai tên môn, công thức, số liệu và thuật ngữ.
6. Gợi ý clip dựa trên từ khóa và timeline, không hiểu đầy đủ nội dung.
7. BHT Explainer chỉ nhận lesson JSON có cấu trúc và adapter hiện tại chỉ dùng Remotion.
8. Intro và outro hiện trỏ tới cùng intro.mp4; chưa có outro riêng.
9. Website BHT, QR, thi thử TOEIC và chức năng quản lý sách chưa nằm trong repo.

## 10. Việc nên làm tiếp theo

| Ưu tiên | Việc | Điều kiện hoàn thành |
|---|---|---|
| P0 | Pilot lecture-edit trên máy Windows thật | Hoàn thành các tình huống A–F và lưu số đo thực tế |
| P0 | Chốt quy trình nhận source | Có folder mẫu, người giao/nhận và xác nhận consent |
| P1 | Chuẩn hóa brand intro/outro | Có file outro riêng hoặc quyết định dùng lại intro |
| P1 | Chốt quy cách phụ đề tiếng Việt | Có người sửa transcript và xác nhận audio/subtitle |
| P1 | Bảo vệ main | Required review và CI trước merge |
| P2 | Chuẩn hóa lesson JSON cho video giải thích | Có ví dụ cho một môn và được người duyệt học thuật xác nhận |
| P2 | Tạo video mẫu BHT Explainer | Render trên máy mục tiêu, xem trên điện thoại và sign-off |
| P3 | Đặc tả kết nối website | Chốt API, quyền, nơi lưu và người vận hành trước khi viết tích hợp |

## 11. Phạm vi tài liệu đã xử lý

Đợt bàn giao tiếng Việt tập trung vào README, hướng dẫn Trainer/Operator, hướng dẫn sử dụng, checklist và các báo cáo engineering của MediaLab.

Giữ nguyên tài liệu và mã kế thừa OpenMontage, gồm README_OPENMONTAGE.md, các bản README dịch của OpenMontage, docs/ARCHITECTURE.md, docs/PROVIDERS.md, docs/UPSTREAM_SYNC.md, docs/PR_REVIEW_GUIDE.md, docs/SPONSORS.md, thư mục skills/, .agents/skills/ và .claude/skills/.

Đây là chủ ý để tránh biến tài liệu của upstream thành tài liệu riêng của BHT.
