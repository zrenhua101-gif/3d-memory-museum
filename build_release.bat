@echo off
rem ============================================================================
rem  Build release executables for the 3D Memory Museum.
rem  - x64 : museum.exe       (Windows 10/11 64-bit)
rem  - x86 : museum_x86.exe   (also runs on 32-bit Windows)
rem  Both are linked with the static C runtime (/MT), so no Visual C++
rem  Redistributable and no debug DLLs are needed on the target PC.
rem ============================================================================
setlocal
cd /d "%~dp0"

set "VSROOT=C:\Program Files\Microsoft Visual Studio\2022\Community"
if not exist "%VSROOT%\VC\Auxiliary\Build\vcvars64.bat" (
  set "VSROOT=C:\Program Files\Microsoft Visual Studio\2022\BuildTools"
)
if not exist "%VSROOT%\VC\Auxiliary\Build\vcvars64.bat" (
  echo [ERROR] Visual Studio 2022 C++ tools not found.
  exit /b 1
)

rem The newest SDK on this PC (10.0.26100.0) is missing system headers.
rem Pin the complete 10.0.22621.0 SDK instead.
set "SDKOLD=10.0.26100.0"
set "SDKNEW=10.0.22621.0"

echo [1/2] x64 ...
call "%VSROOT%\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
set "WindowsSDKVersion=10.0.22621.0\"
call set "INCLUDE=%%INCLUDE:%SDKOLD%=%SDKNEW%%%"
call set "LIB=%%LIB:%SDKOLD%=%SDKNEW%%%"
cl /nologo /W3 /O2 /EHsc /MT /utf-8 /D_CRT_SECURE_NO_WARNINGS museum.cpp /Fe:museum.exe
if errorlevel 1 goto failed

echo [2/2] x86 ...
call "%VSROOT%\VC\Auxiliary\Build\vcvars32.bat" >nul 2>&1
set "WindowsSDKVersion=10.0.22621.0\"
call set "INCLUDE=%%INCLUDE:%SDKOLD%=%SDKNEW%%%"
call set "LIB=%%LIB:%SDKOLD%=%SDKNEW%%%"
cl /nologo /W3 /O2 /EHsc /MT /utf-8 /D_CRT_SECURE_NO_WARNINGS museum.cpp /Fe:museum_x86.exe
if errorlevel 1 goto failed

del /q museum.obj 2>nul
echo.
echo Done.
echo   museum.exe      (x64)
echo   museum_x86.exe  (x86, for 32-bit Windows)
exit /b 0

:failed
echo.
echo [ERROR] build failed.
exit /b 1
