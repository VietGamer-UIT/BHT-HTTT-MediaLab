# Context dự án BHT MediaLab

**Ngày cập nhật:** 11/12/2026  
**Repository:** VietGamer-UIT/BHT-HTTT-MediaLab  
**Nhánh được đối chiếu:** main, commit d27a4836f636474b809e0579ef72dacdfac086f4

Tài liệu này dành cho thành viên BHT, người bàn giao công việc và trợ lý AI cần hiểu MediaLab trước khi sửa code hoặc soạn tài liệu. Khi thông tin trong tài liệu này khác với code, schema hoặc cấu hình đang chạy, phải kiểm tra file thực tế và cập nhật lại context.

## 1. MediaLab dùng để làm gì?

MediaLab là bộ công cụ sản xuất video phục vụ Ban Học tập – Khoa Hệ thống Thông tin, UIT.

Trong giai đoạn đầu, người dùng chính là thành viên Ban Truyền thông. Các bạn nhận video và tài liệu từ Trainer, duyệt nội dung, biên tập, kiểm tra và đóng gói video. Về sau, BHT muốn dùng MediaLab để dựng video giải thích lý thuyết, hướng dẫn giải bài tập và trình bày nguyên lý theo một bộ nhận diện thống nhất.

Hai mục tiêu này đã có hai workflow riêng:

| Workflow | Đầu vào | Kết quả | Trạng thái |
|---|---|---|---|
| lecture-edit | Video, ảnh, tài liệu và source của một bài/chương | Video đã biên tập, phụ đề, clip ngắn và package | Beta |
| bht-explainer | Lesson JSON đã chuẩn bị, lời thuyết minh, dữ kiện và asset | Video giải thích dựng bằng Remotion | Beta |

Không gộp hai workflow thành một bộ đầu vào chung nếu điều đó làm mất khác biệt về timeline, nguồn dữ kiện hoặc duyệt học thuật.

## 2. Người sử dụng và trách nhiệm

- **Trainer / người soạn bài:** chuẩn bị nội dung, ghi hình, cung cấp slide, tài liệu, thuật ngữ và xác nhận quyền sử dụng.
- **Operator Ban Truyền thông:** nhận source, tạo project, kiểm tra file, duyệt đề xuất biên tập, render, soát phụ đề và đóng gói.
- **Người duyệt học thuật:** kiểm tra tính đúng đắn của lời giảng, công thức, ví dụ, đáp án và thuật ngữ.
- **Người phụ trách kỹ thuật:** cài đặt, kiểm tra môi trường, model, lỗi và cập nhật phần mềm.
- **Người phụ trách đăng bài:** nhận bản cuối đã được duyệt và tự thực hiện thao tác đăng trên nền tảng.

MediaLab không tự quyết định bài giảng đã đúng về mặt học thuật. Người tạo nội dung cũng không nên tự duyệt bản cuối của mình nếu quy trình BHT yêu cầu người thứ hai kiểm tra.

## 3. Phạm vi hệ thống

### Đã có trong repository

- Nhận và kiểm tra video, audio, ảnh, một số định dạng tài liệu.
- Đọc văn bản trong DOCX, PPTX và PDF có lớp văn bản; không tự OCR PDF scan.
- Phân tích tiếng nói bằng workflow local đã cấu hình.
- Tạo đề xuất biên tập, duyệt từng bước và lưu trạng thái project.
- Render video ngang, dọc và vuông.
- Phụ đề, logo, intro/outro theo cấu hình thương hiệu.
- Kiểm tra stream, thời lượng, decode, hình đen, audio peak và package.
- Gợi ý clip ngắn theo từ khóa/timeline; Operator phải duyệt ngữ cảnh.
- Lesson JSON, kiểm tra nguồn dữ kiện, scene plan, phụ đề và render BHT bằng Remotion.

### Chưa có hoặc chưa tích hợp

