@echo off
setlocal
cd /d "%~dp0"
echo Signal Studio - dependency installer
for %%V in (3.13 3.12 3.14) do (
  py -%%V -c "import sys; sys.exit(0 if sys.maxsize.bit_length()==63 else 1)" >nul 2>nul
  if not errorlevel 1 (
    py -%%V scripts\setup_env.py
    if errorlevel 1 goto fail
    goto success
  )
)
python -c "import sys; assert sys.version_info[:2] in ((3,12),(3,13),(3,14)) and sys.maxsize.bit_length()==63" >nul 2>nul
if errorlevel 1 goto missing
python scripts\setup_env.py
if errorlevel 1 goto fail
:success
echo Installation complete. Open Start Signal Studio.bat.
pause
exit /b 0
:missing
echo Install Python 3.13 64-bit from https://www.python.org/downloads/
echo Enable 'Add python.exe to PATH', then run this file again.
:fail
echo Installation failed. See the message above and INSTALL.md.
pause
exit /b 1
