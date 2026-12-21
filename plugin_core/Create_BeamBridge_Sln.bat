@echo off
rem ============================================================================
rem Generate AppBeamBridge.sln in a shadow directory (D:\FastCAE\build_AppBeamBridge).
rem Toolchain: VS2022 Build Tools (MSVC 14.44) + Qt 5.14.2 msvc2017_64 + SDK 10.0.26100.0
rem ============================================================================
setlocal

call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvarsall.bat" x64
if errorlevel 1 (
    echo [ERROR] vcvarsall.bat failed.
    exit /b 1
)

set "PATH=C:\Qt\5.14.2\msvc2017_64\bin;C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64;%PATH%"

set "SRC_PRO=%~dp0AppBeamBridge.pro"
set "BUILD_DIR=D:\FastCAE\build_AppBeamBridge"

if not exist "%BUILD_DIR%" mkdir "%BUILD_DIR%"
cd /d "%BUILD_DIR%"

"C:\Qt\5.14.2\msvc2017_64\bin\qmake.exe" -r -tp vc "%SRC_PRO%"
if errorlevel 1 (
    echo [ERROR] qmake failed.
    exit /b 1
)

echo.
echo [OK] Solution generated: %BUILD_DIR%\AppBeamBridge.sln
endlocal
