# MediaLab.cmd chạy file này đầu tiên: máy clone repo bằng git thì lấy bản mới nhất trên GitHub.
# Không có mạng, không có Git, tải repo dạng ZIP hay lỡ sửa file trong repo thì bỏ qua, chạy bản đang có.
# Trả mã 10 khi vừa có bản mới, để MediaLab.cmd mở lại chính nó bằng bản mới.
# Bốn dòng đầu của MediaLab.cmd phải giữ nguyên từng ký tự: cmd đọc tiếp file theo vị trí byte,
# nên dòng gọi file này phải nằm đúng chỗ cũ sau khi git đổi nội dung MediaLab.cmd.
# Đặt MEDIALAB_NO_UPDATE=1 để không tự cập nhật.
param([string]$Root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path)
$ErrorActionPreference = 'Continue'
if ($env:MEDIALAB_NO_UPDATE -eq '1') { exit 0 }
if (-not (Test-Path -LiteralPath (Join-Path $Root '.git'))) { exit 0 }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { exit 0 }
$env:GIT_TERMINAL_PROMPT = '0'
Set-Location -LiteralPath $Root
$branch = & git symbolic-ref --short -q HEAD 2>$null
if (-not $branch) { exit 0 }
$before = & git rev-parse HEAD
Write-Host '==> Kiểm tra bản mới của MediaLab' -ForegroundColor Cyan
& git -c http.lowSpeedLimit=1000 -c http.lowSpeedTime=20 pull --ff-only --quiet 2>&1 | ForEach-Object { "$_" } | Out-Host
if ($LASTEXITCODE -ne 0) {
    Write-Host 'Chưa cập nhật được (mất mạng hoặc có file trong repo đã bị sửa). MediaLab chạy bản đang có.' -ForegroundColor Yellow
    exit 0
}
$after = & git rev-parse HEAD
if ($after -ne $before) {
    Write-Host 'Đã cập nhật MediaLab lên bản mới.' -ForegroundColor Green
    exit 10
}
exit 0
