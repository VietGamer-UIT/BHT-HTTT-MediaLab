# Thông tin dự án BHT MediaLab

**Cập nhật:** 12/12/2026
**Mã nguồn:** VietGamer-UIT/BHT-HTTT-MediaLab
**Nhánh chính được đối chiếu:** `main`, commit `d27a4836f636474b809e0579ef72dacdfac086f4`

Tài liệu này giúp thành viên Ban Học tập, Ban Truyền thông và trợ lý AI hiểu MediaLab trước khi sử dụng hoặc sửa mã nguồn. Khi nội dung tài liệu khác với chương trình, cấu hình hoặc kiểm thử hiện tại, phải kiểm tra lại tệp thực tế.

## 1. MediaLab dùng để làm gì?

MediaLab phục vụ công việc làm video của Ban Học tập – Khoa Hệ thống Thông tin, Trường Đại học Công nghệ Thông tin.

Mục đích chính là tự động hóa việc hậu kỳ video mà Ban Truyền thông nhận từ người giảng: kiểm tra tư liệu, sắp xếp, biên tập, làm phụ đề, kết xuất, kiểm tra chất lượng và đóng gói.

Mục tiêu phát triển tiếp theo là tạo video từ một đề bài hoặc yêu cầu bằng văn bản. Video có thể giải thích nguyên lý, giảng lý thuyết hoặc hướng dẫn giải bài tập. Thành phẩm cần mang nhận diện BHT HTTT, gồm logo, màu sắc, kiểu chữ, đoạn mở đầu và đoạn kết thống nhất.

Hai quy trình hiện có:

| Tên trong mã nguồn | Đầu vào | Kết quả | Tình trạng |
|---|---|---|---|
| `lecture-edit` | Video, ảnh và tài liệu của một bài hoặc một chương | Video đã biên tập, phụ đề, đoạn ngắn và gói bàn giao | Bản thử nghiệm |
| `bht-explainer` | Tệp bài học JSON đã chuẩn bị, lời giảng, dữ kiện và tài nguyên | Video giải thích kết xuất bằng Remotion | Bản thử nghiệm |

Quy trình biên tập video có sẵn là ưu tiên trước mắt. Quy trình tạo video từ đề bài là hướng phát triển tiếp theo, chưa phải chức năng nhập một câu lệnh rồi nhận ngay video hoàn chỉnh.

## 2. Các môn học và đối tượng

Danh sách môn cuối kỳ BHT đang cần hỗ trợ:

| Khóa | Năm tuyển sinh | Môn học |
|---|---:|---|
| K21 | 2026 | Đại số tuyến tính, Giải tích, Nhập môn lập trình |
| K20 | 2025 | Cơ sở dữ liệu, Nhập môn mạng máy tính, Hệ điều hành |

BHT đã có mẫu slide. Khi làm video giải thích, dùng mẫu slide đã được cung cấp; không tự tạo thêm một bộ mẫu khác hoặc thay đổi nhận diện nếu chưa được thống nhất.

Lịch quay, đường dẫn bảng đăng ký, phân công từng người, lịch thi thử và lịch truyền thông được trao đổi trong nhóm nội bộ. Không đưa những thông tin điều hành theo từng đợt này vào tài liệu công khai của repository.

## 3. Người sử dụng và trách nhiệm

- **Người giảng:** chuẩn bị bài, ghi hình, cung cấp slide, tài liệu, đáp án và cách viết thuật ngữ.
- **Người vận hành – Ban Truyền thông:** nhận tư liệu, tạo dự án, duyệt đề xuất biên tập, kết xuất video, kiểm tra phụ đề và đóng gói.
- **Người duyệt học thuật:** kiểm tra lời giảng, công thức, ví dụ, đáp án và thuật ngữ.
- **Người phụ trách kỹ thuật:** cài đặt, kiểm tra máy, mô hình và lỗi chương trình.
- **Người phụ trách đăng bài:** nhận bản cuối đã được duyệt và đăng lên nền tảng của BHT.

MediaLab không tự kết luận nội dung bài giảng đúng về mặt học thuật. Người soạn nội dung cần được người có trách nhiệm kiểm tra trước khi video được đăng.

## 4. Phạm vi hiện có và phần chưa có

### Đã có trong mã nguồn

