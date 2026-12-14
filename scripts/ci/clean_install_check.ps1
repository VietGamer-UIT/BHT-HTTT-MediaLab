# Thử như máy mới clone: bỏ Python, Node, FFmpeg có sẵn trên máy CI khỏi PATH, chạy cài đặt một lần,
# mở MediaLab rồi tạo một video giải bài qua đúng API mà giao diện dùng.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Resolve-Path "$PSScriptRoot\..\..")
$env:PATH = "$env:SystemRoot\System32;$env:SystemRoot;$env:SystemRoot\System32\WindowsPowerShell\v1.0;$env:SystemRoot\System32\Wbem"
$env:MEDIALAB_HOME = Join-Path $PWD 'ci-output\home'
$env:PYTHONUTF8 = '1'
New-Item -ItemType Directory -Force 'ci-output' | Out-Null

foreach ($tool in 'python', 'node', 'npm', 'ffmpeg') {
    if (Get-Command $tool -ErrorAction SilentlyContinue) { throw "$tool vẫn còn trên PATH, máy chưa đủ sạch để thử" }
}

& cmd /c "scripts\windows\setup.cmd /auto"
if (-not (Test-Path '.venv\setup-v6-done')) { throw 'Cài đặt chưa xong (không thấy .venv\setup-v6-done)' }

# Mọi đuôi tài liệu các bạn hay gửi (Word, PowerPoint, Excel cũ và mới, PDF, PDF quét, ảnh, TXT, Markdown).
& '.venv\Scripts\python.exe' 'scripts\ci\document_check.py'
if ($LASTEXITCODE -ne 0) { throw 'Có tài liệu mẫu đọc không đúng' }

$hub = Start-Process -FilePath '.venv\Scripts\python.exe' -ArgumentList '-m', 'medialab', '--no-browser' `
    -RedirectStandardOutput 'ci-output\hub.log' -RedirectStandardError 'ci-output\hub-err.log' -PassThru -NoNewWindow
try {
    $base = 'http://127.0.0.1:8760'
    for ($i = 0; $i -lt 60; $i++) {
        try { $health = Invoke-RestMethod "$base/api/health"; break } catch { Start-Sleep 2 }
    }
    if (-not $health) { throw 'MediaLab không mở được ở cổng 8760' }
    Invoke-WebRequest "$base/" -UseBasicParsing -OutFile 'ci-output\hub.html'
    Write-Host "MediaLab $($health.version) đã chạy"

    $body = @{ name = 'Thử máy sạch'; kind = 'explainer'; prompt = 'Thrashing là gì, vì sao máy chậm?' } | ConvertTo-Json
    $project = Invoke-RestMethod "$base/api/projects" -Method Post -ContentType 'application/json; charset=utf-8' `
        -Body ([Text.Encoding]::UTF8.GetBytes($body))
    $job = Invoke-RestMethod "$base/api/projects/$($project.id)/run" -Method Post
    $deadline = (Get-Date).AddMinutes(75)
    do {
        Start-Sleep 20
        $state = (Invoke-RestMethod "$base/api/projects/$($project.id)").jobs | Where-Object id -eq $job.id
        Write-Host "$(Get-Date -Format HH:mm:ss) $($state.status)"
    } while ($state.status -in 'queued', 'running' -and (Get-Date) -lt $deadline)
    (Invoke-RestMethod "$base/api/jobs/$($job.id)/log") | Out-File 'ci-output\job.log' -Encoding utf8
    if ($state.status -ne 'done') { throw "Việc dựng video kết thúc với trạng thái $($state.status)" }
    $video = Get-ChildItem -LiteralPath $env:MEDIALAB_HOME -Recurse -Filter '*.mp4' |
        Where-Object Name -notlike '*.part*' | Sort-Object Length -Descending | Select-Object -First 1
    if (-not $video -or $video.Length -lt 100KB) { throw 'Không thấy video đầu ra' }
    Copy-Item -LiteralPath $video.FullName 'ci-output\video.mp4'
    Write-Host "Video: $($video.FullName) ($([int]($video.Length / 1KB)) KB)"
} catch {
    foreach ($log in 'ci-output\hub.log', 'ci-output\hub-err.log', 'ci-output\job.log') {
        if (Test-Path $log) { Write-Host "----- $log"; Get-Content $log -Tail 60 }
    }
    throw
} finally {
    Stop-Process -Id $hub.Id -Force -ErrorAction SilentlyContinue
}
