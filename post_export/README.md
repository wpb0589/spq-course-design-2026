# post_export/ — 结果展示与导出（王嘉程负责）

**当前实现只读取 `res.json`**（命令行没有 `--req` 参数，`post_export.py` 与 `results.py` 均不解析 `req.json`），完成图表、极值标注、CSV 导出与运行期异常提示。由于 `res.json` 不回传 `cases[].name`，输出文件名、摘要与 SVG 标题中的工况标识统一使用 `case_id`（如 `LC1`）。字段、单位与正负号以 `docs/data_contract.md` v1.0 为准（**只读 `res.json`，不修改 `fixtures/`、`docs/`**）。**工况名称显示由调用方负责**：D3 已由 `AppBeamBridge` 主窗口读取 `req.json` 的 `id→name` 映射后在结果区显示（`id · name`，未命名回退 `id`；Issue #6 / R-002 / R-003），本目录命令行入口不宣称该能力。D3 三样接口约定冻结版见 `docs/d3_interface_conventions.md`（约定二）。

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
│   └── test_post_export.py      # 42 个单元测试（unittest，标准库；D6 BUG-023 增 4 项）
├── testcases/                   # 异常用例集（见 testcases/README.md）
│   ├── README.md
│   ├── bad_json.json            # E-02 JSON 损坏（截断）
│   ├── ok_false.json            # E-03a 顶层 ok=false
│   ├── array_length_mismatch.json  # E-03b 数组长度不一致
│   ├── case_failed.json         # E-03c 单工况 ok=false（其余工况继续）
│   └── missing_field.json       # E-04 缺少字段 sigma
├── evidence/                    # D3/D4 验证证据（只读留存，不参与运行）
│   ├── d3_r002/                 # 稳定调用哈希报告 + 异常路径 E-01~E-04 截图/原始输出（R-002）
│   ├── d3_r003/                 # 主窗口结果区对接与 id→name 口径核验（R-003）
│   ├── d4_regression/           # D4 合入后回归复核（main aa31e1e；③）
│   ├── d5_regression/           # D5 回归证据（93/93；post_export 38/38 时点）
│   ├── d5_sim_external_model_solver/  # D5 模拟外组 CT-006~CT-010（97/97）
│   ├── d6_bug023/               # D6 BUG-023（#86）修复前后摘要/SVG 对比与回归证据
│   └── d6_delivery/             # D6 交付状态核验（115/115）与 07 视频素材（frames/、transcripts/）
└── fastcae/                     # FastCAE 侧 FITKPlotWindow 对接源码（路线 B 可选，未编译接入，见其 README）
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

:: ② 运行全部单元测试（42 个，全部通过）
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
| `LC1_M.svg` | 弯矩图 M(x)：跨中标注 `M_max = 500000 N·m  @ x = 10.00 m`；若 `M_min < 0`（如悬臂梁）同时标注 M_min 及位置。 |
| `LC1_V.svg` | 剪力图 V(x)：标注 `V_max`、`V_min`（如不同）及位置；位置优先取 `res.extrema` 的可选 `V_max_x`/`V_min_x`，否则按采样点；突变另一侧约定值注明“README DC-03”（见 §3.4 / BUG-023）。 |
| `LC1_w.svg` | 挠度图 w(x)：标注 `w_max = 5.425e-02 m  @ x = 10.00 m`（向下为正）。 |
| `LC1_sigma.svg` | 弯曲正应力图 σ(x)：标注 `sigma_max = 1.5625E7 Pa  @ x = 10.00 m`。 |
| `LC1_summary.txt` | 中文摘要：来源、梁型/尺寸、M_max/M_min/V_max/V_min/w_max/sigma_max 及位置、导出文件清单。 |

极值位置口径：

