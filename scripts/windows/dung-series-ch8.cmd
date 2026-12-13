@echo off
rem Dựng 3 video series Hệ điều hành, Chương 8 Bộ nhớ ảo. Chạy MediaLab.cmd một lần trước để cài đặt.
rem Mặc định khung dọc 9:16 cho TikTok/Reels. Gõ "dung-series-ch8.cmd ngang" để dựng khung ngang 16:9.
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0..\.."
set PROFILE=vertical_9_16
set SUFFIX=doc
if /i "%~1"=="ngang" (
  set PROFILE=landscape_16_9
  set SUFFIX=ngang
)
set OUT=%USERPROFILE%\MediaLab\renders\os-ch8
if not exist "%OUT%" mkdir "%OUT%"
for %%L in (os-ch8-1-thay-trang os-ch8-2-demand-paging os-ch8-3-working-set) do (
  echo === %%L [%SUFFIX%] ===
  .venv\Scripts\python.exe -m tools.video.bht_lesson examples\lessons\%%L.lesson.json --profile %PROFILE% --output "%OUT%\%%L-%SUFFIX%.mp4" --srt "%OUT%\%%L-%SUFFIX%.srt" --render-runtime remotion --render || goto :fail
)
echo Xong. Video nằm trong %OUT%
start "" "%OUT%"
exit /b 0
:fail
echo [LỖI] Dựng video thất bại. Chụp màn hình phần chữ phía trên gửi lại nhé.
pause
exit /b 1