- Nhận và kiểm tra video, âm thanh, ảnh và một số định dạng tài liệu.
- Đọc văn bản trong DOCX, PPTX và PDF có lớp văn bản; chưa tự nhận dạng chữ trong PDF chỉ có ảnh.
- Phân tích lời nói bằng Whisper khi mô hình đã được cài.
- Đề xuất biên tập, cho phép người vận hành duyệt từng bước và lưu trạng thái dự án.
- Kết xuất video ngang, dọc và vuông.
- Làm phụ đề, chèn logo, đoạn mở đầu và đoạn kết theo cấu hình thương hiệu.
- Kiểm tra tệp video, thời lượng, hình đen, âm thanh và gói bàn giao.
- Đề xuất các đoạn video ngắn theo từ khóa và mốc thời gian; người vận hành phải xem lại nội dung.
- Kiểm tra tệp bài học JSON, nguồn dữ kiện, biểu đồ, thứ tự cảnh và kết xuất video giải thích bằng Remotion.

### Chưa có hoặc chưa tích hợp

- Nhập một đề bài bất kỳ rồi tự tạo toàn bộ kịch bản, hình minh họa, lời đọc, phụ đề và video cuối mà không cần chuẩn bị tệp bài học.
- Tự đọc giáo trình bất kỳ rồi tạo bài giảng đã được kiểm chứng.
- Tự xác minh đáp án hoặc tính đúng đắn của kiến thức.
- Trợ lý học tập dùng RAG để tra cứu tài liệu.
- Tự đăng video lên website hoặc mạng xã hội.
- Website bài tập, đăng ký thi thử, mã QR điểm danh và quản lý danh mục sách.
- Đồng bộ nhiều camera hoặc tự ghép âm thanh rời với video.
- Adapter BHT cho HyperFrames hoặc FFmpeg trong quy trình tạo video giải thích.

## 5. Mục tiêu: từ một đề bài đến video mang nhận diện BHT

Đích đến của quy trình tạo video là để người dùng nhập đề bài bằng ngôn ngữ tự nhiên, sau đó hệ thống tạo một video hoàn chỉnh theo cách trình bày của BHT HTTT.

Ví dụ đề bài dùng để kiểm tra trong tương lai:

> Một gói tin có chiều dài L được truyền trên đường liên kết giữa 2 router có tốc độ truyền R = 20 Mbps, khoảng cách giữa 2 Router d = 300 km và tốc độ lan truyền là s = 3 × 10^8 m/s. Biết tổng thời gian trễ là 5 ms, hỏi gói tin có kích thước là bao nhiêu? Giả sử bỏ qua độ trễ xử lý và độ trễ xếp hàng.

Kết quả tính toán dùng để đối chiếu nội dung video:

- Độ trễ lan truyền: (300.000 / (3 × 10^8) = 0,001) giây = 1 ms.
- Độ trễ truyền: (5 - 1 = 4) ms.
- Kích thước gói tin: (20.000.000 × 0,004 = 80.000) bit = 10.000 byte, tức 10 kB theo hệ thập phân.

Một video đạt yêu cầu không chỉ đọc lại đề và đưa ra đáp số. Cần giải thích ý nghĩa các đại lượng, phân biệt độ trễ truyền với độ trễ lan truyền, trình bày công thức, thay số có đơn vị, nêu đáp án và kiểm tra lại kết quả.

Quy trình tương lai cần xử lý được các việc sau:

1. Hiểu đề bài và xác định kiến thức cần giải thích.
2. Lập lời giảng theo từng bước; kiểm tra phép tính và đơn vị.
3. Chọn sơ đồ, biểu đồ hoặc hoạt cảnh phù hợp với nội dung.
4. Chia cảnh và xác định lời đọc, phụ đề, thời lượng.
5. Áp dụng logo, màu sắc, kiểu chữ và đoạn mở đầu/kết thúc của BHT.
6. Kết xuất video và kiểm tra hình, tiếng, phụ đề.
7. Đưa bản xem trước cho người duyệt học thuật và người phụ trách truyền thông.

Đây là mục tiêu cần phát triển và kiểm thử, không phải mô tả khả năng hiện tại. Bản hiện tại vẫn cần tệp bài học JSON có cấu trúc và người duyệt nội dung.

## 6. Quy ước hashtag của BHT

Khi soạn nội dung đăng trên mạng xã hội, luôn có đủ ba hashtag:

`#BHTHTTT #UIT #HTTT`

Thêm hashtag theo loại nội dung:

| Loại nội dung | Hashtag cần thêm |
|---|---|
| Tuyển cộng tác viên | `#BHTHTTT_CTV #BHTHTTT_GEN{số thứ tự gen}` |
| Training | `#BHTHTTT_TRAINING` |
| Thi thử | `#BHTHTTT_THITHU` |
| Training hoặc thi thử giữa kỳ | `#BHTHTTT_GK #{viết_tắt_môn}` |
| Training hoặc thi thử cuối kỳ | `#BHTHTTT_CK #{viết_tắt_môn}` |

