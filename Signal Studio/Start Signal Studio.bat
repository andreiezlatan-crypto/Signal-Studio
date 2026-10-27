@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start_windows.ps1" %*
set "studio_result=%errorlevel%"
if not "%studio_result%"=="0" (
  echo Startup failed. See runtime\logs\startup.log and docs\INSTALL.md.
  pause
)
exit /b %studio_result%
