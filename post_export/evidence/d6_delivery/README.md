# post_export D6 交付状态核验证据（结果展示 / CSV 导出 / 异常提示）

- **任务**：D6 后处理缺陷修复与 05/07 素材——② 结果展示、导出与异常提示打磨到交付状态；① D5 分派缺陷（BUG-023，#86）2026-12-22 已由 PR #90（主责 `model_solver`）+ PR #91（协同 `post_export`）整改并复验关闭，本轮在 `main @ d754b63` 复验仍 9/9。
- **基线**：`main @ 5376f01`（2026-12-22，含 PR #95/#96/#98/#99/#100；`v2.0` tag @ `8311882`，含 `c891b38` BUG-024 修复；本分支合并提交 `1cead8b`），Windows 11 + Python 3.13.14（仅标准库）。
- **结论**：**115/115 检查项通过**（连续两次运行一致）；套件 `post_export` 42/42、`tests` 61/61、`ui_params` 72/72（合计 **175/175**）；`run_error_cases.py` 6/6；BUG-023 复验 9/9；主窗口同链路 6 条链路 / 10 个工况全部通过；异常用例 6 项 + D4 边界 2 项、非法输入 3 项全部符合预期；构建机 `-uismoke` 4/4（D6/v2.0，`hint_shown=true`）只读核对通过。
- **缺陷台账（D6/v2.0）**：累计 BUG-001~BUG-024 共 24 条（高 0 / 中 6 / 低 18），**24/24 已关闭**；D5 BUG-023（#86）与 D6 BUG-024（#94，`ui_params` 极端输入，PR #98）均已复验关闭。
- **GUI 边界**：本机无 Qt/FastCAE 构建树，未启动 `AppBeamBridge.exe`；主窗口结果区/导出/异常以构建机（王鹏博）D6/v2.0 `-uismoke` 终验记录与 4 张截图为准（`plugin_core/evidence/d6/uismoke/`，4/4、`post_fail`/`invalid_input` `hint_shown=true`），本目录只读引用，未修改 `plugin_core/`。

## 1. 通过数

| 组 | 检查项 | 结果 |
|---|---|---:|
| suites | `post_export` 套件 42/42、`tests` 61/61、`ui_params` 72/72（175/175）；`run_error_cases.py` 6/6；BUG-023 复验 9/9 | 5 项 |
| chain:preset/form（6 条链路 × 10 工况） | 每工况：6 文件、CSV 表头/行数/逐格/无 BOM、4 张 SVG 合法、summary 6 项极值、`extrema` 9 键、`id→name` 显示名、`--case` 单工况 6 文件且 CSV 一致 | 94 项 |
| errors | E-01/E-02/E-03a/E-03b/E-03c/E-04 + D4 顶层 `ok` 非布尔 + D4 `case_id` 路径穿越 | 8 项 |
| invalid | 非法表单 `L=-5,nu=0.6`；集中力 `x=25`；`continuous`（`E_UNSUPPORTED_TYPE`） | 3 项 |
| gui（只读） | 构建机 D6/v2.0 `-uismoke` 4/4（`post_rc=[0,0,3,-1]`，`hint_shown=[None,None,True,True]`）与 4 张截图存在 | 5 项 |
| **合计** | | **115/115** |

### 主窗口同链路（结果展示 + CSV 导出）

| 链路 | 工况（采样点） | 结果 |
|---|---|---:|
| 预设 `simple_uniform` | LC1（11） | 全过 |
| 预设 `simple_midpoint` | LC2（11） | 全过 |
| 预设 `cantilever_tip` | LC3（11） | 全过（summary 含 `V_min = 0 N @ x = 20.00 m（突变另一侧约定值，README DC-03）`） |
| 预设 `cantilever_uniform` | LC4（21） | 全过 |
| 预设 `combo` | LC1~LC4（各 101） | 全过（24 文件） |
| 表单 `ui_params/examples/d3_form_strings.json`（`beam_fem`，21 点） | LC1、LC2 | 全过（LC2 空名回退 `LC2`，12 文件） |