- `M_max_x`、`M_min_x`、`w_max_x` 直接取契约 `extrema` 的精确位置。
- 契约 `extrema` 没有 `sigma_max_x`，按采样点 `|sigma|` 最大处确定（多处取最靠左），在摘要中注明“采样点”。
- `V_max_x`、`V_min_x`：优先取 `res.extrema` 的可选扩展字段 `V_max_x` / `V_min_x`（model_solver D6 / BUG-023 起对“采样序列无法体现的 V 极值”给出，如悬臂自由端集中力 `V_min_x = L`）；未给出时按采样点确定并在摘要注明“（采样点）”。
- **突变另一侧约定值（D6 BUG-023）**：当 `extrema.V_max/V_min` 只存在于集中力/支反力突变另一侧、采样序列（按左极限）无法体现（如悬臂自由端集中力 `V_min = 0`、`V` 序列恒为 `+P`）时，摘要/SVG 标注注明“突变另一侧约定值，README DC-03”，标点位置取 `extrema.V_min_x`（旧 `res.json` 无位置字段时写“位置未提供”，**不再错标到采样点 `x[argmin(V)]`**）；V 图纵轴范围纳入该约定值，使标点落在真实数值处。CSV 仍只由 `x/M/V/w/sigma` 数组决定，不受影响。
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
| `<case_id>_V.svg` | 剪力图 `V(x)`；同上尺寸约定；标注 `V_max`、`V_min` 及位置（`res.extrema` 有可选 `V_max_x`/`V_min_x` 时用其；突变另一侧约定值加注“README DC-03”，旧 res 无位置时不画错位标点，见 §3.4）。 |
| `<case_id>_w.svg` | 挠度图 `w(x)`（向下为正）；标注 `w_max` 及位置。 |
| `<case_id>_sigma.svg` | 弯曲正应力图 `σ(x)`；标注 `sigma_max` 及位置（位置按采样点 `|sigma|` 最大处，多处取最靠左）。 |
| `<case_id>_summary.txt` | 中文摘要：来源文件、梁型/`L,b,h`、采样点数、全部极值及位置、导出文件清单。 |

约定要点：

- **后缀大小写固定**：`_M`、`_V`、`_w`（小写 w）、`_sigma`（ASCII，不用 `σ`）。主窗口可直接按 `<case_id>_M.svg` 等拼路径交给 `QSvgWidget`。
- **确定性**：SVG/CSV/摘要均不含时间戳、随机 ID 或运行环境差异（同一平台重复运行字节级一致；Windows 下换行为 CRLF、UTF-8 无 BOM）。摘要中的“来源文件”是传入 `--res` 的路径文本，路径写法不同时仅该行变化。
- **异常时不产出非法文件**：文件不存在、JSON 损坏、顶层 `ok=false` 且为全局错误（`results` 为空、带顶层 `error` 或无任何成功工况）、数组长度不一致、全部工况被跳过时，退出码 `2`，不创建/不写入任何图表、CSV 或摘要（`<dir>` 若原本不存在则不会被创建）；单工况失败（含 `solve.py` 顶层 `ok=false` 但 `results` 仍含成功工况的部分失败）时只为成功工况产出上述 6 个文件，失败工况不产生任何文件。中文提示走 `stderr`（`[错误]` / `[警告]`），成功摘要走 `stdout`（`[完成]` / `[输出]`）。
- **工况名映射（R-003）**：`post_export` 不读 `req.json`，CSV/SVG/摘要与文件名一律用 `case_id`；界面显示工况名由主窗口负责，使用 `ui_params/req_cli.py --spec ... --report ...` 报告中的 `case_map`（或 `--case-map <req.json>`）做 `case_id → 显示名` 映射，仅用于界面显示，不改变导出文件名。
- **实测证据**：两个 fixture 各重复运行两遍，全部文件 SHA-256 一致；异常用例输出/截图见 `post_export/evidence/d3_r002/`（索引见该目录 `README.md`）。

### 3.2 主窗口结果区对接核验（R-003，2026-12-22）

