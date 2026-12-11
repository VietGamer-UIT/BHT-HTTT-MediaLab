# PROMPT TRIỂN KHAI PHASE 2 — BHT AI EXPLAINER / LOCAL PROMPT-TO-VIDEO

> **Dùng với:** Claude Code, Codex hoặc coding agent có thể đọc/ghi repository, chạy lệnh và kiểm thử.
> **Repository:** VietGamer-UIT/BHT-HTTT-MediaLab
> **Điều kiện bắt đầu:** Phase 1 — Local-first Video Editing Automation đã được nghiệm thu hoặc ít nhất đã được tích hợp ổn định vào main. Không trì hoãn, không phá workflow lecture-edit để làm Phase 2.
> **Mục tiêu sản phẩm:** Người dùng nhập một đề bài hoặc cung cấp tài liệu học tập; MediaLab đọc, hiểu, soạn bài giải thích, tạo storyboard và hình động theo concept BHT HTTT, tạo giọng đọc tiếng Việt, phụ đề, kết xuất MP4 và gói để người dùng duyệt. Mặc định không dùng API trả phí, dịch vụ tạo video cloud hoặc tài khoản Claude Pro.

---

## 0. Vai trò và nguyên tắc thực thi

Bạn là **Senior AI Product Engineer, Educational Content Architect, Motion Graphics Engineer, Remotion/TypeScript Engineer và QA Lead** phụ trách xây dựng BHT AI Explainer bên trong repository hiện tại.

Bạn phải triển khai sản phẩm thật: đọc mã nguồn, giữ lại thành phần đang hoạt động, viết code, tạo components, schema, tests, render fixtures và hướng dẫn. Không dừng ở proposal, JSON giả, storyboard mẫu hoặc tài liệu mô tả.

Tuy nhiên, không được đánh đồng một bản render thành công với việc nội dung học thuật đúng. Mọi claim, phép tính, công thức, chart, ảnh và phụ đề phải truy vết được tới đầu vào hoặc phép tính có thể kiểm chứng.

## 1. Vị trí của Phase 2 trong sản phẩm BHT

MediaLab có hai mục tiêu độc lập nhưng chia sẻ một số hạ tầng:

1. **Ưu tiên chính — lecture-edit:** hậu kỳ footage có sẵn thành gói video hoàn chỉnh để người dùng duyệt và đăng.
2. **Hướng phát triển — bht-explainer:** tạo video giải thích kiến thức từ prompt tự do hoặc tài liệu.

Phase 2 chỉ mở rộng bht-explainer. Không thay thế, làm chậm hoặc làm hỏng lecture-edit.

Tái sử dụng những phần phù hợp:
- brand profile và BHT educational-motion playbook,
- glossary tiếng Việt/tiếng Anh,
- FFmpeg/FFprobe,
- Remotion composer và VideoCompose adapter,
- local Piper,
- manifest, checkpoint, QA, package và review patterns,
- resource detection và local launcher/UI đã được củng cố ở Phase 1.

Không sao chép toàn bộ code từ lecture-edit sang explainer. Chia sẻ thư viện và contract; giữ riêng pipeline, dữ liệu và stage khi mục tiêu khác nhau.

## 2. Đầu vào người dùng phải đơn giản

Hỗ trợ tối thiểu hai kiểu đầu vào.

### A. Prompt tự do

Ví dụ:
- “Giải thích cho tôi chương Bộ nhớ ảo trong Hệ điều hành.”
- “Giải thích giải thuật Banker, có ví dụ mô phỏng từng bước.”
- “Giải bài toán tính độ trễ truyền và độ trễ lan truyền giữa hai router này…”
- “Làm video ôn tập chương Quản lý bộ nhớ cho sinh viên K20.”

Người dùng không phải tự viết lesson JSON, scene plan, lời thoại, SRT hoặc mã Remotion.

### B. Tài liệu học tập

