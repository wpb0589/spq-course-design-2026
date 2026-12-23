# plugin_core/ — 主程序骨架（王鹏博负责）

对应 FastCAE 应用 `AppBeamBridge` 的外壳与集成部分。D1 阶段走通 **读 `req.json` → 调外部进程 → 读 `res.json`** 主流程并支持 `-nogui` 无界面回归；D3 阶段（Issue #6 / R-002）按路线 A 在主窗口内补齐“参数/工况表单 → 校验生成 `req.json` → 求解 → 极值表 + SVG 曲线 + 导出 CSV”的完整闭环，并新增 `-uismoke` 自动化界面冒烟入口。三样跨模块接口约定（表单字段/约束、`post_export` 输出、`solve.py` 调用与 `-nogui`）汇总见 [`docs/d3_interface_conventions.md`](../docs/d3_interface_conventions.md)。

## 1. 目录说明

| 路径 | 作用 |
|---|---|
| `app/` | `AppBeamBridge` 应用模块源码（`main.cpp`、`BeamBridgeMainWindow`、`BeamReqBuilder`、`BeamRunController`、求解 driver、工厂/设置/命令行处理器），可直接同步到 `D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge\AppBeamBridge\` |
| `app/BeamReqBuilder.{h,cpp}` | 把 Qt 表单序列化为 raw form JSON（结构同 `ui_params/presets.py` 的 raw），用 `QProcess` 调 `python ui_params/req_cli.py --spec <raw.json> --out <req.json>` 完成校验与导出；C++ 侧不重复实现校验规则 |
| `AppBeamBridge.pro` | `FITK_Apps\AppBeamBridge` 顶层工程文件模板（保留 `FITK_Kernel` / `FITK_Interface` / `FITK_Component` / `GUIFrame` / `GUIWidget` / `GUIDialog` / `Operators*`，去掉 Radioss 应用/服务端/HTTP/图形数据适配子工程） |
| `Create_BeamBridge_Sln.bat` | 生成本机解决方案脚本（VS2022 Build Tools + Qt 5.14.2 + SDK 10.0.26100.0，shadow 目录 `D:\FastCAE\build_AppBeamBridge`） |
| `deploy_to_fastcae.bat` | 把 `plugin_core` 中维护的源码同步到本机 `D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge` |
| `build_AppBeamBridge.bat` | 构建 `FITKCore` / `FITKAppFramework` / `AppBeamBridge`（Release x64，MSVC v143）并部署 Qt 运行库（含 `Qt5Svg.dll`） |
| `build_AppBeamBridge_NativeUI.bat` | **B2 原生界面**全量构建：按依赖顺序编译 40 个工程（Kernel/Interface/Component/GUI*/Operators*/GUIFrame/AppBeamBridge），复制预编译库与第三方运行库并 `windeployqt` |
| `run_AppBeamBridge.bat` | **B2 原生界面**启动器：设置外部 Python、FastCAE 第三方 DLL 的 `PATH` 与内嵌 Python37 的 `PYTHONHOME`，以仓库根为 `-workdir` 启动 exe |
| `fastcae_patch/` | B2 迁移对 FastCAE 应用树的 5 处框架补丁 + 3 个复制子工程及 `apply_patch.bat`（见 `fastcae_patch/README.md`） |
| `app/BeamNativeMainWindow.{h,cpp}` | B2 原生主窗口：`GUI::MainWindow` 子类，追加 Ribbon 页“梁桥分析”/面板“梁桥流程”（校验并生成 req.json、运行主流程、两个内置示例）与左侧停靠面板（内嵌 `BeamBridgeMainWindow`） |
| `app/fastcae/` | `post_export/fastcae/` 的副本（`FITKPostExportWidget`：`FITKXYPlotWindow` 曲线 + 极值标注 + 摘要表 + 导出 CSV），结果页曲线改用该原生绘图组件 |

> 源码以本目录为准，`D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge` 是落地副本；改动后执行 `deploy_to_fastcae.bat` 再生成/编译。

## 2. 骨架结构（`FITK_Apps\AppBeamBridge`）

- 照 `APPRadioss` 复制而来，**去掉**：`AppRadioss`（替换为 `AppBeamBridge`）、`FastCAERadiossServer`、`SimpleHttpClient`、`GraphDataProvider`、`GraphDataVTKAdaptor`、`PickDataProvider`；`FITK_Component.pro` 中移除 4 个 Radioss 专用组件工程（`FITKRadiossData` / `FITKRadiossRadIO` / `FITKRadiossLSDynaTransfer` / `FITKRadiossDataIOHDF5`）。
- **保留**：`FITK_Kernel`、`FITK_Interface`、`FITK_Component`、`Tools`、`GUIFrame`、`GUIWidget`、`GUIDialog`、`OperatorsInterface` / `OperatorsModel` / `OperatorsGUI`，以及 `Resources`、`vtk.pri` 等。
- 生成的 `AppBeamBridge.sln` 共 **33 个工程**（`AppBeamBridge` + 4 Kernel + 9 Interface + 9 Component + GUIFrame/GUIWidget + 5 Dialog + 3 Operators），工程名中不含 Radioss。
- 实际编译链接的工程为 `FITKCore` + `FITKAppFramework` + `AppBeamBridge`（原因见第 6 节 R-001 判定）。

## 3. 主流程实现

```text
BeamBridgeMainWindow（页面①“参数与工况”表单 → “校验并生成 req.json” / “运行主流程（校验 → 求解 → 展示）”）
CommandLineHandler（-nogui 入口）
        └── BeamRunController
                ├── 读取并解析 req.json（QJsonDocument）
                ├── BeamSolverDriver : FITKExecProgramDriver
                │     └── BeamProgramInputInfo : FITKProgramInputInfo（env 追加 PYTHONIOENCODING/PYTHONUTF8）
                │     外部进程：python model_solver/solve.py --in <req> --out <res>
                └── 读取 res.json，汇总工况极值 / 错误码 / 退出码
