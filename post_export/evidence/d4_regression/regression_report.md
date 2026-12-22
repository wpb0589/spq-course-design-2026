# D4 整改合入后回归复核（v1.0 后主窗口结果展示、CSV 导出与异常用例）

- 日期：2026-12-22
- 复核分支：`test/d4-postmerge-verify`，基线 `main @ aa31e1e`（含 PR #59 `6835bfa`、#60 `d3df8b9`、#61 `1cc3390`、#62 `aa31e1e`；`v1.0` tag @ `3eaffff`）
- 复核范围：`v1.0..main` 的 D4 整改（`post_export/`、`ui_params/`、`model_solver/`、`tests/`）；`plugin_core/` 源码在 `v1.0..main` **无改动**（仅 README），主窗口调用逻辑与 v1.0 相同
- 本机环境：Windows，Python 3.13.14；**本机无 Qt 5.14.2 / FastCAE 构建树 / `AppBeamBridge.exe`**，未启动 GUI；主窗口侧按其源码同一调用链复核（`req_cli.py --spec/--preset` → `solve.py` → `post_export.py` → `--case` 导出），与 `post_export/evidence/d3_r003/` 口径一致

## 1. 自动化套件（本机实跑）

| 命令 | 结果 | 退出码 |
|---|---|---:|
| `python -m unittest discover -s tests` | `Ran 58 tests … OK` | 0 |
| `python -m unittest discover -s ui_params/tests` | `Ran 66 tests … OK` | 0 |
| `python -m unittest discover -s post_export/tests -t .` | `Ran 38 tests … OK` | 0 |
| `python post_export/run_error_cases.py` | `演示结果：全部通过` | 0 |

## 2. 主窗口结果展示与 CSV 导出（路线 A 同链路，命令与产出）

| 链路（输入） | 工况 | 四步退出码 | `post/` 产出 | 极值 9 键 | SVG 4 张 | CSV 表头 / 行数 | `--case` 导出 6 文件 | 主窗口显示名（`name` 空回退 `id`）vs `case_map` |
|---|---|---|---:|---|---|---|---|---|
| 预设 `simple_uniform` | LC1 | 0,0,0,0 | 6 文件 | ✓ | ✓ 960×540 | `x,M,V,w,sigma` / 11 | ✓ `LC1.csv` 等 | `LC1 · 全跨均布` / `全跨均布` ✓ |
| 预设 `cantilever_tip` | LC3 | 0,0,0,0 | 6 文件 | ✓ | ✓ 960×540 | `x,M,V,w,sigma` / 11 | ✓ `LC3.csv` 等 | `LC3 · 自由端集中力` / `自由端集中力` ✓ |
| `ui_params/examples/d3_form_strings.json` | LC1 | 0,0,0,0 | 6 文件（共 12） | ✓ | ✓ 960×540 | `x,M,V,w,sigma` / 21 | —（本链路 `--case` 测 LC2） | `LC1 · 全跨均布` / `全跨均布` ✓ |
| 同上 | LC2（未命名） | 0,0,0,0 | 6 文件（共 12） | ✓ | ✓ 960×540 | `x,M,V,w,sigma` / 21 | ✓ `LC2.csv` 等 | `LC2`（回退）✓ |
| 非法表单 `L=-5, nu=0.6`（主窗口第 1 步拦截） | — | `req_cli` **2** | 不生成 `req.json` | — | — | — | — | stderr：`[E_INVALID_VALUE] bridge.L`、`bridge.nu` ✓ |

- 关键极值复核：`simple_uniform/LC1`：`M_max=5.000e+05 N·m @ 10.00 m`、`w_max=5.425e-02 m @ 10.00 m`、`sigma_max=1.5625e+07 Pa`；`cantilever_tip/LC3`：`M_min=-1.000e+06 N·m @ 0.00 m`、`w_max=3.472e-01 m @ 20.00 m`、`sigma_max=3.125e+07 Pa`。
- 全部 SVG 通过 XML 解析、`width=960 height=540`、`viewBox="0 0 960 540"`、无 `<script>`/`<image>`、含“关键极值”；CSV UTF-8 无 BOM、表头 `x,M,V,w,sigma`、行数 = 采样点数。
- 对应主窗口源码口径：`populateResultArea`（极值表 9 键 + `req.json` 的 `id→name`）、`updateSvgPreview`（`<case_id>_{M,V,w,sigma}.svg`）、`onExportCsv`/`runPostExport`（`--res/--outdir`，单工况 `--case <case_id>`）。`plugin_core` 源码与 v1.0 一致。

