# post_export D5 回归复核证据（后处理套件 / 异常演示 / 主窗口同链路结果展示与 CSV 导出）

> 本目录为 **D5 时点（main @ 448e079）历史快照**，不改写原有数据：当时 `post_export` 为 38 项；D6 BUG-023（#86）整改后为 **42 项**（`post_export/tests` 42/42；`d5_regression` 复跑仍 93/93），观察项 OBS-01 已升级为 BUG-023 并完成整改（见 `post_export/evidence/d6_bug023/`）。

- 日期：2026-12-22（D5）
- 基线：`main @ 448e079`（含 PR #70 后的 D5 主线；`v1.0` annotated tag 指向 `3eaffff`）
- 本机环境：Windows，Python 3.13.14（仅标准库）；**本机无 Qt 5.14.2 / FastCAE 构建树 / `AppBeamBridge.exe`**，未启动主窗口 GUI、未重跑 `-uismoke`；主窗口侧按其源码同一调用链核对（`req_cli.py --preset/--spec` → `solve.py` → `post_export.py [--case]` + `id→name` 显示名口径），与 `evidence/d3_r003/`、`evidence/d4_regression/` 口径一致
- 复跑：`python post_export/evidence/d5_regression/run_d5_regression.py`
  - 会先清空 `out/d5_manual/` 再全量重跑；产出各链路 `req.json`/`res.json`/`post*/`、`transcripts/`、`verify_results.json`、`run_log.txt`
  - 本次实跑结果：**结构化核对 93/93 通过**，观察项 1 条（OBS-01，非本轮引入，不阻塞）

## 1. 自动化套件（本机实跑）

| 套件 | 命令 | 实跑结果 | 退出码 |
|---|---|---|---:|
| `post_export` | `python -m unittest discover -s post_export/tests -t .` | `Ran 38 tests … OK`（**38/38**） | 0 |
| `tests` | `python -m unittest discover -s tests` | `Ran 60 tests … OK`（**60/60**） | 0 |
| `ui_params` | `python -m unittest discover -s ui_params/tests` | `Ran 66 tests … OK`（**66/66**） | 0 |
| `run_error_cases.py` | `python post_export/run_error_cases.py --outdir out/d5_manual/error_demo` | 6 个用例全部通过（**6/6**），末行“演示结果：全部通过” | 0 |

三套合计 **164/164** 全过（与 `tests/evidence/d5_baseline.md` 口径一致）。

## 2. 主窗口同链路回归（6 条链路、10 个成功工况）

| 链路（输入） | 工况（CSV 行数） | 四步退出码 | 核验项 | 结果 |
|---|---|---|---|---:|
| 预设 `simple_uniform` | LC1（11） | 0,0,0,0 | 9 | 9/9 |
| 预设 `simple_midpoint` | LC2（11） | 0,0,0,0 | 9 | 9/9 |
| 预设 `cantilever_tip` | LC3（11） | 0,0,0,0 | 9 | 9/9 |
| 预设 `cantilever_uniform` | LC4（21） | 0,0,0,0 | 9 | 9/9 |
| 预设 `combo` | LC1~LC4（各 101） | 0,0,0,0 | 24 | 24/24 |
| 表单 `ui_params/examples/d3_form_strings.json`（`beam_fem`，`n_points=21`） | LC1（21）、LC2（21） | 0,0,0,0 | 15 | 15/15 |

每条链路核对内容（`run_d5_regression.py` 逐项断言，明细见 `verify_results.json` → `checks`）：

- 输出目录文件集合 = 每成功工况 6 文件（`<id>.csv`、`<id>_{M,V,w,sigma}.svg`、`<id>_summary.txt`）；
- CSV：表头 `x,M,V,w,sigma`、5 列、行数 = 采样点数、UTF-8 无 BOM、逐格数值与 `res.json` 数组一致（相对容差 1e-9）；
- SVG ×4：可被 XML 解析、`width=960 height=540`、`viewBox="0 0 960 540"`、无 `<script>`/`<image>`/外链、含“极值”标注；
- `summary.txt`：含 `M_max/M_min/V_max/V_min/w_max/sigma_max` 6 项摘要；
- 极值 9 键齐全且与数组一致（`sigma_max = max|sigma|`；数组为采样值，容差 2e-3 / 位置容差 1 个采样步长）；
- `id→name`：`req_cli.py --case-map` 与 `req.json` 一致；主窗口显示名口径（`name` 非空显示 `id · name`，空则回退 `id`，与 `BeamBridgeMainWindow::caseName` 一致）；
- `--case <id>` 单工况导出：仅 6 文件、CSV 表头与行数正确。

