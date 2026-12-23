# fastcae_patch/ — B2 原生界面迁移对 FastCAE 应用树的补丁（v2.0 之后）

`plugin_core/deploy_to_fastcae.bat` 只同步 `app/` 与顶层 `AppBeamBridge.pro`。B2 迁移到 FastCAE 原生界面（`GUI::MainWindow` + `FITKPlotWindow`）时，`D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge` 里另有 5 处框架侧改动与 3 个从 `APPRadioss` 复制的子工程。本目录保存这些文件的最终版本，便于在新机器 / 重装 FastCAE 后复原：

```bat
plugin_core\fastcae_patch\apply_patch.bat [目标目录，默认 D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge]
```

| 文件 | 改动 | 原因 |
|---|---|---|
| `FITK_Component/FITK_Component.pro` | `SUBDIRS` 加回 `FITKRadiossData`、`FITKRadiossRadIO`、`FITKRadiossLSDynaTransfer`、`FITKRadiossDataIOHDF5` | `GUIWidget`/`GUIFrame`/`Operators*` 链接需要这些库（D3 路线 A 时曾从骨架移除） |
| `FITK_Component/FITKRadiossLSDynaTransfer/FITKRadiossLSDynaTransfer.pri`、`.pro` | `.pri` 删去不存在的 `FITKRadiossLSDynaKeywordMapper.h/.cpp`；`.pro` 三处 `LIBS` 追加 `-lFITKAdaptor -lFITKInterfaceModel -lFITKInterfaceMesh` | 源码缺文件；链接补依赖 |
| `FITK_Component/FITKMeshIO/FITKMeshIO.pro` | `-L$$BUILD_DIR/output/bin` 改为 `-L../../output/bin` | 原路径在 shadow 构建目录下解析不到 |
| `OperatorsModel/OperatorsModel.pro` | 三处 `-lFITKAbaqusData` 前加 `-lFITKAbaqusIOINP` | 解决 `FITKAbaqusINPIO` 符号未解析 |
| `GUIFrame/MainWindow.cpp` | `showAIAssistantDock()` 开头：未注册 `FITKAIAssistant` 组件时静默 `return` | 应用未注册 AI 助手，避免启动日志出现红色 `[Error] AI Assistant create failed!`（其余逻辑未改） |
| `GraphDataProvider/`、`GraphDataVTKAdaptor/`、`PickDataProvider/` | 从 `FITK_Apps/APPRadioss/` 原样复制，并在顶层 `AppBeamBridge.pro` 的 `SUBDIRS` 中登记 | 原生 `CentralWidget`（`GraphArea`/3D 视图）运行时依赖 `"Graph3DWindowVTK"` 组件 |

另有两类**二进制**依赖未入库（体积大，构建脚本自动处理，见 `plugin_core/build_AppBeamBridge_NativeUI.bat`）：

- 本应用树中没有 `.pro` 的预编译库，从各自 `lib/` 复制到 `output/bin`：`FITKAbaqusData`、`FITKNastranBDFIO`、`FITKAbaqusRadiossDataMapper`、`FITKAbaqusIOINP`、`FITKInterfaceStructural`；
- 第三方运行库 DLL（`SARibbonBar.dll`、`qwt.dll`、`python37.dll`、`hdf5*.dll`、`Qt5OpenGL.dll`、`Qt5Xml.dll`、`Qt5Svg.dll`）复制到 `output/bin`；其余第三方 bin 目录（VTK/OCC/PythonQt/dime/OpenGL）由 `plugin_core/run_AppBeamBridge.bat` 运行时加入 `PATH`，并设置 `PYTHONHOME=<Tools\Win64\Python37>` 供内嵌 Python 控制台使用。

> 注意：`GUIFrame/MainWindow.cpp` 含中文，必须保持 UTF-8 **带 BOM** 编码，否则 MSVC（代码页 936）会报大量 C2065 假错误。