- 按主窗口 `plugin_core/app/BeamBridgeMainWindow.cpp` 的 `caseName` / `populateResultArea` / `updateSvgPreview` / `onExportCsv` 口径，用路线 A 真实命令链核验三条输入（预设 `simple_uniform`、`cantilever_tip`、`ui_params/examples/d3_form_strings.json`）：极值表 9 键齐全、每工况 4 张 `<case_id>_{M,V,w,sigma}.svg` 可按路径命中、`--case <case_id>` 导出 `<case_id>.csv`、主窗口 `id · name` / 空名回退 `id` 与 `ui_params` 的 `display_name` 一致。
- 证据与详细对照见 `post_export/evidence/d3_r003/README.md`。本机无 Qt/FastCAE 构建树，未启动 `AppBeamBridge.exe`；GUI 目视证据以 PR #25 的 `-uismoke out/ui_smoke` 截图为准（王鹏博已于 2026-12-22 在 Issue #6 确认 `ok=true` 及截图显示 `LC1 · 全跨均布`/`LC3 · 自由端集中力`）。

### 3.3 D4 代码评审②整改（输入边界加固，2026-12-22）

按马法镇 D4 交叉评审意见（PR #14 / PR #36）修正，Python 版与 `fastcae/FITKPostExportData.cpp` 同步：

- **顶层 `ok` 必须为布尔值**：`"false"`、`0`、`null` 等非布尔值报 `E_INVALID_VALUE`（中文错误、退出码 `2`），不创建输出目录、不产出任何文件；缺少 `ok` 仍报 `E_MISSING_FIELD`。`ok: false` 分两类：全局错误（`results` 为空、带顶层 `error` 或无任何成功工况）报 `E_TOP_LEVEL_NOT_OK`、不产出文件；**部分失败**（`results` 非空且至少一条 `ok=true`、无顶层 `error`，即 `solve.py` 单工况失败时的输出）给中文警告并按单工况失败跳过失败项、继续导出成功工况（退出码 `2`）。
- **单工况 `ok` 必须为布尔值**：缺失或非布尔值按单工况跳过（中文警告、退出码 `2`、不产出该工况文件），不再当作成功；`ok: false` 仍按原逻辑跳过。
- **`case_id` 按契约校验**：须为 1~16 位字母/数字/下划线/短横线（`[A-Za-z0-9_-]{1,16}`）；非法值（如 `../escaped`、`a/b`、含引号/冒号/空白/换行、超长、缺失）按单工况跳过并给中文警告（退出码 `2`），不进入文件名、不创建输出目录，杜绝路径穿越写出 outdir 之外。
- **写出失败保留错误码**：stderr 统一为 `[错误] 消息（E_WRITE_FAILED）`，与输入错误格式一致。
- **SVG `aria-label` 转义双引号**：`escape(..., {'"': '&quot;'})`，含引号/尖括号的 `case_id` 经 `render_curve_svg` 仍生成合法 XML。
- 同步清理可读性小项（`post_export.py` 条件简化、`svg_plot.py` 空 `if` 删除）。
- **D4 整改合入后回归复核（2026-12-22，`main` @ `aa31e1e`）**：主窗口同链路结果展示（极值 9 键 / 4 张 SVG / 显示名）、`--case` 导出 CSV、3 类异常用例（+3 项补充）与 D4 边界用例全部通过；报告、原始命令输出与汇总图见 `post_export/evidence/d4_regression/`。

> 说明：`fastcae/FITKPostExportData.cpp` 已同步 `ok` 布尔校验与 `case_id` 校验，但本机无 Qt/FastCAE 构建树，未编译验证；回归用例见 `tests/test_post_export.py`（新增 7 条，覆盖 3 类顶层 `ok` 类型、单工况 `ok` 缺失/非布尔、10 类非法 `case_id`、路径穿越、SVG 引号与写失败错误码）。

### 3.4 D6 BUG-023 整改（V 极值位置与取值口径一致，#86）

**背景**：悬臂自由端集中力（`cantilever_tip` / `V-003`）`res.json` 中 `V` 序列 11 点恒 `+50000`（集中力作用点取左极限），而 `extrema.V_min = 0.0` 取突变另一侧（自由端外侧 `x=L`，约定口径见 `model_solver/README.md` DC-03）。原 `post_export` 因契约无 `V_min_x`，按采样点 `x[argmin(V)]` 定位，把 `0` 错标到 `x = 0.00 m（采样点）`，与 `V[0]=50000` 自相矛盾（`LC3_summary.txt` / `LC3_V.svg`；马法镇 CT-002 发现，组长登记 BUG-023、黄训涛主责、王嘉程协同）。

