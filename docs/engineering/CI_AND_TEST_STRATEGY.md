# Chiến lược CI và kiểm thử MediaLab

## Mục đích

CI giúp phát hiện lỗi code và hợp đồng dữ liệu trước khi merge. Một lượt CI xanh trên Ubuntu không chứng minh video BHT đã được xem hết hoặc chạy tốt trên máy Windows.

CI mặc định không gọi API trả phí, không tải model lớn, không upload footage và không xuất bản nội dung.

## Lệnh cho người phát triển

```bash
make install-dev
make lint
make test-regressions
make test
make test-contracts
cd remotion-composer
npm ci --ignore-scripts --no-audit --no-fund
npx tsc --noEmit
```

## Các bước kiểm tra tĩnh

- compileall: kiểm tra cú pháp các module lecture, observability và BHT lesson adapter.
- Ruff: kiểm tra lỗi Python trong các module BHT/lecture được quản lý và test hồi quy.
- Mypy: kiểm tra kiểu cho helper observability và BHT adapter theo phạm vi đã cấu hình.
- TypeScript: kiểm tra Remotion bằng `tsc --noEmit`.
- Pytest: chia nhóm regression, contract, media, GPU, model và bài test chậm.

CI không chạy lint nghiêm ngặt cho mọi module kế thừa trong repository.

## Các lớp kiểm thử

| Lớp | Mục đích |
|---|---|
| Unit | Kiểm tra hàm thuần, bộ phân tích, timeline và validator |
| Integration | Kiểm tra FFmpeg, FastAPI, filesystem và pipeline |
| Contract | Kiểm tra manifest, schema, skill, runtime và theme |
| Regression | Đảm bảo lỗi từng gặp không quay lại |
| Synthetic media | Tạo media giả bằng FFmpeg để kiểm tra đặc tính xác định |
| AI evaluation | Đánh giá theo bộ tình huống có chuẩn tham chiếu |
| Human acceptance | Dùng footage thật, nghe tiếng Việt, xem phụ đề, consent và toàn bộ video |

## Ranh giới CI và môi trường đặc biệt

| Kiểm tra | CI Ubuntu mặc định | Môi trường cần thiết |
|---|---|---|
| Python compile, lint, type | Có | Không |
| Schema và contract | Có | Fixture giả/lokal |
| TypeScript Remotion | Có | Node và npm lockfile |
| FFmpeg synthetic media | Có | FFmpeg Ubuntu |
| CUDA/NVENC/Whisper GPU | Không | Máy Windows/NVIDIA |
| Chất lượng Whisper/Piper | Không | Model local và người duyệt tiếng Việt |
| Footage thật và consent | Không | Pilot được cho phép |
| Render và xem hết video | Không | Máy mục tiêu và người duyệt |
| Provider trả phí/live | Không chạy mặc định | Chỉ khi được duyệt riêng |

## Log và dữ liệu riêng tư

Sự kiện stage của lecture được ghi vào `projects/<project-id>/logs/medialab-events.jsonl`. Log lưu ID, module, stage, trạng thái, thời lượng, loại exception và hành động tiếp theo.

Danh sách trường được phép ghi không bao gồm đường dẫn, tên file, transcript, nội dung exception, payload provider hoặc credential. Nếu log lỗi, quá trình biên tập vẫn có thể tiếp tục với cảnh báo.

Project ID phải là một thành phần đường dẫn hợp lệ; thư mục project được kiểm tra nằm bên trong thư mục projects.

## Khi CI thất bại

1. Xác định run, commit, job và step bị lỗi.
2. Đọc log của đúng commit.
3. Tái hiện lỗi bằng test nhỏ nhất.
4. Xác định lỗi thuộc implementation hay test.
5. Sửa nguyên nhân và thêm regression test.
6. Kiểm tra diff, không xóa assertion hoặc thêm file media/secret không liên quan.
7. Chạy lại CI trên đúng commit đang review.

Test bị skip phải có lý do. Những bài cần GPU/model nên chạy ở job riêng, không tùy tiện gắn skip để làm xanh CI.

## Bằng chứng trước khi phát hành

Báo cáo pilot cần ghi máy, phiên bản phần mềm, loại source, consent, tỷ lệ đầu ra, encoder, thời gian thực tế, kiểm tra phụ đề/audio, privacy, giới hạn và chữ ký người duyệt.

Không đưa footage, transcript, thông tin lớp học hoặc credential vào log/CI công khai.
