# Đồng bộ OpenMontage upstream

Repo BHT không phải GitHub fork chính thức, nên commit mới từ `OpenMontageInc/OpenMontage` không tự chạy vào `main`.

## Automation

- Workflow: [`.github/workflows/upstream-sync.yml`](../.github/workflows/upstream-sync.yml).
- Chạy tự động vào **thứ Hai hàng tuần lúc 09:17 giờ Việt Nam**; cũng có thể chạy thủ công trong tab **Actions → OpenMontage upstream sync → Run workflow**.
- Workflow lấy `OpenMontageInc/OpenMontage:main`, kiểm tra lịch sử chung, rồi tạo/cập nhật draft PR `automation/openmontage-upstream-sync` hướng vào BHT `main`.
- Workflow không tự merge. Nhánh `main` của BHT không bị ghi trực tiếp.
- Nếu upstream sửa một file BHT đã tùy biến, hoặc phát sinh merge conflict, workflow dừng và ghi danh sách đường dẫn vào phần Summary. Không tự giải quyết conflict.

## Cần bật quyền tạo pull request một lần

Trong repo BHT, mở **Settings → Actions → General → Workflow permissions**, bật **Allow GitHub Actions to create and approve pull requests**, rồi Save. Workflow chỉ yêu cầu hai quyền ghi tối thiểu: `contents: write` và `pull-requests: write`.

## Cách duyệt một bản cập nhật

1. Mở draft PR do workflow tạo và xem toàn bộ Files changed.
2. Kiểm tra xem thay đổi upstream có ảnh hưởng pipeline `lecture-edit`, branding, bộ cài Windows hoặc các dependency BHT không.
3. Khi đã xem diff và sẵn sàng chạy kiểm thử, bấm **Ready for review**. PR do `GITHUB_TOKEN` tạo có thể khiến các lần chạy từ sự kiện mở/cập nhật PR phải chờ phê duyệt; sự kiện `ready_for_review` do người dùng thao tác là đường kích hoạt CI rõ ràng sau bước review.
4. Chỉ merge sau khi CI xanh và người phụ trách đã xem diff. Không bật auto-merge.

Nếu workflow được chạy lại khi PR đã mở, action sẽ cập nhật cùng PR và đưa nó về draft để đội tiếp tục duyệt. Sau mỗi lần cập nhật, bấm **Ready for review** lại để chạy CI.

## Chính sách bảo vệ

Workflow không đồng bộ tự động các file BHT đã thêm hoặc sửa tại thời điểm tách nhánh, bao gồm `lecture/`, branding, installer, pipeline `lecture-edit`, các file cấu hình liên quan và các test đã tùy biến. Khi upstream chạm vào một trong các đường dẫn được bảo vệ, cần audit và tích hợp thủ công.

Để lấy ngay các commit upstream đang chờ sau khi PR cài automation này được merge, vào **Actions → OpenMontage upstream sync → Run workflow**.