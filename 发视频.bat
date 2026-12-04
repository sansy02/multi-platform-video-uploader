@echo off
rem Double-click to open the upload helper (easy_upload.py): upload / check logins / log in again.
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto run
rem Not installed yet: switch the console to UTF-8 first so the Chinese message below displays correctly.
chcp 65001 >nul
echo.
echo   还没安装运行环境。请先双击「安装.bat」，装好后再双击「发视频.bat」。
echo.
pause
exit /b 1

:run
".venv\Scripts\python.exe" easy_upload.py
if errorlevel 1 pause
