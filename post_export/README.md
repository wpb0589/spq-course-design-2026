# post_export/ — 结果展示与导出（王嘉程负责）

**当前实现只读取 `res.json`**（命令行没有 `--req` 参数，`post_export.py` 与 `results.py` 均不解析 `req.json`），完成图表、极值标注、CSV 导出与运行期异常提示。由于 `res.json` 不回传 `cases[].name`，输出文件名、摘要与 SVG 标题中的工况标识统一使用 `case_id`（如 `LC1`）。字段、单位与正负号以 `docs/data_contract.md` v1.0 为准（**只读 `res.json`，不修改 `fixtures/`、`docs/`**）。**工况名称显示由调用方负责**：D3 集成时由 `AppBeamBridge` 主窗口读取 `req.json` 的 `id→name` 映射后显示（Issue #6 / R-002）；本目录命令行入口不宣称该能力。

## 1. 目录结构

```text
post_export/
├── README.md                    # 本文件：用法、输出、异常用例、对接说明
├── __init__.py
├── post_export.py               # 独立入口（只依赖标准库）：读 res.json -> 校验 -> CSV + SVG
├── results.py                   # res.json 读取/校验、极值整理、中文错误（PostExportError）
├── csv_writer.py                # CSV 导出：列固定 x,M,V,w,sigma
├── svg_plot.py                  # SVG 曲线绘制：M(x)、V(x)、w(x)、sigma(x)，极值标注
├── run_error_cases.py           # 异常用例演示脚本（中文提示、不崩溃）
├── tests/
│   ├── __init__.py
│   └── test_post_export.py      # 31 个单元测试（unittest，标准库）
├── testcases/                   # 异常用例集（见 testcases/README.md）
│   ├── README.md
│   ├── bad_json.json            # E-02 JSON 损坏（截断）
│   ├── ok_false.json            # E-03a 顶层 ok=false
│   ├── array_length_mismatch.json  # E-03b 数组长度不一致
│   ├── case_failed.json         # E-03c 单工况 ok=false（其余工况继续）
│   └── missing_field.json       # E-04 缺少字段 sigma
└── fastcae/                     # FastCAE 侧 FITKPlotWindow 对接源码（未在本机编译，见其 README）
    ├── FITKPostExportData.h/.cpp
    ├── FITKPostExportWidget.h/.cpp
    ├── post_export.pri
    └── README.md
```

## 2. 快速开始（只依赖标准库，无需装 matplotlib / Qt）

在仓库根目录执行：

```bat
:: ① 用样例结果生成 CSV + 4 张曲线图（输出到 out/post_export/）
python post_export/post_export.py --res fixtures/res_simple_uniform.json --outdir out/post_export

:: ② 运行全部单元测试（31 个，全部通过）
python -m unittest discover -s post_export/tests -t . -v

:: ③ 演示 3 类异常用例（中文提示、退出码 2、不崩溃）
python post_export/run_error_cases.py
```

命令行参数：

| 参数 | 说明 |
|---|---|
| `--res <path>` | 必填，结果文件 `res.json` 路径 |
| `--outdir <dir>` | 输出目录，默认 `out/post_export` |
| `--case <case_id>` | 只导出指定工况（默认全部） |
| `--no-plot` / `--no-csv` | 跳过 SVG 图表 / CSV 导出 |

退出码：`0` 全部成功；`2` 输入异常或存在被跳过的工况（如 E-01~E-04）；`3` 输出文件写入失败。所有异常均输出中文提示，不抛未捕获异常。

## 3. 输出文件（以 `fixtures/res_simple_uniform.json` 的 `LC1` 为例）

| 文件 | 内容 |
|---|---|
| `LC1.csv` | 列头固定 `x,M,V,w,sigma`，每行一个采样点（11 行数据）；数值用 12 位有效数字，去二进制浮点尾差。 |
| `LC1_M.svg` | 弯矩图 M(x)：跨中标注 `M_max = 5.000e+05 N·m  @ x = 10.00 m`；若 `M_min < 0`（如悬臂梁）同时标注 M_min 及位置。 |
| `LC1_V.svg` | 剪力图 V(x)：标注 `V_max`、`V_min`（如不同）及采样点位置。 |
| `LC1_w.svg` | 挠度图 w(x)：标注 `w_max = 5.425e-02 m  @ x = 10.00 m`（向下为正）。 |
| `LC1_sigma.svg` | 弯曲正应力图 σ(x)：标注 `sigma_max = 1.562e+07 Pa  @ x = 10.00 m`。 |
| `LC1_summary.txt` | 中文摘要：来源、梁型/尺寸、M_max/M_min/V_max/V_min/w_max/sigma_max 及位置、导出文件清单。 |

极值位置口径：

- `M_max_x`、`M_min_x`、`w_max_x` 直接取契约 `extrema` 的精确位置。
- 契约 `extrema` 没有 `sigma_max_x`，按采样点 `|sigma|` 最大处确定（多处取最靠左），在摘要中注明“采样点”。
- `V_max_x`、`V_min_x` 同理按采样点确定（契约的 `V_max`/`V_min` 已计入集中力两侧突变）。
- 每张 SVG 底部均有一行“关键极值”摘要，同时列出 `M_max`、`w_max`、`sigma_max` 及各自位置，满足标注要求。
- 若 `extrema` 缺失或含非法字段，自动按采样点重算并给出中文警告，不崩溃。

