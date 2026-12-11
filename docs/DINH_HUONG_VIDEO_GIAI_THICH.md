# Định hướng video giải thích kiến thức cho BHT MediaLab

**Trạng thái:** đã có implementation beta trên branch MediaLab; pipeline, playbook, lesson schema, Remotion compositions và local render adapter đã được thêm. Chưa xác minh render end-to-end trên Windows/RTX 4060 hoặc bằng một lesson BHT thật, nên chưa được xem là production-ready.

## Những phần đã triển khai

- Pipeline `bht-explainer` với checkpoint từ research, script, scene plan, assets, edit, compose đến publish.
- Playbook `bht-educational-motion` sử dụng màu ivory/navy/cyan/orange và safe zone cho logo BHT.
- Lesson contract tại `schemas/artifacts/bht-lesson.schema.json`, yêu cầu nguồn cho chart/fact và khai báo quyền sử dụng asset.
- Ba Remotion composition: `BHTExplainerVertical`, `BHTExplainerLandscape`, `BHTExplainerSquare`.
- Adapter `tools/video/bht_lesson.py` chuyển lesson JSON thành payload `video_compose`; có chế độ `--render`.
- Voice dùng audio thành viên cung cấp, Piper local với model `vi_VN-...`, hoặc silent preview. Không tự chọn cloud TTS.
- Subtitle/SRT được tạo theo câu và chia thời lượng ước lượng; vẫn phải đồng bộ với audio thật.
- Regression tests cho schema, renderer routing, asset path, voice selection và chart mapping.

## Giới hạn cần xác nhận trước khi dùng rộng

- Cần cài Remotion composer dependencies, FFmpeg và Piper/voice model tiếng Việt nếu chọn local Piper.
- Cần render thực tế trên Windows/RTX 4060; GitHub CI type-check không thay thế render.
- Cần kiểm tra brand asset, font tiếng Việt, intro/outro, subtitle safe area và chart data trong một video hoàn chỉnh.
- Caption timing là estimated timing, không phải forced alignment/word-level ASR.
- Cần nghe audio Piper tiếng Việt, xác nhận phát âm tên môn/thuật ngữ, và soát phụ đề bằng người.
- Không được đăng tự động; phải duyệt quyền sử dụng footage, nhạc, ảnh, dữ liệu và nội dung.

## Mục tiêu

Định hướng một loại video giáo dục ngắn, ưu tiên dọc 9:16, dễ xem trên điện thoại, giải thích từng bước bằng hình động có chủ đích. Tài liệu này chuyển hóa specification người dùng cung cấp thành yêu cầu sản phẩm BHT; các thông số chưa có file thiết kế gốc chỉ là đề xuất ban đầu để thử nghiệm.

## Nguồn tham chiếu và giới hạn

- Cơ sở hiện tại là bản specification IELTS 1984 do chủ dự án cung cấp trong hội thoại; một số đoạn nguồn bị lỗi mã hóa đã được chuẩn hóa khi viết tài liệu này.
- Chưa xác minh được video mẫu hoặc file `IELTS1984_VIDEO_STYLE_GUIDE.md` trong repository GitHub tại nhánh được kiểm tra. Vì vậy không tuyên bố đã xem video hoặc đo thông số từ video.
- IELTS 1984 chỉ là tham chiếu về bố cục/nhịp trình bày, **không phải thương hiệu của BHT**. Không sử dụng logo, intro, outro, tên thương hiệu hoặc yếu tố nhận diện của IELTS 1984 trong video BHT.
- Tỷ lệ, màu sắc, khoảng cách, cỡ chữ và thời gian dưới đây là baseline tham chiếu; cần được thiết kế và thử nghiệm bằng nội dung môn học thực tế trước khi đóng thành tiêu chuẩn.

## Ngôn ngữ hình ảnh đề xuất

### Khung hình và bố cục

- Khung dọc 9:16, mục tiêu 1080×1920, 30 fps.
- Nền ivory/kem sáng, có thể dùng lưới nền rất nhẹ; giữ khoảng trắng rộng và độ tương phản tốt.
- Cột nội dung ưu tiên lệch trái, không đặt chữ quan trọng sát mép.
- Giữ safe area cho giao diện TikTok/Reels/Shorts: tránh đặt tiêu đề, số liệu, chart label và phụ đề ở vùng dễ bị che bởi nút hoặc caption của nền tảng.
- Thẻ nội dung trắng, bo góc, đổ bóng nhẹ; tránh tạo quá nhiều card khiến video giống một bộ slide tĩnh.

### Typography và thành phần

- Chọn sans-serif dễ đọc, hỗ trợ đầy đủ tiếng Việt và ký tự toán học; ưu tiên font có fallback rõ ràng.
- Hệ thống có thể gồm header, progress bar, chart card, note/answer card, vocabulary card và subtitle.
- Mỗi cảnh chỉ hiển thị lượng thông tin cần thiết tại thời điểm đó; dùng progressive disclosure thay vì show tất cả từ đầu.
- Highlight đúng con số, cụm từ hoặc thành phần đang được thuyết minh; không nhấp nháy hoặc chuyển động liên tục không cần thiết.

### Biểu đồ và dữ liệu

