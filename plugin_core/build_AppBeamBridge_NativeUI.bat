@echo off
rem ============================================================================
rem Build AppBeamBridge with the native FastCAE GUI (B2).
rem Prerequisites:
rem   1) plugin_core\deploy_to_fastcae.bat        (app sources -> FastCAE tree)
rem   2) plugin_core\fastcae_patch\apply_patch.bat (framework patches, once)
rem   3) Create_BeamBridge_Sln.bat               (qmake -r -tp vc in build dir)
rem Output: D:\FastCAE\build_AppBeamBridge\output\bin\AppBeamBridge.exe
rem ============================================================================
setlocal
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvarsall.bat" x64 >nul
if errorlevel 1 (
    echo [ERROR] vcvarsall.bat failed.
    exit /b 1
)
set "PATH=C:\Qt\5.14.2\msvc2017_64\bin;C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64;%PATH%"

set "BUILD_DIR=D:\FastCAE\build_AppBeamBridge"
set "SRC=D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge"
set "TOOLS=%SRC%\Tools\Win64"
set "OUT=%BUILD_DIR%\output\bin"
set "MSBUILD=C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\MSBuild\Current\Bin\MSBuild.exe"

if not exist "%BUILD_DIR%\AppBeamBridge.sln" (
    echo [ERROR] %BUILD_DIR%\AppBeamBridge.sln not found. Run Create_BeamBridge_Sln.bat first.
    exit /b 1
)

rem --- 1) prebuilt FastCAE libs (no .pro in this app tree): copy into output\bin ---
for %%D in (
    "%SRC%\FITK_Component\FITKAbaqusData\lib"
    "%SRC%\FITK_Component\FITKNastranBDFIO\lib"
    "%SRC%\FITK_Component\FITKAbaqusRadiossDataMapper\lib"
    "%SRC%\FITK_Component\FITKAbaqusIOINP\lib"
    "%SRC%\FITK_Interface\FITKInterfaceStructural\lib"
) do (
    if exist "%%~D\*.lib" copy /Y "%%~D\*.lib" "%OUT%\" >nul
    if exist "%%~D\*.dll" copy /Y "%%~D\*.dll" "%OUT%\" >nul
)

rem --- 2) third-party runtime DLLs next to the exe ---
if exist "%TOOLS%\SARibbon\bin\SARibbonBar.dll" copy /Y "%TOOLS%\SARibbon\bin\SARibbonBar.dll" "%OUT%\" >nul
if exist "%TOOLS%\qwt\bin\qwt.dll" copy /Y "%TOOLS%\qwt\bin\qwt.dll" "%OUT%\" >nul
if exist "%TOOLS%\Python37\python37.dll" copy /Y "%TOOLS%\Python37\python37.dll" "%OUT%\" >nul
if exist "%TOOLS%\hdf5\bin\*.dll" copy /Y "%TOOLS%\hdf5\bin\*.dll" "%OUT%\" >nul
if exist "C:\Qt\5.14.2\msvc2017_64\bin\Qt5OpenGL.dll" copy /Y "C:\Qt\5.14.2\msvc2017_64\bin\Qt5OpenGL.dll" "%OUT%\" >nul
if exist "C:\Qt\5.14.2\msvc2017_64\bin\Qt5Xml.dll" copy /Y "C:\Qt\5.14.2\msvc2017_64\bin\Qt5Xml.dll" "%OUT%\" >nul
if exist "C:\Qt\5.14.2\msvc2017_64\bin\Qt5Svg.dll" copy /Y "C:\Qt\5.14.2\msvc2017_64\bin\Qt5Svg.dll" "%OUT%\" >nul

cd /d "%BUILD_DIR%"

