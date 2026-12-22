# D3 收尾核验证据：R-002 主窗口链路算例 + R-003 `id→name` 显示口径

- 负责人：马法镇
- 日期：2026-12-22
- 分支：`test/d3-r002-r003-evidence`（基于 `main @ b90a980`，含 PR #24 集成接口、PR #25 主窗口路线 A、PR #36 后处理侧 R-003 核验、PR #37 `--spec` 冻结）
- 关联：Issue #6、设计评审① R-002 / R-003（`docs/02_软件评审报告.md`）

> **环境限制（如实说明）**：本机没有 Qt 5.14.2 / FastCAE 构建树，也没有 `D:\FastCAE\build_AppBeamBridge\output\bin\AppBeamBridge.exe`，**无法启动主窗口 GUI**。本目录证据为“与主窗口 `runFlow` 完全相同的路线 A 命令链”的真实执行结果 + 按 `BeamBridgeMainWindow.cpp` 源码口径复刻的显示核对，**不是主窗口 GUI 截图**；主窗口 GUI 目视仍以王鹏博 `-uismoke` / 实机截图为准（见第 3 节唯一剩余项）。

## 1. 执行链路（与主窗口一致）

主窗口 `BeamBridgeMainWindow::runFlow` 的实际调用：

1. 表单收集 → `BeamReqBuilder::toRawJson`：序列化为 raw form JSON（数值以字符串提交、省略空 `nu`/`name`、无 `schema_version`/`project`/`meta`）→ 写 `out/ui_form.json`；
2. `python ui_params/req_cli.py --spec out/ui_form.json --out out/req.json`（主窗口不带 `--report`；本证据附加 `--report` 以留结构化报告，不改变退出码 / stderr / `req.json` 行为；文件读取异常由 `--spec` 冻结口径覆盖）；
3. `python model_solver/solve.py --in out/req.json --out out/res.json`（`BeamRunController`）；
4. `python post_export/post_export.py --res out/res.json --outdir out/post_export`（`runPostExport`）；
5. 结果区展示：`res.json.results[].extrema` 9 键填表，工况名由 `req.json.cases[].id→name` 映射（本证据用 `req_cli.py --case-map` 对照）。

主窗口默认求解设置：`method=analytic`、`n_points=101`（`BeamBridgeMainWindow` 初始化 `_nPointsEdit="101"`）。`ui_params` 预设/fixtures 使用 `n_points=11`，本证据对每个正常算例另跑 `n_points=11` 做 fixtures 逐字段对账与采样不变性核对（见 `r002_normal_matrix.png`）。

## 2. R-002 证据清单与结果

### 2.1 面板（PNG，由 `render_panels.py` 用实跑数据渲染）

| 文件 | 内容 |
|---|---|
| `panels/r002_normal_1_simply_uniform.png` | **正常①** 简支梁 + 全跨均布 q（LC1 · 全跨均布，V-001）：输入、4 步退出码、9 项极值 res vs 理论、4 张真实 SVG 曲线、后处理产物、R-003 显示名 |
| `panels/r002_normal_2_cantilever_tip.png` | **正常②** 悬臂梁 + 自由端集中力 P（LC3 · 自由端集中力，V-003）：同上 |
| `panels/r002_normal_matrix.png` | 四组合矩阵（简支/悬臂 × uniform/point）：极值、理论误差、fixtures 对账、n=101/11 采样不变性 |
| `panels/r002_abnormal_2cases.png` | **异常①** 负数 `q=-5000`（`E_INVALID_VALUE`）与 **异常②** `x=25 > L=20`（`E_INVALID_LOAD_X`）：真实 stderr、退出码 2、不生成/不覆盖 `req.json`、`--report` 结构化问题、主窗口预期日志/状态栏 |
| `panels/r003_mapping_check.png` | R-003 映射核对表（4 正常算例 + 空白/缺省/带空格 name 边界 + 手工 req 观察项）+ 结论与剩余项 |

### 2.2 正常算例结果（`n_points=101`，主窗口默认）