- Website BHT và hệ thống bài tập trực tuyến.
- Hệ thống đăng ký thi thử TOEIC hoặc QR điểm danh.
- Tự động tải video lên website hay mạng xã hội.
- Tự đọc giáo trình bất kỳ rồi tạo bài giảng đã kiểm chứng.
- RAG/Academic Assistant, tự crawl tài liệu học thuật hoặc tự xác minh đáp án.
- Đồng bộ nhiều camera và đồng bộ audio rời với video.
- Forced alignment để bảo đảm từng từ phụ đề khớp tuyệt đối với lời nói.
- Adapter BHT Explainer cho HyperFrames hoặc FFmpeg.

Các đầu việc website và TOEIC trong [kế hoạch hoạt động](KE_HOACH_VIDEO_CK1_2026-2027.md) là yêu cầu phối hợp của BHT; không được hiểu là tính năng đã có trong MediaLab.

## 4. Kiến trúc và đường dẫn cần đọc

| Thành phần | Đường dẫn | Vai trò |
|---|---|---|
| Workflow biên tập | lecture/ | Ingest, phân tích, cắt, render, QA và package |
| Giao diện review | lecture/review.html, lecture/server.py | Duyệt project local |
| Khởi chạy | setup.cmd, setup.ps1, edit.cmd | Cài và mở ứng dụng trên Windows |
| Manifest biên tập | pipeline_defs/lecture-edit.yaml | Khai báo các bước và checkpoint |
| Workflow video giải thích | pipeline_defs/bht-explainer.yaml | Khai báo pipeline theo lesson |
| Lesson adapter | tools/video/bht_lesson.py | Chuyển lesson JSON thành render input |
| Explainer pipeline | tools/video/bht_explainer_pipeline.py | Kiểm tra nguồn, dữ kiện, scene và artifact |
| Schema lesson | schemas/artifacts/bht-lesson.schema.json | Hợp đồng đầu vào |
| BHT brand | assets/branding/ban-hoc-tap-httt/ | Logo, intro, brand profile, glossary |
| BHT visual playbook | styles/bht-educational-motion.yaml | Quy tắc màu và thành phần đồ họa |
| Kiểm thử | tests/lecture/, tests/video/ | Unit, regression và contract tests |

### Hai kiểu thực thi

1. **lecture-edit:** Python và FFmpeg xử lý media theo các bước xác định. Giao diện review mở checkpoint để người vận hành quyết định.
2. **bht-explainer:** agent chuẩn bị và kiểm tra artifact theo manifest/skill; runner xác thực lesson JSON rồi chuyển sang adapter Remotion. Nội dung vẫn phải được người duyệt.

Không coi Python là một bộ điều phối sáng tạo dùng chung cho mọi workflow.

## 5. Quy tắc vận hành

- Mặc định chạy local. Ngân sách cho dịch vụ ngoài là 0 USD; không tự chuyển sang API trả phí hoặc cloud khi thiếu model local.
- Không đổi giọng tiếng Việt sang tiếng Anh để né lỗi TTS. Workflow BHT Explainer chỉ dùng audio được cung cấp, Piper tiếng Việt local hoặc silent preview.
- Không sửa source gốc. Giữ dữ liệu project và media cá nhân ngoài GitHub.
- Không ghi token, API key hoặc nội dung riêng tư vào lesson JSON, manifest, log hay commit.
- Không dùng tính năng che mặt/tên như cam kết ẩn danh. Phải xem lại cả video.
- Không tự đăng bài. Việc xuất bản luôn do người có trách nhiệm thực hiện sau khi duyệt.

## 6. Tình trạng hiện tại

- Phase 2, 3A, 3B, 4A, 4B và Phase 5 đã có trên main.
- Commit main được đối chiếu: d27a4836f636474b809e0579ef72dacdfac086f4.
- CI mới nhất trên commit này: run 48826207197, thành công; 3.190 test pass, 17 skip và 14 subtests pass.
- Dự án vẫn ở Beta / pilot nội bộ có kiểm soát.
- Chưa nghiệm thu đầy đủ trên máy Windows thật với source bài giảng của BHT; hiệu năng, RAM/VRAM, transcript tiếng Việt và playback điện thoại chưa có số đo pilot.

