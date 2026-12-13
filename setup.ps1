# Cài dependency nền tảng cho MediaLab trên Windows. Model lớn chỉ cài khi người dùng yêu cầu; CUDA cài sẵn nếu máy có GPU NVIDIA.
# Mọi công cụ nằm trong thư mục .tools và .venv của repo. Chạy lại nhiều lần vẫn an toàn.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Set-Location -LiteralPath $PSScriptRoot
$tools = Join-Path $PSScriptRoot '.tools'
$venv = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$env:PYTHONUTF8 = '1'

function Invoke-Checked([string]$What, [scriptblock]$Command) {
    Write-Host "==> $What" -ForegroundColor Cyan
    & $Command
    if ($LASTEXITCODE -ne 0) { throw "$What không thành công (mã $LASTEXITCODE). Kiểm tra mạng rồi bấm đúp lại MediaLab.cmd." }
}
function Get-Zip([string]$What, [string]$Url, [string]$Name) {
    New-Item -ItemType Directory -Force $tools | Out-Null
    $zip = Join-Path $tools "$Name.zip"
    Invoke-Checked "Tải $What" { curl.exe -L --fail --retry 3 --progress-bar -o $zip $Url }
    $folder = Join-Path $tools "$Name-new"
    if (Test-Path -LiteralPath $folder) { Remove-Item -LiteralPath $folder -Recurse -Force }
    Expand-Archive -LiteralPath $zip -DestinationPath $folder
    Remove-Item -LiteralPath $zip
    return $folder
}

$free = (Get-Item -LiteralPath $PSScriptRoot).PSDrive.Free / 1GB
if ($free -lt 6) { throw ("Ổ đĩa chỉ còn {0:N1} GB trống, cần ít nhất 6 GB." -f $free) }

