@echo off
rem ============================================================================
rem Build AppBeamBridge skeleton: FITKCore -> FITKAppFramework -> AppBeamBridge
rem Prerequisite: run Create_BeamBridge_Sln.bat first (shadow dir D:\FastCAE\build_AppBeamBridge).
rem Note: qmake emits PlatformToolset=v142 by default; override to v143 (VS2022 Build Tools).
rem ============================================================================
setlocal
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvarsall.bat" x64 >nul
if errorlevel 1 (
    echo [ERROR] vcvarsall.bat failed.
    exit /b 1
)
set "PATH=C:\Qt\5.14.2\msvc2017_64\bin;C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64;%PATH%"

set "BUILD_DIR=D:\FastCAE\build_AppBeamBridge"
set "MSBUILD=C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\MSBuild\Current\Bin\MSBuild.exe"

if not exist "%BUILD_DIR%\AppBeamBridge.sln" (
    echo [ERROR] %BUILD_DIR%\AppBeamBridge.sln not found. Run Create_BeamBridge_Sln.bat first.
    exit /b 1
)

cd /d "%BUILD_DIR%"
call :build_one "FITK_Kernel\FITKCore\FITKCore.vcxproj"
if errorlevel 1 exit /b 1
call :build_one "FITK_Kernel\FITKAppFramework\FITKAppFramework.vcxproj"
if errorlevel 1 exit /b 1
call :build_one "AppBeamBridge\AppBeamBridge.vcxproj"
if errorlevel 1 exit /b 1

echo.
echo === Deploying Qt runtime ===
"C:\Qt\5.14.2\msvc2017_64\bin\windeployqt.exe" --release --no-translations --no-system-d3d-compiler --no-opengl-sw "%BUILD_DIR%\output\bin\AppBeamBridge.exe" >nul
if errorlevel 1 echo [WARN] windeployqt failed, add Qt bin to PATH manually.
rem FITKAppFramework.dll imports Qt5Network.dll; windeployqt does not scan dependency DLLs.
if exist "C:\Qt\5.14.2\msvc2017_64\bin\Qt5Network.dll" copy /Y "C:\Qt\5.14.2\msvc2017_64\bin\Qt5Network.dll" "%BUILD_DIR%\output\bin\" >nul

echo.
echo [OK] %BUILD_DIR%\output\bin\AppBeamBridge.exe
endlocal
exit /b 0

:build_one
echo.
echo === Building %~1 ===
"%MSBUILD%" "%~1" /p:Configuration=Release /p:Platform=x64 /p:PlatformToolset=v143 /m /v:m /nologo
exit /b %ERRORLEVEL%