**整改（仅 `post_export/` 展示侧；CSV 与曲线数据不变）**：

- `model_solver`（协同，PR #90）在 `res.extrema` **只增**可选字段 `V_max_x` / `V_min_x`（仅当采样序列无法体现该 V 极值时输出；`cantilever_tip` → `V_max_x=0.0`、`V_min_x=20.0`，取值 `V_min=0` 不变；其余工况与 fixtures 输出不变）。`post_export/results.py` 读取并记录这两个字段是否来自 `res.extrema`（`extrema_from_res`），未给出时保持原有采样点兜底。
- **摘要**（`<id>_summary.txt`）：V 极值位置来自 `res.extrema` 时不加“（采样点）”；突变另一侧值标注 `@ x = {位置} m（突变另一侧约定值，README DC-03）`；旧 `res.json` 既无位置又非采样值时写 `@ 位置未提供（突变另一侧约定值，README DC-03）`，**不再输出 `x = 0.00 m（采样点）`**。
- **SVG**（`<id>_V.svg`）：标注改用 `extrema` 给出的位置（`cantilever_tip` → `V_min = 0 N  @ x = 20.00 m（突变另一侧约定值，README DC-03）`）；V 图纵轴范围纳入该约定值（`cantilever_tip` 纵轴 `0 ~ 50000`，标点落在真实数值处而非被钳制到图框边缘）；旧 `res.json` 无位置时不画极值点/引线（避免错位），在绘图区左下角给出说明框。
- **不影响**：CSV（与是否带 V 扩展字段逐字节一致）、`M/w/sigma` 图、既有 fixtures 的 12 个输出文件（与改动前逐字节一致，已核对）；`--case`、异常用例、退出码与提示不变。
- **回归**：`post_export/tests` **42/42**（新增 `TestBug023VExtremaAnnotation` 4 项：带位置标注/旧 res 不误标/采样序列内位置去“采样点”后缀/CSV 前后一致与缺 extrema 兜底）；`run_error_cases.py` 6/6；`evidence/d5_regression/run_d5_regression.py` 93/93（post_export 套件 42/42）；`evidence/d5_sim_external_model_solver/run_ct.py` **97/97**；修复前后对比与原始输出见 `evidence/d6_bug023/`。

## 4. 异常用例（至少 3 个，均已覆盖）

| 编号 | 场景 | 中文提示要点 | 退出码 | 是否产出文件 |
|---|---|---|---|---|
| E-01 | 结果文件缺失 | `结果文件不存在：…。请确认求解已完成，或检查结果文件路径是否正确。` | 2 | 否 |
| E-02 | JSON 损坏 | `结果文件 JSON 格式损坏，无法解析：…（第 8 行第 1 列：…）。请重新运行求解，或检查文件是否写入完整。` | 2 | 否 |
| E-03a | 顶层 `ok=false`（全局错误，`results=[]`） | `结果文件标记求解失败（ok=false，错误码 E_INVALID_VALUE：…）。请根据错误提示修正输入后重新求解。` | 2 | 否 |
| E-03b | 数组长度不一致 | `工况 LC1 数组长度不一致（x=11，M=10，V=11，w=11，sigma=11），无法绘图或导出 CSV，已跳过。` | 2 | 否 |
| E-03c | 单工况 `ok=false` | `工况 LC2 计算失败，已跳过（错误码 E_INVALID_LOAD_X：…）。其余工况继续处理。` | 2 | 正常工况照常导出 |
| E-04 | 缺少字段（sigma） | `工况 LC1 缺少字段：sigma，无法绘图或导出 CSV，已跳过。` | 2 | 否 |

运行 `python post_export/run_error_cases.py` 可一次看到全部中文提示与产出文件核对结果（当前实测：全部通过）。自动化断言见 `tests/test_post_export.py`。

> D4 评审补充的单工况边界（单工况 `ok` 缺失/非布尔、`case_id` 非法/路径穿越、顶层 `ok` 非布尔）同样按“中文提示 + 不产出非法文件 + 退出码 2”处理，详见 §3.3 与对应单元测试。