### 3.1 D3 主窗口对接约定（稳定接口，2026-12-22 实测）

**唯一调用方式**（主窗口用外部进程调用，不 import 内部函数）：

```bat
python post_export/post_export.py --res <res.json> --outdir <dir>
```

退出码：`0` 全部工况成功；`2` 输入异常或存在被跳过的工况（仍可能已导出其余正常工况）；`3` 写出失败。**只读 `res.json`，不读 `req.json`**；所有输出文件名与图表标题只用 `case_id`，不使用工况名称。

对每个成功工况 `<case_id>`（如 `LC1`、`LC2`），在 `<dir>` 下固定产出 6 个文件：

| 文件名 | 内容约定 |
|---|---|
| `<case_id>.csv` | UTF-8 无 BOM；表头固定 `x,M,V,w,sigma`；每行一个采样点，行数 = `n_points`，`x` 递增；数值用 12 位有效数字。 |
| `<case_id>_M.svg` | 弯矩图 `M(x)`；960×540、`viewBox="0 0 960 540"`；独立 SVG，不依赖外部字体/脚本/图片；标注 `M_max` 及位置（`M_min < 0` 时加标 `M_min`）与底部三项关键极值。 |
| `<case_id>_V.svg` | 剪力图 `V(x)`；同上尺寸约定；标注 `V_max`、`V_min` 及位置。 |
| `<case_id>_w.svg` | 挠度图 `w(x)`（向下为正）；标注 `w_max` 及位置。 |
| `<case_id>_sigma.svg` | 弯曲正应力图 `σ(x)`；标注 `sigma_max` 及位置（位置按采样点 `|sigma|` 最大处，多处取最靠左）。 |
| `<case_id>_summary.txt` | 中文摘要：来源文件、梁型/`L,b,h`、采样点数、全部极值及位置、导出文件清单。 |

约定要点：

- **后缀大小写固定**：`_M`、`_V`、`_w`（小写 w）、`_sigma`（ASCII，不用 `σ`）。主窗口可直接按 `<case_id>_M.svg` 等拼路径交给 `QSvgWidget`。
- **确定性**：SVG/CSV/摘要均不含时间戳、随机 ID 或运行环境差异（同一平台重复运行字节级一致；Windows 下换行为 CRLF、UTF-8 无 BOM）。摘要中的“来源文件”是传入 `--res` 的路径文本，路径写法不同时仅该行变化。
- **异常时不产出非法文件**：文件不存在、JSON 损坏、顶层 `ok=false`、数组长度不一致、全部工况被跳过时，退出码 `2`，不创建/不写入任何图表、CSV 或摘要（`<dir>` 若原本不存在则不会被创建）；单工况失败时只为成功工况产出上述 6 个文件，失败工况不产生任何文件。中文提示走 `stderr`（`[错误]` / `[警告]`），成功摘要走 `stdout`（`[完成]` / `[输出]`）。
- **工况名映射（R-003）**：`post_export` 不读 `req.json`，CSV/SVG/摘要与文件名一律用 `case_id`；界面显示工况名由主窗口负责，使用 `ui_params/req_cli.py --spec ... --report ...` 报告中的 `case_map`（或 `--case-map <req.json>`）做 `case_id → 显示名` 映射，仅用于界面显示，不改变导出文件名。
- **实测证据**：两个 fixture 各重复运行两遍，全部文件 SHA-256 一致；异常用例输出/截图见 `post_export/evidence/d3_r002/`（索引见该目录 `README.md`）。

### 3.2 主窗口结果区对接核验（R-003，2026-12-22）

- 按主窗口 `plugin_core/app/BeamBridgeMainWindow.cpp` 的 `caseName` / `populateResultArea` / `updateSvgPreview` / `onExportCsv` 口径，用路线 A 真实命令链核验三条输入（预设 `simple_uniform`、`cantilever_tip`、`ui_params/examples/d3_form_strings.json`）：极值表 9 键齐全、每工况 4 张 `<case_id>_{M,V,w,sigma}.svg` 可按路径命中、`--case <case_id>` 导出 `<case_id>.csv`、主窗口 `id · name` / 空名回退 `id` 与 `ui_params` 的 `display_name` 一致。
- 证据与详细对照见 `post_export/evidence/d3_r003/README.md`。本机无 Qt/FastCAE 构建树，未启动 `AppBeamBridge.exe`；GUI 目视证据以 PR #25 的 `-uismoke out/ui_smoke` 截图为准（待王鹏博确认带工况名的截图）。

## 4. 异常用例（至少 3 个，均已覆盖）

