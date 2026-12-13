@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist .venv\setup-v5-done call "%~dp0scripts\windows\setup.cmd" /auto
if not exist .venv\setup-v5-done (
  echo Cai dat chua xong. Bam dup lai MediaLab.cmd de cai tiep.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m medialab
pause