## 5. FastCAE 主窗口内展示现状（R-001 路线 A；`fastcae/` 为路线 B 可选）

**D3 实际集成路线（路线 A，已合入 `main`）**：`AppBeamBridge` 主窗口使用 Qt 原生控件（`QTabWidget` / `QTableWidget` / `QComboBox` / `QSvgWidget`）实现“参数/工况表单 + 结果展示”两页闭环：

- 结果页调用 `python post_export/post_export.py --res <res.json> --outdir <dir>` 生成本目录约定二的全部文件；
- 极值表由主窗口读取 `res.json` 的 `results[].extrema` 填充；“工况名称”行/工况下拉用 `req.json` 的 `id→name` 映射（未命名回退 `id`）；
- `QSvgWidget` 按 `<case_id>_M.svg` / `_V.svg` / `_w.svg` / `_sigma.svg` 预览曲线；
- “导出当前工况 CSV…”调用同一脚本加 `--case <case_id>` 生成 `<case_id>.csv`；
- 另有 `-uismoke <dir>` 界面自动化冒烟与 `-nogui` 回归入口，详见 `plugin_core/README.md` 与 `docs/d3_interface_conventions.md`。

**`fastcae/`（FITKPlotWindow 对接源码）定位为路线 B（后续可选）**：`Tools/Win64.zip` 经 LFS 恢复后 `FITKPlotWindow` 可单独编译，但 `GUIFrame`/`GUIWidget` 受已删除的 Radioss 组件引用阻断不可编译，D3 未把 `fastcae/` 接入 `AppBeamBridge`（代码保留，未做编译验证）。若后续切换到 `FITKPlotWindow`，接入步骤见 `fastcae/README.md` 第 3 节（在 `AppBeamBridge.pro` 引入 `post_export.pri`、链接 `FITKPlotWindow`/Qwt，并用 `FITKPostExportWidget::loadResult()` 替换 `QSvgWidget`）。

> 验证状态如实说明：**Python 独立脚本、稳定调用、异常用例与主窗口数据口径核验均已实测（42 个单元测试 + 异常演示全部通过，证据见 `evidence/d3_r002/`、`evidence/d3_r003/`、`evidence/d6_delivery/`）；`fastcae/` 的 C++ 代码未编译、未接入主窗口**（当前本机没有 `C:\Qt` 与 FastCAE 构建树），属路线 B 储备。

## 6. D1 下午任务对照（王嘉程）

| 任务卡要求 | 完成情况 |
|---|---|
| ① 用 `fixtures/res_simple_uniform.json` 写独立脚本：画 M(x)、V(x)、w(x) 并标注极值（M_max、w_max、sigma_max 及位置），导出 CSV（列 x,M,V,w,sigma） | `post_export.py`（标准库实现）已跑通，产出 `LC1.csv`、`LC1_M/V/w/sigma.svg`（额外画 σ(x) 便于核对 sigma_max）及摘要；每张图以及摘要都标注三类极值及位置。 |
| ② 接 FastCAE 的 `FITKPlotWindow`（参考头文件与组件说明） | `fastcae/FITKPostExportWidget.*` + `FITKPostExportData.*` 已完成源码对接与接入文档；D3 按 R-001 改走路线 A（主窗口 `QSvgWidget` + `post_export.py` 输出），`fastcae/` 作为路线 B 可选保留，未编译接入主窗口。 |
| ③ 3 个异常用例：结果文件缺失、JSON 损坏、ok=false 或数组长度不一致，中文提示且不崩溃 | `testcases/` 下 6 个用例文件 + `run_error_cases.py` 演示 + `tests/` 断言，全部通过。 |
| 只改 `post_export/`，提交推送并发 PR | 改动仅位于 `post_export/`，提交到 `feat/post-plot` 并推送，PR 说明见提交记录。 |

## 7. 已知限制与后续

