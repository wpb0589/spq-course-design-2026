# post_export / fastcae — FastCAE 侧后处理展示对接（王嘉程）

本目录是 `post_export` 的 FastCAE 插件侧实现，用 **FITKPlotWindow** 组件在 `AppBeamBridge` 中展示 `res.json` 的曲线与极值，并提供 CSV 导出与中文异常提示。字段与符号完全遵循 `docs/data_contract.md` v1.0，与同目录外的纯 Python 版（`post_export/post_export.py`）保持同一套校验规则与提示口径。

> 归属边界：只新增 `post_export/fastcae/`，未改动 `plugin_core/` 和 FastCAE 源码树。把本模块挂进主窗口需要组长在 `plugin_core`（`AppBeamBridge`）侧做少量接入，步骤见下文第 3 节。

## 1. 文件说明

| 文件 | 作用 |
|---|---|
| `FITKPostExportData.h/.cpp` | `ResultLoader`：用 `QFile` + `QJsonDocument` 读取 `res.json`；校验顶层 `ok`、`results`、单工况 `ok=false`、数组字段完整/数值有效/等长/`x` 递增；`extrema` 缺失时按采样点兜底；`sigma_max_x` / `V_max_x` / `V_min_x` 由采样点确定（契约未给出位置字段）。错误全部为中文，不抛异常。 |
| `FITKPostExportWidget.h/.cpp` | `FITKPostExportWidget`：一个 `QWidget`，内含工况下拉框、曲线下拉框（M/V/w/σ）、极值摘要表、中文提示条、`Plot::FITKXYPlotWindow` 图表窗口和“导出 CSV...”按钮。 |
| `post_export.pri` | qmake 片段，把上述 4 个源文件加入工程。 |

### 与 FITKPlotWindow 的对接方式（依据 `D:\fastcaeee\FITK_Component\FITKPlotWindow` 头文件与 README）

- 曲线窗口：`new Plot::FITKXYPlotWindow(parent)`（`FITKXYPlotWindow.h`）。
- 画曲线：`window->getCurveManager()->clear()` → `new Plot::FITKXYCurveDrawProp()` → `setColor()` → `setData(name, xData, yData)` → `appendGraphObj(curve)` → `window->updataCanvas()`。`setData` 的 `xData/yData` 参数是非 const 的 `QVector<double>&`，实现里已用副本传入。
- 标题/坐标轴：`window->getPlotProperty()->setTitle(...)`、`setAxisName(xName, yName)`、`setLegendVisible(true)`、`setAxisMaxMajor(0/2, 6)`（`FITKXYPlotProperty.h` 约定 `0` 为 Y 轴、`2` 为 X 轴）。
- 极值标注：契约的 `extrema` 只有 `M_max_x`、`M_min_x`、`w_max_x`，`sigma_max` 没有位置字段。实现上用 **单点曲线**作为标记：`setColor(color)` → `setLineType(0)`（无连线）→ `setSymbol(1)`（圆形）→ `setData("M_max = ... @ x = ...", {x}, {y})` → `appendGraphObj()`。标注文字同时进入图例；`Qwt` 曲线符号由符号自身画笔绘制，无连线不影响显示。
- 注意：`FITKXYCurveDrawManager::updataCanvas()` 计算坐标范围时会跳过 `NoPen` 的曲线，所以极值标记不会把坐标轴范围拉偏。
- 摘要表：`QTableWidget` 2 行 × 4 列，列为 `M_max`、`M_min`、`w_max`、`sigma_max`，行为“数值”“位置”。
- 中文提示：`AppFrame::FITKMessageError/Warning/Info`（`FITK_Kernel/FITKAppFramework/FITKMessage.h`，输出到 `FITKCompMessageWidget` 控制台）；同时写入控件内提示条 `_messageLabel`，方便界面直接看到。非 `FITKApplication` 环境（独立 Qt 测试）退回 `qCritical/qWarning`，不会因 `FITKAPP` 为空而崩溃。

## 2. 异常处理（中文提示、不崩溃）

| 场景 | 行为 |
|---|---|
| `res.json` 不存在 / 是目录 / 无权限 | `errors` 给出“结果文件不存在：…。请确认求解已完成，或检查结果文件路径是否正确。”；`loadResult` 返回 false，图表清空、提示条显示；日志经 `FITKMessageError` 输出。 |
| JSON 语法损坏 | 解析 `QJsonParseError`，换算行/列，给出“结果文件 JSON 格式损坏，无法解析：…（第 X 行第 Y 列：…）。请重新运行求解，或检查文件是否写入完整。” |
| 顶层 `ok=false` | 给出“结果文件标记求解失败（ok=false，错误码 E_xxx：…）。请根据错误提示修正输入后重新求解。” |
| 单工况 `ok=false` | 跳过该工况并给出“工况 LC2 计算失败，已跳过（错误码 E_xxx：…）。其余工况继续处理。”；其余工况仍可展示与导出。 |
| 数组长度不一致 / 缺字段 / 非数值 | 跳过该工况，给出中文原因（含各数组长度），不崩溃。 |
| CSV 写入失败 | “无法写入 CSV 文件：…。请检查输出目录是否存在写权限、文件是否被占用。” |