```

- 求解命令固定为 `python model_solver/solve.py --in <req.json> --out <res.json>`，只依赖 `req.json` / `res.json`，符合 `docs/data_contract.md` v1.0。
- 退出码约定（`-nogui` / `-uismoke`）：`0` 成功；`2` `req.json` 无法解析或求解器返回校验失败（含单工况失败）；`3` 工作目录/请求文件/结果文件读写异常、进程启动失败或超时。

### 3.1 主窗口界面（D3，Issue #6 / R-002）

`BeamBridgeMainWindow`（`QMainWindow`，标题“AppBeamBridge — 梁桥受力分析（FastCAE）”）分两页：

- **页面①“① 参数与工况”**
  - 桥型下拉：简支梁 `simply_supported`（v1.0 支持）、悬臂梁 `cantilever`（v1.0 支持）；连续梁 `continuous` 在页面提示“v1.1 预留”，提交时由 `ui_params` 返回 `E_UNSUPPORTED_TYPE`。切换桥型时按 `form_spec.CASE_KINDS` 刷新工况类型可选项。
  - 几何/材料输入：`L`、`b`、`h`、`E`、`nu`（约束与 `ui_params/form_spec.py` 一致，页面下方显示规则提示）。
  - 工况表（6 列：`id`、`name`、`kind`(下拉：均布 `q` / 集中力 `P`)、`q`、`P`、`x`），按钮“添加工况”“删除选中工况”“载入示例：简支梁全跨均布（V-001）”“载入示例：悬臂梁自由端集中力（V-003）”。**预设数据唯一来源为 `ui_params/presets.py`**：启动时由 `BeamReqBuilder::loadPresets` 调 `python ui_params/req_cli.py --form-spec` 读取 `presets[*].raw` 填充（`simple_uniform` / `cantilever_tip`，采样点数等字段与 presets 一致）；读取失败时回退内置示例值并在日志提示（R-011）。
  - 求解设置：方法（`analytic` / `beam_fem`，默认 `analytic`）、采样点数 `n_points`（5~10001，默认 101）。
  - 路径行：`req.json`（默认 `out/ui_req.json`）、`res.json`（默认 `out/ui_res.json`）、后处理输出目录（默认 `out/post_export`），均可浏览。
  - 按钮：“校验并生成 req.json”（只校验/导出，不求解）；“运行主流程（校验 → 求解 → 展示）”。
  - 流程（`runFlow`）：检查 `ui_params/req_cli.py`、`model_solver/solve.py`、`post_export/post_export.py` 存在 → Python 环境预检（`python`/`python3` 缺失时中文提示“请安装 Python 3.9+ 并加入 PATH”）→ `BeamReqBuilder::build`（写 `out/ui_form.json` 并调 `req_cli.py --spec ... --out ...`，失败时日志显示中文问题清单与退出码）→ `BeamRunController::run` → 若 `res.json` 非空，调 `post_export.py --res <res> --outdir <dir>` 生成 CSV 与 SVG 并切到页面②。**完整流程成功 = 求解成功 且 `post_export` 退出码为 0**：后处理失败时状态栏显示“求解成功但后处理失败（退出码 N），详见日志”，`runFlow` 返回 `false`（R-010）。
  - **异常提示（D6/v2.0 改进项）**：统一错误码映射 `errorCodeHint`（`E_INVALID_JSON`/`E_MISSING_FIELD`/`E_INVALID_VALUE`/`E_INVALID_LOAD_X`/`E_UNSUPPORTED_TYPE`/`E_SOLVER_ERROR`/`E_WRITE_FAILED` → 一句中文处理建议）；校验失败（解析 `req_cli.py` stderr 中的 `[E_xxx]`）、求解失败（读取 `res.json` 顶层/失败工况 `error.code`）、后处理失败（输出目录为已存在文件或不可写）时，日志追加“处理建议：…”行（同一错误码去重）；导出 CSV 失败同样追加建议。
- **页面②“② 结果展示”**
  - 工况下拉（仅列出成功工况，显示 `id · name`，`name` 由主窗口用 `req.json` 的 `id→name` 映射得到，满足 R-003 的调用方映射口径）；曲线下拉（`M` / `V` / `w` / `sigma`）。
  - 极值表（11 行）：工况名称、`M_max`、`M_max_x`、`M_min`、`M_min_x`、`V_max`、`V_min`、`w_max`、`w_max_x`、`sigma_max`、状态（失败工况显示 `失败：[code] message`）。
  - 曲线预览：`QSvgWidget` 加载 `post_export` 输出的 `<outDir>/<case_id>_<M|V|w|sigma>.svg`（含极值标注），窗口 `QT += svg`。
  - 按钮“导出当前工况 CSV…”：选目录后调 `post_export.py --res <res> --outdir <dir> --case <case_id>`，提示生成的 `<dir>/<case_id>.csv`。
  - 底部为执行日志（`QPlainTextEdit`）。
- **命令行**（`-help` 可查看）：

```bat
AppBeamBridge.exe -nogui  -in fixtures/req_simple_uniform.json -out out/res.json [-workdir <仓库根目录>]
AppBeamBridge.exe -uismoke out/ui_smoke [-workdir <仓库根目录>]
```

不指定 `-workdir` 时会依次从 `-workdir` 参数、环境变量 `BEAMBRIDGE_WORKDIR`、当前目录向上、程序目录向上查找包含 `model_solver/solve.py` 的仓库根目录。

### 3.2 `-uismoke` 自动化界面冒烟

读取 `qApp` 属性 `BeamUiSmokeDir` 后进入静默模式（不弹模态对话框），顺序执行四个用例并把结果写入 `<dir>/ui_smoke_report.json`：

| 用例 | 输入 | 预期 |
|---|---|---|
| `simply_uniform` | 预设 `simple_uniform`（简支梁全跨均布，来自 `--form-spec`） | 退出码 0；`post_rc=0`；`LC1` 的 CSV + 4 张 SVG 存在；`files_ok=true`；`preset_source=form-spec`、`preset_match_spec=true` |
| `cantilever_tip` | 预设 `cantilever_tip`（悬臂梁自由端集中力，来自 `--form-spec`） | 退出码 0；`post_rc=0`；`LC3` 的 CSV + 4 张 SVG 存在；`files_ok=true`；`preset_source=form-spec`、`preset_match_spec=true` |
| `post_fail` | 预设 0，后处理输出目录指向一个已存在的普通文件（`post_fail_blocker`），使 `post_export` 无法建目录 | 求解成功但 `post_export` 退出码非 0（3）；`runFlow` 返回 false；状态栏含“后处理失败”；`post_rc=3`；日志含“处理建议：…已是已存在文件”（`hint_shown=true`） |
| `invalid_input` | `L=-5`、`nu=0.6` | 校验拒绝：`runFlow(true)` 返回 false、不生成 `req.json`，stderr 给出 2 条 `[E_INVALID_VALUE]` 中文问题；日志追加按错误码映射的“处理建议：”行（`hint_shown=true`） |

每个用例同时用 `grab()` 保存窗口截图（`gui_<tag>.png` / `gui_post_fail.png` / `gui_invalid_input.png`），报告含 `runs[].extrema`（极值摘要）、`runs[].solver`、`runs[].post_rc`、`runs[].preset_source`、`runs[].preset_match_spec`、`runs[].summary`（`req_cli` 首行）等。全部用例符合预期时进程退出码 0，否则 1。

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

> Qt 工程需要 `QT += core widgets gui svg`（`plugin_core/app/AppBeamBridge.pro` 已配置），`windeployqt` 会同时部署 `Qt5Svg.dll`。

### 无界面回归（-nogui）

```bat
cd /d <仓库根目录>
D:\FastCAE\build_AppBeamBridge\output\bin\AppBeamBridge.exe -nogui -in fixtures/req_simple_uniform.json -out out/res.json
:: 退出码 0；out/res.json 与 fixtures/res_simple_uniform.json 一致（仅 meta.elapsed_ms 不同）
```

### 界面自动化冒烟（-uismoke）

```bat
cd /d <仓库根目录>
D:\FastCAE\build_AppBeamBridge\output\bin\AppBeamBridge.exe -uismoke out/ui_smoke
:: 退出码 0；生成 out/ui_smoke/ui_smoke_report.json（ok=true）、gui_*.png、smoke_req_*.json / smoke_res_*.json、post_* 目录
```

### 人工界面启动

直接运行 `AppBeamBridge.exe`（可加 `-workdir <仓库根目录>`），默认载入简支均布示例，可修改参数/工况后点“校验并生成 req.json”或“运行主流程（校验 → 求解 → 展示）”，在“② 结果展示”页查看极值表与 M/V/w/sigma 曲线并导出 CSV。

## 5. 已验证记录（2026-12-21 首验；2026-12-22 主线 `main` @ `3eaffff` 复验）

- 构建：`FITKCore`、`FITKAppFramework`、`AppBeamBridge` 编译链接通过（MSBuild Release|x64，PlatformToolset=v143，Qt 5.14.2 msvc2017_64）；`windeployqt` 已部署 `Qt5Svg.dll`、`Qt5Widgets.dll` 等。
- `-nogui` 对 `fixtures/req_simple_uniform.json`、`fixtures/req_simple_midpoint.json`：退出码 0，结果与 `fixtures/res_*.json` 逐字段一致（忽略 `meta.elapsed_ms`），D1 异常路径（坏 JSON/`continuous`/单工况越界/文件缺失）行为不变。
- `-uismoke out/ui_smoke`：退出码 0，`ui_smoke_report.json` `ok=true`：
  - `simply_uniform`：`LC1`，`M_max=500000 N·m`、`w_max=0.054253472222 m`、`sigma_max=15625000 Pa`，CSV + 4 张 SVG 齐全，`files_ok=true`；
  - `cantilever_tip`：`LC3`，`M_min=-1000000 N·m`、`w_max=0.347222222222 m`、`sigma_max=31250000 Pa`，CSV + 4 张 SVG 齐全，`files_ok=true`；
  - `invalid_input`：`L=-5`、`nu=0.6` 被拒绝，未写出 `req.json`，stderr 给出 `[E_INVALID_VALUE] bridge.L`、`[E_INVALID_VALUE] bridge.nu` 两条中文问题；
  - 截图 `out/ui_smoke/gui_simply_uniform.png`、`gui_cantilever_tip.png`、`gui_invalid_input.png` 已人工查看：极值表、M(x) SVG 曲线与极值标注、日志、状态栏显示正常；工况下拉/名称行分别显示 `LC1 · 全跨均布` / `全跨均布`、`LC3 · 自由端集中力` / `自由端集中力`（R-003 目视项已确认）。
- 模块测试：`tests` 53/53、`ui_params` 60/60、`post_export` 31/31 全部通过（界面接入未改动三个 Python 模块；合入后主线 `main` @ `3eaffff` 上复跑三套测试与 `-uismoke` 仍全部通过）。
- **D4 整改复验（2026-12-22，`main @ aa31e1e` + 本分支）**：`-uismoke out/d4/uismoke_verify` 退出码 0、`ok=true`，4 个用例全部符合预期：
  - `simply_uniform` / `cantilever_tip`：`post_rc=0`、`preset_source=form-spec`、`preset_match_spec=true`（预设来自 `req_cli.py --form-spec`，`n_points=11` 与 `ui_params/presets.py` 一致；极值 `M_max=500000`、`w_max=0.054253472222`、`sigma_max=15625000` 不变）；
  - `post_fail`：输出目录指向已存在文件 → 求解成功、`post_export` 退出码 3，状态栏显示“求解成功但后处理失败（退出码 3），详见日志”，`runFlow` 返回 false；
  - `invalid_input`：仍被 `ui_params` 拒绝且不写 `req.json`；
  - `-nogui -in fixtures/req_simple_uniform.json` 与 `fixtures/res_simple_uniform.json` 逐字段一致（忽略 `meta.elapsed_ms`）；
  - 三套模块测试 `tests` 58 / `ui_params` 66 / `post_export` 38 全部通过。R-010（#47）、R-011（#48）复验通过。
- **D6 / v2.0 改进项复验（2026-12-22，`plugin_core` 异常提示完善，证据 `plugin_core/evidence/d6/`）**：
  - 构建：`deploy_to_fastcae.bat` + `build_AppBeamBridge.bat` 重新编译 `FITKCore`/`FITKAppFramework`/`AppBeamBridge` 成功（`evidence/d6/build_output.txt`）；
  - `-uismoke out/d6/uismoke`：退出码 0、`ok=true`、4/4 用例通过，`post_fail` 与 `invalid_input` 报告 `hint_shown=true`（日志含“处理建议：…”行；`post_fail` 为“输出目录 … 已是已存在文件”）；
  - `-nogui -in fixtures/req_simple_uniform.json`：退出码 0，与 `fixtures/res_simple_uniform.json` 逐字段一致（忽略 `meta.elapsed_ms`）；
  - 构造 `PATH` 无 Python 场景：状态栏显示“未找到 Python 解释器，请检查 PATH”（中文预检生效，不暴露 `QProcess` 英文错误），`evidence/d6/nopython/`。

## 6. R-001 路线判定与已知限制（2026-12-21）

**判定：走路线 A（原生 Qt 控件闭环）；路线 B 记为后续可选。**

> **后续更新（v2.0 交付之后）：已按组长决定执行 B2，把主窗口迁移到 FastCAE 原生界面 `GUI::MainWindow`，结果曲线改用 `FITKPlotWindow`，见第 8 节。** 下面第 6 节保留 D3 当时的判定与理由作为历史记录；第 7 节“明确未做：不接 FITKPlotWindow”的结论同样已被第 8 节取代。

- 已尝试恢复 `Tools`：`Tools` 是嵌套子模块（remote `https://atomgit.com/fastcaecodebase/Tools.git`），在 `FITK_Apps/APPRadioss/Tools` 下执行 `git lfs pull --include="Win64.zip"` 后，`Win64.zip` 恢复为 1,014,768,110 字节实体文件，解压到 `FITK_Apps/AppBeamBridge/Tools/Win64`（约 5.7 GB，含 SARibbon/PythonQt/VTK/VTK942/OCC/qwt/Python37/hdf5）。因 shadow 构建目录下 vcxproj 的相对路径 `../../Tools/Win64/qwt/include` 解析不到，在 `D:\FastCAE\build_AppBeamBridge` 下用 junction 指向 `FITK_Apps\AppBeamBridge\Tools` 后，`FITKPlotWindow` 单独编译链接成功（产出 `FITKPlotWindow.dll/.lib`）。
- 但 **`GUIFrame` / `GUIWidget` 仍不可编译**：`GUIWidget.pro` 链 `-lFITKRadiossData`，且 `GUIWidget` / `GUIFrame` 约 12 个文件直接引用已从骨架删除的 Radioss 组件（如 `GUITreeWidgetBase`、`ResultTreeWidget`、`MainWindow.cpp`）；`post_export/fastcae/FITKPostExportWidget` 需引入 `post_export/fastcae/post_export.pri` 并补 `-lFITKPlotWindow`，本机未做编译验证。
- 因此 D3 主窗口不依赖 FastCAE 原生界面框架与 `FITKPlotWindow`：使用 Qt 原生 `QTabWidget` / `QTableWidget` / `QComboBox` / `QSvgWidget` 实现表单、极值表与曲线预览，SVG/CSV 由 `post_export.py` 脚本生成。界面形态为“两页式参数/结果窗口 + 日志区”，与 FastCAE 原生的 Ribbon + 树形工作台不同，答辩与文档中按此如实说明。
- 后续若要把曲线切到 `FITKPlotWindow`：复用已恢复的 `Tools/Win64` 与已编译的 `FITKPlotWindow`，在 `AppBeamBridge.pro` 引入 `post_export/fastcae/post_export.pri`、链接 `-lFITKPlotWindow`，并在结果页用 `PostExport::FITKPostExportWidget::loadResult(resPath)` 替换 `QSvgWidget`；`GUIFrame` 需先清理其 Radioss 组件引用。
- 其他限制：`continuous` 连续梁返回 `E_UNSUPPORTED_TYPE`（退出码 2，v1.1 预留）；`-uismoke` 通过 `grab()` 验证窗口与生成物，真实人工点击“浏览…/导出 CSV…”目录选择框的交互未纳入自动化（导出流程已在 `-uismoke` 内以同一 `runPostExport` 路径生成 CSV 覆盖）；`post_export.py` 输出标识只用 `case_id`，工况名由主窗口按 `req.json` 映射。

