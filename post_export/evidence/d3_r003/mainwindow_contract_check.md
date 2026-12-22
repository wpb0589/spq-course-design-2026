# 主窗口结果区对接核验（R-002 / R-003 · post_export 侧配合）

- 日期：2026-12-22
- 分支：`test/d3-post-mainwindow-verify`（基于 `main` @ `c60fd4c`）
- 本机环境：Windows，Python 3.13.14；**本机无 Qt 5.14.2 / FastCAE 构建树，无 `AppBeamBridge.exe`**，因此无法本机启动主窗口 GUI；GUI 实机冒烟以 `main` PR #25 的 `-uismoke out/ui_smoke` 记录（`ok=true`、`gui_*.png`）为准，王鹏博已于 2026-12-22 在 Issue #6 人工目视确认显示 `LC1 · 全跨均布`/`LC3 · 自由端集中力`，本文补充后处理侧的数据与调用口径核验。

## 1. 与主窗口调用路径逐项核对（`plugin_core/app/BeamBridgeMainWindow.cpp`，`main` @ `c60fd4c`；行号在 `main` @ `232025c` 复核一致）

| 主窗口位置 | 实现行为 | post_export 侧对应 | 结论 |
|---|---|---|---|
| `runPostExport` L483-L526 | 子进程执行 `post_export/post_export.py --res <abs res> --outdir <abs dir>`，单工况导出追加 `--case <case_id>` | 稳定调用入口；`--case` 仅导出指定工况 | 一致 |
| `populateResultArea` L667-L748（`caseName` L648-L658） | 9 个极值键 `M_max/M_max_x/M_min/M_min_x/V_max/V_min/w_max/w_max_x/sigma_max` 填极值表；工况名取 `req.json` 的 `cases[].id→name`，表头/下拉 `id · name`，空名回退 `cid`；“工况名称”行显示 `name`（空则 `cid`） | `res.json.results[].extrema` 全 9 键存在且数值有效；文件名不依赖工况名 | 一致 |
| `updateSvgPreview` L750-L771 | `QSvgWidget` 加载 `<outdir>/<case_id>_<M|V|w|sigma>.svg` | 每工况输出 `_M/_V/_w/_sigma.svg`，960×540、纯 SVG 无脚本/外链 | 一致 |
| `onExportCsv` L795-L831 | 调 `runPostExport(..., caseFilter=cid)` 后检查 `<dir>/<case_id>.csv` | `--case <cid>` 产出 `<cid>.csv`，表头 `x,M,V,w,sigma` | 一致 |

补充：`ui_params/validator.py` 会对 `name` 做 `strip()`、空白名降为无 `name`，因此主窗口“空名回退 `id`”与 `ui_params` 的 `display_name = name.strip() 或 id` 口径一致，未发现显示名分歧。

## 2. 路线 A 实际链路核验（三条）

| 来源 | 工况 | req.name | 主窗口预期显示（表头/下拉 → 工况名称行） | `--case-map` display_name | 一致 | 极值 9 键 | SVG 4 张 | CSV |
|---|---|---|---|---|---|---|---|:---:|---|---|
| 预设 `simple_uniform`（-uismoke simply_uniform 同款） | LC1 | 全跨均布 | `LC1 · 全跨均布` → `全跨均布` | `全跨均布` | ✓ | ✓ | ✓ | 正常 |
| 预设 `cantilever_tip`（-uismoke cantilever_tip 同款） | LC3 | 自由端集中力 | `LC3 · 自由端集中力` → `自由端集中力` | `自由端集中力` | ✓ | ✓ | ✓ | 正常 |
| `ui_params/examples/d3_form_strings.json` | LC1 | 全跨均布 | `LC1 · 全跨均布` → `全跨均布` | `全跨均布` | ✓ | ✓ | ✓ | 正常 |
| 同上 | LC2 | （空） | `LC2` → `LC2` | `LC2` | ✓ | ✓ | ✓ | `--case LC2` → `LC2.csv`（21 行） |

三条链路六步命令退出码均为 `0`（`req_cli` / `solve` / `post_export`，含 `--case LC2`）；`req_report.json` 的 `case_map` 与 `req_cli.py --case-map` 输出一致。

## 3. 数值与图表抽查

- `simple_uniform` / `LC1`：`M_max=5.000e+05 N·m @ x=10.00 m`、`w_max=5.425e-02 m @ x=10.00 m`、`sigma_max=1.562e+07 Pa @ x=10.00 m`；`LC1_M.svg` 含 `M_max = 5.000e+05 N·m  @ x = 10.00 m` 与底部“关键极值”三项。
- `cantilever_tip` / `LC3`：`M_min=-1.000e+06 N·m @ x=0.00 m`、`w_max=3.472e-01 m @ x=20.00 m`、`sigma_max=3.125e+07 Pa @ x=0.00 m`；`LC3_M.svg` 同时标注 `M_max = 0 N·m @ x=20.00 m` 与 `M_min = -1.000e+06 N·m @ x=0.00 m`（悬臂负弯矩）。
- 全部 SVG 均通过 XML 解析、`width=960 height=540 viewBox="0 0 960 540"`、无 `<script>`/`<image>`；CSV 表头 `x,M,V,w,sigma` 且行数等于采样点数（11 或 21）。

## 4. GUI 目视确认（已确认，王鹏博，Issue #6）

- 本机无 `AppBeamBridge.exe`，未在本机启动 GUI；王鹏博于 2026-12-22 在 Issue #6 回帖确认（`main` @ `3eaffff`）：`AppBeamBridge.exe -uismoke out/ui_smoke` 退出码 0、`ok=true`，人工目视 `out/ui_smoke/gui_simply_uniform.png`、`gui_cantilever_tip.png` 确认“工况名称”行/工况下拉显示 `LC1 · 全跨均布`/`全跨均布`、`LC3 · 自由端集中力`/`自由端集中力`。与本文代码走查和数据口径核验一致，R-003 主窗口侧目视证据已确认。

## 5. 证据文件

- `verify_results.json`：上述核对的结构化结果（由真实输出生成）。
- `ui_contract_check.png`：核对结果汇总图（数据口径核对，非 GUI 截图）。
- `simple_uniform_LC1_plots.png`、`cantilever_tip_LC3_plots.png`：两预设真实生成的 SVG 曲线预览（含悬臂 `M_min` 标注）。
- `transcripts/`：三条链路真实命令与输出文本。