| 组合 | 工况 | 链路退出码（spec/solve/post/case-map） | 极值（`res.json`） | 理论值（闭式解） | 9 项最大相对误差 | 后处理产物 |
|---|---|---|---|---|---|---|
| 简支 + 全跨均布 q=10000 N/m | LC1 · 全跨均布 | 0/0/0/0 | `M_max=500000 N·m @10m`、`V_max=100000 N`、`V_min=-100000 N`、`w_max=0.054253472222 m`、`sigma_max=15625000 Pa` | `M_max=qL²/8`、`V=±qL/2`、`w_max=5qL⁴/(384EI)`、`σ=M/W`，`I=0.0128 m⁴`，`W=0.032 m³`，`EI=3.84e8 N·m²` | 4.096e-12 | `LC1.csv`（101 行，表头 `x,M,V,w,sigma`）+ `LC1_{M,V,w,sigma}.svg`（合法 XML、960×540、无脚本/外链）+ `LC1_summary.txt` |
| 简支 + 跨中集中力 P=100 kN @ x=10 m | LC2 · 跨中集中力 | 0/0/0/0 | `M_max=500000 N·m @10m`、`V_max=50000 N`、`V_min=-50000 N`、`w_max=0.043402777778 m`、`sigma_max=15625000 Pa` | `M_max=PL/4`、`V=±P/2`、`w_max=PL³/(48EI)` | 5.120e-12 | `LC2.csv` + 4 SVG + `LC2_summary.txt` |
| 悬臂 + 自由端集中力 P=50 kN @ x=20 m | LC3 · 自由端集中力 | 0/0/0/0 | `M_max=0 @20m`、`M_min=-1000000 N·m @0m`、`V_max=50000 N`、`V_min=0`、`w_max=0.347222222222 m @20m`、`sigma_max=31250000 Pa` | `M_min=-PL`、`w_max=PL³/(3EI)`、`σ=|M_min|/W` | 6.396e-13 | `LC3.csv` + 4 SVG + `LC3_summary.txt` |
| 悬臂 + 全跨均布 q=10000 N/m | LC4 · 悬臂全跨均布 | 0/0/0/0 | `M_max=0 @20m`、`M_min=-2000000 N·m @0m`、`V_max=200000 N`、`V_min=0`、`w_max=0.520833333333 m @20m`、`sigma_max=62500000 Pa` | `M_min=-qL²/2`、`V_max=qL`、`w_max=qL⁴/(8EI)`、`σ=|M_min|/W` | 6.397e-13 | `LC4.csv` + 4 SVG + `LC4_summary.txt` |

- 4 个正常算例 `req.json` 均规范化为 `schema_version="1.0"`、`n_points` 为 `int`、数值为数字；`res.json` 均 `ok=true`、`meta.solver=analytic-stub-v0`、9 项极值键齐全；主窗口结果区应显示 `成功（analytic-stub-v0）`。
- **fixtures 对账（同一链路 `n_points=11` 对齐 fixture 采样点）**：`fixtures/res_simple_uniform.json`（N1）与 `fixtures/res_simple_midpoint.json`（N2）均 **逐字段一致（仅忽略 `meta.elapsed_ms`，diffs=0）**；`req.json` 的 `bridge/cases/solver` 与 `fixtures/req_simple_*.json` 字段一致（diffs=0）。`n_points=101` 时 9 项极值与 fixture 一致（数组长度为 101 vs fixture 11 点）。
- **采样不变性**：4/4 组合 9 项极值在 `n_points=101` 与 `11` 下完全一致。

### 2.3 异常算例结果（主窗口第 1 步即拦截）

| 异常 | 输入 | 退出码 | stderr（= 主窗口日志区问题清单） | `--report` | 文件行为 |
|---|---|---|---|---|---|
| 负数 | 简支梁，LC1 均布 `q=-5000` N/m（`n_points=101`） | 2 | `[校验失败] … 校验未通过（共 1 项问题）：`<br>`1. [E_INVALID_VALUE] cases[0].q：均布荷载 q 必须大于 0（N/m），当前为 -5000` | `ok=false, exit_code=2, req_path=null, cases=[], case_map={}`；`issues[0].field=cases[0].q, code=E_INVALID_VALUE` | 未生成 `req.json`；先写入的哨兵 `req.json` 重跑后 **sha256 不变**（未覆盖）；不进入 `solve.py` / `post_export.py` |
| `x>L` | 简支梁，LC2 集中力 `P=50000` N @ `x=25` m（L=20 m） | 2 | `[校验失败] … 校验未通过（共 1 项问题）：`<br>`1. [E_INVALID_LOAD_X] cases[0].x：集中力位置 x=25 超出梁长范围 [0, 20]（m）` | `issues[0].field=cases[0].x, code=E_INVALID_LOAD_X` | 同上 |

主窗口 `runFlow` 在 `br.ok == false` 时记录 `br.stderrText`、状态栏显示 `输入校验失败（退出码 2），未生成 req.json` 并返回 `false`，不会调用求解/后处理，也不切换结果页。

> 说明：主窗口实际调用 `--spec` 时不带 `--report`；本证据附加 `--report` 仅用于提供结构化 `issues`（`--spec` 冻结口径已覆盖，不影响退出码 / stderr / `req.json` 行为）。异常算例未覆盖 `continuous`（既有 `E_UNSUPPORTED_TYPE` 由既有测试覆盖）。

## 3. R-003 确认（主窗口用 `req.json` 的 `id→name` 映射显示工况名）

源码口径（`plugin_core/app/BeamBridgeMainWindow.cpp`，`main @ b90a980`）：

