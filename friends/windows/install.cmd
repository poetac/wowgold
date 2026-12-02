@echo off
rem Goblin Scout: double-click to install it (or update it; your upload link is kept). See docs/FRIENDS.md.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scout-upload.ps1" -Install
echo.
pause