关键极值（`res.json` → `results[].extrema`）：

| 链路/工况 | M_max (N·m) @ x | M_min (N·m) @ x | V_max / V_min (N) | w_max (m) @ x | sigma_max (Pa) |
|---|---|---|---|---|---|
| simple_uniform / LC1（11 点） | 5.000e5 @ 10.0 | 0 @ 0 | +1.000e5 / -1.000e5 | 5.4253e-2 @ 10.0 | 1.5625e7 |
| simple_midpoint / LC2（11 点） | 5.000e5 @ 10.0 | 0 @ 0 | +5.000e4 / -5.000e4 | 4.3403e-2 @ 10.0 | 1.5625e7 |
| cantilever_tip / LC3（11 点） | 0 @ 20.0 | -1.000e6 @ 0 | +5.000e4 / 0 | 3.4722e-1 @ 20.0 | 3.1250e7 |
| cantilever_uniform / LC4（21 点） | 0 @ 20.0 | -1.600e6 @ 0 | +1.600e5 / 0 | 4.1667e-1 @ 20.0 | 5.0000e7 |
| combo / LC1~LC4（101 点） | LC1 5.000e5@10；LC2 5.000e5@10；LC3 1.920e5@4；LC4 2.500e5@10 | 0 @ 0 | LC1 ±1e5；LC2 ±5e4；LC3 +4.8e4/-1.2e4；LC4 ±5e4 | LC1 5.4253e-2@10；LC2 4.3403e-2@10；LC3 1.5085e-2@8.686（解析精确位置，非采样点）；LC4 2.7127e-2@10 | 1.5625e7 / 1.5625e7 / 6.0e6 / 7.8125e6 |
| form_spec / LC1（21 点，beam_fem） | 5.000e5 @ 10.0 | ≈0（-1.7e-9，FEM 数值误差） | ±1.000e5 | 5.4253e-2 @ 10.0 | 1.5625e7 |
| form_spec / LC2（21 点，beam_fem） | 5.000e5 @ 10.0 | ≈0（-1.4e-9） | ±5.000e4 | 4.3403e-2 @ 10.0 | 1.5625e7 |

显示名核对：`simple_uniform` → `LC1 · 全跨均布`；`cantilever_tip` → `LC3 · 自由端集中力`；`d3_form_strings` → `LC1 · 全跨均布` / `LC2`（无 `name`，回退 `id`；`--case-map` 中 `case_map.LC2="LC2"`）。

## 3. 非法输入拦截（3/3 通过）

| 场景 | 命令 | 退出码 | 实测结果 |
|---|---|---:|---|
| 非法表单 `L=-5, nu=0.6` | `python ui_params/req_cli.py --spec out/d5_manual/form_bad_L5_nu06.json --out out/d5_manual/invalid_form_req.json` | 2 | 不写 `req.json`；stderr 2 条：`[E_INVALID_VALUE] bridge.L`、`[E_INVALID_VALUE] bridge.nu` |
| 集中力 `x=25 > L=20` | `python ui_params/req_cli.py --spec out/d5_manual/form_bad_x25.json --out out/d5_manual/invalid_x_req.json` | 2 | 不写 `req.json`；`[E_INVALID_LOAD_X] cases[0].x` |
| `continuous` 连续梁 | `python model_solver/solve.py --in out/d5_manual/req_continuous.json --out out/d5_manual/res_continuous.json` | 2 | `res.json` 顶层 `ok=false`、`error.code=E_UNSUPPORTED_TYPE`（消息注明 v1.1 预留，改用 simply_supported/cantilever） |

## 4. 后处理异常用例（直接调用 `post_export.py`，6/6 通过）

