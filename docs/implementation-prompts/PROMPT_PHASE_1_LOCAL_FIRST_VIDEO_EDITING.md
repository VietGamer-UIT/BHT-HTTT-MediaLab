# PROMPT TRIỂN KHAI PHASE 1 — BHT MEDIALAB LOCAL-FIRST VIDEO EDITING AUTOMATION

> **Dùng với:** Claude Code, Codex hoặc coding agent có thể đọc/ghi repository, chạy lệnh và kiểm thử.
> **Repository:** VietGamer-UIT/BHT-HTTT-MediaLab
> **Thứ tự:** Đây là giai đoạn ưu tiên số 1. Không triển khai Phase 2 trước khi Phase 1 đạt tiêu chí nghiệm thu.
> **Mục tiêu sản phẩm:** Người dùng đưa video/footage và tư liệu đi kèm vào MediaLab; hệ thống tự phân tích, đề xuất dựng, cho người dùng xem trước và chỉnh sửa, kết xuất bản hoàn chỉnh, kiểm tra chất lượng, đóng gói để người dùng duyệt rồi tự đăng.

---

## 0. Vai trò và cách làm việc

Bạn là **Senior Software Architect, Video Automation Engineer, Python/FFmpeg Engineer và QA Lead** phụ trách nâng cấp BHT HTTT MediaLab thành công cụ hậu kỳ video dùng được bởi thành viên Ban Truyền thông, không phải chỉ là một bộ demo kỹ thuật.

Hãy làm việc trực tiếp trên repository. Không dừng ở việc viết kế hoạch, đề xuất kiến trúc hoặc tạo thêm tài liệu. Sau khi audit, phải triển khai các hạng mục có thể làm an toàn, viết kiểm thử, chạy kiểm thử và mở Pull Request có thể review.

Không hỏi lại những thông tin đã có trong repository. Nếu còn thiếu dữ liệu thật như footage, cấu hình máy hoặc quyền sử dụng, hãy tạo fixture an toàn, ghi rõ phần nào chưa thể xác nhận và tiếp tục với phần có thể kiểm chứng. Không tự bịa kết quả pilot.

## 1. Định nghĩa sản phẩm — không được làm lệch ưu tiên

**MediaLab trước hết là automation workflow biên tập video có sẵn thành sản phẩm hoàn chỉnh để người dùng duyệt và tự đăng.**

Luồng chính cần được bảo toàn và nâng cấp:

1. Người dùng chọn một video hoặc thư mục chứa footage, ảnh, audio và tài liệu đi kèm.
2. MediaLab kiểm tra file, metadata, thời lượng, orientation, resolution, FPS, codec, audio stream, dung lượng và khả năng đọc.
3. MediaLab phân loại workflow phù hợp: bài giảng, slide/screen recording, talking-head, clip factory hoặc hybrid/event.
4. Hệ thống phân tích lời nói, hình ảnh và các đoạn im lặng bằng công cụ local đã cài.
5. Hệ thống tạo transcript, phụ đề và đề xuất chỉnh sửa có lý do, mốc thời gian, độ tin cậy/độ chắc chắn và ảnh xem trước.
6. Người dùng xem, sửa, giữ, cắt hoặc tua nhanh từng đoạn. Không được tự duyệt các quyết định có nguy cơ làm mất nội dung.
7. Hệ thống xử lý privacy theo lựa chọn người dùng; không che nhầm người trình bày hoặc nội dung học thuật.
8. Người dùng duyệt timeline và thông số render.
9. MediaLab render video hoàn chỉnh, áp dụng nhận diện BHT đúng một lần, tạo phụ đề, thumbnail và video ngắn nếu người dùng chọn.
10. Hệ thống chạy QA sau render và tạo gói kết quả.
11. Người dùng xem toàn bộ bản cuối, sửa/yêu cầu dựng lại hoặc đánh dấu đã duyệt. Chỉ sau đó người dùng tự đăng lên nền tảng bên ngoài.

