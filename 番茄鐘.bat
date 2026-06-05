@echo off
REM Pomodoro Timer launcher - double-click to start.
REM Switch console to UTF-8 so Chinese text displays correctly.
chcp 65001 >nul
REM Move to this script's folder so it can find pomodoro.py.
cd /d "%~dp0"
REM Launch the timer, passing through any extra args (e.g. --work 50).
python pomodoro.py %*
echo.
pause