| 用例 | 输入（`post_export/testcases/`） | 退出码 | 输出目录 | 首行中文提示（实测） |
|---|---|---:|---|---|
| E-01 结果文件缺失 | `not_exists_res.json` | 2 | 不创建 | `[错误] 结果文件不存在：…。请确认求解已完成，或检查结果文件路径是否正确。（E_FILE_NOT_FOUND）` |
| E-02 JSON 损坏 | `bad_json.json` | 2 | 不创建 | `[错误] 结果文件 JSON 格式损坏，无法解析：…（第 8 行第 1 列：Expecting value）。请重新运行求解，或检查文件是否写入完整。（E_INVALID_JSON）` |
| E-03a 顶层 `ok=false` | `ok_false.json` | 2 | 不创建 | `[错误] 结果文件标记求解失败（ok=false，错误码 E_INVALID_VALUE：…）。请根据错误提示修正输入后重新求解。（E_TOP_LEVEL_NOT_OK）` |
| E-03b 数组长度不一致 | `array_length_mismatch.json` | 2 | 不创建 | `[警告] 工况 LC1 数组长度不一致（x=11，M=10，V=11，w=11，sigma=11），无法绘图或导出 CSV，已跳过。` |
| E-03c 单工况 `ok=false` | `case_failed.json` | 2 | 仅 LC1 的 6 个合法文件 | `[警告] 工况 LC2 计算失败，已跳过（错误码 E_INVALID_LOAD_X：…）。其余工况继续处理。` |
| E-04 缺字段 `sigma` | `missing_field.json` | 2 | 不创建 | `[警告] 工况 LC1 缺少字段：sigma，无法绘图或导出 CSV，已跳过。` |

全部用例无 Python Traceback；`run_error_cases.py` 一键演示 6/6 通过（退出码 0）。

## 5. 观察项（不阻塞，非本轮引入）

| 编号 | 现象 | 复现 | 说明 |
|---|---|---|---|
| OBS-01 | 悬臂自由端集中力（`a=L`，预设 `cantilever_tip` / `combo` 的 LC3）：`res.json` 的 `extrema.V_min = 0.0`，但 `V` 数组全段（含 x=L）为左极限 `+P=50000`，数组最小值为 50000 | `python ui_params/req_cli.py --preset cantilever_tip --out out/x/req.json && python model_solver/solve.py --in out/x/req.json --out out/x/res.json` | 契约规定集中力处取左极限、极值“含突变两侧”：求解器把自由端右侧（梁外）的 0 计入 `V_min`，而采样数组在 x=L 仍取左极限。影响：主窗口极值表/摘要显示 `V_min = 0` 与 V 曲线（恒 +50 kN）不一致。V-001/V-002 与 `cantilever_uniform` 无此现象。属 `model_solver` 口径细节，待负责人（黄训涛/杨喆）确认是数组取值还是 `V_min` 约定；本轮未改代码 **D6 更新：已登记 BUG-023（#86）并整改（取值不变 `V_min=0`；摘要/SVG 位置改 `x=20.00 m（突变另一侧约定值，README DC-03）`；证据 `post_export/evidence/d6_bug023/`），待组长复验关闭。** |

## 6. 目录与文件

| 文件 | 内容 |
|---|---|
| `run_d5_regression.py` | 可复跑回归脚本（按自身位置定位仓库根目录，输出到 `out/d5_manual/`，不改受版本控制文件） |
| `verify_results.json` | 结构化结果：`summary`（93/93）、`suites`、`chains`、`invalid`、`error_cases`、`checks`（逐项 name/ok/detail）、`findings` |
| `transcripts/` | 75 份原始命令/输出文本：`suite_*` 套件、`quick_*` 快速开始、`preset_*`/`form_spec` 链路、`casemap_*`、`invalid_*`、`err_*` 异常用例、`doc_*`（26 份：`docs/05_操作说明.md` 中每条命令的逐字实跑记录）、`probe_*`（`--form-spec`/`--vtk`/Web 表单探测） |

## 7. 边界与说明

- 本机无 Qt/FastCAE 构建树与 `AppBeamBridge.exe`，未在本机启动主窗口，也未重跑 `-uismoke`；`plugin_core/` 主窗口 `-uismoke` 4/4（含 `post_fail`、`invalid_input`、`preset_match_spec`）与 `-nogui` 记录见 `plugin_core/README.md` §5（D4 复验 PR #69）与 `post_export/evidence/d4_regression/`。
- 本轮只新增 `post_export/evidence/d5_regression/` 与 `docs/05_操作说明.md`（初稿），未改 `post_export` 业务代码与其他模块。
- 主窗口同链路核对的是 `post_export` 产物与 `id→name` 口径（与 `BeamBridgeMainWindow::populateResultArea` / `updateSvgPreview` / `onExportCsv` 的调用一致），不等同于 GUI 点击回归；GUI 侧以构建机 `-uismoke` 为准。
