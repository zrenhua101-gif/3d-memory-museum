@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo   3D Memory Museum (OpenGL)  -  build + demo screenshots
echo ============================================================
echo.

set "BUILD=%TEMP%\museum_build"
if not exist "%BUILD%" mkdir "%BUILD%" >nul 2>&1
copy /y "%~dp0museum.cpp" "%BUILD%\museum.cpp" >nul
if not exist "%BUILD%\patch" mkdir "%BUILD%\patch" >nul 2>&1
copy /y "%~dp0patch\specstrings_strict.h" "%BUILD%\patch\" >nul 2>&1
cd /d "%BUILD%"

rem ---------------- pick a Windows SDK that is actually complete ----------------
rem  (this PC has 10.0.26100.0 with missing headers - skip it if another one is fine)
set "GOODSDK="
for /d %%d in ("%ProgramFiles(x86)%\Windows Kits\10\include\10.*") do (
    if exist "%%d\um\winnls.h" if exist "%%d\shared\specstrings_strict.h" set "GOODSDK=%%~nxd"
)

rem ---------------- find the compiler ----------------
set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
set "VSPATH="
if exist "%VSWHERE%" for /f "usebackq tokens=*" %%i in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VSPATH=%%i"
if defined VSPATH goto use_msvc
goto use_mingw

:use_msvc
echo [1/3] compiler : MSVC
call "%VSPATH%\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
if errorlevel 1 goto use_mingw
if defined GOODSDK call :fixsdk "%GOODSDK%"
echo       windows sdk : %WindowsSDKVersion%

cl /nologo /O2 /EHsc /utf-8 museum.cpp /Fe:museum.exe > build.log 2>&1
if not errorlevel 1 goto build_ok
rem ---- fallback: some Windows SDK installs are missing specstrings_strict.h
findstr /C:"specstrings_strict.h" build.log >nul 2>&1
if errorlevel 1 goto build_failed
echo       note: this Windows SDK is missing specstrings_strict.h
echo             retrying with the bundled compatibility header ...
cl /nologo /O2 /EHsc /utf-8 /I"%BUILD%\patch" museum.cpp /Fe:museum.exe > build.log 2>&1
if not errorlevel 1 goto build_ok
goto build_failed

rem ---- make INCLUDE / LIB really point at the complete SDK ----------------------
:fixsdk
if not defined WindowsSDKVersion goto :eof
set "WANTVER=%~1\"
if /i "%WindowsSDKVersion%"=="%WANTVER%" goto :eof
echo       adjusting sdk include / lib paths
call set "INCLUDE=%%INCLUDE:%WindowsSDKVersion%=%WANTVER%%%"
call set "LIB=%%LIB:%WindowsSDKVersion%=%WANTVER%%%"
set "WindowsSDKVersion=%WANTVER%"
goto :eof

:use_mingw
where g++ >nul 2>&1
if errorlevel 1 goto no_compiler
echo [1/3] compiler : MinGW g++
g++ -O2 -std=c++11 -o museum.exe museum.cpp -lopengl32 -lgdi32 -luser32 -mwindows -static-libgcc -static-libstdc++ > build.log 2>&1
if errorlevel 1 goto build_failed
goto build_ok

:build_ok
echo [2/3] rendering 10 demo screenshots ...
if exist "screenshots" rmdir /s /q "screenshots" >nul 2>&1
museum.exe --shots
if not exist "screenshots\01_hall_overview.bmp" goto shots_failed
if not exist "screenshots\10_camera_selected.bmp" goto shots_failed

echo [3/3] copying result ...
if not exist "%~dp0screenshots" mkdir "%~dp0screenshots" >nul 2>&1
copy /y "screenshots\*.png" "%~dp0screenshots\" >nul 2>&1
copy /y "screenshots\*.bmp" "%~dp0screenshots\" >nul 2>&1
copy /y "museum.exe" "%~dp0museum.exe" >nul 2>&1
if exist models if not exist "%~dp0models" mkdir "%~dp0models" >nul 2>&1
xcopy /y /q "models\*.obj" "%~dp0models\" >nul 2>&1

start "" "%~dp0screenshots"
echo.
echo Done : 10 screenshots -^> %~dp0screenshots
echo Run play.bat to open the interactive demo window.
echo.
pause
exit /b 0

:build_failed
echo.
echo [ERROR] compile failed. Build log:
echo ------------------------------------------------------------
type build.log
echo ------------------------------------------------------------
findstr /C:"specstrings_strict.h" build.log >nul 2>&1
if not errorlevel 1 (
  echo The Windows SDK on this PC is incomplete - it is missing its own header
  echo    shared\specstrings_strict.h
  echo Every Win32 program fails to compile until that file exists.
  echo Permanent fix: Visual Studio Installer -^> Individual components
  echo    -^> Windows 11 SDK / Windows 10 SDK -^> Modify / Repair
  echo The bundled workaround in the patch folder was tried as well.
) else (
  echo If MSVC is incomplete, install Visual Studio and choose
  echo the workload "Desktop development with C++".
)
pause
exit /b 1

:no_compiler
echo.
echo [ERROR] no C++ compiler found (MSVC or MinGW).
echo Install Visual Studio with the workload "Desktop development with C++".
pause
exit /b 1

:shots_failed
echo.
echo [ERROR] museum.exe did not produce screenshots.
echo Run this manually and look for an error dialog:
echo    %BUILD%\museum.exe --shots
pause
exit /b 1
