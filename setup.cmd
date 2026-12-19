@echo off
setlocal
if not "%~2"=="" goto usage
set "buildMode="
if /I "%~1"=="--no-build" (
    set "buildMode=-NoBuild"
) else if not "%~1"=="" goto usage
powershell.exe -NoLogo -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0setup.ps1" %buildMode%
exit /b %errorlevel%

:usage
echo Usage: setup.cmd [--no-build] 1>&2
exit /b 2
