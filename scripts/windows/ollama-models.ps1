# MediaLab.cmd chạy file này mỗi lần mở app. Chỉ tải mô hình khi máy có Ollama mà còn thiếu mô hình,
# nên cài Ollama lúc nào thì lần mở MediaLab sau sẽ tự có đủ.
$ErrorActionPreference = 'Stop'
function Invoke-Checked([string]$What, [scriptblock]$Command) {
    Write-Host "==> $What" -ForegroundColor Cyan
    & $Command
    if ($LASTEXITCODE -ne 0) { throw "$What không thành công (mã $LASTEXITCODE)." }
}
# Máy đã cài Ollama thì tải sẵn hai mô hình MediaLab dùng: qwen3:4b soạn lời giảng (khoảng 2,5 GB)
# và qwen3-vl:4b-instruct đọc ảnh đề bài có công thức (khoảng 3,3 GB). Đã có thì bỏ qua.
# Đặt MEDIALAB_SKIP_OLLAMA_MODELS=1 để không tải. Máy chưa có Ollama thì MediaLab vẫn chạy, ảnh đọc bằng Tesseract.
$ollama = Get-Command ollama -ErrorAction SilentlyContinue
if (-not $ollama) {
    $guess = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
    if (Test-Path -LiteralPath $guess) { $ollama = Get-Item -LiteralPath $guess }
}
if ($ollama -and $env:MEDIALAB_SKIP_OLLAMA_MODELS -ne '1') {
    $ollamaExe = if ($ollama.Source) { $ollama.Source } else { $ollama.FullName }
    try {
        $up = $false
        try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 'http://127.0.0.1:11434/api/tags' | Out-Null; $up = $true } catch {}
        if (-not $up) {
            Start-Process -FilePath $ollamaExe -ArgumentList 'serve' -WindowStyle Hidden
            foreach ($i in 1..20) {
                Start-Sleep 1
                try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 'http://127.0.0.1:11434/api/tags' | Out-Null; $up = $true; break } catch {}
            }
        }
        if (-not $up) { throw 'Ollama không mở được.' }
        $have = (& $ollamaExe list 2>$null) -join "`n"
        foreach ($model in @('qwen3:4b', 'qwen3-vl:4b-instruct')) {
            if ($have -match [regex]::Escape($model)) { continue }
            Invoke-Checked "Tải mô hình $model cho Ollama (chỉ tải lần đầu)" { & $ollamaExe pull $model }
        }
    } catch {
        Write-Host "[CẢNH BÁO] Chưa tải được mô hình Ollama ($($_.Exception.Message)). MediaLab vẫn chạy, bấm đúp MediaLab.cmd lần sau để thử lại." -ForegroundColor Yellow
    }
} elseif (-not $ollama) {
    Write-Host '[GHI CHÚ] Máy chưa có Ollama. MediaLab vẫn làm video; muốn máy tự soạn lời giảng và đọc ảnh công thức thì cài Ollama từ https://ollama.com rồi mở lại MediaLab.' -ForegroundColor Yellow
}
