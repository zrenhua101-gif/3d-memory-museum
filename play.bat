@echo off
setlocal
cd /d "%~dp0"
title 3D Memory Museum

rem 64-bit Windows (including 32-bit cmd on 64-bit Windows) -> museum.exe
set "EXE=museum.exe"
if /i "%PROCESSOR_ARCHITEW6432%"=="AMD64" goto pick_done
if /i "%PROCESSOR_ARCHITEW6432%"=="ARM64" goto pick_done
if /i "%PROCESSOR_ARCHITECTURE%"=="AMD64" goto pick_done
if /i "%PROCESSOR_ARCHITECTURE%"=="ARM64" goto pick_done
rem 32-bit Windows -> museum_x86.exe
set "EXE=museum_x86.exe"

:pick_done
if exist "%EXE%" goto launch
rem fallback: if the preferred build is missing, try the other one
if /i "%EXE%"=="museum.exe" (
    if exist "museum_x86.exe" (set "EXE=museum_x86.exe" & goto launch)
) else (
    if exist "museum.exe" (set "EXE=museum.exe" & goto launch)
)

echo.
echo [ERROR] museum.exe / museum_x86.exe not found.
echo Please extract the whole ZIP to a normal folder, then run play.bat again.
echo.
pause
exit /b 1

:launch
start "" "%EXE%"
exit /b 0
