@echo off
rem Dựng 3 video series Hệ điều hành, Chương 8 Bộ nhớ ảo. Chạy MediaLab.cmd một lần trước để cài đặt.
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0..\.."
set OUT=%USERPROFILE%\MediaLab\renders\os-ch8
if not exist "%OUT%" mkdir "%OUT%"
for %%L in (os-ch8-1-thay-trang os-ch8-2-demand-paging os-ch8-3-working-set) do (
  echo === %%L ===
  .venv\Scripts\python.exe -m tools.video.bht_lesson examples\lessons\%%L.lesson.json --output "%OUT%\%%L.mp4" --srt "%OUT%\%%L.srt" --render-runtime remotion --render || goto :fail
)
echo Xong. Video nằm trong %OUT%
start "" "%OUT%"
exit /b 0
:fail
echo [LỖI] Dựng video thất bại. Chụp màn hình phần chữ phía trên gửi lại nhé.
pause
exit /b 1
