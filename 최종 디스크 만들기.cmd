@echo off
setlocal
python -B -X utf8 "%~dp0Pipeline\tools\run.py" final-images
set "build_code=%ERRORLEVEL%"
pause
exit /b %build_code%