if (-not (Test-Path -LiteralPath $venv)) {
    $uv = Join-Path $tools 'uv\uv.exe'
    if (-not (Test-Path -LiteralPath $uv)) {
        $folder = Get-Zip 'trình cài Python' 'https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip' 'uv'
        Move-Item -LiteralPath $folder -Destination (Join-Path $tools 'uv')
    }
    $env:UV_PYTHON_INSTALL_DIR = Join-Path $tools 'python'
    $env:UV_LINK_MODE = 'copy'
    Invoke-Checked 'Cài Python 3.12 riêng cho repo' { & $uv venv --python 3.12 --python-preference only-managed --seed .venv }
}
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue) -and -not (Test-Path -LiteralPath (Join-Path $tools 'ffmpeg\bin\ffmpeg.exe'))) {
    $folder = Get-Zip 'FFmpeg (khoảng 100 MB)' 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip' 'ffmpeg'
    Move-Item -LiteralPath (Get-ChildItem -LiteralPath $folder -Directory | Select-Object -First 1).FullName -Destination (Join-Path $tools 'ffmpeg')
    Remove-Item -LiteralPath $folder -Recurse -Force
}
$ffbin = Join-Path $tools 'ffmpeg\bin'
if (Test-Path -LiteralPath $ffbin) { $env:PATH = "$ffbin;$env:PATH" }
Invoke-Checked 'Cài thư viện Python' { & $venv -m pip install --disable-pip-version-check -q -r requirements-lecture.txt }
# Windows mới cài thường thiếu thư viện C++. Đặt cạnh python.exe thì Windows tìm thấy trước tiên.
$base = & $venv -c "import sys; print(sys.base_prefix)"
if ($base -like "$tools*") {
    Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot '.venv') -Recurse -Filter 'msvcp140*.dll' |
        Where-Object { $_.FullName -notlike '*site-packages*' } | Copy-Item -Destination $base -Force
}
# Giọng đọc tiếng Việt cho video giải bài (Piper, khoảng 60 MB). Chỉ tải khi chưa có.
Invoke-Checked 'Cài Piper đọc tiếng Việt' { & $venv -m pip install --disable-pip-version-check -q 'piper-tts>=1.3' }
$piperDir = if ($env:OPENMONTAGE_MODELS_DIR) { Join-Path $env:OPENMONTAGE_MODELS_DIR 'Piper' } else { Join-Path $HOME '.openmontage\models\Piper' }
if (-not (Get-ChildItem -LiteralPath $piperDir -Recurse -Filter 'vi_VN-vais1000-medium.onnx' -ErrorAction SilentlyContinue)) {
    New-Item -ItemType Directory -Force -Path $piperDir | Out-Null
    Invoke-Checked 'Tải giọng vi_VN-vais1000-medium' { & $venv -m piper.download_voices --download-dir $piperDir 'vi_VN-vais1000-medium' }
}
# Giọng nam đọc tiếng Việt cho video giải bài (VieNeu-TTS, Apache-2.0, chạy bằng CPU, không cần API).
# Lần đầu tải model giọng đọc từ Hugging Face. Đặt MEDIALAB_SKIP_VIENEU=1 để bỏ qua và dùng giọng Piper cũ.
if ($env:MEDIALAB_SKIP_VIENEU -ne '1') {
    Invoke-Checked 'Cài giọng đọc VieNeu-TTS' { & $venv -m pip install --disable-pip-version-check -q 'vieneu>=3.8,<4' }
    Invoke-Checked 'Tải model giọng đọc và thử một câu (chỉ tải lần đầu)' { & $venv -m tools.video.bht_voice --warmup }
}
# Mặc định máy có GPU NVIDIA thì cài thư viện tăng tốc phiên âm. Đặt MEDIALAB_INSTALL_CUDA=0 để bỏ qua.
if ((Get-Command nvidia-smi -ErrorAction SilentlyContinue) -and $env:MEDIALAB_INSTALL_CUDA -ne '0') {
    Invoke-Checked 'Cài thư viện tăng tốc phiên âm CUDA (khoảng 600 MB, chỉ tải lần đầu)' { & $venv -m pip install --disable-pip-version-check -q 'nvidia-cublas-cu12' }
} elseif (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
    Write-Host '[BỎ QUA] Đã tắt cài CUDA bằng MEDIALAB_INSTALL_CUDA=0. Phiên âm sẽ chạy bằng CPU.' -ForegroundColor Yellow
} else {
    Write-Host '[GHI CHÚ] Không thấy GPU NVIDIA. Phiên âm chạy bằng CPU, xuất video vẫn dùng GPU AMD/Intel nếu có.' -ForegroundColor Yellow
}
# Video giải bài dựng bằng Remotion, cần Node.js. Máy chưa có thì tải bản Node.js chạy tại chỗ (khoảng 30 MB) vào .tools.
$node = Join-Path $tools 'node'
if (-not (Get-Command npm -ErrorAction SilentlyContinue) -and -not (Test-Path -LiteralPath (Join-Path $node 'npm.cmd'))) {
    $folder = Get-Zip 'Node.js (khoảng 30 MB)' 'https://nodejs.org/dist/v22.12.0/node-v22.12.0-win-x64.zip' 'node'
    Move-Item -LiteralPath (Get-ChildItem -LiteralPath $folder -Directory | Select-Object -First 1).FullName -Destination $node
    Remove-Item -LiteralPath $folder -Recurse -Force
}
if (Test-Path -LiteralPath (Join-Path $node 'npm.cmd')) { $env:PATH = "$node;$env:PATH" }
# Thư viện dựng video giải bài (Remotion). Chỉ cài khi chưa có, để chạy lại setup không tải lại.
if (Get-Command npm -ErrorAction SilentlyContinue) {
    $rc = Join-Path $PSScriptRoot 'remotion-composer'
    if (-not (Test-Path -LiteralPath (Join-Path $rc 'node_modules\remotion'))) {
        Push-Location $rc
        try {
            Invoke-Checked 'Cài thư viện dựng video Remotion' { npm ci --no-audit --no-fund }
            Invoke-Checked 'Tải trình duyệt nền Remotion dùng để dựng (khoảng 100 MB)' { npx remotion browser ensure }
        } finally { Pop-Location }
    }
} else {
    Write-Host '[CẢNH BÁO] Không cài được Node.js. Video giải bài chưa dựng được; biên tập video vẫn dùng được.' -ForegroundColor Yellow
}
Invoke-Checked 'Kiểm tra công cụ và cấu hình (không tự tải model lớn)' { & $venv -m lecture doctor }
Set-Content -LiteralPath (Join-Path $PSScriptRoot '.venv\setup-done') -Value (Get-Date)
Set-Content -LiteralPath (Join-Path $PSScriptRoot '.venv\setup-v5-done') -Value (Get-Date)
Write-Host "`nXong. Bấm đúp MediaLab.cmd để mở MediaLab." -ForegroundColor Green
