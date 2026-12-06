@echo off
setlocal
where pythonw.exe >nul 2>&1
if errorlevel 1 goto console
start "" pythonw.exe -B -X utf8 "%~dp0Pipeline\tools\text\review_checklist.py"
if not errorlevel 1 exit /b 0

:console
python -B -X utf8 "%~dp0Pipeline\tools\text\review_checklist.py"
set "review_code=%ERRORLEVEL%"
if not "%review_code%"=="0" pause
exit /b %review_code%