## 7. D6 / v2.0 改进项（主窗口异常提示完善，Issue #93）

v2.0 改进项从 `plugin_core/` 实际条件选取“异常提示完善 + 可维护性小清理”，量力而行、如实说明范围：

| 编号 | 改进点 | 实现 | 验证 |
|---|---|---|---|
| IMP-01 | 契约错误码 → 中文处理建议 | 匿名命名空间 `errorCodeHint` 集中映射 7 个错误码（`E_INVALID_JSON`/`E_MISSING_FIELD`/`E_INVALID_VALUE`/`E_INVALID_LOAD_X`/`E_UNSUPPORTED_TYPE`/`E_SOLVER_ERROR`/`E_WRITE_FAILED`）；`formatErrorHints` 组装“处理建议：[E_xxx] …”行并去重 | `-uismoke` `invalid_input`：日志含 `[E_INVALID_VALUE]` 处理建议，`hint_shown=true` |
| IMP-02 | Python 环境预检 | `runFlow` 执行前用 `QStandardPaths::findExecutable` 检查 `python`/`python3`，缺失时中文提示并返回 false，不再触发 `QProcess` 英文错误 | 构造无 Python `PATH` 跑 `-uismoke`：状态栏“未找到 Python 解释器，请检查 PATH”（`evidence/d6/nopython/`） |
| IMP-03 | 后处理失败定位提示 | `post_export` 非 0 退出码时按输出目录类型给出建议（已存在文件/不可写）；导出 CSV 失败同样追加 | `-uismoke` `post_fail`：日志含“后处理退出码: 3”“处理建议：输出目录 … 已是已存在文件…”，`hint_shown=true` |
| IMP-04 | 可维护性小清理 | 错误码收集（`errorCodesInText`/`errorCodesInRes`）、建议格式化和后处理建议均提取为纯函数，`runFlow`/`onExportCsv`/`runUiSmoke` 复用 | diff 仅涉及 `plugin_core/` 与 `plugin_core/README.md`；原有 4 个冒烟用例与 `-nogui` 行为不变 |