每条链路均核对：`req_cli --preset/--spec` 生成 `req.json`/`report.json`（`ok=true`）→ `solve.py` 成功 → `post_export.py` 退出码 0；每工况 6 文件、CSV 与 `res.json` 逐格一致（12 位有效数字、UTF-8 无 BOM）、4 张 SVG 960×540/无脚本外链、summary 6 项极值、`extrema` 9 键、`case_map` 显示名、`--case <case_id>` 仅导出该工况 6 文件且 CSV 与全量逐字节一致。

### 异常用例（直调 `post_export.py`，全部退出码 2、中文提示、无 Traceback）

| 用例 | 结果文件 | 首行提示要点 | 产出 |
|---|---|---|---|
| E-01 结果文件缺失 | 不存在的 `not_exists_res.json` | `[错误] 结果文件不存在：…（E_FILE_NOT_FOUND）` | 不建输出目录 |
| E-02 JSON 损坏 | `testcases/bad_json.json` | `[错误] 结果文件 JSON 格式损坏，无法解析：…（第 8 行第 1 列：Expecting value）…（E_INVALID_JSON）` | 不建输出目录 |
| E-03a 顶层 `ok=false` | `testcases/ok_false.json` | `[错误] 结果文件标记求解失败（ok=false…）…（E_TOP_LEVEL_NOT_OK）` | 不建输出目录 |
| E-03b 数组长度不一致 | `testcases/array_length_mismatch.json` | `[警告] 工况 LC1 数组长度不一致（x=11，M=10…），已跳过。` | 不建输出目录 |
| E-03c 单工况失败 | `testcases/case_failed.json` | `[警告] 工况 LC2 计算失败，已跳过（E_INVALID_LOAD_X…）。其余工况继续处理。` | 仅 LC1 的 6 文件 |
| E-04 缺少字段 `sigma` | `testcases/missing_field.json` | `[警告] 工况 LC1 缺少字段：sigma…已跳过。` | 不建输出目录 |
| D4 顶层 `ok="false"` | 构造 | `[错误] …顶层字段 ok 必须为布尔值…（E_INVALID_VALUE）` | 不建输出目录 |
| D4 `case_id="../escaped"` | 构造 | `[警告] …已跳过` | 仅 LC1 6 文件，无越界文件 |

## 2. 复跑

```bat
python post_export/evidence/d6_delivery/run_d6_delivery.py
:: ==== D6 交付核验：115/115 checks passed ====
```

- 脚本会重建 `out/d6_delivery/`（被 `.gitignore` 忽略）与本目录的 `verify_results.json`、`transcripts/`；`os.makedirs(TR, exist_ok=True)` 支持重复执行（连续两次均 `115/115 passed`）；不修改其他受版本控制文件。
- 单跑套件：`python -m unittest discover -s post_export/tests -t .`（42）、`tests`（61）、`ui_params/tests`（72）、`python post_export/run_error_cases.py`（6/6）、`python post_export/evidence/d6_bug023/run_d6_bug023.py`（9/9）。

## 3. 文件说明

| 路径 | 内容 |
|---|---|
| `run_d6_delivery.py` | 交付状态核验脚本（套件 / 同链路 / 异常 / 非法输入 / GUI 只读核对） |
| `verify_results.json` | 115 项逐条结果（`group`、`name`、`ok`、`detail`）与 6 条链路汇总 |
| `transcripts/` | 逐条命令与原始输出（`suite_*`、`run_error_cases`、`run_d6_bug023`、`chain_*`、`error_*`、`boundary_*`、`invalid_*`） |
| `video/` | 07 汇报视频素材：分镜帧 `frames/`（14 张）、`run_cli_demo.py`、`render_frames.py`、`transcripts/`、说明见 `video/README.md` |
| `../d6_bug023/` | BUG-023 修复前后对比与复验脚本（9/9） |

## 4. 与交付文档的对应

- `docs/05_操作说明.md` v0.6（D6/v2.0 交付定稿）：§9.1 测试计数 61/72/42=175/175、§9.3 D6 交付核验（115/115）、§10 已知限制（含缺陷台账 24/24 关闭）、§4 主窗口操作、§8.4 主窗口异常提示。
- `docs/07_汇报视频素材.md`：分镜表、旁白逐字稿、主窗口实机录制步骤、CLI 录屏命令、素材清单。
- `post_export/README.md` §8：D6 交付状态核验摘要；测试数统一为 42。