## 3. 3 类异常用例（含补充 E-04）仍通过

| 用例 | 场景 | 退出码 | 产出目录 | stderr 首行（中文） |
|---|---|---:|---|---|
| E-01 | 结果文件缺失 | 2 | 未创建，无文件 | `[错误] 结果文件不存在：…（E_FILE_NOT_FOUND）` |
| E-02 | JSON 损坏（截断） | 2 | 未创建，无文件 | `[错误] 结果文件 JSON 格式损坏，无法解析：…（第 8 行第 1 列：Expecting value）…（E_INVALID_JSON）` |
| E-03a | 顶层 `ok=false` | 2 | 未创建，无文件 | `[错误] 结果文件标记求解失败（ok=false，错误码 E_INVALID_VALUE：…）（E_TOP_LEVEL_NOT_OK）` |
| E-03b | 数组长度不一致 | 2 | 未创建，无文件 | `[警告] 工况 LC1 数组长度不一致（x=11，M=10，V=11，w=11，sigma=11）…已跳过。` |
| E-03c | 单工况 `ok=false`（LC2 失败、LC1 正常） | 2 | 仅 LC1 的 6 个合法文件；无 LC2 文件 | `[警告] 工况 LC2 计算失败，已跳过（错误码 E_INVALID_LOAD_X：…）。其余工况继续处理。` |
| E-04 | 缺少字段 `sigma`（补充） | 2 | 未创建，无文件 | `[警告] 工况 LC1 缺少字段：sigma，无法绘图或导出 CSV，已跳过。` |

全部无 Python Traceback、退出码 2；失败场景不创建输出目录、不产出非法/临时文件；部分成功（E-03c）只导出成功工况文件。

## 4. D4 整改边界（合入后仍生效）

| 场景 | 结果 |
|---|---|
| 顶层 `ok="false"`（字符串） | 退出码 2、`[错误] … 必须为布尔值 …（E_INVALID_VALUE）`、无输出目录/无文件 |
| `results[0].case_id="../escaped"` | 退出码 2、中文警告并跳过、outdir 未创建、无越界文件（`escaped_side_effect=[]`） |
| LC1 正常 + LC2 `ok="true"`（字符串） | 退出码 2、LC2 跳过并中文警告、仅 LC1 的 6 个文件 |

## 5. 边界与说明

- 本机无 Qt/FastCAE 构建树与 `AppBeamBridge.exe`，未在本机重新启动主窗口 GUI，也未重跑 `-uismoke`；v1.0 的 `-uismoke out/ui_smoke` 通过记录见 `plugin_core/README.md` §5 与 Issue #6（王鹏博 2026-12-22 确认 `ok=true`；`LC1 · 全跨均布`/`LC3 · 自由端集中力`）。因 `plugin_core/` 源码在 `v1.0..main` 无改动，主窗口调用路径未变；如需 D4 后新截图，可由组长构建机补跑一次 `-uismoke`。
- `post_export/fastcae/` C++（路线 B，未接入主线）仍因本机无 Qt/FastCAE 构建树未编译，残余风险已在 PR #60 复验与 D4 台账记录。
- 本次仅新增 `post_export/evidence/d4_regression/` 证据目录，未改 `post_export` 业务代码与其他模块。

## 6. 证据文件

- `verify_results.json`：结构化复核结果（由真实命令输出生成）。
- `regression_report.md`：本报告。
- `transcripts/`：三套测试、路线 A 四步链路、异常用例与 D4 边界用例的原始命令/输出文本（26 份）。
- `regression_summary.png`：套件/主窗口链路/CSV/显示名核对汇总图。
- `error_cases.png`：3 类异常用例（含补充）核对汇总图。
