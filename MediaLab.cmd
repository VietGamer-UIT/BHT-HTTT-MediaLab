@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist .venv\setup-v2-done call "%~dp0setup.cmd" /auto
if not exist .venv\setup-v2-done (
  echo Cai dat chua xong. Chay lai setup.cmd.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m medialab
pause