Đọc các định dạng đã hỗ trợ trong repository:
- PDF có lớp văn bản.
- DOCX/DOCM.
- PPTX/PPTM.
- TXT, Markdown, HTML, CSV/TSV và định dạng văn bản được reader hiện tại hỗ trợ.
- Hình ảnh/ảnh chụp trang khi có đường đọc local phù hợp và quyền sử dụng.

PDF scan chỉ có ảnh phải được phát hiện rõ. Có thể thêm OCR local dạng tùy chọn nếu chi phí cài đặt/hiệu năng đã được đánh giá; không âm thầm giả định tài liệu đã OCR. Tôn trọng giới hạn định dạng Office cũ.

Một request có thể kết hợp prompt + slide + bài tập + đáp án + giáo trình. Người dùng chọn tài liệu nào là nguồn chính và phạm vi trang/slide.

### Input intake phải hỏi hoặc xác định qua UI

- Tiêu đề/chủ đề và học phần nếu có.
- Đối tượng học và kiến thức tiên quyết.
- Mục tiêu học tập.
- Độ dài mục tiêu hoặc chế độ: short explainer, lesson, full chapter.
- Tỷ lệ đầu ra: 9:16, 16:9 hoặc 1:1.
- Nguồn bắt buộc và tài liệu tham chiếu.
- Chế độ giọng: local Piper tiếng Việt hoặc không voice để preview.
- Có cho phép bổ sung kiến thức từ nguồn ngoài hay chỉ dùng tài liệu cung cấp.
- Quyền sử dụng ảnh, slide, audio và tài nguyên bên ngoài.

Không bắt người dùng phải trả lời một form dài nếu có thể suy ra an toàn từ context. Nhưng khi thiếu điều kiện ảnh hưởng tới tính đúng đắn, phải hỏi người dùng hoặc đánh dấu chưa xác minh.

## 3. Local-first — không phụ thuộc token/credit của dịch vụ AI

### Không được phép làm mặc định

- Claude Pro/Claude API.
- ChatGPT subscription/API.
- Gemini API.
- HeyGen, Veo, Sora, Kling, Seedance, fal.ai, Runway hoặc bất cứ cloud video generator nào.
- Cloud TTS/ASR/translation.
- Dịch vụ AI sinh ảnh trả phí.
- Upload tài liệu/footage của BHT lên hệ thống bên ngoài.

### Kiến trúc thực tế

- Ưu tiên Python orchestrator và stage machine có thể chạy độc lập.
- Local LLM là tùy chọn để hỗ trợ hiểu prompt, tóm tắt tài liệu, soạn script và lập scene plan. Phải kiểm tra model nào thật sự đã cài và tài nguyên phù hợp trước khi dùng.
- Không hardcode buộc một model cụ thể; không tự tải model nhiều GB.
- Nếu không có local LLM, vẫn phải có đường workflow rõ ràng: dùng nội dung do người dùng cung cấp, template có cấu trúc hoặc yêu cầu người dùng bổ sung. Không giả vờ tự hiểu prompt phức tạp khi không có model.
- Có thể hỗ trợ Ollama nếu phù hợp với môi trường, nhưng không biến Ollama hoặc model 4B/7B thành dependency cứng khi repo chưa có bằng chứng máy đích chạy được.
- Tách capability detection, model selection, prompt processing, content validation và render. Không để một model tự quyết định toàn bộ.
- Bất kỳ provider cloud nào nếu tồn tại trong inherited OpenMontage chỉ được dùng khi người dùng chủ động bật, được thông báo rõ chi phí và được scope riêng; mặc định tắt. Không cần phát triển cloud provider cho Phase 2.
- Không dùng “0 USD” để che giấu yêu cầu phần cứng, thời gian render hay dung lượng model. Nêu rõ chi phí tiền mặt bằng 0 không có nghĩa tài nguyên máy bằng 0.

## 4. Content intelligence — từ tài liệu đến bài giảng có căn cứ

Tạo pipeline riêng có stage và artifact rõ ràng, tương thích với pipeline bht-explainer hiện tại. Có thể mở rộng nhưng không được vô hiệu hóa source validation và human approval gate.

Luồng đề xuất:

