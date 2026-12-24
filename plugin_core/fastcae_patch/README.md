# fastcae_patch/ — B2 原生界面迁移对 FastCAE 应用树的补丁（v2.0 之后）

`plugin_core/deploy_to_fastcae.bat` 只同步 `app/` → `AppBeamBridge/`、`operators/` → `OperatorsModel/` 与顶层 `AppBeamBridge.pro`。B2 迁移到 FastCAE 原生界面（`GUI::MainWindow` + `FITKPlotWindow`）以及“全链路原生”补齐（数据对象 / IO 适配器 / 可视化适配器 / 操作器 / 驱动工厂）时，`D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge` 里另有下列框架侧改动与 3 个从 `APPRadioss` 复制的子工程。本目录保存这些文件的最终版本，便于在新机器 / 重装 FastCAE 后复原：

```bat
plugin_core\fastcae_patch\apply_patch.bat [目标目录，默认 D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge]
```

> `apply_patch.bat` 内部先 `pushd` 到本目录再用裸文件名 `/EXCLUDE:exclude.txt`（部分 Windows 版本上 `xcopy /EXCLUDE:"绝对路径"` 会报“无法读取文件”）。

| 文件 | 改动 | 原因 |
|---|---|---|
| `FITK_Component/FITK_Component.pro` | `SUBDIRS` 加回 `FITKRadiossData`、`FITKRadiossRadIO`、`FITKRadiossLSDynaTransfer`、`FITKRadiossDataIOHDF5` | `GUIWidget`/`GUIFrame`/`Operators*` 链接需要这些库（D3 路线 A 时曾从骨架移除） |
| `FITK_Component/FITKRadiossLSDynaTransfer/FITKRadiossLSDynaTransfer.pri`、`.pro` | `.pri` 删去不存在的 `FITKRadiossLSDynaKeywordMapper.h/.cpp`；`.pro` 三处 `LIBS` 追加 `-lFITKAdaptor -lFITKInterfaceModel -lFITKInterfaceMesh` | 源码缺文件；链接补依赖 |
| `FITK_Component/FITKMeshIO/FITKMeshIO.pro` | `-L$$BUILD_DIR/output/bin` 改为 `-L../../output/bin` | 原路径在 shadow 构建目录下解析不到 |
| `OperatorsModel/OperatorsModel.pro` | 三处 `-lFITKAbaqusData` 前加 `-lFITKAbaqusIOINP`；三处 `-lFITKInterfaceIO` 前加 `-lFITKAdaptor -lFITKRenderWindowVTK -lFITKVTKAlgorithm -lFITKPlotWindow`；`win32{ msvc { QMAKE_CXXFLAGS += /utf-8 } }` | 解决 `FITKAbaqusINPIO` 符号未解析；全链路原生适配器/操作器需要适配器工厂、VTK 窗口与图表组件；新增源码含中文，无 `/utf-8` 时按代码页 936 编译会把 UTF-8 字节误读成续行符（`BeamCaseForm` 报 C3254/C2838） |
| `OperatorsModel/OperatorsModel.pri`（新增入库） | 在原有 HEADERS/SOURCES 末尾追加 8 组梁桥文件：`BeamData`、`BeamFlowSupport`、`BeamJsonIOAdaptor`、`BeamViewAdaptor`、`OperBeamRun`、`BeamReqBuilder`、`BeamRunController`、`BeamSolverDriver` | `deploy_to_fastcae.bat` 把 `plugin_core/operators/` 同步到 `OperatorsModel/`，但 `.pri` 不在其中，需由补丁补上，否则 qmake 生成的 vcxproj 不含这些源文件（构建“成功”但 DLL 无导出） |
| `FITK_Component/FITKPlotWindow/FITKXYPlotWindow.cpp`（新增入库） | 构造函数中给 `yLeft`/`xBottom` 轴设置 `EngineeringScaleDraw`（`QwtScaleDraw` 子类），刻度标签用工程记数（`500000`、`0.054`、`1.5E7`），替代 Qwt 默认 `1.5e+07` 写法 | 曲线图坐标轴刻度不再出现 `e+0` 类写法；与 `post_export/svg_plot.py::fmt_engineering` 及 `FITKPostExportData::formatSci` 口径一致 |
| `GUIFrame/MainWindow.cpp` | `showAIAssistantDock()` 开头：未注册 `FITKAIAssistant` 组件时静默 `return` | 应用未注册 AI 助手，避免启动日志出现红色 `[Error] AI Assistant create failed!`（其余逻辑未改） |
| `GraphDataProvider/`、`GraphDataVTKAdaptor/`、`PickDataProvider/` | 从 `FITK_Apps/APPRadioss/` 原样复制，并在顶层 `AppBeamBridge.pro` 的 `SUBDIRS` 中登记 | 原生 `CentralWidget`（`GraphArea`/3D 视图）运行时依赖 `"Graph3DWindowVTK"` 组件 |

另有两类**二进制**依赖未入库（体积大，构建脚本自动处理，见 `plugin_core/build_AppBeamBridge_NativeUI.bat`）：

- 本应用树中没有 `.pro` 的预编译库，从各自 `lib/` 复制到 `output/bin`：`FITKAbaqusData`、`FITKNastranBDFIO`、`FITKAbaqusRadiossDataMapper`、`FITKAbaqusIOINP`、`FITKInterfaceStructural`；
- 第三方运行库 DLL（`SARibbonBar.dll`、`qwt.dll`、`python37.dll`、`hdf5*.dll`、`Qt5OpenGL.dll`、`Qt5Xml.dll`、`Qt5Svg.dll`）复制到 `output/bin`；其余第三方 bin 目录（VTK/OCC/PythonQt/dime/OpenGL）由 `plugin_core/run_AppBeamBridge.bat` 运行时加入 `PATH`，并设置 `PYTHONHOME=<Tools\Win64\Python37>` 供内嵌 Python 控制台使用。

> 注意：`GUIFrame/MainWindow.cpp` 含中文，必须保持 UTF-8 **带 BOM** 编码，否则 MSVC（代码页 936）会报大量 C2065 假错误。