Xem [Báo cáo audit](BAO_CAO_AUDIT_MEDIALAB.md), [Báo cáo kiểm thử](engineering/FINAL_TEST_REPORT.md) và [Kế hoạch pilot](engineering/PHASE_5_PILOT_ACCEPTANCE.md).

## 7. Bộ nhận diện BHT

Asset đang có:

- logo.png
- intro.mp4
- brand.yaml
- glossary.yaml

Cấu hình hiện tại trỏ cả intro và outro tới cùng file intro.mp4. Chưa có outro riêng. Logo watermark mặc định nằm ở vùng giữa phía trên. Font khai báo có Segoe UI, Be Vietnam Pro và Noto Sans.

Khi làm video mới, cần giữ cách dùng logo, màu, font, vùng an toàn và nhịp intro/outro nhất quán. Không tự tạo logo thay thế. Nếu muốn outro có chuyển động hoặc lời cảm ơn riêng, BHT cần cung cấp file outro đã được duyệt.

## 8. Cách đưa context cho ChatGPT

Không cần dán toàn bộ 1.000+ tài liệu của repo vào một cuộc trò chuyện. Với mỗi nhiệm vụ:

1. Gửi repository link hoặc cung cấp các file liên quan.
2. Đưa file này làm context chung.
3. Gửi đúng tài liệu nghiệp vụ hoặc code cần làm trong nhiệm vụ hiện tại.
4. Nêu kết quả mong muốn, điều không được sửa và ai là người duyệt.
5. Yêu cầu trợ lý kiểm tra file thật trước khi kết luận; không đoán nội dung từ tên file.

Prompt mẫu:

> Bạn đang hỗ trợ dự án BHT MediaLab của Ban Học tập – Khoa Hệ thống Thông tin, UIT. Hãy đọc README.md và docs/BHT_CONTEXT.md trước. Nhiệm vụ lần này là: [mô tả nhiệm vụ]. Đọc thêm các file source/test liên quan trước khi sửa. Giữ nguyên tài liệu và skill thuộc OpenMontage; không tự dùng dịch vụ trả phí, không upload media và không publish. Phân biệt rõ tính năng đã có, đề xuất và phần cần BHT xác nhận. Viết tài liệu bằng tiếng Việt tự nhiên, có thông tin cụ thể; không thêm câu quảng cáo hoặc nguồn không kiểm chứng. Sau khi làm, chạy kiểm tra phù hợp và báo đúng file đã đổi cùng giới hạn còn lại.

Với một video cụ thể, gửi thêm đề bài, slide/tài liệu, đáp án đã được người phụ trách duyệt, thời lượng, tỷ lệ khung hình, voice và quyền sử dụng asset. Chỉ gửi dữ liệu được phép chia sẻ.

## 9. Cách viết tài liệu BHT

Tài liệu nên giống cách một thành viên giải thích công việc cho thành viên khác:

- Viết thẳng việc cần làm, ai làm và khi nào.
- Dùng tên chức năng, đường dẫn, số liệu và ví dụ cụ thể.
- Dùng câu ngắn vừa phải; không biến mọi đoạn thành khẩu hiệu.
- Tránh lời khen chung chung, câu kết luận khuôn mẫu và các cụm như “đóng vai trò then chốt”, “mở ra bức tranh toàn diện” nếu không có thông tin cụ thể đi kèm.
- Không dùng quá nhiều chữ in đậm, danh sách ba ý lặp lại hoặc các tiêu đề kiểu marketing.
- Không tạo cảm giác chắc chắn khi thông tin chỉ là dự kiến.
- Nếu thiếu dữ liệu, ghi đúng phần chưa chốt và người cần quyết định.

Mục tiêu là giúp người đọc làm đúng việc. Không có cách viết nào bảo đảm qua được một công cụ nhận diện AI; vì vậy cần ưu tiên tính chính xác, giọng văn thật và việc người phụ trách đọc duyệt.
