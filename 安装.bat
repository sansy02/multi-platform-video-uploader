@echo off
rem First-time setup: double-click to install Python 3.11, the dependencies and the Chromium browser (runs install.ps1).
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
echo.
pause
