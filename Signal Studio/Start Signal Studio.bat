@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  call "Install Signal Studio.bat"
  if errorlevel 1 exit /b 1
)
".venv\Scripts\python.exe" signal_studio.py
if errorlevel 1 (
  echo Signal Studio stopped with an error. Run the installer or see INSTALL.md.
  pause
  exit /b 1
)