rem --- 3) build in dependency order ---
for %%P in (
    "FITK_Kernel\FITKCore\FITKCore.vcxproj"
    "FITK_Kernel\FITKAppFramework\FITKAppFramework.vcxproj"
    "FITK_Kernel\FITKAdaptor\FITKAdaptor.vcxproj"
    "FITK_Kernel\FITKPython\FITKPython.vcxproj"
    "FITK_Interface\FITKInterfaceModel\FITKInterfaceModel.vcxproj"
    "FITK_Interface\FITKInterfaceIO\FITKInterfaceIO.vcxproj"
    "FITK_Interface\FITKInterfaceGeometry\FITKInterfaceGeometry.vcxproj"
    "FITK_Interface\FITKInterfaceMeshGen\FITKInterfaceMeshGen.vcxproj"
    "FITK_Interface\FITKInterfacePhysics\FITKInterfacePhysics.vcxproj"
    "FITK_Interface\FITKInterfaceMesh\FITKInterfaceMesh.vcxproj"
    "FITK_Interface\FITKInterfaceStructuralPost\FITKInterfaceStructuralPost.vcxproj"
    "FITK_Interface\FITKVTKAlgorithm\FITKVTKAlgorithm.vcxproj"
    "FITK_Interface\FITKInterfaceGeoIOHDF5\FITKInterfaceGeoIOHDF5.vcxproj"
    "FITK_Component\FITKCompMessageWidget\FITKCompMessageWidget.vcxproj"
    "FITK_Component\FITKWidget\FITKWidget.vcxproj"
    "FITK_Component\FITKRenderWindowVTK\FITKRenderWindowVTK.vcxproj"
    "FITK_Component\FITKGeoCompOCC\FITKGeoCompOCC.vcxproj"
    "FITK_Component\FITKRadiossData\FITKRadiossData.vcxproj"
    "FITK_Component\FITKRadiossRadIO\FITKRadiossRadIO.vcxproj"
    "FITK_Component\FITKGmshExeDriver\FITKGmshExeDriver.vcxproj"
    "FITK_Component\FITKGmshMshIO\FITKGmshMshIO.vcxproj"
    "FITK_Component\FITKRadiossDataIOHDF5\FITKRadiossDataIOHDF5.vcxproj"
    "FITK_Component\FITKGeoOCCIOHDF5\FITKGeoOCCIOHDF5.vcxproj"
    "FITK_Component\FITKRadiossLSDynaTransfer\FITKRadiossLSDynaTransfer.vcxproj"
    "FITK_Component\FITKMeshIO\FITKMeshIO.vcxproj"
    "FITK_Component\FITKPlotWindow\FITKPlotWindow.vcxproj"
    "OperatorsInterface\OperatorsInterface.vcxproj"
    "GUIWidget\GUIWidget.vcxproj"
    "GraphDataVTKAdaptor\GraphDataVTKAdaptor.vcxproj"
    "GraphDataProvider\GraphDataProvider.vcxproj"
    "PickDataProvider\PickDataProvider.vcxproj"
    "GUIDialog\GUIToolDialog\GUIToolDialog.vcxproj"
    "GUIDialog\GUIGeometryDialog\GUIGeometryDialog.vcxproj"
    "GUIDialog\GUIMeshDialog\GUIMeshDialog.vcxproj"
    "GUIDialog\GUIPostDialog\GUIPostDialog.vcxproj"
    "GUIDialog\GUIAnalysisDialog\GUIAnalysisDialog.vcxproj"
    "OperatorsGUI\OperatorsGUI.vcxproj"
    "OperatorsModel\OperatorsModel.vcxproj"
    "GUIFrame\GUIFrame.vcxproj"
    "AppBeamBridge\AppBeamBridge.vcxproj"
) do (
    echo.
    echo === Building %%~1 ===
    "%MSBUILD%" "%%~1" /p:Configuration=Release /p:Platform=x64 /p:PlatformToolset=v143 /m /v:m /nologo
    if errorlevel 1 (
        echo [ERROR] build failed: %%~1
        exit /b 1
    )
)

echo.
echo === Deploying Qt runtime ===
"C:\Qt\5.14.2\msvc2017_64\bin\windeployqt.exe" --release --no-translations --no-system-d3d-compiler --no-opengl-sw "%OUT%\AppBeamBridge.exe" >nul
if errorlevel 1 echo [WARN] windeployqt failed, add Qt bin to PATH manually.
if exist "C:\Qt\5.14.2\msvc2017_64\bin\Qt5Network.dll" copy /Y "C:\Qt\5.14.2\msvc2017_64\bin\Qt5Network.dll" "%OUT%\" >nul

echo.
echo [OK] %OUT%\AppBeamBridge.exe
echo      Run it with plugin_core\run_AppBeamBridge.bat (sets PATH + PYTHONHOME for FastCAE runtime).
endlocal
exit /b 0
