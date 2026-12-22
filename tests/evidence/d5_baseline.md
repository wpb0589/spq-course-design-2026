# D5 集中测试基线记录（2026-12-22）

用途：D5 集中测试的全量自动化测试与理论算例基线证据，含 **V1.0 复核（与 D3 的 V1.0 证据一致）** 与 **当前主线（含 R-033 修复）D5 基线**。
数据全部来自脚本实际运行，不手工填写、不编造；V1.0 证据文件 `tests/evidence/test_report.{md,json}` 保持 D3/D4 归档内容不被覆盖。

- 环境：Python 3.13.14，Windows 11；仅标准库，不启动 FastCAE 界面
- V1.0 被测版本：`v1.0` annotated tag → 提交 `3eaffff`（`3eaffffa24755ddf11c132ba8a2babbccb0ad181`）
- D5 主线基线：`test/d5-baseline` 分支（基于 `main` @ `3f00e68` + R-033 修复 `233d92f` + 清单 v7/对接包 `81d2edb`）
- D5 报告（主线）：`tests/evidence/d5_main_report.{md,json}`（生成时间 2026-12-22 12:03:35，`label=test/d5-baseline@81d2edb`、`dirty=false`、`label_source=auto`）
- 执行命令：
  - 主线：`python tests/report_export.py --repeat 3 --all-suites --out tests/evidence/d5_main_report.json --md tests/evidence/d5_main_report.md`
  - V1.0 复核（在 `v1.0` tag worktree 上，仅替换报告脚本以支持 `--all-suites`/`args` 字段）：`python tests/report_export.py --label V1.0 --repeat 3 --all-suites --out <tmp>.json --md <tmp>.md`
  - 理论算例：`python model_solver/verify_convergence.py --out out/_d5/verify.json`、`python model_solver/verify_driver_call.py`

## 1. 全量测试数（V1.0 复核，与 D3 的 V1.0 证据一致）

| 套件 | 命令 | D3 V1.0 证据（`tests/evidence/test_report.json`） | D5 复跑（`v1.0` @ `3eaffff`） | 一致 |
|---|---|---:|---:|---|
| tests（契约 / 数值 / 独立 oracle） | `python -m unittest discover -s tests` | 53/53 | 53/53 | 一致 |
| ui_params（表单 / 校验 / CLI / D3 接口） | `python -m unittest discover -s ui_params/tests` | 60/60 | 60/60 | 一致 |
| post_export（后处理 / 异常用例） | `python -m unittest discover -s post_export/tests -t .` | 31/31 | 31/31 | 一致 |
| 合计 | — | **144/144**（100%） | **144/144**（100%） | 一致 |

- 理论误差逐字段比对：`theory[*].rel_err` 与 `beam_fem` 的 `meta.error`/`convergence` **0 差异**（脚本比对 `test_report.json` 与 V1.0 复跑 JSON）。
- 批量耗时（4/4 通过）：D3 证据 124.492 ms（117.163~133.278），D5 复跑 144.385 ms（4/4 通过）；同机同命令，差异为机器负载波动。
- 结论：V1.0 基线数据（53 / 60 / 31、V-001~V-003 误差、收敛阶 p=4.00）与 D3 的 V1.0 证据**一致**；`test_report.{md,json}` 未改动。

## 2. 全量测试数（D5 主线基线，含 R-033 修复）

| 套件 | 用例数 | 通过 | 耗时 s | 结果 | 相对 V1.0 变化 |
|---|---:|---:|---:|---|---|
| tests | 60 | 60 | 13.01 | OK（100.0%） | 53→60：+TC-054~TC-060（D4 R-012/T4 整改 5 条 + D5 R-033 整改 2 条） |
| ui_params | 66 | 66 | 19.57 | OK（无重试） | 60→66：PR #62 补 D4-01~D4-06 回归 6 条 |
| post_export | 38 | 38 | 0.96 | OK（无重试） | 31→38：PR #60 补 R-018~R-022 回归 7 条 |
| **合计** | **164** | **164** | — | **全部通过（100.0%）** | 144→164 |

