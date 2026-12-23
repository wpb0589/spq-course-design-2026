@echo off
rem ============================================================================
rem Start AppBeamBridge (native FastCAE GUI, B2) with the runtime environment.
rem  - PATH: external Python (req_cli/solve/post_export) + FastCAE third-party DLLs
rem  - PYTHONHOME: embedded Python37 for the FastCAE Python console page
rem    (the app removes it again for its external Python child processes)
rem ============================================================================
setlocal
set "ROOT=%~dp0.."
for %%I in ("%ROOT%") do set "ROOT=%%~fI"
set "W=D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge\Tools\Win64"
set "EXE=D:\FastCAE\build_AppBeamBridge\output\bin\AppBeamBridge.exe"

if not exist "%EXE%" (
    echo [ERROR] %EXE% not found. Run build_AppBeamBridge_NativeUI.bat first.
    pause
    exit /b 1
)

if exist "C:\Users\wpb\.workbuddy\binaries\python\versions\3.13.12\python.exe" set "PATH=C:\Users\wpb\.workbuddy\binaries\python\versions\3.13.12;%PATH%"
set "PYTHONHOME=%W%\Python37"
set "PATH=C:\Qt\5.14.2\msvc2017_64\bin;%W%\SARibbon\bin;%W%\qwt\bin;%W%\VTK942\bin;%W%\VTK\bin;%W%\OCC\bin;%W%\hdf5\bin;%W%\PythonQt\bin;%W%\Python37;%W%\dime\bin;%W%\OpenGL\freeglut\bin;%W%\OpenGL\glew\bin;%PATH%"

cd /d "%ROOT%"
start "" "%EXE%" -workdir "%ROOT%" %*
endlocal
