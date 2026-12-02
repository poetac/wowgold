@echo off
rem Goblin Scout: double-click to stop the uploads.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scout-upload.ps1" -Uninstall
echo.
pause
