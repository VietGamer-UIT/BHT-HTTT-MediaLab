# MediaLab — Hướng dẫn sử dụng cho thành viên BHT (Windows)

MediaLab chạy local và **không tự đăng video**. Luôn giữ source gốc; xem/nghe toàn bộ output trước khi dùng.

## 1. Cài lần đầu

Yêu cầu: Windows 10/11 64-bit, Internet khi cài dependencies, tối thiểu 6 GB trống theo setup script (video dài cần nhiều hơn). Không bắt buộc NVIDIA GPU. Node.js cần cho Remotion; cài Node.js 24 rồi mở PowerShell mới.

1. Tải ZIP từ branch/PR đã được BHT chấp thuận và giải nén vào thư mục local.
2. Chạy `setup.cmd`. Script tạo Python riêng, cài lecture dependencies và FFmpeg nếu máy chưa có.
3. Setup mặc định **không tải model Whisper/face lớn** và không cài CUDA tự động.
4. Kiểm tra Node/npm và cài Remotion:

```powershell
node --version
npm --version
Set-Location "C:\\BHT\\BHT-HTTT-MediaLab"
Set-Location .\\remotion-composer
npm ci
Set-Location ..
.\\.venv\\Scripts\\python.exe -m lecture doctor
```

Model warnings là bình thường nếu chưa dùng transcription/face features. FFmpeg/brand errors phải xử lý.

## 2. Model và tài nguyên

Chuyển model sang ổ khác:

```powershell
$env:OPENMONTAGE_MODELS_DIR = "D:\\MediaLabModels"
```

Chọn Whisper nhỏ trước khi tải:

```powershell
$env:LECTURE_WHISPER_SIZE = "small"
.\\.venv\\Scripts\\python.exe -m lecture doctor --download-models
```

Đây là opt-in và có thể tải nhiều GB (Whisper, face model, denoiser). Model nhỏ tiết kiệm RAM hơn nhưng có thể sai thuật ngữ tiếng Việt. Human phải review transcript. Nếu chưa cài model, job sẽ dừng với hướng dẫn; không tự tải qua mạng.

Bật CUDA libs khi chủ động muốn cài trên máy NVIDIA:

```powershell
$env:MEDIALAB_INSTALL_CUDA = "1"
.\\setup.cmd
```

GPU có mặt không bảo đảm CUDA/NVENC chạy. Không có model thì có thể ingest/inspect qua media foundation và chạy BHT Explainer với lesson/audio có sẵn hoặc silent. Workflow `python -m lecture edit/run` hiện cần Whisper local ở bước analyze; không thể hoàn tất video-edit job nếu chưa cài model. Local Piper cũng cần voice/model riêng. Không có cloud/English/paid fallback tự động.

## 3. Talking-head

```powershell
.\\.venv\\Scripts\\python.exe -m lecture edit "D:\\BHT\\input\\talking-head.mp4" --workflow talking-head
```

Duyệt ingest, transcript, cuts, privacy, render, clips, package. Chỉ approve stage đang chờ.

## 4. Lecture / Slides

```powershell
.\\.venv\\Scripts\\python.exe -m lecture edit "D:\\BHT\\input\\lecture-folder" --workflow lecture --content-type slides
```

Ưu tiên landscape. Kiểm tra thời gian đọc slide, animation, công thức và nội dung không bị cắt.

## 5. Clip Factory

```powershell
.\\.venv\\Scripts\\python.exe -m lecture edit "D:\\BHT\\input\\long-recording.mp4" --workflow clip-factory
```

Với slide/screen recording thêm `--content-type slides`. Timeline nguồn được giữ nguyên; review từng clip boundary, ngữ cảnh, subtitle và audio.

## 6. Hybrid event

```powershell
.\\.venv\\Scripts\\python.exe -m lecture edit "D:\\BHT\\event-folder" --workflow hybrid-event
```

Review thứ tự nguồn, orientation, audio, quyền sử dụng và transitions. Maturity hiện Prototype/Beta.

## 7. Approve/reopen project

Lấy slug từ terminal, chỉ approve đúng stage đang chờ:

```powershell
.\\.venv\\Scripts\\python.exe -m lecture approve "<project-slug>" cuts
.\\.venv\\Scripts\\python.exe -m lecture reopen "<project-slug>" cuts
```

## 8. BHT Explainer

Tạo UTF-8 lesson JSON theo `schemas/artifacts/bht-lesson.schema.json`; khai báo source/fact refs, chart data, profile, Vietnamese script và để `script_review.status=draft`.

Validate/prepare trước:

```powershell
.\\.venv\\Scripts\\python.exe -m tools.video.bht_explainer_pipeline .\\lessons\\lesson.json --output .\\renders\\lesson.mp4 --artifacts-dir .\\projects\\lesson-001 --render-runtime remotion
```

Kiểm tra `lesson.json`, `sources.json`, `scene-plan.json`, `captions.json`, `subtitles.vi.srt`, `render-input.json`, `manifest.json` và QA. Chỉ sau khi người phụ trách nội dung thật sự duyệt, đổi script_review.status thành approved và chạy:

```powershell
.\\.venv\\Scripts\\python.exe -m tools.video.bht_explainer_pipeline .\\lessons\\lesson.json --output .\\renders\\lesson.mp4 --artifacts-dir .\\projects\\lesson-001 --render-runtime remotion --render
```

Adapter hiện chỉ hỗ trợ Remotion. Piper yêu cầu voice/model local tiếng Việt; có thể chọn silent hoặc supplied audio. Caption timing ước lượng cần nghe/đọc đối chiếu.

## 9. Final review

- Mở MP4 và xem từ đầu đến cuối.
- Kiểm tra resolution/aspect, stream, transitions, black frames và BHT branding.
- Nghe audio; kiểm tra clipping, volume, pronunciation và sync.
- Đọc SRT, dấu tiếng Việt, tên riêng, công thức, thuật ngữ.
- Chọn thumbnail từ frame thật.
- Đối chiếu QA/manifest với output.
- Xác nhận consent, source attribution và media rights.

Package Editing thường nằm ở `projects/<project>/renders/package/`. Giữ source và workspace; MediaLab không tự upload.

## 10. Troubleshooting

| Lỗi | Cách xử lý |
|---|---|
| Thiếu disk | Dọn ổ hoặc chuyển model directory; render cần thêm workspace |
| Doctor báo thiếu Whisper | Chọn small/base rồi chạy doctor --download-models hoặc dùng transcript có sẵn |
| Không thấy FFmpeg | Chạy lại setup, mở PowerShell mới, kiểm tra `ffmpeg -version` |
| Remotion/npm lỗi | Kiểm tra Node/npm và chạy `npm ci` trong remotion-composer |
| CUDA/NVENC lỗi | Bỏ CUDA option, dùng CPU/x264 sau khi probe |
| Piper thiếu model | Cài đúng voice tiếng Việt; không fallback English |
| SRT lệch audio | Chỉnh SRT/narration rồi render lại; chưa có forced alignment |
| Job gián đoạn | Giữ workspace/manifest/log; không xóa source; kiểm tra checkpoint trước job mới |
| QA fail | Không publish; xử lý nguyên nhân và render lại |

Khi báo lỗi, loại bỏ transcript, API keys, đường dẫn cá nhân và dữ liệu riêng tư khỏi log. Không đính kèm footage gốc vào issue công khai.
