@echo off
chcp 65001 >nul
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\windows\update.ps1" & if errorlevel 10 (call "%~f0" & exit /b)
set PYTHONUTF8=1
if not exist .venv\setup-v6-done call "%~dp0scripts\windows\setup.cmd" /auto
if not exist .venv\setup-v6-done (
  echo Cai dat chua xong. Bam dup lai MediaLab.cmd de cai tiep.
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\windows\ollama-models.ps1"
.venv\Scripts\python.exe -m medialab
pause
