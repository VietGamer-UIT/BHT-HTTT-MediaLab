# Kiểm tra máy Windows cho MediaLab. Chỉ đọc thông tin, không cài hay tải gì.
# Chạy trong thư mục repo:  powershell -ExecutionPolicy Bypass -File scripts\windows\kiem-tra-may.ps1
# Kết quả in ra màn hình và lưu vào kiem-tra-may.txt (đường dẫn cá nhân được thay bằng ~).
$ErrorActionPreference = 'Continue'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$out = New-Object System.Collections.Generic.List[string]
function Say($k, $v) { $line = "{0,-22} {1}" -f $k, $v; $out.Add($line); Write-Host $line }
function Ver($cmd, $args1) {
  $c = Get-Command $cmd -ErrorAction SilentlyContinue
  if (-not $c) { return 'CHƯA CÓ' }
  try { return ((& $cmd @args1 2>&1 | Select-Object -First 1) -as [string]).Trim() } catch { return "LỖI: $_" }
}

Say '== Máy' ''
$os = Get-CimInstance Win32_OperatingSystem
Say 'Windows' "$($os.Caption) $($os.Version)"
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
Say 'CPU' "$($cpu.Name.Trim()) / $($cpu.NumberOfLogicalProcessors) luồng"
Say 'RAM' ("{0:N1} GB, trống {1:N1} GB" -f ($os.TotalVisibleMemorySize/1MB), ($os.FreePhysicalMemory/1MB))
Get-CimInstance Win32_VideoController | ForEach-Object { Say 'GPU' "$($_.Name) (driver $($_.DriverVersion))" }
$drive = (Get-Item .).PSDrive
Say 'Ổ đĩa repo' ("{0}: trống {1:N0} GB" -f $drive.Name, ($drive.Free/1GB))
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
  Say 'nvidia-smi' ((nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader) -join '; ')
  Say 'CUDA (driver)' (((nvidia-smi) | Select-String 'CUDA Version').ToString().Trim())
} else { Say 'nvidia-smi' 'CHƯA CÓ' }

Say '== Công cụ' ''
Say 'Python' (Ver python @('--version'))
if (Test-Path .venv\Scripts\python.exe) { Say 'Python .venv' (& .venv\Scripts\python.exe --version 2>&1) } else { Say 'Python .venv' 'CHƯA CÓ (chưa mở MediaLab.cmd lần nào)' }
Say 'Node.js' (Ver node @('--version'))
Say 'npm' (Ver npm @('--version'))
Say 'Rust (rustc)' (Ver rustc @('--version'))
Say 'Cargo' (Ver cargo @('--version'))
Say 'LLVM (clang)' (Ver clang @('--version'))
Say 'LIBCLANG_PATH' ($(if ($env:LIBCLANG_PATH) { 'có đặt' } else { 'chưa đặt' }))
Say 'Vulkan' ($(if (Get-Command vulkaninfo -ErrorAction SilentlyContinue) { ((vulkaninfo --summary 2>&1 | Select-String 'apiVersion' | Select-Object -First 1) -as [string]).Trim() } else { 'vulkaninfo CHƯA CÓ' }))
Say 'Tesseract' (Ver tesseract @('--version'))
Say 'Ollama' (Ver ollama @('--version'))
if (Get-Command ollama -ErrorAction SilentlyContinue) { (ollama list 2>&1) | ForEach-Object { Say '  model' $_ } }

Say '== FFmpeg' ''
Say 'ffmpeg' (Ver ffmpeg @('-hide_banner','-version'))
Say 'ffprobe' (Ver ffprobe @('-hide_banner','-version'))
if (Get-Command ffmpeg -ErrorAction SilentlyContinue) {
  $listed = ffmpeg -hide_banner -encoders 2>&1 | Out-String
  foreach ($enc in 'libx264','h264_nvenc','hevc_nvenc','h264_amf','h264_qsv') {
    if ($listed -notmatch "\b$enc\b") { Say $enc 'không có trong bản FFmpeg này'; continue }
    # Có trong danh sách chưa chắc dùng được: thử mã hóa 1 giây ảnh test, không ghi file.
    ffmpeg -hide_banner -loglevel error -f lavfi -i testsrc2=size=1280x720:rate=30 -t 1 -c:v $enc -f null - 2>$null
    Say $enc ($(if ($LASTEXITCODE -eq 0) { 'DÙNG ĐƯỢC' } else { 'có tên nhưng chạy lỗi' }))
  }
}

Say '== Mô hình trong .venv' ''
if (Test-Path .venv\Scripts\python.exe) {
  foreach ($m in 'faster_whisper','whisper','whisperx','piper','torch','fastapi') {
    & .venv\Scripts\python.exe -c "import importlib.util,sys;sys.exit(0 if importlib.util.find_spec('$m') else 1)" 2>$null
    Say $m ($(if ($LASTEXITCODE -eq 0) { 'có' } else { 'chưa có' }))
  }
  & .venv\Scripts\python.exe -c "import torch;print('CUDA dùng được' if torch.cuda.is_available() else 'CUDA không dùng được')" 2>$null | ForEach-Object { Say 'torch CUDA' $_ }
}
$onnx = Get-ChildItem -Recurse -Filter *.onnx -ErrorAction SilentlyContinue -Path . | Where-Object { $_.FullName -notmatch 'node_modules' } | Select-Object -First 10
foreach ($f in $onnx) { Say 'tệp .onnx' ("{0} ({1:N0} MB)" -f $f.Name, ($f.Length/1MB)) }
Say 'outro.mp4' ($(if (Test-Path assets\branding\ban-hoc-tap-httt\outro.mp4) { 'có' } else { 'chưa thấy trong assets\branding\ban-hoc-tap-httt' }))

$text = ($out -join "`r`n").Replace($env:USERPROFILE, '~')
$outDir = Join-Path $HOME 'MediaLab'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$outFile = Join-Path $outDir 'kiem-tra-may.txt'
Set-Content -Path $outFile -Value $text -Encoding UTF8
Write-Host "`nĐã lưu $outFile. Gửi tệp này khi cần hỗ trợ."
