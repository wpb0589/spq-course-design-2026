@echo off
rem Sync AppBeamBridge sources maintained in plugin_core/ to the local FastCAE tree.
rem Target: D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge
setlocal
set "HERE=%~dp0"
set "TARGET=D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge"

if not exist "%TARGET%" (
    echo [ERROR] %TARGET% not found. Create the APPRadioss-based skeleton first.
    exit /b 1
)

if not exist "%TARGET%\AppBeamBridge" mkdir "%TARGET%\AppBeamBridge"
xcopy "%HERE%app\*" "%TARGET%\AppBeamBridge\" /E /Y /Q
if errorlevel 1 exit /b 1
rem Data object / IO adaptor / view adaptor / operator (OperatorsModel library)
if not exist "%TARGET%\OperatorsModel" mkdir "%TARGET%\OperatorsModel"
xcopy "%HERE%operators\*" "%TARGET%\OperatorsModel\" /E /Y /Q
if errorlevel 1 exit /b 1
copy /Y "%HERE%AppBeamBridge.pro" "%TARGET%\AppBeamBridge.pro" >nul
copy /Y "%HERE%Create_BeamBridge_Sln.bat" "%TARGET%\Create_BeamBridge_Sln.bat" >nul

echo [OK] AppBeamBridge sources synced to %TARGET%
endlocal
