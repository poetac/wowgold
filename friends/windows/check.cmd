@echo off
rem Goblin Scout: double-click to see what is set up and what would be sent. Nothing is sent.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scout-upload.ps1" -Check
echo.
pause