明确未做（如实说明）：不接 `FITKPlotWindow`（`Tools` 已恢复、`FITKPlotWindow` 可单独编译，但 `GUIFrame`/`GUIWidget` 仍受 Radioss 引用阻断且会牵动已冻结链路，v2.0 保持路线 A，路线 B 记后续可选，见第 6 节）；不做无依据的性能重写。

## 8. B2 原生界面迁移（v2.0 交付之后，组长决定）

**目标**：主窗口不再用项目自带的 `QMainWindow` 当顶层窗口，而是直接继承 FastCAE `GUIFrame::GUI::MainWindow`（`SARibbonMainWindow` + `CentralWidget`/3D 视图 + 左侧 `ControlPanel` + 底部 `MessageTabWidget` + 状态栏），业务面板作为停靠窗口嵌入；曲线从 `QSvgWidget` 静态 SVG 换成 FastCAE 原生 `FITKPlotWindow` 绘图组件。

### 8.1 改动清单（`plugin_core/app/`）

| 文件 | 改动 |
|---|---|
| `BeamNativeMainWindow.{h,cpp}`（新） | `class BeamNativeMainWindow : public GUI::MainWindow`：标题“AppBeamBridge — 梁桥受力分析（FastCAE 原生界面）”；构造时先由基类完成原生工作台（Ribbon/控制面板/3D 视图/消息面板），再把 `BeamBridgeMainWindow` 放进左侧 `QDockWidget`“梁桥受力分析（参数 / 工况 / 结果）”；`setupBeamRibbon()` 用 `GUI::SARibbonBarHelper` 追加 Ribbon 页“梁桥分析”→ 面板“梁桥流程”→ 4 个 `QAction`（校验并生成 req.json / 运行主流程 / 示例：简支均布 / 示例：悬臂端部集中力），绑定到 `BeamBridgeMainWindow::runCurrentForm(true/false)` 与 `applyPreset(0/1)`；首次 `showEvent` 按屏幕可用区域放大窗口、压窄左侧原生 `ControlPanel` 并把业务面板撑到约 900 px、切到“梁桥分析”页 |
| `MainWindowGenerator.cpp` | `genMainWindow()` 返回 `new BeamNativeMainWindow(workDir, reqPath, resPath)` |
| `GlobalDataFactory.{h,cpp}` | 按原生框架要求提供全局数据对象：`createGeoData()`→`Interface::FITKGeoCommandList`、`createPhysicsData()`→`Radioss::FITKRadiossCase`、`createPostData()`→`Radioss::FITKRadiossPostData`、`createMeshData()`→`nullptr`、`createOtherData()`→空表 |
| `ComponentFactory.cpp` | 照 `APPRadioss` 注册 16 个组件：`Comp::ConsoleComponent`、`Comp::FITKGraph3DWindowInterface`、`OCC::FITKGeoCompOCCInterface`、`Radioss::FITKRadiossRadIoInterface`、`Radioss::FITKRadiossLSDynaIOInterface`、`Gmsh::FITKMeshGenGmshExecInterface`、`Gmsh::FITKGmshMshIOInterface`、`Plot::FITKPlotWindowsInterface`、`OperModel::OpersModelInterface`、`GUIOper::OperGUIInterface`、`IO::FITKRadiossDataHDF5Interface`、`IO::FITKOCCIOHDF5Interface`、`Nastran::FITKNastranBDFIOInterface`、`AbaqusRadiossDataMapper::FITKAbaqusRadiossDataMapperInterface`、`IO::FITKMeshIOInterface`、`IO::FITKAbaqusINPIO` |
| `fastcae/`（新） | 从 `post_export/fastcae/` 复制 `FITKPostExportWidget.{h,cpp}`、`post_export.pri`（`FITKXYPlotWindow` 曲线 + 极值单点标注 + 摘要表 + 导出 CSV + 中文提示） |
| `BeamBridgeMainWindow.{h,cpp}` | 成员 `QSvgWidget *_svgWidget` → `PostExport::FITKPostExportWidget *_plotWidget`；结果页“M / V / w / σ 曲线（FastCAE FITKPlotWindow 原生绘图组件）”；`updateSvgPreview()` 改为：无结果→`clearAll()`，结果路径变化→`loadResult(absRes)`；`-uismoke` 截图改为抓取顶层原生窗口（`window()->grab()`，在独立窗口模式下等价于 `this->grab()`） |
| `BeamReqBuilder.cpp` / `BeamBridgeMainWindow.cpp` / `BeamSolverDriver.cpp` | 业务子进程（`req_cli.py`、`solve.py`、`post_export.py`）的环境里剔除 `PYTHONHOME`/`PYTHONPATH`：FastCAE 内嵌 Python37 需要 `PYTHONHOME=<Tools\Win64\Python37>`，但外部业务 Python 3.x 继承后会 `SRE module mismatch`；`BeamNativeMainWindow` 构造完成（内嵌 Python 已初始化）后也 `qunsetenv` 一次，`-nogui` 由 `BeamSolverDriver::run` 兜底 |
| `AppBeamBridge.pro` / `AppBeamBridge.pri` | 加入 `fastcae/post_export.pri`、`BeamNativeMainWindow`；`INCLUDEPATH` 加 `./fastcae` 与 SARibbon 头文件；`Release`/`Debug` 链接 `GUIFrame`、`GUIWidget`、`FITKWidget`、`FITKCompMessageWidget`、`FITKPlotWindow`、`FITKInterface*`、`FITKRadioss*`、`FITKRenderWindowVTK`、`FITKGeoCompOCC`、`FITKGmsh*`、`FITKAdaptor`、`Operators*`、`SARibbonBar` 等 |

框架侧 5 处补丁与 3 个复制子工程见 `fastcae_patch/README.md`。

### 8.2 构建与启动（构建机实测）

```bat
plugin_core\deploy_to_fastcae.bat
plugin_core\fastcae_patch\apply_patch.bat
D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge\Create_BeamBridge_Sln.bat
plugin_core\build_AppBeamBridge_NativeUI.bat
plugin_core\run_AppBeamBridge.bat
```