- 独立入口不显示工况名称：`res.json` 不含 `cases[].name`，输出仅使用 `case_id`；工况名由调用方用 `req.json` 的 `id→name` 映射显示（D3 主窗口已落地，未命名回退 `id`）；`post_export.py` 不提供 `--req` 参数（R-003 口径，不新增功能）。
- `fastcae/` 保留为路线 B（`FITKPlotWindow`）可选对接源码，未编译、未接入主窗口；D3 主线走路线 A（原生 Qt + `QSvgWidget` + 本脚本输出）。
- 独立脚本用 SVG 输出（不依赖 matplotlib），浏览器可直接打开；主窗口 `QSvgWidget` 直接加载 `<case_id>_{M,V,w,sigma}.svg`；若后续需要 PNG，可在路线 B 用 `FITKXYPlotWindow::saveImage()` 导出，或另装绘图库生成。
- 配对代码评审：与 `ui_params/`（马法镇）互审；本次新增的契约外字段仅为内部推导的 `sigma_max_x`（未改契约、未改 `fixtures/`）；D4 评审②意见已按 PR #14 / PR #36 整改（见 §3.3），2026-12-22 已复验关闭。
- 主窗口实机验证边界：本机（王嘉程）无 Qt/FastCAE 构建环境，主窗口 GUI 目视以 PR #25 的 `-uismoke` 证据为准（王鹏博已于 Issue #6 确认 `ok=true` 与 `LC1 · 全跨均布`/`LC3 · 自由端集中力` 显示）；后处理侧的数据/调用口径核验见 `evidence/d3_r003/`。


## 8. D6 交付状态核验（2026-12-22，`main @ 5376f01` / `v2.0` @ `8311882`）

脚本 `evidence/d6_delivery/run_d6_delivery.py`（可复跑，产出 `out/d6_delivery/` 并重建 `verify_results.json`、`transcripts/`；`os.makedirs(TR, exist_ok=True)`，连续两次运行一致）→ **115/115 通过**：

| 项 | 通过数 / 结果 |
|---|---|
| 自动化套件 | `post_export` **42/42**、`tests` **61/61**、`ui_params` **72/72**（合计 **175/175**）；`run_error_cases.py` **6/6**；BUG-023 复验 `run_d6_bug023.py` **9/9** |
| 主窗口同链路（结果展示 + CSV 导出） | 6 条链路（5 预设 + `d3_form_strings.json`）、10 个工况全部通过：每工况 6 文件、CSV 逐格核对、4 张 SVG 合法（960×540/无脚本外链）、summary 6 项极值、`extrema` 9 键、`id→name` 显示名（空名回退 `id`）、`--case` 单工况 6 文件且 CSV 与全量逐字节一致 |
| 异常用例 | E-01 / E-02 / E-03a / E-03b / E-03c / E-04 **6/6** + D4 边界 2 项（顶层 `ok` 非布尔、`case_id` 路径穿越）：退出码 2、中文提示、无 Traceback、不产出非法文件 |
| 非法输入拦截 | **3/3**（非法表单 `L=-5,nu=0.6`；集中力 `x=25`；`continuous` → `E_UNSUPPORTED_TYPE`） |
| 构建机 GUI 终验（只读引用） | `-uismoke` **4/4** + 4 张截图（`plugin_core/evidence/d6/uismoke/`，D6/v2.0；`post_fail`/`invalid_input` `hint_shown=true`） |
| 缺陷台账（只读引用） | 累计 BUG-001~BUG-024 共 24 条，**24/24 已关闭**（D6 新增 BUG-024 #94 已由 PR #98 整改并关闭） |

- 07 汇报视频素材：`docs/07_汇报视频素材.md` + `evidence/d6_delivery/video/`（14 张分镜帧、CLI 演示脚本 `run_cli_demo.py`、分镜渲染脚本 `render_frames.py`、`transcripts/`）。
- 05 操作说明：`docs/05_操作说明.md` v0.7（D7 终稿/交付终校：与根 README 的 10 条常用命令逐字一致，D7 终验 44/44；环境与安装 / 快速开始 / 主窗口操作 / 命令行用法 / 异常提示 / 已知限制）。


## 9. meta.plot_points 绘图关键点与荷载组合结果展示（2026-12-23）