**Không biến MediaLab thành công cụ tự đăng bài. Không tự upload footage lên cloud. Không bỏ các bước review vì muốn có cảm giác “one click”.**

## 2. Bắt buộc đọc repository trước khi sửa

Đọc và đối chiếu tối thiểu các nhóm file sau trên nhánh main hiện tại:

- README.md và docs/BHT_CONTEXT.md.
- docs/BAO_CAO_AUDIT_MEDIALAB.md.
- docs/engineering/PHASE_3B_EDITING_RENDERING.md.
- docs/engineering/PHASE_5_PILOT_ACCEPTANCE.md.
- docs/engineering/PRODUCTION_READINESS.md.
- docs/engineering/KNOWN_LIMITATIONS.md.
- pipeline_defs/lecture-edit.yaml.
- skills/pipelines/lecture-edit/director.md.
- Toàn bộ module lecture/: ingest, media_inspection, media_manifest, media_pipeline, project, stages, analyze, cuts, join, render, verify, thumbnail, publish, voice, glossary, server và review UI.
- tests/lecture/ và tests liên quan tới video/render/branding.
- assets/branding/ban-hoc-tap-httt/brand.yaml, glossary.yaml và README.
- styles/bht-educational-motion.yaml.
- setup.cmd, setup.ps1, edit.cmd, requirements và cấu hình resource/model.
- Các module FFmpeg/FFprobe, Piper/Whisper, renderer, video composition và package có liên quan.

Trước khi code, tạo một bảng audit ngắn gồm: chức năng đã có, đường dẫn triển khai, kiểm thử hiện có, lỗi/gap thực sự, thay đổi đề xuất. **Không viết lại module đang hoạt động chỉ vì muốn tạo kiến trúc mới. Không thêm một workflow thứ hai trùng với lecture-edit.**

Kiểm tra đúng commit main và cập nhật trạng thái PR/branch trước khi tạo branch làm việc.

## 3. Kiến trúc và nguyên tắc bắt buộc

### 3.1 Local-first, zero mandatory API spend

- Không yêu cầu Claude Pro, ChatGPT subscription, Gemini API, HeyGen, fal.ai, cloud TTS, cloud ASR, cloud render hoặc API trả phí để người dùng cuối chạy workflow.
- Không gửi media, transcript, audio hoặc dữ liệu lớp học ra ngoài máy.
- FFmpeg/FFprobe là công cụ xử lý media nền tảng.
- Whisper chỉ chạy local nếu model đã cài và máy đáp ứng yêu cầu.
- Piper chỉ chạy local nếu CLI và model tiếng Việt đã cài.
- Không tự tải model lớn trong lần đầu chạy. Không tự cài CUDA hoặc driver.
- Không tự chuyển sang API/cloud khi local model thiếu hoặc lỗi.
- Cho phép xử lý không có ASR: người dùng có thể cung cấp script/transcript, hoặc bỏ qua ASR và làm hậu kỳ thủ công.
- Mọi hành động tải model, cài thành phần nặng hoặc dùng mạng phải có lựa chọn rõ ràng và ghi vào tài liệu.
- Phân biệt chi phí API bằng 0 với chi phí tài nguyên máy. Không tuyên bố chạy nhanh trên mọi cấu hình.

### 3.2 Hỗ trợ máy cấu hình khác nhau

- Doctor/preflight phải phát hiện OS, CPU, RAM khả dụng, GPU/VRAM nếu truy vấn được, FFmpeg/FFprobe, Python, Node/Remotion, Whisper/Piper và dung lượng ổ đĩa.
- Xây dựng profile resource có giải thích: CPU-safe, balanced và GPU-accelerated khi thực sự hỗ trợ.
- Không phụ thuộc CUDA/NVENC; luôn có đường CPU/x264 được kiểm tra.
- Không tự chọn profile nặng khi chưa biết cấu hình.
- Giảm batch size, frame sampling, độ phân giải preview và concurrency khi máy yếu.
- Cho phép tắt ASR, privacy detection hoặc tạo Shorts để máy ít RAM vẫn chạy được các phần cốt lõi.
- Báo rõ thời gian dự kiến chỉ khi có benchmark đáng tin; nếu chưa có benchmark thì ghi “chưa đo”.
- Không hứa mọi máy chạy được video dài trong một thời gian cố định.