| 编号 | 场景 | 中文提示要点 | 退出码 | 是否产出文件 |
|---|---|---|---|---|
| E-01 | 结果文件缺失 | `结果文件不存在：…。请确认求解已完成，或检查结果文件路径是否正确。` | 2 | 否 |
| E-02 | JSON 损坏 | `结果文件 JSON 格式损坏，无法解析：…（第 8 行第 1 列：…）。请重新运行求解，或检查文件是否写入完整。` | 2 | 否 |
| E-03a | 顶层 `ok=false` | `结果文件标记求解失败（ok=false，错误码 E_INVALID_VALUE：…）。请根据错误提示修正输入后重新求解。` | 2 | 否 |
| E-03b | 数组长度不一致 | `工况 LC1 数组长度不一致（x=11，M=10，V=11，w=11，sigma=11），无法绘图或导出 CSV，已跳过。` | 2 | 否 |
| E-03c | 单工况 `ok=false` | `工况 LC2 计算失败，已跳过（错误码 E_INVALID_LOAD_X：…）。其余工况继续处理。` | 2 | 正常工况照常导出 |
| E-04 | 缺少字段（sigma） | `工况 LC1 缺少字段：sigma，无法绘图或导出 CSV，已跳过。` | 2 | 否 |

运行 `python post_export/run_error_cases.py` 可一次看到全部中文提示与产出文件核对结果（当前实测：全部通过）。自动化断言见 `tests/test_post_export.py`。

## 5. FastCAE 内展示（FITKPlotWindow）

`fastcae/` 下已按 `D:\fastcaeee\FITK_Component\FITKPlotWindow` 头文件写好对接代码：

- `FITKPostExportWidget` 内含 `FITKXYPlotWindow + FITKXYCurveDrawManager`：工况下拉框、曲线下拉框（M/V/w/σ）、极值摘要表（`M_max`、`M_min`、`w_max`、`sigma_max` 及位置）、“导出 CSV...”按钮；
- 极值用单点曲线符号标注（`setLineType(0)` + `setSymbol(1)`），标题/坐标轴用 `FITKXYPlotProperty`；
- 异常通过 `FITKMessageError/Warning`（`FITKCompMessageWidget` 控制台）+ 控件内提示条输出中文提示，不崩溃；
- 接入 `AppBeamBridge` 需要组长在 `plugin_core/` 侧加 4 个源文件并链接 `FITKPlotWindow`（含 Qwt），详细步骤见 `fastcae/README.md` 第 3 节。

> 验证状态如实说明：**Python 独立脚本与异常用例已在本机实测通过（31 个单元测试 + 异常演示全部通过）；`fastcae/` 的 C++ 代码本机未编译**（当前机器没有 `C:\Qt` 与 FastCAE 构建树，`Tools/Win64.zip` 为 LFS 指针缺少 Qwt 等第三方库），需在集成机按 `fastcae/README.md` 编译确认。

## 6. D1 下午任务对照（王嘉程）

| 任务卡要求 | 完成情况 |
|---|---|
| ① 用 `fixtures/res_simple_uniform.json` 写独立脚本：画 M(x)、V(x)、w(x) 并标注极值（M_max、w_max、sigma_max 及位置），导出 CSV（列 x,M,V,w,sigma） | `post_export.py`（标准库实现）已跑通，产出 `LC1.csv`、`LC1_M/V/w/sigma.svg`（额外画 σ(x) 便于核对 sigma_max）及摘要；每张图以及摘要都标注三类极值及位置。 |
| ② 接 FastCAE 的 `FITKPlotWindow`（参考头文件与组件说明） | `fastcae/FITKPostExportWidget.*` + `FITKPostExportData.*` 已完成源码对接与接入文档；受本机环境限制未编译运行，待集成机验证。 |
| ③ 3 个异常用例：结果文件缺失、JSON 损坏、ok=false 或数组长度不一致，中文提示且不崩溃 | `testcases/` 下 6 个用例文件 + `run_error_cases.py` 演示 + `tests/` 断言，全部通过。 |
| 只改 `post_export/`，提交推送并发 PR | 改动仅位于 `post_export/`，提交到 `feat/post-plot` 并推送，PR 说明见提交记录。 |

## 7. 已知限制与后续

- 独立入口不显示工况名称：`res.json` 不含 `cases[].name`，输出仅使用 `case_id`；如需显示工况名，由调用方用 `req.json` 的 `id→name` 映射（D3 主窗口，Issue #6）；`post_export.py` 暂不提供 `--req` 参数（评审问题 R-003，本次仅修正 README 表述使其与实现一致，不新增功能）。
- `fastcae/` 未在真实 FastCAE 构建环境中编译；需组长在 `AppBeamBridge.pro` 补 `FITKPlotWindow` 依赖后验证（必要时按编译报错微调 include 路径/链接项）。
- 独立脚本用 SVG 输出（不依赖 matplotlib），浏览器可直接打开；若后续需要 PNG，可在 FastCAE 侧用 `FITKXYPlotWindow::saveImage()` 导出，或另装绘图库生成。
- 配对代码评审：与 `ui_params/`（马法镇）互审；本次新增的契约外字段仅为内部推导的 `sigma_max_x`（未改契约、未改 `fixtures/`）。