- `results.py`：`CaseData` 新增 `plot_points`（解析 `results[].meta.plot_points`，缺字段/非法项忽略并给出中文警告，不影响旧结果读取）、`is_combined` / `combined_terms_text`（`meta.combined/terms`）与 `curve_points(field)`：原等距采样点 + 关键点合并（剔除与关键点同 x 的采样点；同 x 保留左/右极限顺序并按 x 稳定排序）。`sigma_max_x` 优先采用 `extrema.sigma_max_x`（`solve.py` 在带关键点时附加，等于 `|M|max` 位置）。
- `svg_plot.py`：曲线/面积/采样点/纵轴范围改用 `curve_points(field)`，偏置集中力处弯矩图呈真实尖角、剪力图呈突变陡线，`w_max`/`M_max` 标记落在折线上；副标题在 `plot_points` 非空时追加“绘图关键点 +N”，组合结果显示“荷载组合 COMB1 · 叠加 LC1×1 + LC2×0.5”。无 `plot_points` 时输出与旧版逐字节一致。
- `post_export.py`：摘要新增“类型：荷载组合（线性叠加 …）”“绘图关键点：N 个 …”两行（仅组合/带关键点时出现）；`sigma_max_x` 来自 `extrema` 时去掉“（采样点）”后缀。CSV 仍只输出原 `x/M/V/w/sigma` 等距采样（逐字节不变）。
- 回归：`post_export/tests` **45/45**（新增 `TestPlotPointsAndCombined` 3 条：曲线合并/CSV 不变/非法点警告/组合摘要与 SVG 标注/`sigma_max_x` 位置）。

## 10 数值格式（工程记数，2026-12-24 v0.12）

摘要/标注/坐标轴刻度统一用工程记数：`0.01 ≤ |v| < 1e6` 定点小数（去尾随 0，如 `500000`、`0.054253`），`|v| < 1e-6` 视为计算尘埃按 `0`，其余用大写 `E` 科学计数法（不带 `+` 号、不补零指数，如 `1.5625E7`、`9.1E6`、`8.06E-7`）。不再出现 `5.000e+05`、`-1.667e-09` 这类 Qt/Python 默认 `e+0` 格式；公开接口 `fmt_sci` 保留为 `fmt_engineering` 的旧名别名（`post_export/svg_plot.py`），`res.json`/CSV 数值不变。


## 11 部分失败结果兼容（RV04 交叉测试反馈，2026-12-25）

- **背景**：多工况中单个工况失败时，`solve.py` 输出 `res.json` 顶层 `ok=false`（无顶层 `error`）、`results` 中该工况 `ok=false`、其余工况成功；此前 `load_result_file` 见顶层 `ok=false` 直接报 `E_TOP_LEVEL_NOT_OK` 整批拒绝，成功工况也无法导出，与“其余工况继续 / 单工况失败只导成功工况”的约定不一致（第 4 组交叉测试反馈，一般问题）。
- **修复**：`post_export/results.py::load_result_file` 区分全局错误与部分失败——部分失败（`results` 非空且至少一条 `ok=true`、无顶层 `error`）追加中文警告“结果文件顶层 ok=false（存在失败工况），但包含 N 个成功工况；按单工况失败处理，仅导出成功工况，其余工况继续处理。”后继续解析，失败项仍由 `_parse_case` 逐条跳过（退出码 2）；全局错误仍报 `E_TOP_LEVEL_NOT_OK`、不产出文件。原生 `FITKPostExportData.cpp::ResultLoader::loadResult`（`plugin_core/app/fastcae/` 与 `post_export/fastcae/` 同步）同口径。`solve.py` 输出语义与契约字段不变。
- **回归**：`post_export/tests` **49/49**（新增部分失败加载、全局错误仍拒绝、部分失败仅导出成功工况 3 条）；`tests` **69/69**（新增 `test_partial_failure_post_export_exports_good_case` 端到端：`solve.py` 退出码 2 → `post_export.py` 退出码 2、仅 `LC1` 6 个文件、stderr 含顶层部分失败与 `LC2 E_INVALID_LOAD_X` 警告）。