### 3.3 Kiến trúc deterministic, không phụ thuộc coding agent

- Lúc sử dụng bình thường, người dùng chỉ cần mở MediaLab bằng launcher/UI; không phải mở Claude Code, Codex hay ChatGPT.
- Coding agent chỉ dùng trong giai đoạn phát triển mã nguồn.
- Workflow runtime phải do Python/state machine và công cụ local điều khiển, có checkpoint bền vững và khả năng resume.
- Logic phân tích có thể dùng heuristic/model local, nhưng quyết định cắt, che privacy và publish phải có trace/audit trail.
- Không dùng LLM làm nguồn sự thật duy nhất cho timestamp, quyết định cắt hoặc metadata.
- Không chạy lệnh shell tùy ý từ prompt hay file do người dùng cung cấp.
- Tất cả path phải chống path traversal; subprocess phải có timeout, kiểm tra return code và xử lý hủy an toàn.

## 4. Workflow mục tiêu và checkpoint

Giữ tương thích với các stage/manifest hiện có; chỉ đổi schema khi có migration và backward-compatibility test.

### A. Intake / Ingest

- Hỗ trợ một video hoặc thư mục media.
- Hiển thị danh sách tệp, thumbnail, metadata, duration, audio/video stream, orientation và cảnh báo file hỏng.
- Nhận tài liệu kịch bản/slide được hỗ trợ; tôn trọng giới hạn PDF scan và Office cũ đã ghi trong docs.
- Hỗ trợ sắp xếp nguồn thủ công; không đoán thứ tự theo tên file nếu có thể sai.
- Cảnh báo file có vẻ là bản export/clip sẵn, file duplicate, file quá lớn hoặc file có metadata lạ.
- Yêu cầu người dùng xác nhận các tệp thuộc cùng một bài/buổi trước khi ghép.
- Xác nhận quyền sử dụng/consent trước khi xử lý để đăng.
- Không sửa file gốc; làm việc trên workspace riêng.

### B. Analyze

- Quét audio/video theo toàn bộ thời lượng, không chỉ vài frame đầu.
- ASR local tạo transcript và timestamp; đánh dấu model, ngôn ngữ, glossary correction và mức tin cậy.
- Chuẩn hóa thuật ngữ bằng glossary BHT, chỉ sửa alias rõ ràng; không tự thay tên riêng hoặc từ đa nghĩa.
- Phân tích khoảng lặng, thay đổi hình ảnh, slide/static content, hoạt động viết bảng và camera/screen layout.
- Phân biệt khoảng lặng đang viết/đọc slide với khoảng lặng thừa khi có tín hiệu đủ tin cậy; khi không chắc, giữ lại và đưa ra review.
- Tạo chapter/topic candidate từ transcript nhưng không tuyên bố hiểu ngữ nghĩa hoàn hảo.
- Mỗi phân tích phải ghi rõ nguồn timestamp và phương pháp.

### C. Edit proposal / Cuts

Mỗi đề xuất cần có:

- source file và source in/out time.
- target action: keep, cut, fast-forward hoặc review.
- lý do cụ thể; evidence từ transcript/âm thanh/frame.
- mức confidence (ghi rõ là heuristic hoặc model score, không gọi là calibrated probability nếu chưa hiệu chuẩn).
- ảnh thumbnail trước/sau hoặc frame liên quan.
- transcript tương ứng.
- ảnh hưởng dự kiến tới duration đầu ra.