`Create_BeamBridge_Sln.bat` 必须在 `D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge` 目录下运行（从 `plugin_core` 运行会找不到 `OperatorsGUI` 等子目录）。`run_AppBeamBridge.bat` 已设置好 `PATH`/`PYTHONHOME` 并以仓库根为 `-workdir`，双击即可打开原生界面（直接双击 exe 会因缺少第三方 DLL 与 `-workdir` 而失败）。

### 8.3 验证记录（2026-12-23，构建机）

- `-uismoke out/ui_smoke_b2`：退出码 0，`ui_smoke_report.json` `ok=true`，4/4 用例通过（`simply_uniform` / `cantilever_tip`：`post_rc=0`、`files_ok=true`、`preset_match_spec=true`；`post_fail`：`post_rc=3`、状态栏“求解成功但后处理失败（退出码 3），详见日志”、`hint_shown=true`；`invalid_input`：`expect_reject=true`、未写 `req.json`、`hint_shown=true`），截图见 `plugin_core/evidence/b2/uismoke/`（原生窗口：Ribbon“梁桥分析”页、左侧“梁桥受力分析”停靠面板、`FITKPlotWindow` 曲线、极值表、日志区、底部 Log/Python 面板）；
- `-nogui -in fixtures/req_simple_uniform.json`：退出码 0，`out/res.json` 与 `fixtures/res_simple_uniform.json` 逐字段一致（忽略 `meta.elapsed_ms`）；
- 界面启动：`GUI::MainWindow` 原生工作台完整初始化（Ribbon、控制面板、3D 视图、消息面板、状态栏进度条），启动日志无 `AI Assistant create failed` 报错。

### 8.4 布局适配（2026-12-23 下午，原生停靠面板防拥挤）

在 1080×612 逻辑分辨率（1920×1080 @175% 缩放）下实测发现原生工作台里业务面板被挤窄，做了如下调整：

- `BeamNativeMainWindow`：首次显示铺满屏幕可用区域；隐藏空装配树 `ControlPanel`；业务 dock 允许浮动/关闭并占窗口约 68% 宽度；Ribbon 按钮文案缩短为“校验表单 / 运行求解 / 简支示例 / 悬臂示例”（详细说明保留在 tooltip）。
- `BeamBridgeMainWindow`：参数页套 `QScrollArea` 不再裁剪底部；“① 参数与工况”按钮与标签缩短、工况表列宽固定可横向滚动；结果页改为子页签——**“M / V / w / σ 曲线（FITKPlotWindow）”**（`FITKPostExportWidget` 自带工况/曲线选择、摘要表、导出 CSV）与**“全部工况极值表”**，去掉外层重复的工况/曲线下拉与导出按钮；运行日志移到独立的“③ 运行日志”页；`currentResultCaseId()` 改取 `_plotWidget->currentCaseId()`。
- `app/fastcae/FITKPostExportWidget.cpp`（副本，`post_export/fastcae/` 原模块未动）：摘要表固定 92 px（两行“数值/位置”可见）、曲线窗口最小高度 360→180，适配停靠面板高度。
- 复验：`-uismoke` 仍 4/4 `ok=true`，截图更新至 `evidence/b2/uismoke/`；参数页/结果页在 1080×612 下无截断、曲线坐标轴与图例完整显示。

## 9. 全链路原生补齐（2026-12-23 下午，数据 / GUI / Operator / 适配器 / 驱动 / 图表组件）

**背景**：第 8 节完成后，界面已经是 FastCAE 原生工作台，但按 FastCAE 开发文档“个性化代码四部分（数据、GUI、Operator、main）+ 适配器（IO / 可视化）”对照，仍属“框架集成型”：业务逻辑全写在面板类里、没有自定义数据对象、没有走 `FITKOperatorRepo`、没有 IO / 可视化适配器、驱动未注册到 `FITKProgramDriverFactory`、曲线窗口直接 `new FITKXYPlotWindow`。本节把这几层补齐，做到**全链路原生**。第 8.1 节中 `GlobalDataFactory.createOtherData()` 为空表、`BeamBridgeMainWindow` 内直接执行流程、`BeamReqBuilder/BeamRunController/BeamSolverDriver` 放在 `app/` 等描述以本节为准。

### 9.1 目录与职责