Thêm `#K21` hoặc `#K20` khi nội dung dành cho khóa tương ứng. Không tự đặt cách viết tắt môn nếu BHT chưa thống nhất.

Ví dụ một bài training cuối kỳ cho K21 có thể dùng:

`#BHTHTTT #UIT #HTTT #BHTHTTT_TRAINING #BHTHTTT_CK #{viết_tắt_môn} #K21`

## 7. Kiến trúc và các tệp cần đọc

| Thành phần | Đường dẫn | Vai trò |
|---|---|---|
| Quy trình biên tập | `lecture/` | Nhận tư liệu, phân tích, cắt, kết xuất và kiểm tra |
| Giao diện duyệt | `lecture/review.html`, `lecture/server.py` | Duyệt dự án trên máy vận hành |
| Tệp khởi chạy | `setup.cmd`, `setup.ps1`, `edit.cmd` | Cài đặt và mở MediaLab trên Windows |
| Mô tả quy trình biên tập | `pipeline_defs/lecture-edit.yaml` | Các bước và điểm dừng chờ duyệt |
| Mô tả quy trình giải thích | `pipeline_defs/bht-explainer.yaml` | Các bước tạo video giải thích |
| Bộ chuyển dữ liệu bài học | `tools/video/bht_lesson.py` | Chuyển tệp bài học thành dữ liệu cho Remotion |
| Chương trình tạo video giải thích | `tools/video/bht_explainer_pipeline.py` | Kiểm tra nguồn, dữ kiện, cảnh và tệp kết quả |
| Khuôn dạng bài học | `schemas/artifacts/bht-lesson.schema.json` | Quy định cấu trúc dữ liệu đầu vào |
| Nhận diện BHT | `assets/branding/ban-hoc-tap-httt/` | Logo, đoạn mở đầu, màu sắc và thuật ngữ |
| Quy tắc đồ họa | `styles/bht-educational-motion.yaml` | Màu và thành phần hình ảnh |
| Kiểm thử | `tests/lecture/`, `tests/video/` | Kiểm thử chức năng và lỗi đã được sửa |

## 8. Quy tắc vận hành

- Ưu tiên xử lý tại máy. Ngân sách cho dịch vụ bên ngoài mặc định là 0 USD; không tự chuyển sang dịch vụ trả phí khi thiếu mô hình cài trên máy.
- Không đổi giọng đọc tiếng Việt sang tiếng Anh để né lỗi. Quy trình tạo video giải thích chỉ dùng âm thanh được cung cấp, Piper tiếng Việt cài trên máy hoặc bản xem trước không lời.
- Không sửa tư liệu gốc. Không đưa video, âm thanh, bản chép lời hoặc dữ liệu cá nhân lên GitHub.
- Không ghi khóa truy cập, mã bí mật hoặc nội dung riêng tư vào tệp bài học, tệp theo dõi, nhật ký hoặc commit.
- Che mặt và tên chỉ hỗ trợ rà soát, không bảo đảm đã ẩn danh.
- Không tự đăng bài. Người có trách nhiệm phải duyệt bản cuối trước khi đăng.

## 9. Tình trạng kỹ thuật

- Phase 2, 3A, 3B, 4A, 4B và Phase 5 đã được tích hợp vào `main`.
- Commit main được đối chiếu: `d27a4836f636474b809e0579ef72dacdfac086f4`.
- Lượt CI trên commit này: 3.190 kiểm thử thành công, 17 kiểm thử bỏ qua và 14 kiểm tra phụ thành công.
- MediaLab vẫn là bản thử nghiệm nội bộ có kiểm soát.
- Chưa có bộ bài giảng thật được BHT cho phép sử dụng để chạy thử. Máy tính của người phụ trách cũng chưa được chạy thử; hiệu năng, bộ nhớ, chất lượng nhận dạng tiếng Việt và khả năng phát trên điện thoại đều chưa được đo.

## 10. Bộ nhận diện BHT

Tài nguyên hiện có:

- `logo.png`
- `intro.mp4`
- `brand.yaml`
- `glossary.yaml`

Cấu hình hiện tại dùng cùng `intro.mp4` cho đoạn mở đầu và đoạn kết. Chưa có tệp outro riêng. Vị trí logo mặc định nằm ở vùng giữa phía trên. Kiểu chữ khai báo gồm Segoe UI, Be Vietnam Pro và Noto Sans.

