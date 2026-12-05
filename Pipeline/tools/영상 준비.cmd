@echo off
setlocal
chcp 65001 >nul
python -B -X utf8 "%~dp0video\media.py" %*
set "video_code=%ERRORLEVEL%"
pause
exit /b %video_code%