`plugin_core/operators/`（部署到 `AppBeamBridge\OperatorsModel\`，编译进 `OperatorsModel.dll`）：

| 文件 | 层次 | 说明 |
|---|---|---|
| `BeamData.{h,cpp}` | 数据层 | `class OperatorsModelAPI BeamData : public Core::FITKAbstractDataObject`，`Q_OBJECT`；`getClassName()` 返回 `"BeamData"`；承载表单 `form`、路径 `workDir/reqPath/resPath/outDir`、`req`/`res`（`QJsonObject`）、`lastRunOk/lastPostRc/lastSummary/statusText/logText/switchToResultTab/silentMode`；信号 `dataChanged()`、`logAppended(QString)`、`formUpdated()`；`Register2FITKDataFactory(BEAM, BeamData)` |
| `BeamJsonIOAdaptor.{h,cpp}` | IO 适配器 | `class BeamJsonIOAdaptor : public Adaptor::FITKAbstractIOAdaptor`，`Target = TargetReq / TargetRes / TargetRaw`；`adaptR()` 读 JSON 写回 `BeamData::req/res`，`adaptW()` 写缩进 JSON；`Register2FITKIOAdaptorFactory(BEAMJSON, BeamData, BeamJsonIOAdaptor)` |
| `BeamViewAdaptor.{h,cpp}` | 可视化适配器 | `class BeamViewAdaptor : public Adaptor::FITKAbstractViewAdaptor`；`adapt()` 遍历主窗口下全部 `Comp::FITKGraph3DWindowVTK`（前处理 / 后处理两个视图），取最上层渲染器 `getVTKRenderer(getRenderCount()-1)`，先移除上次 actor，再用 VTK 画灰蓝半透明梁体（`vtkCubeSource` bounds `[0,L]×[-b/2,b/2]×[-h/2,h/2]`）与红色挠曲线（`res.results` 首个成功工况 `x/w`，按 `0.15L/max|w|` 缩放），`ResetCamera()` + `reRender()` + `update()`；`Register2FITKViewAdaptorFactory(BeamModel, BeamData, BeamViewAdaptor)` |
| `OperBeamRun.{h,cpp}` | Operator 层 | `namespace OperModel { class OperBeamRun : public Core::FITKActionOperator }`，`execGUI()` 返回 true、`execProfession()` 按 `_emitter->objectName()` 分发：`actionBeamPresetSimply` / `actionBeamPresetCantilever`（读 `ui_params` 预设 → `BeamData::form` + `formUpdated`）、`actionBeamValidate` / `actionBeamRun`（先经 `QMetaObject::invokeMethod(panel,"syncFormToData")` 取界面当前输入，再执行校验/求解/后处理/可视化）；`Register2FITKOperatorRepo(actionBeamValidate|actionBeamRun|actionBeamPresetSimply|actionBeamPresetCantilever, OperBeamRun)` |
| `BeamSolverDriver.{h,cpp}` | 驱动层 | 改造：`static const int ProgramType = 1001; static const char *ProgramName = "BeamSolverDriver"`；`Register2FITKProgramDriverFactory(1001, BeamSolverDriver, BeamSolverDriver)`；输入改为由调用方 `setInputInfo(new BeamProgramInputInfo(args))` + `setWorkingDirectory(workDir)`，`run()` 开头剔除 `PYTHONHOME/PYTHONPATH` |
| `BeamRunController.{h,cpp}` | 流程控制 | 改造：读 `req.json` / 写回 `res.json` 改走 `BeamJsonIOAdaptor`；求解改为 `FITKAPP->getProgramTaskManager()->createProgram(1001, "BeamSolverDriver", info)` 创建驱动（失败时回退直接 `new`），返回的驱动由任务管理器托管不手动 delete |
| `BeamReqBuilder.{h,cpp}`、`BeamFlowSupport.{h,cpp}` | 工具 | 从 `app/` 迁入并拆分（`writeRawForm` / `runCli` / `build`）；错误码→中文处理建议的纯函数集中到 `BeamFlow` 命名空间 |
| 导出宏 | — | 跨 DLL 使用的类/函数加 `OperatorsModelAPI`（`Q_DECL_EXPORT/IMPORT`）：`BeamData`、`BeamReqBuilder`、`BeamRunController`、`BeamFlow::*`。**不加导出宏时 `OperatorsModel.lib` 只有 4 KB（无导出），`AppBeamBridge` 链接会报 13 个 LNK2019** |

`plugin_core/app/`（改动）：

| 文件 | 改动 |
|---|---|
| `GlobalDataFactory.cpp` | `createOtherData()` 返回 `{ AppFrame::FITKGlobalDT::GDTOther + 1 : new BeamData }`，`BeamData` 经全局数据总线（`FITKAPP->getGlobalData()->getData<BeamData>(GDTOther + 1)`）取用 |
| `BeamBridgeMainWindow.{h,cpp}` | 改为**纯视图层**：按钮 / `runFlow` / `applyPreset` 一律 `triggerOperator("actionBeamRun|actionBeamValidate|actionBeamPresetSimply|actionBeamPresetCantilever")`（`FITKOperatorRepo::getOperatorT<Core::FITKActionOperator>(key)` → `setEmitter(QAction*)` → `actionTriggered()`）；监听 `BeamData::dataChanged / logAppended / formUpdated` 刷新状态栏、日志、结果区与表单；`public slots: syncFormToData()` 供操作器回读界面输入；不再 include `BeamRunController/BeamSolverDriver/BeamReqBuilder` 的业务实现（只保留 `BeamReqBuilder::loadPresets` 读预设标题） |
| `fastcae/FITKPostExportWidget.cpp` | 曲线窗口改为经组件接口创建：`FITKAPP->getComponents()->getComponentTByName<Plot::FITKPlotWindowsInterface>("FITKPlotWindowsInterface")->getWidget(0)` → `dynamic_cast<Plot::FITKXYPlotWindow*>`（非组件环境回退 `new`） |
| `AppBeamBridge.pri` | HEADERS/SOURCES 去掉迁走的 3 个文件 |
| `AppBeamBridge.pro` | `INCLUDEPATH` 增加 `../OperatorsModel` |
| `deploy_to_fastcae.bat` | 增加 `operators\*` → `OperatorsModel\` 同步 |

框架侧补丁：`fastcae_patch/OperatorsModel/OperatorsModel.pri`（追加 8 组文件）、`OperatorsModel.pro`（追加 `-lFITKAdaptor -lFITKRenderWindowVTK -lFITKVTKAlgorithm -lFITKPlotWindow` 与 `/utf-8`），见 `fastcae_patch/README.md`。

### 9.2 与 FastCAE 开发文档的对应

| 文档要求 | 本项目实现 |
|---|---|
| 数据对象继承 `FITKAbstractDataObject` 并注册 `FITKDataFactory` | `BeamData` + `Register2FITKDataFactory(BEAM, BeamData)`，经 `GlobalDataFactory::createOtherData()` 挂到 `GDTOther + 1` |
| IO 适配器继承 `FITKAbstractIOAdaptor` 并注册 `FITKIOAdaptorFactory` | `BeamJsonIOAdaptor`（`BEAMJSON` + `BeamData`），主流程读写 `req.json` / `res.json` 与原始表单均经它 |
| 可视化适配器继承 `FITKAbstractViewAdaptor` 并注册 `FITKViewAdaptorFactory` | `BeamViewAdaptor`（`BeamModel` + `BeamData`），把梁几何与挠曲线画到原生 3D 视图 |
| Operator 继承 `FITKActionOperator` 并注册 `FITKOperatorRepo`，由 `QAction` 驱动 | `OperBeamRun` 注册 4 个 `actionBeam*`；Ribbon 按钮与面板按钮都走 `ActionEventHandler` / `triggerOperator` |
| 求解器驱动注册 `FITKProgramDriverFactory`，经 `FITKProgramTaskManager::createProgram` 创建 | `BeamSolverDriver`（type 1001，name `BeamSolverDriver`） |
| 图表窗口经 `FITKPlotWindowsInterface::getWidget(0)` 创建 | `FITKPostExportWidget` 已改（组件缺失时回退直接 `new`） |
| 界面只做视图，不承载业务逻辑 | `BeamBridgeMainWindow` 只收集表单、触发操作器、响应 `BeamData` 信号 |

### 9.3 构建要点（踩坑记录）

1. `OperatorsModel` 里的类要给 `AppBeamBridge` 用，必须加 `OperatorsModelAPI` 导出宏（头文件含 `OperatorsModelAPI.h`，`INCLUDEPATH` 已含 `./`），否则 `.lib` 无导出、链接报 LNK2019。
2. `OperatorsModel.pro` 原无 `/utf-8`，新增文件含中文，MSVC 按代码页 936 编译会把 UTF-8 字节误判成续行符，报一堆 `qvarlengtharray.h` 的 C3254/C2838；加 `msvc { QMAKE_CXXFLAGS += /utf-8 }` 解决。
3. `OperatorsModel.pri` 的续行列表里不能插空行（空行会截断列表，qmake 生成的 vcxproj 会变成 0 个源文件，构建工具秒退且 rc=0）；新增条目要直接接在最后一项后面。
4. 新增文件后必须重跑 `Create_BeamBridge_Sln.bat`（qmake 重新生成 vcxproj / moc 规则），再编译 `OperatorsModel`、`AppBeamBridge` 两个工程。
5. FastCAE 原生 `CentralWidget` 里实际有**两个** 3D 视图（`PreGraphWidget` / `PostGraphWidget`），`findChild` 拿到的第一个不一定是当前可见的那个；`BeamViewAdaptor` 对全部 3D 视图都添加 actor。
6. `FITKGraph3DWindowVTK::reRender()` 只调 `m_renderWindow->Render()`，在 `QVTKOpenGLNativeWidget` 里还需 `win->update()` 才会刷新到控件帧缓冲。
7. `xcopy /EXCLUDE:"绝对路径"` 在本机报“无法读取文件”，`apply_patch.bat` 改为 `pushd` 后用相对文件名。

### 9.4 验证记录（2026-12-23 下午，构建机）

- `OperatorsModel` / `AppBeamBridge` 两个工程 Release x64 编译通过（`OperatorsModel.lib` 18 KB，含 `BeamData` 等导出）。
- `-uismoke out/ui_smoke_b2 -workdir <仓库>`：退出码 0，`ok=true`，4/4 用例通过（`simply_uniform` / `cantilever_tip`：`post_rc=0`、`files_ok=true`、`preset_match_spec=true`；`post_fail`：`post_rc=3`、状态栏“求解成功但后处理失败（退出码 3），详见日志”、`hint_shown=true`；`invalid_input`：`expect_reject=true`、未写 `req.json`、`hint_shown=true`）。截图见 `plugin_core/evidence/fullnative/`：右侧原生 3D 视图出现灰蓝梁体 + 红色挠曲线，曲线页仍由 `FITKPlotWindow` 组件绘制，状态栏“运行成功（退出码 0，耗时 … ms）”。
- `-nogui -in fixtures/req_simple_uniform.json -out out/res_b2.json`：退出码 0，输出与 `fixtures/res_simple_uniform.json` 完全一致（`identical: True`）。
- 预设按钮 / Ribbon 按钮 / 面板按钮均经 `OperBeamRun` 操作器执行（`preset_match_spec=true` 说明预设经 `BeamData` → `formUpdated` → 面板表单 → `syncFormToData` 后生成的 `req.json` 与 `presets[key].raw` 一致）。

## 10. 模型管理补齐：几何模型文件导入与显示（2026-12-23 合规整改，任务书 4.2）

**背景**：任务书 4.2 要求“模型管理：实现工程几何模型或网格文件的导入与显示”。B2 之前模型仅由参数表单构造，缺少“文件导入”入口；本次补齐几何模型文件导入链路，不改变求解/后处理与测试计数（175/175）。

### 10.1 改动

| 文件 | 改动 |
|---|---|
| `operators/BeamReqBuilder.{h,cpp}` | 新增 `fromModelJson()` / `loadModelFile()`：解析两类文件——① 梁桥几何模型文件 `*.model.json`（`model{name?,type,L,b,h,E,nu}`，也接受顶层 `bridge`/`geometry` 对象）；② `req.json`（`bridge` + `cases` + `solver` 全量回填）。校验桥型（仅 `simply_supported` / `cantilever`）、`L/b/h/E>0`、`0≤nu<0.5`、工况字段与 `x∈[0,L]`、`method`/`n_points` 范围；失败返回中文原因 |
| `operators/OperBeamRun.{h,cpp}` | 新增 `actionBeamImportModel`（`Register2FITKOperatorRepo`）与 `importModel()`：GUI 下弹 `QFileDialog` 选择 `*.json`（默认定位 `fixtures/models/`），也可由 `BeamData::pendingImportPath` 程序化指定；成功后写 `BeamData::form / modelFilePath / modelName`、发 `formUpdated`、清空旧 `res` 并经 `BeamViewAdaptor` 在原生 3D 视图绘制梁体（`lastViewOk`）；失败给中文原因且不覆盖当前表单 |
| `operators/BeamData.h` | 新增 `pendingImportPath`、`modelFilePath`、`modelName`、`lastImportOk`、`lastViewOk` |
| `operators/BeamViewAdaptor.cpp` | `adapt()` 记录 `beam->lastViewOk`（供冒烟断言 3D 显示） |
| `app/BeamNativeMainWindow.cpp` | Ribbon“梁桥分析 → 梁桥流程”新增动作 **导入模型**（`actionBeamImportModel`） |
| `app/BeamBridgeMainWindow.{h,cpp}` | 面板工况按钮区新增 **导入模型…** 按钮；新增 `importModel(filePath="")` 与 `-modelsmoke` 冒烟 `runModelImportSmoke()`；`triggerOperator` 改用栈上 `QAction` 并在调用后 `setEmitter(nullptr)`（消除每次点击泄漏一个 QAction） |
| `app/main.cpp` | 帮助文本与参数解析新增 `-modelsmoke <dir>` |
| `fixtures/models/*.model.json` | 新增 `simply_supported_beam.model.json`、`cantilever_beam.model.json` 两个几何模型样例 |

### 10.2 模型文件格式

```json
{
  "schema_version": "1.0",
  "name": "悬臂梁 20m（b=0.35m, h=0.6m）",
  "model": { "type": "cantilever", "L": 20.0, "b": 0.35, "h": 0.6, "E": 30000000000.0, "nu": 0.2 }
}
```

也可直接导入 `req.json`（`bridge` 即模型对象，`cases`/`solver` 一并回填）；文件不含 `cases` 时保留当前工况，不含 `solver` 时保留当前求解选项。

### 10.3 验证记录（2026-12-23，构建机）

- `AppBeamBridge.exe -workdir <repo> -modelsmoke out/model_smoke_b2`：退出码 0，`ok=true`，3 步通过——`model_file`（悬臂梁模型：`bridge_type=cantilever`、`L=20`、`b=0.35`、`h=0.6`、`E=30000000000`、`nu=0.2`，保留工况 `LC1`，`view_ok=true`）、`req_json`（`req_simple_midpoint.json`：工况 `LC2` + `n_points=11` 全量回填，`view_ok=true`）、`invalid_model`（`type=continuous` 被拒绝，日志含“不支持的桥型”，表单不变）。截图 `gui_model_import.png` 显示右侧原生 3D 视图的梁体与 Ribbon“导入模型”动作。
- 回归：`-uismoke out/ui_smoke_check` 仍 4/4 `ok=true`；`-nogui` 输出与 `fixtures/res_simple_uniform.json` 完全一致。
- 证据：`plugin_core/evidence/model_import/`（`README.md`、`model_import_smoke_report.json`、`gui_model_import.png`、`gui_model_import_req.png`）。


## 11. 多工况重跑刷新与 3D 多挠曲线修复（BUG-025，2026-12-23）

**现象**：在工况表“添加工况”加入 `LC2`（集中力 `P=1e6 N, x=2 m`）后点“运行求解”，结果页（“M / V / w / σ 曲线”与摘要表）仍是上一次的结果，右侧原生 3D 视图也始终只有一条红色挠曲线（LC1），看不出 LC2 的影响。

**原因（三处）**：

1. `app/BeamBridgeMainWindow.cpp::updateSvgPreview()` 仅当 `resAbs != _lastLoadedResAbs` 才调用 `_plotWidget->loadResult()`；`res.json` 路径固定为 `out/res.json`，重跑只是覆盖同一文件，路径不变 → 曲线页/摘要表/工况下拉不重载（“全部工况极值表”由 `_lastRes` 直接填充是新的，两处不一致）。
2. `operators/BeamViewAdaptor.cpp::addBeamActors()` 遍历 `results` 画完**第一个**成功工况就 `break`，且按单工况 `max|w|` 归一化到 `0.15L` → 即使重绘也永远只有 LC1 一条、幅值被拉平。
3. 附带发现：GUI 默认“请求 req.json”路径为只读样例 `fixtures/req_simple_uniform.json`，每次“运行求解/校验表单”都会把样例覆盖写回（`meta.author` 等被改写），污染受版本控制的 fixture。

**修复**：

| 文件 | 改动 |
|---|---|
| `app/BeamBridgeMainWindow.{h,cpp}` | `updateSvgPreview()` 改为按 `路径｜mtime｜大小` 指纹判断是否重载结果（同一 `res.json` 重跑必重载）；重载后调用 `selectCase(previousCase)` 保持原选中工况；`-uismoke` 新增第 5 步 `two_cases_refresh` 回归 |
| `app/fastcae/FITKPostExportWidget.{h,cpp}` | 新增 `selectCase(caseId)`：按 `case_id` 切换当前工况（重载后恢复选中） |
| `operators/BeamViewAdaptor.cpp` | 每个成功工况各画一条挠曲线（去掉 `break`），颜色区分（红/蓝/绿/橙/紫/青）；所有工况共用同一缩放系数（按全部成功工况 `max|w|` 映射到 `0.15L`），变形越大曲线越深；返回/记录绘制条数 |
| `operators/BeamData.h` | 新增 `lastViewCurveCount`（最近一次 3D 视图绘制的挠曲线条数） |
| `operators/OperBeamRun.cpp` | 求解后日志追加“3D 视图已更新：梁体 + N 条挠曲线（LC1 / LC2；各工况统一缩放、颜色区分）” |
| `app/main.cpp` | GUI 未指定 `-in` 时默认请求路径改为 `out/req.json`（`-nogui` 默认仍为 `fixtures/req_simple_uniform.json`，只读不写）；帮助文本同步 |

**使用口径**：在工况表中新增/修改工况后，需再点一次“运行求解”（或 Ribbon“运行求解”）才会重新校验、求解并刷新结果页与 3D 视图；同一 `res.json` 重跑会保留原先选中的工况（若仍存在）。

### 11.1 验证记录（2026-12-23，构建机）

- 编译：`OperatorsModel`、`AppBeamBridge`（VS2022 v143 / Qt 5.14.2）通过。
- `-uismoke out/ui_smoke_fix`：退出码 0，`ok=true`，**5/5**——原 4 步不变，新增 `two_cases_refresh`：先单工况 `LC1` 跑一次（`first_curves=1`），追加 `LC2`（`point, P=1e6 N, x=2 m`）重跑到同一 `res.json`，断言 `case_count=2`、`both_ok=true`、`table_refreshed=true`、`plot_refreshed=true`（曲线页可切到 `LC2`）、`view_curves=2`、`view_two_curves=true`（日志含“2 条挠曲线”）、`lc2_w_max=0.131646 m`（理论/求解约 0.1316 m，`x≈8.51 m`）。
- 截图 `gui_two_cases.png` 目视：结果页工况下拉为 `LC2`、摘要表 `M_max=1.800e+06 N·m @ x=2.00 m`、`w_max=1.316e-01 m @ x=8.51 m`；右侧 3D 视图同时显示红色（LC1，较浅）与蓝色（LC2，较深）两条挠曲线。
- 回归：`-modelsmoke out/model_smoke_fix` 3/3 `ok=true`；`-nogui` 输出与 `fixtures/res_simple_uniform.json` 逐字段一致（忽略 `meta.elapsed_ms`）；运行后 `fixtures/` 无改动（`git status` 干净）。
- 证据：`plugin_core/evidence/fullnative/`（`ui_smoke_report.json` 5 步、`gui_two_cases.png` 等 5 张截图）。


## 12. 多工况荷载组合（线性叠加）与集中力尖角/极值落线修复（2026-12-23）

**需求与现象**：① 软件原先只能逐工况查看 M/V/w/σ，无法做多工况叠加受力分析；② 偏置集中力（如 `P=100000 N, x=7 m`，`n_points=11` 采样点 x=0,2,…,20 不含 7）时，弯矩图在集中力处被采样折线"削角"、剪力图无突变、`M_max_x=7` 与 `w_max_x=9.18` 的极值标记浮在曲线外。

**求解端（`model_solver/`，向后兼容只增）**：
- `solve.py`：`req.combinations`（`[{id, name?, terms:[{case, factor}]}]`）校验与求解；analytic 按系数线性叠加闭式解，`beam_fem` 用多集中力网格/一致节点力组装一次求解；组合结果追加到 `results`，`case_id=组合 id`，`meta.solver="superposition-v1"`、`meta.combined=true`、`meta.base_solver`、`meta.terms`、`meta.error`（FEM）；精确极值按集中力位置分段求取（含悬臂自由端 `V_min` 右侧约定）。
- 偏置集中力/网格外极值：`results[].meta.plot_points` 输出集中力处左/右极限两条（M 尖角、V 突变）与 `w_max_x` 等极值点；`extrema.sigma_max_x` 可选字段给出 `|M|max` 位置；`x/M/V/w/sigma` 仍为原等距数组（CSV 不变），fixtures 无关键点时完全不输出、逐字段保持基线。
- `beam_fem.py`：`build_mesh_multi`/`_assemble_terms`/`_element_forces_multi`/`_eval_point_multi`/`compute_extrema_multi`/`solve_fem_terms` 多荷载叠加路径；`compute_extrema_multi` 补悬臂自由端节点集中力右侧极限（组合 `V_min` 与解析口径一致）。

**参数/界面端**：
- `ui_params/validator.py`：`combinations` 校验与规范化（表单 `expr` 表达式 `LC1*1.0 + LC2*0.5` 解析为 `terms`；`--spec` 输出 req.json 始终为规范 `terms`，`--check` 严格校验）；`integration.case_map` 追加组合显示名。
- `plugin_core/app/BeamBridgeMainWindow.{h,cpp}`：新增“荷载组合（多工况线性叠加，可选）”表格（组合编号/名称/叠加表达式）与“添加组合/删除选中组合”按钮（默认 `COMB1` 预填全部工况 ×1.0）；结果页“全部工况极值表”与曲线工况下拉自动追加 `COMB*`（显示“组合叠加”与叠加式）；导入 `req.json`/模型文件保留/解析 `combinations`；`-uismoke` 新增第 6 步 `load_combination`。
- `plugin_core/operators/BeamReqBuilder.{h,cpp}`：`BeamCombinationForm` 表单结构、`toRawJson` 输出 `combinations`、`fromModelJson` 支持 `combinations`（`terms` 或 `expr`）。
- `plugin_core/app/fastcae/FITKPostExportData.{h,cpp}` + `FITKPostExportWidget.cpp`：解析 `meta.plot_points`，`CaseData::curveData()` 合并原采样点与关键点绘制（同 x 保留左/右极限顺序）；组合工况显示“组合叠加/组合 COMB1（LC1×1 + LC2×1）”；`sigma_max_x` 来自 res 时摘要不再标“（采样点）”；CSV 导出仍用原等距数组。
- `plugin_core/operators/BeamViewAdaptor.cpp`：3D 挠曲线同样合并 `plot_points`（含 `w_max` 点）并纳入统一缩放。

**后处理（`post_export/`）**：`results.py` 解析 `meta.plot_points`（非法项跳过并警告）与 `meta.combined/terms`，`CaseData.curve_points(field)` 合并采样点+关键点；`svg_plot.py` 用合并曲线绘制（集中力尖角、V 陡跳、极值标记落线，副标题注明“绘图关键点 +N”/“荷载组合 … 叠加 …”）；`post_export.py` 摘要新增组合类型/绘图关键点说明，`sigma_max_x` 来自 res 时去掉“（采样点）”；CSV 逐字节不变。

**验证（构建机实测，2026-12-23）**：
- 三套 Python 回归：`tests` **68/68**、`ui_params` **78/78**、`post_export` **45/45**（合计 **191/191**）；既有 61+72+42 全过，新增 `TestCombinationAndPlotPoints` 7 条、`TestCombinationValidation` 6 条、`TestPlotPointsAndCombined` 3 条。fixtures 与 `-nogui` 输出逐字段一致（无 `plot_points`）。
- `-uismoke out/ui_smoke_combo`：退出码 0，`ok=true`，**6/6**（新增 `load_combination`：LC1 均布 + LC2 偏置集中力 P=100000 N x=7 m + COMB1=LC1+LC2，断言 `case_count=3`、`combo_M_max=910000 @ x=7`、`combo_w_max=0.0925178 @ x=9.65`、`lc2_plot_points=3`、`combo_plot_points=3`、`table_three_cols=true`、`widget_combo_selected=true`、`combo_files_ok=true`、`lc2_widget_selected=true`）；截图 `gui_combination.png`、`gui_lc2_point.png` 目视：M 图在 x=7 成尖角且 `M_max` 标记落在顶点，组合下拉/摘要正常。
- `-modelsmoke out/model_smoke_combo`：**3/3**；`-nogui` 与 `fixtures/res_simple_uniform.json` 逐字段一致。

**构建脚本**：`deploy_to_fastcae.bat` 同时把 `BeamReqBuilder.*`、`BeamRunController.*`、`BeamSolverDriver.*` 覆盖到 `AppBeamBridge\` 子目录（旧骨架残留副本也会被 vcxproj 编译，避免与 `OperatorsModel\` 版本不一致）。