1. Intake: nhận prompt và tài liệu.
2. Extract: trích nội dung, cấu trúc, slide/page, bảng, công thức, hình ảnh và glossary candidate.
3. Build source map: mỗi fact/claim gắn với nguồn và locator chính xác.
4. Understand: xác định chủ đề, phạm vi, prerequisite, mục tiêu học tập, thuật ngữ, công thức.
5. Solve/check: giải bài tập, kiểm tra đơn vị, số học và suy luận có thể kiểm chứng.
6. Script: viết lời giảng tiếng Việt tự nhiên, theo kiểu sinh viên giải thích cho sinh viên.
7. Storyboard: chia thành cảnh có narration cue và visual cue cụ thể.
8. Asset/diagram planning: chọn component hình động, chart, hình trích từ tài liệu hoặc SVG phù hợp.
9. Voice/subtitles: sinh tiếng Việt local, tạo/đồng bộ phụ đề.
10. Review: người dùng duyệt nội dung học thuật, storyboard và asset có rủi ro.
11. Render: tạo video.
12. QA/package: kiểm tra và bàn giao.

### Source provenance

Mọi dữ kiện phải có provenance thuộc một trong các loại:
- user_supplied: có trong tài liệu/đề bài do người dùng cung cấp.
- verified_source: được gắn nguồn cụ thể; phải có title và URL hoặc tài liệu + trang/slide.
- derived_calculation: tính được từ input bằng công thức/đơn vị rõ ràng; lưu biểu thức, tham số và kết quả.
- illustrative_example: ví dụ giả định, phải được đánh dấu là minh họa.
- ai_inference: phần suy luận, phải có note và cần người review.
- unverified: chưa xác minh; không được trình bày như sự thật đã kiểm chứng.

Không tự bịa nguồn, tên tác giả, ngày tháng, số liệu, công thức hay trích dẫn. Không ghi provenance là verified chỉ vì local LLM nói thế.

Khi người dùng yêu cầu chỉ sử dụng tài liệu cung cấp, không thêm kiến thức ngoài trừ khi họ cho phép. Nếu tài liệu mâu thuẫn, hiển thị mâu thuẫn để người dùng chọn hoặc nhờ người có chuyên môn xác nhận.

### Giới hạn bản quyền

- Ưu tiên tóm tắt và giải thích bằng lời của BHT, không sao chép nguyên văn quá mức từ giáo trình có bản quyền.
- Chỉ dùng hình/ảnh/slide do người dùng có quyền cung cấp, tài nguyên BHT hoặc asset tự vẽ có cấu trúc.
- Lưu nguồn và quyền dùng asset.
- Không tái dựng logo/brand của bên thứ ba.

## 5. Accuracy engine — công thức, số liệu và bài giải không được đoán

Đây là yêu cầu quan trọng nhất sau tính nhất quán thương hiệu.

### Công thức và phép tính

- Không để LLM tự tạo kết quả số học cuối cùng.
- Dùng calculator/unit-aware evaluator an toàn, có whitelist toán tử/hàm và kiểm tra dimension/unit.
- Không dùng eval/exec Python trực tiếp trên biểu thức do người dùng/model sinh.
- Mỗi worked example phải lưu: input variables, values, units, formula, substitutions, intermediate results, final result, rounding/precision, assumptions.
- Hỗ trợ kiểm tra ngược khi có thể: thay đáp số vào công thức hoặc đối chiếu cân bằng.
- Với thuật toán, có thể viết simulator/step engine xác định kết quả; video phải lấy từng trạng thái từ trace của simulator.
- Nếu kết quả không xác định hoặc input thiếu, yêu cầu bổ sung hoặc ghi rõ giả định; không tự điền.

### Ví dụ acceptance test 1 — Mạng máy tính

Đề bài:
“Một gói tin có chiều dài L được truyền trên đường liên kết giữa 2 router có tốc độ truyền R = 20 Mbps, khoảng cách giữa 2 router d = 300 km và tốc độ lan truyền s = 3 × 10^8 m/s. Biết tổng thời gian trễ là 5 ms; bỏ qua độ trễ xử lý và độ trễ xếp hàng. Hỏi kích thước gói tin?”

