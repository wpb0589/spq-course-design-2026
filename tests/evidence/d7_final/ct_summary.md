# D5 交叉测试归档汇总（组内模拟外组测试，非真实第三方）

> **性质声明**：D5 交叉测试为**组内模拟外组测试（非真实第三方）**——不邀请真实第三方小组，由第 08 组 4 名成员按 Issue #78 §2 分工测试非本人负责模块，且只使用公开文档与 CLI 提示；不得表述为真实第三方/外组测试。
> 归档时间：2026-12-23（D7）；被测版本：主口径 `main @ 448e079`（干净克隆 + `mkdir out`），补充表 `v1.0 @ 3eaffff`（全新浅克隆）；清单版本 `tests/cross_test_checklist.md` v12。
> 口径：Issue #78 裁定——主口径 **CT-001~CT-020**；清单 v8 的 CT-001~CT-027 降为**补充表 v8-CT-001~CT-027**（引用写“补充表 v8-CT-xxx”）。

## 1. 主口径 CT-001~CT-020（Issue #78 §2，各成员本人执行）

| 编号 | 执行人（被测对象） | 主题 | 检查项 | 结论 | 证据 / 备注 |
|---|---|---|---:|---|---|
| CT-001 | 马法镇（主窗口/`plugin_core`） | 两页闭环①：简支全跨均布（V-001） | 34/34 | **P** | 极值与闭式解误差 ≤1e-12，CSV 逐格一致 |
| CT-002 | 马法镇（主窗口/`plugin_core`） | 两页闭环②：悬臂自由端集中力（V-003） | 31/32（整改前） | **F → 已整改复验通过** | 发现 **BUG-023**（#86）；PR #90/#91 整改后 `V_min = 0 N @ x = 20.00 m（突变另一侧约定值，README DC-03）`，复验 9/9 |
| CT-003 | 马法镇（主窗口/`plugin_core`） | `-uismoke` 4 用例 | 11/11（构建机产物复核） | **阻塞** | 本机无 Qt 5.14.2/MSVC/FastCAE 构建树；构建机产物黑盒复核 11/11 |
| CT-004 | 马法镇（主窗口/`plugin_core`） | `-nogui` 无界面回归 | 5/5（等价 CLI + 构建机产物复核） | **阻塞** | 等价 `solve.py` 与 fixtures 一致；构建机 `nogui_res.json` 与 fixtures 一致 |
| CT-005 | 马法镇（主窗口/`plugin_core`） | 异常输入提示 | 10/10 | **P** | 退出码/错误码/字段路径/中文提示符合 05 手册；无 Traceback |
| CT-006 | 王嘉程（`model_solver` CLI） | `solve.py` 基本契约 | 7/7 | **P** | 两 fixtures 与 `fixtures/res_*.json` 逐字段一致（忽略 `elapsed_ms`） |
| CT-007 | 王嘉程（`model_solver` CLI） | `beam_fem` + `meta.error` + 收敛 | 9/9 | **P** | V-001 `rel_err_w=1.901e-7`；V-002 `3.313e-12`；V-003 `2.351e-11`、`rel_err_V_extrema=4.545e-11`；p=4.00 |
| CT-008 | 王嘉程（`model_solver` CLI） | `n_points` 5~10001 / 缺省 101 / 非法值 | 20/20 | **P** | 合法/缺省/9 个非法值 rc=2 + `E_INVALID_VALUE` |
| CT-009 | 王嘉程（`model_solver` CLI） | 集中力 `x` 边界与支座容差（2e-11） | 19/19 | **P** | `x=0/L`、`1e-11/2e-11` 零响应；`2.1e-11` 起解析/FEM 一致；越界 → `E_INVALID_LOAD_X` |
| CT-010 | 王嘉程（`model_solver` CLI） | 异常退出与错误处理 | 42/42 | **P** | 坏 JSON/缺文件 → 顶层 `E_INVALID_JSON`；缺字段 → `E_MISSING_FIELD`；`continuous` → `E_UNSUPPORTED_TYPE`；输出目录不存在 → rc=3（O-01 复现） |
| CT-011 | 黄训涛（`post_export`） | 正常导出 | 78/78 | **P** | rc=0、6 文件；CSV 无 BOM、CRLF、表头 `x,M,V,w,sigma`、12 行 |
| CT-012 | 黄训涛（`post_export`） | 顶层 `ok=false` | 6/6 | **P** | rc=2、`E_TOP_LEVEL_NOT_OK`、不建目录 |
| CT-013 | 黄训涛（`post_export`） | 部分成功（LC1 导出、LC2 跳过） | 11/11 | **P** | LC1 6 文件、LC2 跳过、rc=2 |
| CT-014 | 黄训涛（`post_export`） | 结果文件不存在 | 6/6 | **P** | rc=2、`E_FILE_NOT_FOUND`、不建目录 |
| CT-015 | 黄训涛（`post_export`） | 数组不等长 | 5/5 | **P** | rc=2、警告跳过、不建目录 |
| CT-016 | 王鹏博（`ui_params`） | `--spec` 合法输入 | 3/3 | **P** | `spec_valid_form.json` → rc=0、`--check` 0、`report.ok=true`、`n_points=21`（int） |
| CT-017 | 王鹏博（`ui_params`） | 缺字段 | 7/7 | **P** | rc=2、`E_MISSING_FIELD`/`E_INVALID_VALUE`、中文逐项、不写/不覆盖文件 |
| CT-018 | 王鹏博（`ui_params`） | `L/b/h/E≤0`、`nu` 越界、多问题一次列出 | 8/8 | **P** | 各非法值 rc=2、`E_INVALID_VALUE`；`spec_invalid_common.json` 一次列出 12 项 |
| CT-019 | 王鹏博（`ui_params`） | `q/P≤0`、`x` 越界 | 6/6 | **P** | `q/P≤0` → `E_INVALID_VALUE`；`x=-1/25` → `E_INVALID_LOAD_X` |
| CT-020 | 王鹏博（`ui_params`） | 重复 id、非法 id、Web/表单行为 | 8/8 | **P** | 重复 `LC1` → `cases[1].id`；非法 id → rc=2；`--form-spec`/`--case-map` 正常 |

