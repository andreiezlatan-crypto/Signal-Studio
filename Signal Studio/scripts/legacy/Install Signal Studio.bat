@echo off
call "%~dp0..\..\Start Signal Studio.bat" --setup-only %*
exit /b %errorlevel%