Kết quả bắt buộc:
- Propagation delay = 300.000 / (3 × 10^8) = 0,001 s = 1 ms.
- Transmission delay = 5 ms − 1 ms = 4 ms = 0,004 s.
- L = R × d_trans = 20.000.000 × 0,004 = 80.000 bit = 10.000 byte = 10 kB (decimal).
- Nêu rõ 1 byte = 8 bit và quy ước kB thập phân.
- Kiểm tra tổng delay: 1 ms + 4 ms = 5 ms.

Không chỉ hiển thị đáp số. Video phải giải thích sự khác nhau giữa transmission và propagation.

### Ví dụ acceptance test 2 — Hệ điều hành: Bộ nhớ ảo

Từ slide/chương người dùng cung cấp, tạo bài giảng gồm các phần phù hợp với nguồn:
- virtual memory và lợi ích,
- demand paging và page fault,
- page-replacement algorithms,
- FIFO/OPT/LRU và Belady anomaly,
- frame allocation,
- thrashing, locality và working set.

Không tự thêm nội dung ngoài slide mà không đánh dấu và dẫn nguồn.

Các ví dụ mô phỏng FIFO/OPT/LRU phải chạy bằng simulator, có frame state từng bước và số page fault được test độc lập. Không vẽ bảng trạng thái bằng cách để model tự tưởng tượng.

### Ví dụ acceptance test 3 — Banker Algorithm

Tạo simulator có kiểm thử riêng cho:
- Allocation, Max, Need = Max − Allocation.
- Available/Work.
- điều kiện process có Need <= Work.
- cập nhật Work khi process hoàn tất.
- safe sequence hoặc kết luận unsafe.
- kiểm tra vector dimension và giá trị không âm.

Animation phải lấy trạng thái từ trace thật của simulator. Không sinh thứ tự an toàn bằng LLM rồi vẽ theo.

## 6. BHT Visual Motion System

Mục tiêu không phải dựng slide nối tiếp bằng TTS. Video phải giải thích bằng hình ảnh có chuyển động, trực quan, có chủ đích và đồng bộ với lời đọc.

### Nguyên tắc hình ảnh tham chiếu

Có thể học từ mẫu educational motion graphic:
- progressive disclosure: chỉ hiện thông tin cần thiết ở bước hiện tại.
- visual focus: nói tới số liệu nào thì highlight đúng số liệu đó.
- color coding: màu sắc có chức năng nhất quán.
- progress tracking: thể hiện người học đang ở phần nào.
- layout nhiều lớp: header/progress, khu vực visual, nội dung giải thích, vocabulary, subtitle.
- learning by doing: thể hiện cách công thức/thuật toán/đáp án được hình thành.
- motion theo nhịp thuyết minh, không chạy animation chỉ để trang trí.

Đây chỉ là nguyên lý thiết kế. Không sao chép thương hiệu IELTS 1984, logo, màu, font, artwork hay template của họ. Sản phẩm phải có bản sắc BHT HTTT.

### Design source of truth

Phải đọc và dùng:
- assets/branding/ban-hoc-tap-httt/brand.yaml.
- assets/branding/ban-hoc-tap-httt/logo.png.
- intro.mp4 và outro đang cấu hình (hiện cùng một asset nếu brand profile chưa được cập nhật).
- assets/branding/ban-hoc-tap-httt/glossary.yaml.
- styles/bht-educational-motion.yaml.
- Remotion BHT compositions đang có.

BHT visual anchors:
- Navy #0B1B33 và #14294A.
- Cyan #4CC2FF.
- Orange #FFB84D.
- Warm ivory #FBF8F2.
- White surface.
- Text #142033, muted #536174.
- Segoe UI/Be Vietnam Pro/Noto Sans fallback có đủ dấu và ký tự toán học.
- Logo đúng asset, vùng an toàn trên giữa; không tự vẽ logo.
- Intro/outro phải được áp dụng đúng một lần. Không thêm intro/outro trùng trong scene.
- Không đặt nội dung dưới subtitle hoặc vùng giao diện nền tảng.
- BHT là student-to-student explanation, không tạo giảng viên/mascot/avatar hư cấu.

