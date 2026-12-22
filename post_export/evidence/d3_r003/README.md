# D3 主窗口结果区对接核验（R-002 / R-003 · post_export 侧）

日期：2026-12-22　分支：`test/d3-post-mainwindow-verify`（基于 `main` @ `c60fd4c`）　负责人：王嘉程

本目录是任务 ③（后处理侧配合主窗口结果区与 `id→name` 显示）的核验证据。**本机没有 Qt 5.14.2 / FastCAE 构建树，无法启动 `AppBeamBridge.exe`**；因此这里做的是“按主窗口源码口径 + 路线 A 真实命令链路”的数据与调用核验，GUI 实机目视以 `main` PR #25 的 `-uismoke out/ui_smoke` 记录（`ok=true`、`gui_*.png`）为准。

## 1. 证据清单

| 文件 | 内容 |
|---|---|
| `mainwindow_contract_check.md` | 完整核验报告：主窗口调用路径逐项对照（`BeamBridgeMainWindow.cpp` 行号）、三条链路核验表、数值抽查、GUI 目视确认记录（已确认） |
| `verify_results.json` | 结构化核验结果（由真实输出生成） |
| `ui_contract_check.png` | 核验汇总图：`id→name` 主窗口显示口径 vs `--case-map` 对照、极值/SVG/CSV 核对（非 GUI 截图） |
| `simple_uniform_LC1_plots.png` | 预设 `simple_uniform` 真实生成的 4 张 SVG（LC1，简支均布） |
| `cantilever_tip_LC3_plots.png` | 预设 `cantilever_tip` 真实生成的 4 张 SVG（LC3，悬臂；M 图含 `M_min` 负弯矩标注） |
| `transcripts/simple_uniform.txt` | 路线 A 真实命令与输出（`req_cli --preset` → `solve` → `post_export`） |
| `transcripts/cantilever_tip.txt` | 同上（悬臂预设） |
| `transcripts/named_unnamed.txt` | `d3_form_strings.json` 链路（LC1 有名称、LC2 无名称）+ `post_export.py --case LC2` 导出 CSV |

## 2. 核验结论（摘要）

- **极值表**：三条链路共 4 个成功工况，`res.json.results[].extrema` 均含主窗口使用的 9 个键且为有效数值；`populateResultArea` 口径可正常填表。
- **M/V/w/σ 曲线**：每工况 4 张 `<case_id>_{M,V,w,sigma}.svg` 均存在、合法 XML、`960×540`、无脚本/外链，`updateSvgPreview` 的 `<cid>_<量>.svg` 拼接路径可命中；悬臂 LC3 的 M 图正确标注 `M_max` 与 `M_min`。
- **导出 CSV**：`--case LC2`（主窗口 `onExportCsv` 同路径）退出码 0，产出 `LC2.csv` 等 6 个文件，表头 `x,M,V,w,sigma`，21 行与采样点数一致。
- **`id→name` 显示（R-003）**：主窗口预期显示与 `ui_params` 的 `display_name` 完全一致：
  - `simple_uniform`：LC1 `全跨均布` → 表头/下拉 `LC1 · 全跨均布`、“工况名称”行 `全跨均布`；
  - `cantilever_tip`：LC3 `自由端集中力` → `LC3 · 自由端集中力` / `自由端集中力`；
  - `d3_form_strings`：LC1 `全跨均布`；LC2 未命名（`name` 缺省）→ 回退 `LC2`（与 `--case-map` 的 `display_name` 一致）。
  - 另核对 `ui_params/validator.py` 会对 `name` 做 `strip()`，空白名降为缺省，因此主窗口空名回退 `id` 与 `display_name` 口径一致。

## 3. GUI 目视确认（已确认，王鹏博，Issue #6）

王鹏博于 2026-12-22 在 Issue #6 回帖确认（`main` @ `3eaffff`）：`AppBeamBridge.exe -uismoke out/ui_smoke` 退出码 0、`ok=true`；人工目视 `gui_simply_uniform.png`、`gui_cantilever_tip.png` 确认工况下拉/“工况名称”行显示 `LC1 · 全跨均布`/`全跨均布`、`LC3 · 自由端集中力`/`自由端集中力`。后处理侧数据/调用口径核验与本条目视确认一致，R-003 主窗口 GUI 目视项已确认。

## 4. 复现命令

```bat
python ui_params/req_cli.py --preset simple_uniform --out out/d3_r003/simple_uniform/req.json --report out/d3_r003/simple_uniform/req_report.json
python model_solver/solve.py --in out/d3_r003/simple_uniform/req.json --out out/d3_r003/simple_uniform/res.json
python post_export/post_export.py --res out/d3_r003/simple_uniform/res.json --outdir out/d3_r003/simple_uniform/post

python ui_params/req_cli.py --preset cantilever_tip --out out/d3_r003/cantilever_tip/req.json --report out/d3_r003/cantilever_tip/req_report.json
python model_solver/solve.py --in out/d3_r003/cantilever_tip/req.json --out out/d3_r003/cantilever_tip/res.json
python post_export/post_export.py --res out/d3_r003/cantilever_tip/res.json --outdir out/d3_r003/cantilever_tip/post

python ui_params/req_cli.py --spec ui_params/examples/d3_form_strings.json --out out/d3_r003/named_unnamed/req.json --report out/d3_r003/named_unnamed/req_report.json
python model_solver/solve.py --in out/d3_r003/named_unnamed/req.json --out out/d3_r003/named_unnamed/res.json
python post_export/post_export.py --res out/d3_r003/named_unnamed/res.json --outdir out/d3_r003/named_unnamed/post
python post_export/post_export.py --res out/d3_r003/named_unnamed/res.json --outdir out/d3_r003/named_unnamed/export_lc2 --case LC2
```
