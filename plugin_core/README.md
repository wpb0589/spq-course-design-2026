# plugin_core/ — 主程序骨架（王鹏博负责）

对应 FastCAE 应用 `AppBeamBridge` 的外壳与集成部分。D1 阶段目标：不接界面、不接真实求解器，用桩求解器启动空主窗口，并走通 **读 `req.json` → 调外部进程 → 读 `res.json`** 主流程；同时支持 `-nogui` 供测试做端到端回归。

## 1. 目录说明

| 路径 | 作用 |
|---|---|
| `app/` | `AppBeamBridge` 应用模块源码（`main.cpp`、主窗口、主流程控制器、求解 driver、工厂/设置/命令行处理器），可直接同步到 `D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge\AppBeamBridge\` |
| `AppBeamBridge.pro` | `FITK_Apps\AppBeamBridge` 顶层工程文件模板（保留 `FITK_Kernel` / `FITK_Interface` / `FITK_Component` / `GUIFrame` / `GUIWidget` / `GUIDialog` / `Operators*`，去掉 Radioss 应用/服务端/HTTP/图形数据适配子工程） |
| `Create_BeamBridge_Sln.bat` | 生成本机解决方案脚本（VS2022 Build Tools + Qt 5.14.2 + SDK 10.0.26100.0，shadow 目录 `D:\FastCAE\build_AppBeamBridge`） |
| `deploy_to_fastcae.bat` | 把 `plugin_core` 中维护的源码同步到本机 `D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge` |
| `build_AppBeamBridge.bat` | 构建 `FITKCore` / `FITKAppFramework` / `AppBeamBridge`（Release x64，MSVC v143）并部署 Qt 运行库 |

> 源码以本目录为准，`D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge` 是落地副本；改动后执行 `deploy_to_fastcae.bat` 再生成/编译。

## 2. 骨架结构（`FITK_Apps\AppBeamBridge`）

- 照 `APPRadioss` 复制而来，**去掉**：`AppRadioss`（替换为 `AppBeamBridge`）、`FastCAERadiossServer`、`SimpleHttpClient`、`GraphDataProvider`、`GraphDataVTKAdaptor`、`PickDataProvider`；`FITK_Component.pro` 中移除 4 个 Radioss 专用组件工程（`FITKRadiossData` / `FITKRadiossRadIO` / `FITKRadiossLSDynaTransfer` / `FITKRadiossDataIOHDF5`）。
- **保留**：`FITK_Kernel`、`FITK_Interface`、`FITK_Component`、`Tools`、`GUIFrame`、`GUIWidget`、`GUIDialog`、`OperatorsInterface` / `OperatorsModel` / `OperatorsGUI`，以及 `Resources`、`vtk.pri` 等。
- 生成的 `AppBeamBridge.sln` 共 **33 个工程**（`AppBeamBridge` + 4 Kernel + 9 Interface + 9 Component + GUIFrame/GUIWidget + 5 Dialog + 3 Operators），工程名中不含 Radioss。

## 3. 主流程实现

```text
BeamBridgeMainWindow（GUI 点击“运行主流程”）
CommandLineHandler（-nogui 入口）
        └── BeamRunController
                ├── 读取并解析 req.json（QJsonDocument）
                ├── BeamSolverDriver : FITKExecProgramDriver
                │     └── BeamProgramInputInfo : FITKProgramInputInfo
                │     外部进程：python model_solver/solve.py --in <req> --out <res>
                └── 读取 res.json，汇总工况极值 / 错误码 / 退出码
```

- 求解命令固定为 `python model_solver/solve.py --in <req.json> --out <res.json>`，只依赖 `req.json` / `res.json`，符合 `docs/data_contract.md` v1.0。
- 退出码约定（`-nogui`）：`0` 成功；`2` `req.json` 无法解析或求解器返回校验失败（含单工况失败）；`3` 工作目录/请求文件/结果文件读写异常、进程启动失败或超时。
- 命令行：

```bat
AppBeamBridge.exe -nogui -in fixtures/req_simple_uniform.json -out out/res.json [-workdir <仓库根目录>]
```

不指定 `-workdir` 时会依次从 `-workdir` 参数、环境变量 `BEAMBRIDGE_WORKDIR`、当前目录向上、程序目录向上查找包含 `model_solver/solve.py` 的仓库根目录。

## 4. 本机构建与运行（已验证）

```bat
:: 1) 同步源码（若尚未创建骨架，先按第 2 节说明复制 APPRadioss 目录）
plugin_core\deploy_to_fastcae.bat

:: 2) 在 shadow 目录生成 sln / vcxproj（33 个工程）
D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge\Create_BeamBridge_Sln.bat

:: 3) 构建 FITKCore -> FITKAppFramework -> AppBeamBridge 并部署 Qt 运行库
plugin_core\build_AppBeamBridge.bat
```

生成物位置：`D:\FastCAE\build_AppBeamBridge\AppBeamBridge.sln`、`D:\FastCAE\build_AppBeamBridge\output\bin\AppBeamBridge.exe`。

### 无界面回归（-nogui）

```bat
cd /d <仓库根目录>
D:\FastCAE\build_AppBeamBridge\output\bin\AppBeamBridge.exe -nogui -in fixtures/req_simple_uniform.json -out out/res.json
:: 退出码 0；out/res.json 与 fixtures/res_simple_uniform.json 一致（仅 meta.elapsed_ms 不同）
```

### 空主窗口

直接运行 `AppBeamBridge.exe`（可加 `-workdir <仓库根目录>`），显示标题为“AppBeamBridge — 梁桥受力分析（FastCAE 骨架）”的骨架主窗口，可填写 req/res 路径并点击“运行主流程”查看摘要。

## 5. 已验证记录（2026-12-21）

- `FITKCore.dll`、`FITKAppFramework.dll`、`AppBeamBridge.exe` 编译链接通过（MSBuild Release|x64，PlatformToolset=v143，Qt 5.14.2 msvc2017_64）。
- `-nogui` 跑 `fixtures/req_simple_uniform.json` 与 `fixtures/req_simple_midpoint.json`：退出码 0，结果与对应 `fixtures/res_*.json` 一致（忽略 `meta.elapsed_ms`）。
- 异常路径：坏 JSON 退出码 2；`continuous` 连续梁返回 `E_UNSUPPORTED_TYPE` 退出码 2；单工况越界（`LC2 x=25`）其余工况继续计算、退出码 2；请求文件缺失/工作目录无效退出码 3；`-help` 退出码 0。
- GUI 启动验证：进程存活，主窗口标题与句柄正常。

## 6. 已知限制与后续

- 本机 `Tools/Win64.zip` 为 Git LFS 指针（第三方库未解压），缺少 SARibbon / VTK / OCC / PythonQt 头文件与库，因此 `GUIFrame`、`GUIWidget`、`Operators*` 等工程仅在 sln 中保留、暂未编译；当前 `AppBeamBridge` 可执行程序只链接 `FITKCore` + `FITKAppFramework`，主窗口为自带的 `BeamBridgeMainWindow`（`QMainWindow`）。后续解压 `Tools/Win64` 后可将 `MainWindowGenerator` 切回 `GUI::MainWindow` 并链接 `GUIFrame` 等库。
- `GUIWidget` / `Operators*` 中仍保留部分 Radioss 相关操作器源码，待接入完整界面时按需裁剪。
- 后续 D2/D3 接入马法镇界面、黄训涛 FEM 内核、王嘉程后处理时，只需替换 `req.json` 来源与 `res.json` 展示，不改本主流程契约。