- Chart phải được vẽ bằng SVG/DOM/đồ họa có cấu trúc từ dữ liệu thật.
- Không dùng ảnh AI để tạo số liệu, nhãn, trục, công thức hoặc biểu đồ.
- Mỗi số liệu phải có đơn vị, ngữ cảnh và nguồn trong lesson data; nếu không có nguồn thì ghi là ví dụ minh họa do người soạn cung cấp.
- Không tự bịa band score, điểm thi, ngày thi, thống kê, nguyên nhân hay sample answer.

### Chuyển động và âm thanh

- Animation tiết chế, có quan hệ trực tiếp với lời giải thích.
- Chuyển động phải deterministic theo frame/timeline/audio; không phụ thuộc wall-clock hoặc random.
- Voice-over tiếng Việt và subtitle phải đồng bộ; highlight được gắn với cue cụ thể.
- Nếu TTS được dùng, phải có lựa chọn/approval rõ ràng về giọng, ngôn ngữ và provider trước khi tạo batch; không tự đổi giọng hoặc chuyển sang tiếng Anh.

## BHT branding — yêu cầu bắt buộc

- Dùng đúng `assets/branding/ban-hoc-tap-httt/brand.yaml`, `logo.png` và asset intro/outro do Ban quản lý.
- Intro và outro BHT là lớp nhận diện ở đầu/cuối thành phẩm; style nội dung chỉ điều khiển phần giữa video, không thay thế hoặc xóa nhận diện BHT.
- Logo BHT nằm trong vùng an toàn, đúng tỷ lệ theo profile, không che chart, text, progress bar hoặc subtitle.
- Không dùng logo IELTS 1984, logo OpenMontage hoặc logo tạo mới để thay logo chính thức.
- Có thể dùng màu chart tương thích với brand BHT, nhưng không ép nền toàn video thành navy nếu điều đó phá bố cục ivory của tham chiếu.

## Input contract dự kiến

Pipeline tương lai nên nhận một lesson package có cấu trúc, thay vì prompt tự do đơn lẻ:

| Thành phần | Dữ liệu cần có |
|---|---|
| Lesson metadata | mã bài, tiêu đề, đối tượng học, mục tiêu học tập, ngôn ngữ |
| Facts | giá trị, đơn vị, giải thích, nguồn hoặc ghi chú dữ liệu minh họa |
| Script | lời thuyết minh, người nói, thứ tự và nội dung đã được duyệt |
| Cues | start/end hoặc frame range, câu thoại, đối tượng cần highlight |
| Charts | loại chart, labels, series/data, đơn vị, source, annotation |
| Assets | file ảnh/video/logo phụ, nguồn, giấy phép và quyền sử dụng |
| Voice | file thu âm hoặc quyết định TTS đã được duyệt |
| Output | tỷ lệ, kích thước, FPS, codec, subtitle format |

Đề xuất tên file trung tâm: `lesson.json`; schema cụ thể chỉ được chốt khi bắt đầu triển khai feature.

## Kiến trúc pipeline đề xuất

1. **Validate lesson input:** schema, nguồn số liệu, quyền dùng assets và sự đầy đủ của script.
2. **Script/cue review:** người soạn duyệt nội dung, phát âm tên riêng và thời điểm highlight.
3. **Scene plan:** chia bài thành các cảnh có mục tiêu học tập, visual grammar và cue timeline.
4. **Asset check:** kiểm tra font, logo BHT, chart data và giấy phép asset.
5. **Compose:** ưu tiên Remotion/React/TypeScript nếu môi trường hiện có phù hợp; phương án tối giản là SVG/HTML + FFmpeg. Không cài runtime lớn hoặc dependency mới trước khi có brief và đánh giá môi trường.
6. **QA:** kiểm tra schema, overflow, subtitle, safe area, chart labels, khoảng đọc, black frames, audio peaks/silence và metadata video.
7. **Human review gates:** duyệt script, scene plan, voice/assets, bản render và bản cuối; không tự approve hoặc publish.

## Quality gates dự kiến

- Không có text/label tràn khung hoặc bị UI nền tảng che.
- Mọi chart label và con số khớp dữ liệu đầu vào; nguồn được ghi rõ.
- Subtitle tiếng Việt đúng chính tả, không che chart và khớp lời thoại.
- Mỗi cảnh có đủ thời gian đọc; không chuyển cảnh quá nhanh.
- Highlight chỉ xuất hiện khi cue tương ứng được phát.
- Không có frame đen ngoài chủ đích, frame lỗi, audio clipping hoặc khoảng lặng bất thường.
- Metadata đầu ra đúng 1080×1920, 30 fps (hoặc profile đã được duyệt).
- Intro/outro BHT và logo chính thức được dùng đúng policy.

## Ngoài phạm vi hiện tại

- Chưa xây pipeline text-to-motion graphics.
- Chưa tạo script, lesson data, chart hoặc video mẫu cho một môn học cụ thể vì chưa có đề bài và số liệu được cung cấp.
- Chưa cài thêm Remotion runtime, package hoặc model chỉ để tạo demo.
- Chưa kiểm chứng trên video tham chiếu IELTS 1984 thực tế.

## Điều kiện bắt đầu triển khai

Chỉ bắt đầu feature này khi có đề bài cụ thể, dữ liệu/chart có nguồn, script/lời giải đã được duyệt, voice-over hoặc quyết định TTS rõ ràng và asset/reference cần thiết. Sau đó tách thành feature branch, schema, renderer và test riêng; không trộn vào pipeline lecture editor.