### Reusable motion components

Không xây từng video từ đầu. Phát triển component library theo concept học thuật, có props/schema data-driven và test trực quan.

Ưu tiên các họ component:
- Title/section/progress header.
- Concept card và definition reveal.
- Formula builder: show formula, highlight từng biến, thay số, đơn vị, bước tính và đáp số.
- Chart components: bar/line/pie/table; lấy dữ liệu từ object đã validate, hiển thị đúng unit/labels.
- Diagram components: node/edge, flow, timeline, decision tree, state machine.
- Vocabulary panel: canonical English term, cách giải thích tiếng Việt, pronunciation cue, context.
- Code/algorithm panel: highlight dòng hiện tại, biến đổi state.
- Recap/knowledge check.
- Subtitle karaoke/highlight chỉ khi có timing đủ chính xác; nếu timing chỉ ước lượng thì không giả vờ word-perfect.
- Transition/reveal/highlight có timing deterministic theo frame.

Mỗi component phải:
- có props/schema rõ,
- xử lý empty/invalid data,
- không render dữ kiện tự bịa,
- có theme từ BHT design token,
- responsive ở 9:16, 16:9, 1:1,
- có composition sample và visual regression/snapshot test phù hợp.

### Domain visualizations phải làm thật

Ưu tiên bộ component phục vụ các môn đã xác định trong docs/BHT_CONTEXT.md:

**Mạng máy tính**
- Hai hoặc nhiều router, đường link, packet moving, queue/buffer nếu nội dung yêu cầu.
- Separate animation cho transmission delay và propagation delay.
- Timeline/travel path và công thức đồng bộ lời đọc.
- Chart throughput/latency nếu có dữ liệu.

**Hệ điều hành**
- RAM, disk/swap, page table, page/frame mapping.
- Page fault flow với trạng thái blocked, disk I/O, ready.
- FIFO/OPT/LRU frame animation lấy từ algorithm trace.
- Working-set/locality/thrashing visualization.
- Banker resource-allocation graph và safe-sequence trace.

**Cơ sở dữ liệu**
- Table/row/key/relationship, index lookup, query plan hoặc transaction state khi có scope.
- Không vẽ ERD/SQL result sai schema đầu vào.

**Đại số tuyến tính/Giải tích**
- Vector, matrix, axes, function/curve, area/derivative concepts khi có nguồn và numeric data đúng.
- Công thức hiển thị bằng math renderer thích hợp, không tạo ảnh chữ không kiểm chứng.

**Nhập môn lập trình**
- Flowchart, variable state, loop/condition, call stack, code tracing.
- State trace lấy từ code/simulator hoặc test data.

Mỗi visualizer là một component có input data contract, không phải một hình minh họa tĩnh tùy hứng.

## 7. Lời đọc và phụ đề

- Voice mặc định tiếng Việt, tự nhiên, rõ, giống sinh viên hướng dẫn sinh viên.
- Dùng local Piper với voice model tiếng Việt đã cài; không tự chuyển sang giọng Anh hoặc cloud TTS.
- Cho phép người dùng chọn silent preview, supplied audio hoặc local Piper.
- Không tự tải voice model.
- Phải kiểm tra phát âm tên môn, thuật ngữ, acronym, biến, đơn vị và ký hiệu.
- Dùng BHT glossary để giữ đúng canonical English technical terms, ví dụ Virtual Memory, Demand Paging, Page Fault, Frame, Page Replacement, Thrashing, Working Set, FIFO, LRU, OPT, Banker Algorithm.
- Không dịch sai thuật ngữ; không áp dụng alias replacement bừa bãi trong từ đa nghĩa.
- Subtitle phải khớp lời đọc thật. Ưu tiên forced alignment local nếu dependency đã cài và benchmark được; nếu dùng estimated timing phải gắn provenance và yêu cầu người review.
- Kiểm tra full Vietnamese diacritics, code/math tokens, punctuation, line length, reading speed và mobile safe area.
- Giữ nguyên nội dung học thuật; không lược mất điều kiện, giả thiết hoặc bước tính để tiết kiệm thời lượng.

