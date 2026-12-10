# Bộ nhận diện của Ban Học tập

Đây là asset chính thức được pipeline `lecture-edit` của BHT MediaLab yêu cầu khi xuất video.

| File | Dùng để làm gì |
|---|---|
| `logo.png` | Logo watermark trên phần nội dung (theo vị trí được chọn) |
| `intro.mp4` | Asset intro; profile hiện cũng trỏ outro tới file này |
| `brand.yaml` | Tên đơn vị, màu, font, thời lượng intro/outro và cấu hình watermark |

Pipeline kiểm tra profile, logo, intro, outro và thông số watermark trước khi render. Nếu thiếu asset hoặc cấu hình nhận diện bị tắt/sai, render phải dừng với thông báo lỗi; không tự thay bằng logo khác hay bỏ intro/outro.

Logo và video là tài sản nhận diện của Ban Học tập Khoa Hệ thống Thông tin, UIT. Không dùng cho video của nhóm khác nếu chưa được Ban cho phép.

Muốn thay asset, maintainer phải xác nhận quyền sử dụng, cập nhật `brand.yaml` và chạy test render/QA trước khi phát hành.