- **主口径汇总**：20 条，**P 17 / F 1（BUG-023，已整改关闭）/ 阻塞 2（CT-003/004，构建机复核闭环）**；执行 18 条，通过率 17/18 = 94.4%（阻塞不计入分母）；新缺陷 1 条（BUG-023 #86）。
- **杨喆抽查复核**（`tests/evidence/cross_test_2026-12-22_sim/main_spotcheck/`）：CT-001、CT-006、CT-011、CT-016 复跑 **4/4 与记录一致**。

### 主口径证据目录（各角色，均已合入）

| 执行人 / 段 | 证据目录 | 合入 PR |
|---|---|---|
| 马法镇 CT-001~005 | `ui_params/evidence/d5_ct_mainwindow/`（`CT_REPORT.md`、`results.json`、`transcripts/`、`panels/`、`build_machine_ref/`） | PR #87（`6347679`） |
| 王嘉程 CT-006~010 | `post_export/evidence/d5_sim_external_model_solver/`（`CT_REPORT.md`、`ct_results.json`、`transcripts/`、`inputs/`、`outputs/`） | PR #88（`7f64cbb`） |
| 黄训涛 CT-011~015 | `model_solver/evidence/d5_sim_external/post_export/`（`CT_REPORT.md`、`ct_results.json`、`transcripts/`、`outputs/`、`screenshots/`：`CT-011_015_summary.png`、`LC1_M.png`、`LC1_V.png`、`LC1_w.png`、`LC1_sigma.png`） | PR #84（`07f5899`） |
| 王鹏博 CT-016~020 | `plugin_core/evidence/d5_sim_external/ui_params/`（`CT_REPORT.md`、`ct_results.json`、`transcripts/`、`inputs/`、`outputs/`、`v8_align_results.json`） | PR #79（`1828c8c`） |
| 杨喆抽查 | `tests/evidence/cross_test_2026-12-22_sim/main_spotcheck/`（`logs/ENV.txt`、`logs/CT-001/006/011/016.txt`、`summary.json`） | PR #81 |

## 2. 补充表 v8-CT-001~CT-027（补充交叉执行记录，非主表）

| 指标 | 数值 |
|---|---|
| 执行用例数 | 27（v8-CT-001~CT-027，无阻塞） |
| 通过 / 失败 / 阻塞 | **27 / 0 / 0**（100.0%） |
| 类型覆盖 | 数值正确性 5、边界值 5、异常 4、接口与集成 6、功能 6、性能/边界 1 |
| 新发现缺陷 | 0 |
| 执行归属 | 杨喆统一脚本化执行留痕（14:42~14:44，本机 `out/sim_ext`）、各成员复核确认 |
| 抽查复现 | 杨喆独立第二份全新 `v1.0` 克隆复跑 v8-CT-001/006/011/016 **4/4 一致**（`spotcheck.txt/json`） |
| 组长复核 | `v1.0` 复跑 v8-CT-001~007 7/7 P（`plugin_core/evidence/d5_sim_external/v8_wpb_ct001_007/`）；ui_params 相关 4 条 4/4（`.../ui_params/v8_align_results.json`） |

- 证据：`tests/evidence/cross_test_2026-12-22_sim/`（`README.md`、`ENV.txt`、`CT-001.txt`~`CT-027.txt`、`summary.json`、`spotcheck.txt/json`、`known_v10_defects.txt`、`issue_draft.md`）。

## 3. 相关截图与图像证据索引

| 类别 | 路径 |
|---|---|
| 主窗口两页闭环 / `-uismoke`（构建机 D6/v2.0） | `plugin_core/evidence/d6/uismoke/gui_simply_uniform.png`、`gui_cantilever_tip.png`、`gui_invalid_input.png`、`gui_post_fail.png`、`ui_smoke_report.json` |
| D5 收尾构建机复跑 | `plugin_core/evidence/d5_regression/final_d5/uis/gui_*.png` |
| `post_export` 导出图（CT-011~015） | `model_solver/evidence/d5_sim_external/post_export/screenshots/CT-011_015_summary.png`、`LC1_M.png`、`LC1_V.png`、`LC1_w.png`、`LC1_sigma.png` |
| `post_export` 正常/异常/稳定性图（D3） | `post_export/evidence/d3_r002/*.png`、`post_export/evidence/d3_r003/*.png` |
| 数值收敛与位置边界 | `model_solver/evidence/d5_numeric/figures/fig1_v001_convergence.png`、`fig2_position_boundary.png` |
| 主口径抽查原始输出（文本） | `tests/evidence/cross_test_2026-12-22_sim/main_spotcheck/logs/CT-001.txt` 等 4 份 + `ENV.txt` |