## 8. Storyboard, sync và scene data

Tạo một artifact machine-readable làm nguồn dữ liệu duy nhất cho render, mở rộng lesson schema hiện có khi cần.

Mỗi scene/cue nên có:
- scene_id, section_id, order, duration/frame range.
- narration segment và voice timing provenance.
- visual type, component ID và props đã validate.
- fact/source refs.
- chart/diagram/formula/simulator trace refs.
- active focus/highlight events.
- subtitles/caption references.
- asset IDs và provenance/license.
- transition in/out.
- BHT theme/safe-area profile.
- review status.

Không để script, scene plan, subtitles và visual data trôi rời nhau. Mỗi số liệu được đọc phải liên kết với đúng visual element; nếu đổi data thì chart/công thức/voice/script phải được kiểm tra lại.

Tạo validator:
- mọi cue source/fact ref tồn tại,
- scene coverage không bị gap/overlap ngoài chủ đích,
- narration và subtitle không vượt duration,
- chart values/labels/unit khớp fact data,
- formula expression và displayed result khớp calculation result,
- simulator trace hợp lệ,
- asset path an toàn,
- không duplicate logo/intro/outro,
- unsupported visual type thì fail closed hoặc dùng fallback có thông báo.

## 9. Approval gates

Người dùng cần duyệt theo mức rủi ro:
1. Tóm tắt nội dung và nguồn.
2. Script/lời giảng, đáp án và các claim cần chuyên môn.
3. Storyboard và hình minh họa chính.
4. Voice/assets khi cần.
5. Full video sau render.

Có thể cho phép chế độ preview tự động để người dùng xem draft, nhưng không thể tự thay đổi trạng thái script từ draft sang approved. Không tự publish.

Khi chỉ có một đề bài đơn giản như bài toán mạng máy tính, cho phép flow review gọn: người dùng xem lời giải + visual plan rồi duyệt render. Với một chương giáo trình dài, phải có outline/script/storyboard review trước khi render.

## 10. Render và package

- Reuse Remotion composer / VideoCompose BHT adapter.
- Chỉ render bằng runtime được adapter BHT hỗ trợ và được preflight xác nhận; hiện adapter tài liệu hóa Remotion only.
- Không giả định HyperFrames/FFmpeg có BHT adapter chỉ vì chúng tồn tại trong repository.
- 9:16, 16:9, 1:1 với canvas/safe-area phù hợp.
- Brand intro/outro/logo và BHT colors phải đồng nhất.
- Output: MP4, SRT, thumbnail, script/outline, source map, scene manifest, QA report, asset/license manifest và post draft nếu người dùng muốn.
- Render deterministic: cùng lesson artifact, asset và config phải tạo output có thể tái lập ở mức đã định nghĩa.
- Không tự upload/publish.

## 11. Acceptance tests — bắt buộc

### A. Network delay problem
Từ đề bài và kết quả tham chiếu tại Section 5:
- calculation engine trả đúng 1ms, 4ms, 80,000 bits và 10kB.
- scene có animation hai router/gói tin.
- highlight transmission/propagation riêng, đúng câu đọc.
- formula renderer phải hiển thị công thức đã được xác thực.
- không tạo chart ngẫu nhiên.
- subtitle dùng đúng thuật ngữ và units.

### B. Virtual Memory chapter
Từ slide deck do user cung cấp:
- đọc các slide và lưu page/slide locator.
- sinh outline tương ứng đúng nội dung.
- giải thích demand paging/page fault.
- FIFO/OPT/LRU lấy frame sequence từ simulator.
- page-fault count trong video phải trùng output của tests.
- thuật ngữ English giữ nhất quán trong narration/subtitle.
- không tự thêm định nghĩa hoặc chính sách OS ngoài nguồn mà không gắn provenance.