Khi làm video mới, giữ logo, màu sắc, kiểu chữ và vùng an toàn thống nhất. Không tự vẽ logo thay thế. Nếu BHT muốn đoạn kết khác đoạn mở đầu, cần cung cấp tài nguyên đã duyệt rồi mới cập nhật cấu hình.

## 11. Cách cung cấp ngữ cảnh cho ChatGPT

Không cần đưa toàn bộ repository vào mỗi cuộc trò chuyện. Với mỗi nhiệm vụ:

1. Gửi đường dẫn repository.
2. Đưa `README.md` và tài liệu này làm ngữ cảnh chung.
3. Gửi thêm đúng tài liệu, mã nguồn hoặc tư liệu liên quan đến việc đang làm.
4. Nêu rõ kết quả cần có, phần không được sửa và người duyệt.
5. Yêu cầu đọc tệp thực tế trước khi kết luận; không suy đoán từ tên tệp.

Prompt mẫu:

> Bạn đang hỗ trợ dự án BHT MediaLab của Ban Học tập – Khoa Hệ thống Thông tin, UIT. Hãy đọc README.md và docs/BHT_CONTEXT.md trước. Nhiệm vụ lần này là: [mô tả nhiệm vụ]. Đọc các mã nguồn và bài kiểm thử liên quan trước khi sửa. Giữ nguyên tài liệu và kỹ năng thuộc OpenMontage; không tự dùng dịch vụ trả phí, không tải tư liệu riêng tư lên mạng và không tự đăng video. Phân biệt rõ tính năng đã có, đề xuất và phần cần BHT xác nhận. Viết tài liệu bằng tiếng Việt tự nhiên, dùng từ ngữ cụ thể, không thêm câu quảng cáo hoặc nguồn không kiểm chứng. Sau khi làm, chạy kiểm tra phù hợp và báo rõ tệp đã đổi cùng những giới hạn còn lại.

Với một video cụ thể, gửi thêm đề bài, tài liệu, đáp án đã được duyệt, thời lượng mong muốn, tỷ lệ khung hình, giọng đọc và quyền sử dụng hình ảnh/âm thanh. Chỉ gửi dữ liệu được phép chia sẻ.

## 12. Quy ước viết tài liệu

Tài liệu nên giống cách một thành viên giải thích công việc cho thành viên khác:

- Nói rõ việc cần làm, người phụ trách và điều kiện hoàn thành.
- Dùng tên chức năng, đường dẫn, số liệu và ví dụ cụ thể.
- Viết tiếng Việt nhất quán. Giữ nguyên tên phần mềm, tên mô hình, lệnh, đường dẫn và định danh trong mã nguồn khi cần.
- Tránh lời khen chung chung, câu kết luận khuôn mẫu và khẩu hiệu không có thông tin cụ thể.
- Không lặp một ý bằng nhiều gạch đầu dòng chỉ để làm đoạn văn dài hơn.
- Không biến thông tin dự kiến thành lịch đã chốt.
- Nếu chưa có dữ liệu, ghi rõ chưa xác nhận thay vì tự điền.

Mục tiêu là để người đọc hiểu và làm đúng việc. Người phụ trách vẫn cần đọc duyệt trước khi phát hành; không có cách viết nào bảo đảm kết quả của một công cụ nhận diện AI.

## 13. Cách quản lý nhánh trên GitHub

- `main` là nhánh dùng chung; chỉ đưa thay đổi vào sau khi đã kiểm tra và duyệt yêu cầu hợp nhất.
- Công việc mới nên tạo nhánh riêng theo loại việc, ví dụ `feat/`, `fix/` hoặc `docs/`.
- Khi yêu cầu hợp nhất đã được nhập vào `main`, có thể xóa nhánh công việc nếu không còn thay đổi riêng cần giữ.
- Nhánh thử nghiệm đã hoàn tất và không còn được sử dụng có thể xóa.
- Không xóa nhánh còn chứa mã nguồn hoặc tài liệu chưa được nhập vào `main` nếu chưa kiểm tra phần khác biệt.
- Với nhánh đã đóng yêu cầu hợp nhất nhưng còn chức năng riêng, chỉ lấy từng thay đổi cần thiết; không nhập toàn bộ nhánh cũ vào `main`.
- Giữ nhánh đang gắn với yêu cầu hợp nhất còn mở cho đến khi yêu cầu đó được nhập hoặc đóng.

Không cần xóa mọi nhánh ngay sau khi tạo. Chỉ nên giữ các nhánh đang làm việc hoặc còn lưu thay đổi có thể cần dùng; dọn các nhánh thử nghiệm đã hết mục đích.
