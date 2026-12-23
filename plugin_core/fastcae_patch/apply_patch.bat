@echo off
rem ============================================================================
rem Apply B2 (native FastCAE GUI) framework patches to the local FastCAE tree.
rem Target: D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge (override with 1st arg)
rem Patched files:
rem   FITK_Component\FITK_Component.pro            (add back 4 Radioss component subdirs)
rem   FITK_Component\FITKRadiossLSDynaTransfer\*    (drop missing KeywordMapper, add libs)
rem   FITK_Component\FITKMeshIO\FITKMeshIO.pro      (lib output path)
rem   OperatorsModel\OperatorsModel.pro             (link FITKAbaqusIOINP; +FITKAdaptor/FITKRenderWindowVTK/FITKVTKAlgorithm/FITKPlotWindow; /utf-8)
rem   OperatorsModel\OperatorsModel.pri             (add beam data/adaptor/operator sources)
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
rem NOTE: xcopy /EXCLUDE fails with a quoted path on some Windows builds; cd to the
rem patch directory and pass a bare relative file name instead.
pushd "%HERE%"
xcopy "%HERE%*" "%TARGET%\" /E /Y /Q /EXCLUDE:exclude.txt
set "RC=%ERRORLEVEL%"
popd
if not "%RC%"=="0" exit /b %RC%
echo [OK] FastCAE B2 patches applied to %TARGET%
endlocal