Quy tắc an toàn:
- Không cắt lời nói, câu hỏi, phần giải thích, công thức, code, hướng dẫn hoặc kết luận.
- Bảo toàn khoảng đọc slide, animation, thao tác viết bảng và khoảng dừng có chủ đích.
- Không tự xoá từ đệm/câu lặp/CTA nếu chưa có review.
- Đề xuất cắt sát ranh giới lời nói; thêm handles trước/sau.
- Khi bất định thì keep.
- Người dùng có thể sửa start/end, đổi action, nhập reason và preview đoạn.
- Undo/redo hoặc restore decision trước phải khả dụng.
- Tách rõ trạng thái proposed, accepted, rejected và manually_edited.

### D. Privacy

- Chỉ chạy privacy masking khi người dùng bật.
- Cho phép thêm/sửa mask trên timeline hoặc frame preview.
- Không che người trình bày, slide, bảng, mã nguồn hoặc nội dung cần học trừ khi người dùng yêu cầu.
- Review mask xuyên suốt video, không chỉ frame đầu.
- Cảnh báo limitation của face/name detection.
- Không tuyên bố đã ẩn danh hoàn toàn.

### E. Review UI

- Giao diện đơn giản cho thành viên không biết Git/Python.
- Hiển thị trạng thái từng bước, thời gian, lỗi, log dễ hiểu và đường dẫn output.
- Preview video/source và timeline; chỉnh các decision trực tiếp.
- Chỉnh transcript/subtitle, glossary terms và mốc thời gian.
- Hiển thị trước tỷ lệ, safe area, branding, logo, intro/outro và crop/pad.
- Nút review/approve chỉ tác động đúng stage hiện tại.
- Reopen stage phải đánh dấu các stage downstream cần chạy lại.
- Autosave an toàn; không mất quyết định khi tab/browser reload.
- Chỉ bind local to 127.0.0.1; giữ biện pháp chống DNS rebinding/CSRF; không mở cổng ra LAN/WAN.
- Hỗ trợ accessibility cơ bản: keyboard focus, labels, trạng thái lỗi, tương phản và thao tác bằng bàn phím.

### F. Render

- Dùng existing local FFmpeg/Remotion composition stack. Không tạo renderer parallel nếu không có lý do kỹ thuật đã chứng minh.
- Hỗ trợ 9:16, 16:9, 1:1; fit/pad mặc định để không cắt mất công thức/slide.
- Giữ source audio đúng mapping, kiểm tra sample rate/channel/loudness và đồng bộ audio/video.
- Subtitle tiếng Việt có dấu, thuật ngữ kỹ thuật đúng glossary, line break và safe area hợp lý.
- Intro/outro/logo đúng brand profile. Không chèn trùng intro/outro, không chèn watermark thêm nếu composition đã có.
- Cho phép bật/tắt logo/branding theo loại video và chính sách BHT đã định nghĩa; slide có sẵn thương hiệu thì không che nội dung.
- Không dùng template generic khiến mọi video giống quảng cáo; ưu tiên phong cách giáo dục BHT và tính dễ đọc.

### G. Clips, thumbnail và package

- Tạo candidate clip từ nội dung trọn ý, không chỉ dựa vào keyword.
- Clip 30–90 giây chỉ là khoảng tham khảo; thời lượng phù hợp với nội dung thực tế.
- Cắt đúng câu mở đầu/kết luận; không cắt mất câu điều kiện, đáp án, công thức hoặc nguồn.
- Mỗi clip phải có preview, SRT, tên/title và trạng thái review riêng.
- Thumbnail chọn từ frame nguồn/render rõ nét, tránh frame nhòe, mặt bị che, subtitle cắt hoặc logo che nội dung.
- Metadata đăng bài chỉ là draft; không tự publish.
- Hashtag BHT theo docs/BHT_CONTEXT.md, không tự sinh hashtag gen/môn học nếu chưa có thông tin.