## 3. 接入 AppBeamBridge（需要组长配合，属 `plugin_core/` 改动）

当前 `plugin_core/app/AppBeamBridge.pro` 只链接了 `FITKAppFramework`、`FITKCore`，尚未链接 `FITKPlotWindow` 和 `Qwt`。在具备完整 FastCAE 构建环境的机器（Qt 5.14.2 + Qwt + `Tools/Win64` 已解压）上：

1. **复制源码**：把本目录的 4 个文件复制到 `FITK_Apps/AppBeamBridge/AppBeamBridge/`（或直接 include `post_export.pri`）。
2. **修改工程**（`FITK_Apps/AppBeamBridge/AppBeamBridge/AppBeamBridge.pro`）：
   - 在 `HEADERS` / `SOURCES` 中加入 `FITKPostExportData.h/.cpp`、`FITKPostExportWidget.h/.cpp`（或 `include(<仓库>/post_export/fastcae/post_export.pri)`）；
   - 在 `Release:LIBS` / `Debug:LIBS` 中补 `-lFITKPlotWindow`（该库在 FastCAE 完整工程里已包含 `qwt.pri`，会传递 Qwt 依赖；若直接编译链接报 Qwt 符号缺失，再加 Qwt 的库目录与 `-lqwt`）；
   - 确认 `AppBeamBridge` 的 `FITK_Component` 子工程列表里已包含 `FITKPlotWindow`（照 `APPRadioss` 的 `FITK_Component.pro`）。
3. **挂到主窗口**（`plugin_core/app/BeamBridgeMainWindow.*`，或迁移到 `GUI::MainWindow` 后）：主流程生成 `res.json` 成功后调用：

```cpp
#include "FITKPostExportWidget.h"

// 在 BeamBridgeMainWindow 构造时创建并放入布局（例如右侧面板或 QSplitter）
PostExport::FITKPostExportWidget *postWidget = new PostExport::FITKPostExportWidget(this);
postWidget->setMinimumWidth(560);
// 例如：layout->addWidget(postWidget); 或 tabWidget->addTab(postWidget, "后处理");

// onRunClicked() 中，BeamRunController 成功产出 res.json 后：
postWidget->loadResult(resResult.resPath);   // 内部已做中文异常提示，失败不会抛异常
```

`BeamRunController` 返回的 `BeamRunResult` 已有 `resPath` 字段可直接传入；若求解失败（退出码 2 且无有效 `res.json`）也调用 `loadResult` 即可，控件会显示对应的中文错误提示。

4. **构建验证**：在 `D:\FastCAE\build_AppBeamBridge` 下按组长 README 重新生成 sln，编译 `FITKPlotWindow` → `AppBeamBridge`；运行 `AppBeamBridge.exe`，加载 `fixtures/res_simple_uniform.json` 应看到：
   - 摘要表：`M_max=5.000e+05`、`M_min=0`、`w_max=5.425e-02`、`sigma_max=1.562e+07`；
   - 默认曲线 `M(x)`：跨中极值标记“M_max = 5.000e+05 N·m  @ x = 10.00 m”；
   - 切换曲线到 `V(x)`、`w(x)`、`σ(x)`，对应 V_max/V_min、w_max、sigma_max 标记；
   - 点击“导出 CSV...”导出文件列头为 `x,M,V,w,sigma`。

## 4. 验证状态（如实说明）

- **已验证（本机，2026-12-21；2026-12-22 按 D4 评审同步源码）**：`ResultLoader` 的校验规则与 Python 版逐条对齐（缺失、坏 JSON、顶层 `ok=false`/非布尔/缺失、单工况 `ok=false`/非布尔/缺失、`case_id` 非法或缺失、数组长度不一致、缺字段）；Python 版 29 个单元测试全过（D3 新增 2 个稳定性用例后为 31 个，D4 评审整改新增 7 个输入边界用例后为 38 个），异常演示脚本全部通过。D4 同步的 `ok` 布尔校验与 `case_id` 校验**尚未重新编译**（见下条）。
- **未编译验证**：本机当前没有 `C:\Qt`、`D:\FastCAE` 构建树（FastCAE 源码克隆在 `D:\fastcaeee`，为浅克隆且 `Tools/Win64.zip` 为 LFS 指针，Qwt/第三方库未解压），因此 `FITKPostExportData.cpp` / `FITKPostExportWidget.cpp` 只做了对照头文件的静态编写，**尚未经过 qmake/MSVC 编译与运行**。需在组长/集成机完成第 3 节步骤后编译确认；若编译报错（例如 include 路径或 `-lFITKPlotWindow` 链接项），按报错微调即可，接口与逻辑不需要改。