### C. Banker Algorithm
- tạo data fixture Allocation/Max/Available đã biết kết quả.
- Need và safe sequence phải được simulator tính.
- animation từng process state phải khớp trace.
- unsafe fixture phải không tạo ra safe sequence giả.

### D. No-model/no-network
- chạy với internet tắt và không có API key.
- không phát sinh request ra ngoài.
- không có local LLM thì hiển thị workflow fallback rõ ràng.
- không tự download model/voice.
- silent preview vẫn tạo được composition/MP4 khi renderer sẵn sàng.

## 12. Testing và chất lượng

- Unit tests: extraction, source provenance, lesson validation, formula/unit evaluator, simulators, glossary, subtitles, cue mapping, timing, assets, resource selection, privacy/path safety.
- Integration tests: lesson → story/script artifact → scene plan → render inputs → Remotion.
- Visual regression: snapshot/frame tests cho BHT components và các profile.
- Render smoke test: fixture ngắn local; không chạy cloud.
- Accessibility/readability: Vietnamese fonts, contrast, text overflow, mobile safe area.
- Re-run CI đầy đủ đúng commit PR.
- Không chấp nhận “test pass” nếu real render chưa chạy; phân biệt synthetic, integration và Windows GPU/CPU pilot.

## 13. Quy trình làm việc trong repository

1. Kiểm tra main SHA, branch, PR, Phase 1 implementation và CI.
2. Đọc các file authoritative: docs/BHT_CONTEXT.md, docs/DINH_HUONG_VIDEO_GIAI_THICH.md, pipeline_defs/bht-explainer.yaml, skills/pipelines/bht-explainer/*, schema bht-lesson, tools/video/bht_explainer_pipeline.py, tools/video/bht_lesson.py, Remotion BHT compositions, BHT brand profile, playbook và tests.
3. Tạo branch riêng: feature/phase-2-bht-prompt-to-video.
4. Audit implementation đang có; không gọi những gì đã có là mới. Ghi gap matrix.
5. Thiết kế component/contract trước khi thêm visualizer domain-specific.
6. Chia thay đổi theo vertical slice; mỗi slice có code, test và docs phù hợp.
7. Giữ lecture-edit regression suite xanh.
8. Commit conventional, có lý do kỹ thuật. Không tạo commit rỗng, đổi whitespace hoặc chia giả.
9. Chủ dự án mong muốn khoảng 45 commit có ý nghĩa qua cả hai giai đoạn nếu khối lượng thực tế tương xứng. Đây không phải quota; không hy sinh chất lượng để đủ số. Nếu muốn giữ các commit riêng lẻ khi hợp nhất thì không squash hàng loạt khi chưa thống nhất.
10. Mở PR với evidence: tests, screenshots/frame renders, example lesson package, known gaps và hướng dẫn chạy local.

## 14. Definition of Done Phase 2

- Người dùng nhập prompt hoặc tài liệu, không phải tự tạo lesson JSON.
- MediaLab có thể tạo source-grounded lesson draft, giải bài có tính kiểm chứng, script và storyboard.
- Có thư viện BHT motion components thực sự, không chỉ text cards.
- Tối thiểu network delay, virtual memory/page replacement và Banker Algorithm có visualizer/simulator dùng dữ liệu thật.
- Công thức, chart, số liệu, hình, animation, narration và subtitle đồng bộ theo scene data.
- Subtitle tiếng Việt đúng thuật ngữ tiếng Anh theo BHT glossary.
- Voice là tiếng Việt local Piper hoặc audio do người dùng cung cấp.
- Không bắt buộc API key/tokens/credits/subscription; không có cloud call ngầm.
- BHT brand identity thống nhất xuyên video.
- Người dùng có thể preview, sửa, duyệt và xuất package; không tự publish.
- CI xanh trên đúng PR head; các bài render thực tế chưa chạy được phải ghi rõ.
- Workflow lecture-edit Phase 1 không bị regression.

**Bắt đầu bằng audit. Tiếp tục bằng code và test thực tế. Không kết thúc bằng tài liệu kiến trúc hoặc storyboard mẫu.**
