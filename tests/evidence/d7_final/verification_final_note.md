# 交杨喆：03 报告「工程计算正确性验证」最终稿交付说明（D7，2026-12-23）

**交付文件（可直接复制发送）**
- 章节最终稿：`output/D7_03报告_工程计算正确性验证_最终稿_黄训涛.md`（表 1～表 9、图 1～图 2，含公式、判据、误差、收敛、边界、命令与证据）
- 插图（若 03 需要配图）：`model_solver/evidence/d5_numeric/figures/fig1_v001_convergence.{svg,png}`、`fig2_position_boundary.{svg,png}`（同文件也已在 `output/d5_charts/`）
- 关联 PR（仅 `model_solver/` 口径定稿，不涉数据变化）：**PR #107** `fix/d7-solver-finalize`（`verify_convergence.py` 控制台“相对误差”改为按量相对误差、README 补 D7 §11、字节数 16868→16919 说明），请 Review/Approve
- 关联 PR（`docs/01` 求解章节核对，非 03）：**PR #108** `docs/d7-01-solver-sync`

**可直接发杨喆的消息**

> 杨喆，03 报告的「工程计算正确性验证」最终稿已定稿：
> - 文件：`output/D7_03报告_工程计算正确性验证_最终稿_黄训涛.md`（含表 1～9、图 1～2；图文件在 `model_solver/evidence/d5_numeric/figures/`）；
> - 已核对 `docs/03` v0.6 **§4.2 主表**与 **§10.3** 的 V-001～V-003 误差、收敛数据与最终稿逐位一致，**表数据无需改动**，可直接把最终稿作为 §4.2 的完整版/附注合入（或仅补图 1/图 2）；
> - 基线 `main @ 86f557a`（`v2.0 @ 8311882`）D7 复核：`verify_convergence.py` 与 `model_solver/verification_report.json` 逐字节一致（16919 B，sha256 `2a74acf5…`）；`verify_d5_numeric.py` 116/116；`verify_regression.py` 5/5；`verify_driver_call.py` 12/12；
> - 另：`verify_convergence.py` 控制台原“相对误差”按最大理论值统一归一（与 §4.2 表口径不同），已在 **PR #107** 改为按量相对误差（理论为 0 列绝对误差），JSON 与字节不变；请顺带 Approve。
> - D5 初稿 v2 里表 3 表头“n_points=401”应为 32 单元主结果 `n_points=101`（401 仅收敛探针），最终稿已更正。

**核对结论（供 03 定稿引用）**

| 项 | 最终稿 / 03 §4.2/§10.3 | 来源 |
|---|---|---|
| 解析极值相对误差 | ≤ 5.12e-12（V-002 `w_max`） | `tests/evidence/test_report.md`、`d5_numeric_report.json` |
| FEM 极值相对误差 | ≤ 4.55e-11（V-003 `V_max`）；V-003 `M_max` 绝对 4.9e-07 N·m | `verification_report.json`、`test_report.md` |
| FEM vs 解析数组最大相对误差 | 1.90e-07（V-001 `w`） | `meta.error.rel_err_w` |
| V-001 收敛（2→64 单元） | `rel_err_w` 1.250e-02 → 1.188e-08；`p = 4.000～4.005` | `verification_report.json` `convergence` |
| 基准 / 阈值 | 32 单元默认；QG-02：极值 ≤1e-6、数组 ≤1e-4、`p=4±0.15` | `docs/质量计划.md`、`docs/data_contract.md` |
| 可复现 | `verify_convergence.py --out` 字节级一致（16919 B） | D7 `main @ 86f557a` 实跑 |

**未改动/边界**：本次不改 `docs/03`（归你）；`docs/03` 如暂不插图，表 3/表 6 已可独立支撑结论，图 1/图 2 可选插入。`model_solver/verification_report.json` 内容未变（仍为 16919 B）。
