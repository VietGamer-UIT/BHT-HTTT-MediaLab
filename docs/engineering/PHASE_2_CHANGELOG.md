# Phase 2 — Nhật ký gia cố chất lượng

**Ngày ghi nhận:** 11/12/2026  
**Nhánh phát triển tại thời điểm đó:** `fix/phase-2-ci-quality-hardening`  
**Base lịch sử:** PR #6, head `e23356798c1bd82f3d440214c15c2387160a36cb`.

Tài liệu này lưu lại giai đoạn xử lý lỗi và chuẩn hóa test của Phase 2. PR #6 sau đó đã đóng nhưng không merge vì branch lệch nhiều so với main. Không được hiểu toàn bộ nội dung trên branch đó là code đang có trong main.

## 1. Tình trạng CI trước khi sửa

- Main lúc đó: `d653d7f10551888dcd50617fd64bc1317a9a0a84`; run 48582119649 thành công.
- PR #6 mở tại `e23356798c1bd82f3d440214c15c2387160a36cb`.
- Run mới nhất lúc kiểm tra: 48705973298; một job thất bại.
- Pytest: 3.046 passed, 17 skipped, 1 failed, 14 subtests passed.
- Lỗi duy nhất: test chờ chuỗi “not stored”, trong khi fixture ghi “no private footage is stored in the repository”.

Một run cũ hơn ghi nhận 3.025 passed, 17 skipped và 8 failed. Tám lỗi đã được kiểm tra lại trên run mới và pass: BHT planning, compose runtime, theme contrast, slide motion trong khoảng lặng, silent pause, DOCX chỉ chứa ảnh, duration-weighted profile và thumbnail scoring.

## 2. Các hướng sửa đã được thực hiện trên branch candidate

| Khu vực | Nguyên nhân | Hướng sửa | Test liên quan |
|---|---|---|---|
| Golden scenario | Assertion dùng từ đồng nghĩa khác fixture | Kiểm tra đúng câu thông báo quyền riêng tư | Golden portability |
| BHT runtime | Adapter mặc định cứng Remotion | Yêu cầu runtime được chọn rõ ràng; từ chối lựa chọn chưa hỗ trợ | BHT lesson |
| BHT skill/manifest | Tài liệu mô tả rộng hơn adapter | Ghi rõ Remotion-only và điều kiện dừng | Runtime contract |
| Project path | Project ID có thể bị hiểu như đường dẫn tùy ý | Kiểm tra slug và vị trí thư mục sau resolve | Reliability |
| Observability | Thiếu thông tin liên kết một lần chạy | Ghi sự kiện JSONL, loại bỏ dữ liệu riêng tư | Reliability |
| Static analysis | Compile chỉ bao phủ ít file | Thêm Ruff, Mypy theo phạm vi và compileall | CI lint/type |
| Feedback | Chỉ chạy full suite | Thêm lượt regression riêng trước full suite | test-regressions |

Không kết luận các thay đổi candidate đều được merge. Báo cáo trạng thái hiện tại nằm ở [Báo cáo kiểm thử](FINAL_TEST_REPORT.md) và [Những giới hạn hiện tại](KNOWN_LIMITATIONS.md).

## 3. Các giới hạn không được coi là đã xử lý

- Không có kiểm thử Windows 10/11 + RTX 4060 trong giai đoạn này.
- Chưa xác nhận CUDA/NVENC và chất lượng Whisper/Piper trên footage thật.
- Mypy chỉ áp dụng cho một số module, không phải strict typing toàn repository.
- BHT Explainer của adapter hiện tại chỉ hỗ trợ Remotion.
- CI Ubuntu không thay thế pilot Windows hoặc việc xem hết video.

## 4. Lệnh tái hiện kiểm thử

```bash
make lint
make test-regressions
make test
make test-contracts
cd remotion-composer
npm ci --ignore-scripts --no-audit --no-fund
npx tsc --noEmit
```

Chỉ cập nhật kết quả sau khi GitHub Actions ghi nhận trên đúng commit.
