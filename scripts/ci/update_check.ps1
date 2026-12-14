# Thử tự cập nhật của MediaLab.cmd trên Windows thật: một repo "gốc" có bản mới, một bản clone cũ của người dùng.
# Kiểm ba chuyện: lấy được bản mới và MediaLab.cmd chạy đúng bản mới (dù chính nó vừa bị git đổi),
# lần mở sau không cập nhật nữa, và bản clone có file bị sửa thì bỏ qua mà vẫn chạy.
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$tmp = Join-Path $env:RUNNER_TEMP 'update-check'
if (Test-Path $tmp) { Remove-Item -Recurse -Force $tmp }
New-Item -ItemType Directory -Force $tmp | Out-Null
$origin = Join-Path $tmp 'origin'
$user = Join-Path $tmp 'user'
function G { & git -c user.name=ci -c user.email=ci@example.invalid @args; if ($LASTEXITCODE -ne 0) { throw "git $args" } }

$head = ([IO.File]::ReadAllText((Join-Path $repo 'MediaLab.cmd')) -split "`r`n")[0..3] -join "`r`n"
function Write-Cmd([string]$Body) { [IO.File]::WriteAllText((Join-Path $origin 'MediaLab.cmd'), "$head`r`n$Body`r`n") }

G init -q -b main $origin
New-Item -ItemType Directory -Force (Join-Path $origin 'scripts\windows') | Out-Null
Copy-Item (Join-Path $repo 'scripts\windows\update.ps1') (Join-Path $origin 'scripts\windows\update.ps1')
Set-Content -LiteralPath (Join-Path $origin 'bai.txt') 'ban 1'
Write-Cmd 'echo PHIEN-BAN-1'
G -C $origin add -A
G -C $origin commit -q -m one
G clone -q $origin $user

Write-Cmd "rem Ban moi them dong de do dai file doi han`r`nrem them nua cho chac`r`necho PHIEN-BAN-2"
Set-Content -LiteralPath (Join-Path $origin 'bai.txt') 'ban 2'
G -C $origin add -A
G -C $origin commit -q -m two

$out = (& cmd /c "`"$user\MediaLab.cmd`"" 2>&1) -join "`n"
Write-Host $out
if ($out -notmatch 'PHIEN-BAN-2') { throw 'MediaLab.cmd did not run the new version after updating' }
if ($out -match 'PHIEN-BAN-1') { throw 'MediaLab.cmd ran the old version' }
if ((G -C $user rev-parse HEAD) -ne (G -C $origin rev-parse HEAD)) { throw 'clone was not updated' }

$out = (& cmd /c "`"$user\MediaLab.cmd`"" 2>&1) -join "`n"
if ($out -notmatch 'PHIEN-BAN-2' -or $out -match 'Đã cập nhật') { throw 'second start should not update again' }

Set-Content -LiteralPath (Join-Path $user 'bai.txt') 'ban sua tay'
Set-Content -LiteralPath (Join-Path $origin 'bai.txt') 'ban 3'
G -C $origin add -A
G -C $origin commit -q -m three
$before = G -C $user rev-parse HEAD
$out = (& cmd /c "`"$user\MediaLab.cmd`"" 2>&1) -join "`n"
Write-Host $out
if ($out -notmatch 'PHIEN-BAN-2') { throw 'a clone with edited files should still start' }
if ((G -C $user rev-parse HEAD) -ne $before) { throw 'edited clone should be left alone' }
Write-Host 'TU CAP NHAT: DAT'
