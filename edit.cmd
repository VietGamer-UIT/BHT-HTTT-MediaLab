@echo off
chcp 65001 >nul
set "VIDEO=%~f1"
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist .venv\setup-done call "%~dp0setup.cmd" /auto
if not exist .venv\setup-done (
  echo Cai dat chua xong. Chay lai setup.cmd.
  pause
  exit /b 1
)
if "%~1"=="" set /p "VIDEO=Keo file video hoac thu muc chua video, anh vao day roi bam Enter: "
set "VIDEO=%VIDEO:"=%"
.venv\Scripts\python.exe -m lecture edit "%VIDEO%"
pause
