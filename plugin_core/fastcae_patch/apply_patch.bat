@echo off
rem ============================================================================
rem Apply B2 (native FastCAE GUI) framework patches to the local FastCAE tree.
rem Target: D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge (override with 1st arg)
rem Patched files:
rem   FITK_Component\FITK_Component.pro            (add back 4 Radioss component subdirs)
rem   FITK_Component\FITKRadiossLSDynaTransfer\*    (drop missing KeywordMapper, add libs)
rem   FITK_Component\FITKMeshIO\FITKMeshIO.pro      (lib output path)
rem   OperatorsModel\OperatorsModel.pro             (link FITKAbaqusIOINP)
rem   GUIFrame\MainWindow.cpp                       (skip AI dock silently if component absent)
rem   GraphDataProvider / GraphDataVTKAdaptor / PickDataProvider (copied from APPRadioss)
rem ============================================================================
setlocal
set "HERE=%~dp0"
set "TARGET=%~1"
if "%TARGET%"=="" set "TARGET=D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge"
if not exist "%TARGET%" (
    echo [ERROR] %TARGET% not found.
    exit /b 1
)
xcopy "%HERE%*" "%TARGET%\" /E /Y /Q /EXCLUDE:"%HERE%exclude.txt"
if errorlevel 1 exit /b 1
echo [OK] FastCAE B2 patches applied to %TARGET%
endlocal