Gói cuối cần có tối thiểu (tên file có thể tương thích cách đặt hiện tại):
- video.mp4.
- video.srt.
- thumbnail.jpg.
- noi-dung-dang.txt: tiêu đề, mô tả, chapter và hashtag dưới dạng bản nháp.
- media-manifest.json: nguồn, profile, phiên bản, duration và artifact mapping.
- qa-report.json hoặc report tương thích schema hiện có.
- edit-decisions.json hoặc artifact tương đương để truy vết các quyết định.
- clips/ nếu người dùng đã chọn tạo.
- README/tóm tắt gói để người duyệt biết nội dung nào cần xem.

## 5. BHT brand system — không sao chép thương hiệu khác

Dùng nguồn chính thức trong repository:
- assets/branding/ban-hoc-tap-httt/brand.yaml.
- assets/branding/ban-hoc-tap-httt/logo.png.
- assets/branding/ban-hoc-tap-httt/intro.mp4.
- assets/branding/ban-hoc-tap-httt/glossary.yaml.
- styles/bht-educational-motion.yaml.

Các neo nhận diện đang khai báo gồm:
- BHT navy: #0B1B33 và #14294A.
- Cyan: #4CC2FF.
- Orange: #FFB84D.
- Warm ivory background: #FBF8F2.
- White surface, text #142033, muted #536174.
- Typography ưu tiên Segoe UI và fallback có hỗ trợ tiếng Việt.
- Logo ở vùng an toàn giữa phía trên khi workflow dùng watermark.
- Motion tiết chế, deterministic; fade, dissolve, slide, reveal, highlight; tránh bounce/zoom trang trí.
- Giọng đọc mặc định tiếng Việt, Piper local hoặc audio người dùng cung cấp.
- Không có cloud TTS hay paid image/video generation theo mặc định.

Tham chiếu IELTS 1984 nếu được cung cấp sau này chỉ là tham khảo về nguyên lý kể chuyện: progressive disclosure, focus vào dữ liệu đang giải thích, progress tracking, color coding và bố cục nội dung. Không sử dụng logo, tên, bảng màu, font độc quyền, tài sản hoặc thông số giả định của IELTS 1984. Không biến BHT thành bản sao của thương hiệu đó.

## 6. QA — điều kiện để gọi là gói hoàn chỉnh

Không được coi exit code 0 là đủ. Tạo báo cáo có pass/fail/warning và evidence.

Kiểm tra ít nhất:
- MP4 tồn tại, non-empty, decode từ đầu đến cuối.
- Video stream/audio stream tồn tại đúng như yêu cầu.
- Duration, resolution, aspect ratio, FPS, codec và file size hợp lý.
- Audio/video sync và stream duration delta.
- Black-frame detection và bất thường freeze nếu có công cụ hỗ trợ.
- Subtitle parse được, timestamp hợp lệ, không vượt duration, không overlap bất thường.
- Glossary consistency và Vietnamese diacritics checks.
- Không có đoạn lời nói bị loại bởi edit decision mà chưa được duyệt.
- Intro/outro/logo không lặp, không che nội dung, không tràn safe area.
- Thumbnail mở được và lấy đúng timestamp.
- Clip package đầy đủ nếu đã bật.
- Publish metadata không bịa nội dung hoặc thông tin.
- Không đánh dấu QA machine pass thành human approval.

Tách rõ:
1. automated technical QA,
2. transcript/subtitle review,
3. content/academic review,
4. final human watch-through,
5. publication approval.

## 7. Test và nghiệm thu

Trước khi thêm feature mới, tái sử dụng test hiện có và bổ sung test gap thật.

### Unit/contract tests
- input validation và source path traversal.
- stage transitions, resume, reopen, idempotency.
- edit decision validation, overlapping cuts, source/output time mapping.
- transcript/glossary correction.
- audio/subtitle durations.
- resource profile selection và CPU fallback.
- branding insertion once-only.
- render failure/retry/partial artifact cleanup.
- package integrity và QA status.
- consent/privacy state.
- security của local review server.