- 通过率口径 `passed / total`（跳过 0、预期失败 0）；`--all-suites` 两子套件首轮 `rc=0`，`retried=false`，未出现 R-033 所述偶发失败。
- 说明：用例数增加均为 D4 评审整改/D5 报告导出回归的新增用例，非功能回退；D5 基线以本表实测为准。

## 3. 理论算例 V-001~V-003（D5 主线，对照独立 oracle）

| 算例 | 方法 | M_max 误差 | w_max 相对误差 | V_max 相对误差 | sigma_max 相对误差 |
|---|---|---:|---:|---:|---:|
| V-001 简支均布 | analytic | 0.00e+00 | 4.10e-12 | 0.00e+00 | 0.00e+00 |
| V-001 简支均布 | beam_fem | 3.40e-12 | 4.10e-12 | 4.18e-12 | 3.40e-12 |
| V-002 跨中集中力 | analytic | 0.00e+00 | 5.12e-12 | 0.00e+00 | 0.00e+00 |
| V-002 跨中集中力 | beam_fem | 2.61e-12 | 5.12e-12 | 6.53e-12 | 2.61e-12 |
| V-003 悬臂端部集中力 | analytic | 0.0e+00（绝对，M 期望为 0） | 6.40e-13 | 0.00e+00 | 0.00e+00 |
| V-003 悬臂端部集中力 | beam_fem | 4.9e-07（绝对，M 期望为 0） | 2.24e-11 | 4.55e-11 | 2.95e-11 |

- `beam_fem` 的 `meta.error`：V-001 `rel_err_w_max=3.35e-12`、`rel_err_M=3.94e-12`；V-002 `3.28e-12`、`3.12e-12`；V-003 `2.35e-11`、`2.95e-11`。
- V-001 单元加密收敛（2/4/8/16/32/64 单元，探针 401 点）：`rel_err_w` 1.250e-02 → 7.813e-04 → 4.883e-05 → 3.042e-06 → 1.901e-07 → 1.188e-08，相邻误差阶 **p = 4.00**（满足 QG-02 `p=4±0.15`）。
- 全部误差均远小于 QG-02 要求（极值相对误差 ≤1e-6，解析/FEM 数组 ≤1e-4）。
- `verify_convergence.py --out out/_d5/verify.json` 与 `model_solver/verification_report.json` **逐字段一致**；`verify_driver_call.py` **12/12 PASS**。
- 与 V1.0 复核对比：V-001~V-003 各项误差数值完全相同（V1.0 复跑与 D3 证据 0 差异），R-017 修复未改变这三个非支座用例的数值。

## 4. 批量工况耗时（D5 主线，`--repeat 3`）

| 批次 | 工况数 | n_points | 平均耗时 ms | 退出码 | 结果 |
|---|---:|---:|---:|---:|---|
| builtin/n_points=11 | 4 | 11 | 141.387 | 0 | OK |
| builtin/n_points=101 | 4 | 101 | 144.487 | 0 | OK |
| builtin/n_points=501 | 4 | 501 | 153.309 | 0 | OK |
| builtin/cantilever | 2 | 101 | 140.871 | 0 | OK |

- 批次通过 **4/4**（100%），单批平均 **145.013 ms**，范围 140.871~153.309 ms（V1.0 证据 124.492 ms、D5 复跑 144.385 ms，均 4/4 通过，随机器负载波动）。

## 5. 与 V1.0 基线的关系

- V1.0 基线（用于 D3/D4 报告与 `v1.0` tag 验收）：`tests` 53 / `ui_params` 60 / `post_export` 31 = 144，见 `tests/evidence/test_report.{md,json}` 与 `v1.0_baseline.md`；D5 复核确认未被破坏、数据与 D3 证据一致。
- D5 主线基线（用于 D5 集中测试与 D6 对比起点）：`tests` 60 / `ui_params` 66 / `post_export` 38 = 164，见 `d5_main_report.{md,json}`；后续 V2.0 回归以此对比（配合 D6 的 `v2.0` tag 重跑）。