- `caseName(id)`（L648）：在 `_lastReq.cases[]` 中按 `id` 找 `name`（`_lastReq` 来自 `BeamRunController` 读回的 `req.json`）；
- `populateResultArea`（L667）：表头/工况下拉显示 `id · name`，空名回退 `id`；“工况名称”行显示 `name`，空名回退 `id`；
- `updateSvgPreview` / `onExportCsv`：`post_export` 输出路径与 CSV 只用 `case_id`（`<case_id>.csv`、`<case_id>_{M,V,w,sigma}.svg`、`<case_id>_summary.txt`）。

本目录核对（`r003_mapping_check.png`、`transcripts/R003_mapping_check.txt`、`verify_results.json.r003_mapping`）：

| 场景 | `req.json` 规范化 name | 主窗口表头/下拉 | 主窗口名称行 | `--case-map` display_name | 一致 |
|---|---|---|---|---|---|
| N1 LC1 | `全跨均布` | `LC1 · 全跨均布` | `全跨均布` | `全跨均布` | ✓ |
| N2 LC2 | `跨中集中力` | `LC2 · 跨中集中力` | `跨中集中力` | `跨中集中力` | ✓ |
| N3 LC3 | `自由端集中力` | `LC3 · 自由端集中力` | `自由端集中力` | `自由端集中力` | ✓ |
| N4 LC4 | `悬臂全跨均布` | `LC4 · 悬臂全跨均布` | `悬臂全跨均布` | `悬臂全跨均布` | ✓ |
| name=`"  跨中集中力  "` | `跨中集中力`（`--spec` strip） | `LC9 · 跨中集中力` | `跨中集中力` | `跨中集中力` | ✓ |
| name=`"   "` | 省略（无 `name` 键） | `LC9` | `LC9` | `LC9` | ✓ |
| name 缺省 | 省略 | `LC9` | `LC9` | `LC9` | ✓ |

- **结论**：主窗口自产 `req.json`（经 `--spec` 规范化：`name` 已 strip、空白/缺省省略）下，主窗口 `id→name` 显示与 `ui_params --case-map` 的 `display_name` **完全一致**；`post_export` 文件名与摘要不含中文名，仅用 `case_id`（4 个正常算例实测 `any_file_contains_name=false`、`summary_contains_name=false`）。**R-003 数据/接口口径侧无分歧。**
- **非阻塞观察项（手工 req 场景）**：若手工构造/改写 `req.json` 使 `name` 带首尾空格，主窗口 `caseName` 未 `trimmed()` 会显示带空格名称，而 `--case-map` 会 strip；此场景不在主窗口自产链路内。建议可选加固（C++ `caseName` 返回 `trimmed()` 且空串回退 `id`），不阻塞 R-003。
- **唯一剩余 GUI 目视项**：请王鹏博在构建机复跑 `AppBeamBridge.exe -uismoke out/ui_smoke`（或实机载入预设）确认/回帖 `out/ui_smoke/gui_simply_uniform.png`、`gui_cantilever_tip.png` 中表头/下拉/名称行显示 `LC1 · 全跨均布` / `全跨均布`、`LC3 · 自由端集中力` / `自由端集中力`（与 `post_export/evidence/d3_r003/README.md` 的待确认项为同一项）。

## 4. 文件清单

| 文件 | 说明 |
|---|---|
| `run_verify.py` | 一键执行 4 正常 + 2 异常 + n=11 对账 + 映射边界，生成 `verify_results.json`、`transcripts/`、`forms/` |
| `render_panels.py` | 由 `verify_results.json` 与 `out/d3_mainwindow_cases/` 真实产物渲染 5 张面板 PNG（无头 Edge） |
| `verify_results.json` | 结构化结果（命令、退出码、stdout/stderr、req/res 摘要、理论误差、fixture 比对、异常报告、映射核对） |
| `forms/*.ui_form.json` | 主窗口 `BeamReqBuilder::toRawJson` 同构的表单输入（各正常/异常算例） |
| `transcripts/N1~N4 *.txt` | 4 个正常算例完整命令与输出、理论核对、fixture 对齐结果 |
| `transcripts/E1_negative_q.txt`、`E2_x_gt_L.txt` | 2 个异常算例完整命令、stderr、报告与主窗口预期行为 |
| `transcripts/R003_mapping_check.txt` | R-003 映射核对表与结论 |
| `panels/*.png` | 5 张核验面板（见 2.1 / 3） |

`out/d3_mainwindow_cases/` 为运行工作目录（已由 `.gitignore` 忽略），不改动 `plugin_core/`、`post_export/`、`docs/` 等目录。

## 5. 复现命令（仓库根目录，Python ≥ 3.9）

```bat
python ui_params/evidence/d3_r002_r003/run_verify.py
python ui_params/evidence/d3_r002_r003/render_panels.py
python -m unittest discover -s ui_params/tests
python -m unittest discover -s tests
python -m unittest discover -s post_export/tests -t .
```

`run_verify.py` 全部通过时退出码 0，`verify_results.json.summary.all_ok=true`。