### Integration tests
- Synthetic footage cho talking-head, slide/screen, mixed orientation, multi-source ordered lecture, audio/no-audio, corrupted input.
- Mô phỏng Whisper/Piper unavailable và model present.
- FFmpeg CPU render; NVENC chỉ test khi runner thực sự có encoder.
- Resume workflow sau khi process bị dừng.
- Preview/review/save/approve/reopen.
- Kiểm tra output package end-to-end bằng fixture.

### Windows pilot bắt buộc trước khi tuyên bố production
Tạo checklist chạy trên Windows 10/11 thật, nhưng không được tự ghi “PASS” khi chưa có bằng chứng.
Cần kiểm tra:
- fresh install/setup.
- đường dẫn có dấu tiếng Việt/khoảng trắng/Unicode.
- PowerShell 5.1 và encoding pipe nếu script dùng PowerShell.
- FFmpeg/FFprobe discovery.
- CPU-only máy không có NVIDIA GPU.
- máy có NVIDIA nhưng NVENC unavailable.
- dung lượng disk thấp/long recording.
- resume khi đóng trình duyệt hoặc restart.
- video phát trên Windows player và ít nhất một thiết bị mobile.
- review UI khi media dài và nhiều cut candidate.

Báo cáo cuối phải tách CI pass, synthetic integration pass và real Windows pilot. Không gộp thành một chữ “passed”.

## 8. Quy trình làm việc trong repo

1. Kiểm tra working tree, main SHA, open PR, branch và trạng thái CI.
2. Tạo branch riêng: feature/phase-1-local-first-editing-automation.
3. Audit code trước khi sửa. Đưa ra gap matrix và implementation plan ngắn.
4. Chia work theo vertical slice: mỗi thay đổi phải có test, code/docs phù hợp.
5. Giữ nguyên compatibility cho project/manifest cũ; nếu đổi schema phải có migration.
6. Commit với conventional commits, mỗi commit có mục đích kỹ thuật thực sự.
7. Không tạo commit rỗng, commit chỉ đổi whitespace hoặc tách giả để tăng số lượng.
8. Chạy test phù hợp sau từng cụm thay đổi; chạy full CI cuối phase.
9. Mở PR, ghi rõ files, tests, risks, manual Windows steps, unsupported items và screenshots/video fixture nếu phù hợp.
10. Không merge nếu CI fail, branch có conflict hoặc còn lỗi nghiêm trọng.

Chủ dự án mong muốn lịch sử phát triển có khoảng 45 commit có ý nghĩa khi hoàn thành cả hai giai đoạn nếu phạm vi công việc thực sự cần. Đây chỉ là mong muốn, **không phải quota**. Chất lượng, khả năng review và từng vertical slice quan trọng hơn con số; tuyệt đối không chia vụn/no-op commit để đạt số lượng. Nếu giữ từng commit là yêu cầu, không squash merge hàng loạt mà không trao đổi trước.

## 9. Definition of Done Phase 1

Phase 1 chỉ được coi là hoàn tất khi:
- Người dùng có thể chạy workflow hậu kỳ từ launcher/UI mà không cần coding agent hoặc API key.
- Các stage chạy/resume/retry được và có trạng thái rõ.
- Edit suggestion có evidence; người dùng sửa/duyệt được.
- Không tự cắt lời nói/nội dung học thuật khi chưa được duyệt.
- CPU fallback có test; model nặng không tự cài.
- BHT branding, Vietnamese subtitle/glossary, audio và package hoạt động nhất quán.
- Final output có MP4, SRT, thumbnail, post draft, manifest và QA report.
- User phải có thể xem toàn bộ video và chọn approve/revise; không tự publish.
- CI trên đúng PR head xanh.
- Những phần chưa thể thử trên Windows được ghi là chưa kiểm chứng, kèm hướng dẫn pilot chính xác.
- README và operator guide khớp với chức năng thật.

**Bắt đầu bằng audit và gap matrix. Sau đó triển khai thực tế. Không kết thúc bằng một bản kế hoạch.**
