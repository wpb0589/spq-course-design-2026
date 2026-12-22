# D5 集中测试工作记录（组长：组织、回归、模拟外组测试与缺陷分派）

- 日期：2026-12-22（D5）
- 被测版本：D5 基线 `main` @ `448e079`（D4 整改全部合入）；D5 收尾核对基线 `main` @ `7f64cbb`（合入 PR #85/#83/#81/#82/#87/#88，仅新增证据/文档/验证脚本，未改被测业务代码）；**D5 最终基线 `main` @ `de86116`**（合入整改 PR #90/#91/#89，BUG-023 与 O 项闭环，全量 168/168）；对照 `v1.0` tag @ `3eaffff`（D3 交付基线，补充表 v8 的被测版本）
- 记录人：王鹏博（组长）　测试汇总：杨喆（测试与质量度量）
- 说明：本文件是 D5 集中测试的**组织记录与组长执行证据**（供 `docs/03_软件测试报告.md`、`docs/04_软件质量改进报告.md` 引用）；`docs/03` v0.2、`docs/04` v0.2 由杨喆主笔成稿（PR #81 修订版 `28c889a`，已 Approve 合入 `6701db0`）。
- **统稿口径（2026-12-22 组长裁定）**：D5 分工与 CT 编号**以 Issue #78 §2 为准（CT-001~CT-020，按被测模块分工）**；杨喆清单 v8 的“不测本人模块”CT-001~CT-027 与之冲突，**仅作补充交叉执行记录保留（引用写“补充表 v8-CT-xxx”）**；杨喆已按此口径修订为清单 v9 并同步 `docs/03`、`docs/04`、Issue #80。

## 1. 测试范围与基线

| 项目 | 内容 |
|---|---|
| 测试范围 | 全量自动化回归（`tests` 60、`ui_params` 66、`post_export` 38，合计 164 条）+ 求解器回归/驱动/收敛脚本 + 主窗口 `-uismoke`/`-nogui` + D5 模拟外组交叉测试（**主口径 Issue #78 §2：CT-001~CT-020**，四人按模块分工；杨喆清单 v8 的 CT-001~CT-027 作为补充交叉执行记录） |
| 组织方式 | **不找真实外组，组内成员扮演外组互测**（组内模拟外组测试，**非真实第三方**）；`docs/03_软件测试报告.md`、`docs/04_软件质量改进报告.md` 均已如实写明 |
| 缺陷编号 | D5 新缺陷从 **BUG-023** 续编（D4 已用至 BUG-022；BUG-003/004 等已知缺陷不重复登记） |
| 对照基线 | `v1.0` tag @ `3eaffff`：`tests` 53 / `ui_params` 60 / `post_export` 31 = 144/144（`tests/evidence/v1.0_baseline.md`） |
| 跟踪 Issue | #78（D5 组织/汇总，已关闭）；#80（杨喆 D5 汇总，已关闭）；#86（BUG-023，**已整改关闭**）；PR #79（本记录，已合入 `1828c8c`）、PR #81（清单 v9 + 03/04 v0.2，已合入 `6701db0`）、PR #82/#83/#85/#87/#88（回归与 CT 证据，已合入）、**PR #90（黄训涛，BUG-023 主责整改 + O-01/O-MS-02/03，`f9f1dbf`）、PR #91（王嘉程，BUG-023 协同整改 + 05 v0.3，`ef72709`）、PR #89（杨喆，O-02 闭环 + 清单 v10，`de86116`）** |

## 2. 群消息（2026-12-22 14:45 发全员，可直接复制）

```text
【D5 集中测试安排（2026-12-22）】
- 被测版本：main @ 448e079（D4 整改全部合入）；对照 v1.0 tag @ 3eaffff。
- 全量基线：tests 60 / ui_params 66 / post_export 38 = 164/164（杨喆已复跑，组长已复核，证据 tests/evidence/d5_*、plugin_core/evidence/d5_regression/）。
- 组织方式：不找真实外组，自己人扮演外组互测（组内模拟外组测试，非真实第三方）；03 报告如实写明。
- 角色与 CT 编号段（D5 模拟外组 CT 表，CT-001~CT-020；与 tests/cross_test_checklist.md v7 的 CT-001~027 分表编号，互不混用）：
  · 马法镇：测主窗口 / plugin_core，CT-001~CT-005
  · 王嘉程：测 model_solver，CT-006~CT-010
  · 黄训涛：测 post_export，CT-011~CT-015
  · 王鹏博：测 ui_params，CT-016~CT-020
  · 杨喆：抽查复核各角色证据，汇总 CT/BUG 清单并回填 Issue #78
- 规则：只用 README、05 操作说明、--help 与程序提示判定期望；不读被测模块源码、不询问作者；真实执行，保留命令/输入/期望/实际/退出码与截图或日志（证据放各人目录或 tests/evidence/）。
- 缺陷：当天发现当天登记 Issue，标题“BUG-xxx [模块] 简述”，编号从 BUG-023 续编，标签 类型:缺陷 + 严重程度:* + 阶段:D5，指派责任人；不重复登记已知缺陷（BUG-003/004 等）。
- 时间表：
  14:45 发令（本条）→ 14:45~15:00 全员同步 main 并跑各自回归（基线 164/164）
  → 15:00 杨喆发布 D5 模拟外组 CT 表与记录模板
  → 15:00~16:00 模拟外组互测（4 人各 5 条 CT）+ 杨喆抽查复核
  → 16:00~16:20 发现即登记 BUG-023+ Issue
  → 16:20~16:40 全员回归结果 + CT/BUG 汇总到组长（杨喆汇总，回填 Issue #78）
  → 16:40~17:10 组长核对全量回归实际通过数与 CT/BUG 清单，逐条定责任人/严重程度/整改期限，落 Issue，发“D5 缺陷分派表”（D6 派工依据）
  → 17:10~17:50 缺陷修复与复验（当日可修当日闭环）
  → 18:00 退出条件核对，宣布进 D6。
- 纪律：不替别人改代码，只改本人负责目录；组长只改 plugin_core/ 与组长维护的 docs/ 公共文档。
- 请各位收到后回“收到”，并在自己节点完成后在 Issue #78 回帖证据路径。
```

> **口径裁定（2026-12-22，组长）**：杨喆 14:40 通过 PR #81 发布的清单 v8 按“不测本人模块”将 CT 编号段定为王鹏博 CT-001~CT-007、马法镇 CT-008~CT-014、王嘉程 CT-015~CT-019、黄训涛 CT-020~CT-027，与本 Issue #78 §2 的模块分工口径（马法镇 CT-001~005、王嘉程 CT-006~010、黄训涛 CT-011~015、王鹏博 CT-016~020）**编号段重叠、含义不同**。经核对：**D5 统稿以 Issue #78 §2 为准**（CT-001~CT-020）；v8 的 CT-001~CT-027 仅作补充交叉执行记录保留，引用时须加“补充表 v8-CT-xxx”，不得与主表混用；组长在 PR #79 / PR #81 中“主表以 v8 为准、组长复核改记 L-CT”的表述**撤回**，组长 `ui_params` 复核恢复记作 **CT-016~CT-020**。`docs/03`、`docs/04`、清单 v8、Issue #80 由杨喆按 Issue #78 口径修订。

## 3. 时间表与节点跟踪

| 时间 | 节点 | 责任 | 状态（截至 15:40，D5 收尾） |
|---|---|---|---|
| 14:40 | 发布清单 v8 并脚本化执行 CT-001~CT-027、抽查复现 | 杨喆 | 已完成并按组长口径修订为 **v9**（PR #81 `28c889a`，已合入 `6701db0`）：5.1 主口径 CT-001~020 + 5.2 补充表 v8-CT-001~027（27/27 P，如实写明“杨喆统一脚本化执行留痕、各成员复核确认”）；主口径抽查 CT-001/006/011/016 **4/4 一致** |
| 14:45 | 群内发令：范围、时间表、角色与 CT 编号段、规则 | 王鹏博 | 已发（文本见第 2 节）；CT 段以 Issue #78 §2 为准 |
| 14:45–15:00 | 全员同步 `main` 并跑各自回归（基线 164/164） | 全员 | 已完成：组长 164/164；马法镇 164/164 + 表单 59/59（PR #83 已合入）；黄训涛 164/164 + 数值 116/116（PR #82 已合入）；王嘉程 164/164 + 链路 93/93（PR #85 已合入）；杨喆基线 164/164 |
| 14:41–15:00 | 组长模拟外组测 `ui_params`（CT-016~CT-020） | 王鹏博 | 已完成：主表 32/32（CT-016~CT-020），另按 v8 原命令复跑 4/4 作补充（第 6 节） |
| 15:00–16:00 | 模拟外组互测（CT-001~CT-020）与证据回填 | 全员 | 已完成 4/4：黄训涛 CT-011~015 **5/5 P**（106/106，PR #84）；王鹏博 CT-016~020 **5/5 P**（32/32）；马法镇 CT-001~005 **P 2 / F 1 / 阻塞 2**（CT-002 登记 BUG-023；CT-003/004 本机无 Qt/MSVC 标阻塞，构建机产物复核 11/11、5/5，组长构建机复跑 `-uismoke` 4/4、`-nogui` 一致，PR #87）；王嘉程 CT-006~010 **5/5 P**（97/97，PR #88 已合入 `7f64cbb`）；杨喆主口径抽查 **4/4 一致** |
| 16:00–16:20 | 发现即登记 BUG-023+ Issue（当天发现当天登记） | 发现人 / 杨喆 | 已完成：**BUG-023**（#86，马法镇 CT-002，低，黄训涛主责/王嘉程协同，期限 2026-12-23）；观察项 O-01/O-02/O-MS-01~03 不单独开 BUG |
| 16:20–16:40 | 全员回归结果 + CT/BUG 汇总到组长 | 杨喆 | 已完成：回归全员 164/164 一致；CT/BUG 汇总见 Issue #78 §7、Issue #80、`docs/03`/`docs/04` v0.2（PR #81 已合入） |
| 16:40–17:10 | 组长核对回归通过数与 CT/BUG 清单，定责任人/严重程度/期限，落 Issue，发“D5 缺陷分派表” | 王鹏博 | **已完成**：最终 `main @ 7f64cbb` 复跑 164/164（`6347679` 首轮 + `7f64cbb` 复跑）、RG 5/5、driver 12/12、`-uismoke` 4/4、`-nogui` 一致；各角色证据脚本复跑一致（第 5、8 节）；Issue #78 §7/§8 定稿；分派表与发群稿见第 9 节 |
| 17:10–17:50 | 缺陷修复与复验 | 责任人 | D6 首日执行：BUG-023 黄训涛主责、王嘉程协同，期限 2026-12-23 提交整改 PR 并复验关闭；O-01/O-02/O-MS-02/O-MS-03 按分派表在 D6 前闭环 |
| 18:00 | 退出条件核对，宣布进 D6 | 王鹏博 | **已确认满足，宣布进入 D6**（第 10 节） |

## 4. 模拟外组角色、CT 编号段与规则（统稿以 Issue #78 §2 为准）

**（1）主口径：Issue #78 §2 分工（统稿、`docs/03`/`docs/04` 与对外材料一律采用）**

| 模拟外组角色 | 被测对象 | CT 编号段 | 条数 | 执行/回填 | 证据 |
|---|---|---|---:|---|---|
| 马法镇 | 主窗口 / `plugin_core` | CT-001~CT-005 | 5 | **P 2 / F 1 / 阻塞 2**（CT-003/004 本机无 Qt/MSVC 构建树标阻塞，构建机产物复核 11/11、5/5；组长构建机复跑 `-uismoke` 4/4、`-nogui` 一致）；新 BUG 1（BUG-023） | `ui_params/evidence/d5_ct_mainwindow/`（PR #87，已合入 `6347679`） |
| 王嘉程 | `model_solver` | CT-006~CT-010 | 5 | **5/5 P**（97/97，新 BUG 0，观察项 O-MS-01~03） | `post_export/evidence/d5_sim_external_model_solver/`（PR #88，已合入 `7f64cbb`） |
| 黄训涛 | `post_export` | CT-011~CT-015 | 5 | **5/5 P**（106/106），新 BUG 0 | `model_solver/evidence/d5_sim_external/post_export/`（PR #84，`07f5899`） |
| 王鹏博（组长） | `ui_params` | CT-016~CT-020 | 5 | **5/5 P**（32/32），新 BUG 0 | `plugin_core/evidence/d5_sim_external/ui_params/`（PR #79） |
| 杨喆 | 抽查复核 | — | — | 主口径抽查 **CT-001/006/011/016 复跑 4/4 一致**（`main @ 0f13f68` 全新克隆） | `tests/evidence/cross_test_2026-12-22_sim/main_spotcheck/`（PR #81，已合入） |
| **合计** | — | CT-001~CT-020 | 20 | **执行 18：P 17 / F 1（通过率 17/18 = 94.4%）；阻塞 2（构建机复核通过 2/2）**；新 BUG 1（BUG-023） | — |

**（2）补充记录：杨喆清单 v8（`tests/cross_test_checklist.md` v8 → 已修订为 v9，PR #81 `28c889a`，已合入 `6701db0`）——与主口径冲突，不并列为主表**

| 执行人（v8 角色） | 负责模块（不得测） | v8 CT 编号段 | 条数 | v8 结果 | 与 Issue #78 主口径的关系 |
|---|---|---|---:|---|---|
| 王鹏博 | `plugin_core`、FastCAE 集成 | v8-CT-001~007 | 7 | 7/7 P | 组长已按 v8 原命令在 `v1.0` 复跑 7/7；主口径对应 CT-016~020（ui_params） |
| 马法镇 | `ui_params` | v8-CT-008~014 | 7 | 7/7 P | 主口径对应 CT-001~005（plugin_core） |
| 王嘉程 | `post_export` | v8-CT-015~019 | 5 | 5/5 P | 主口径对应 CT-006~010（model_solver） |
| 黄训涛 | `model_solver` | v8-CT-020~027 | 8 | 8/8 P | 主口径对应 CT-011~015（post_export，本人已按主口径实跑 5/5 P） |
| 杨喆 | `tests`（组织/抽查/汇总） | 不分配 | — | 抽查 4/4 一致 | 抽查 4/4 一致；过程合规问题见第 7 节 |

**（3）口径冲突的处理**

- 两表 CT 编号段重叠、含义不同，**统稿以 Issue #78 §2 为准（CT-001~CT-020）**；组长此前“主表以 v8 为准、组长复核改记 L-CT”的表述撤回，组长 `ui_params` 复核恢复记作 **CT-016~CT-020**。
- v8 的 CT-001~CT-027 作为补充交叉执行记录保留在 PR #81 / Issue #80；引用时必须写“**补充表 v8-CT-xxx**”，不得与主表 CT-xxx 混用；`docs/03`、`docs/04` 与清单 v8 由杨喆按 Issue #78 口径修订（或明确标注为补充并给出映射）。
- 黄训涛已按 Issue #78 分工以本人环境实跑 CT-011~CT-015（PR #84，5/5 P，106/106 检查项）；其 v8-CT-020~027 段不属其主口径任务，以 Issue #78 为准。

规则：
1. 只用 README（根 `README.md` 与各模块 README）、05 操作说明、`--help`、`--form-spec` 与程序提示判定期望；**不读被测模块源码、不询问作者**。
2. 真实执行，记录命令、输入、期望/实际、退出码与证据路径（截图/日志）。
3. 发现问题**当天登记** Issue（`BUG-023` 起，标签 `类型:缺陷` + `严重程度:*` + `阶段:D5`，指派责任人）；已知缺陷不重复登记。
4. 只改本人负责目录；组长只改 `plugin_core/` 与组长维护的 `docs/` 公共文档，不替别人改代码。
5. 编号引用：对外材料（`docs/03`、`docs/04`、答辩）**以 Issue #78 的 CT-001~CT-020 为准**；引用补充表时写“补充表 v8-CT-xxx”。

## 5. 组长回归结果（`main` @ `448e079`，2026-12-22）

证据目录：`plugin_core/evidence/d5_regression/`（命令与输出可复跑）。

| 项目 | 命令 | 结果 | 证据文件 |
|---|---|---|---|
| 全量回归 | `python tests/report_export.py --repeat 3 --all-suites --label main@448e079` | `tests` **60/60**、`ui_params` **66/66**、`post_export` **38/38** = **164/164**（通过率 100.0%）；两子套件 `retried=false`；V-001~V-003 误差 analytic ≤6.40e-13、beam_fem ≤4.55e-11；批量 4/4 通过、平均 190.395 ms | `d5_regression_report.{json,md}` |
| 求解器回归 | `python model_solver/verify_regression.py` | RG-01~RG-05 **5/5** 通过 | `verify_regression.json` |
| 驱动调用验收 | `python model_solver/verify_driver_call.py` | **12/12** 通过 | `verify_driver_call.json` |
| 收敛性验证 | `python model_solver/verify_convergence.py` | 与 `verification_report.json` 一致 | `verify_convergence.json` |
| 主窗口冒烟 | `AppBeamBridge.exe -uismoke plugin_core/evidence/d5_regression/uismoke` | 退出码 0、`ok=true`，4/4 用例（`simply_uniform`/`cantilever_tip` `post_rc=0`、`preset_source=form-spec`、`preset_match_spec=true`；`post_fail` `post_rc=3`；`invalid_input` 拒绝且不写 `req.json`） | `uismoke/ui_smoke_report.json`、`gui_*.png`、`uismoke_stdout.txt` |
| 无界面回归 | `AppBeamBridge.exe -nogui -in fixtures/req_simple_uniform.json -out ...` | 退出码 0，与 `fixtures/res_simple_uniform.json` 逐字段一致（忽略 `meta.elapsed_ms`） | `nogui_res.json`、`nogui_stdout.txt` |

结论：组长回归与杨喆 D5 基线（`tests/evidence/d5_baseline.md`、`d5_main_report.{md,json}`：164/164）一致；`main @ 448e079` 较 `3f00e68` 仅多文档/收尾提交（PR #74/#75/#76/#70 等），代码与用例未变。

### 5.1 最终 `main`（`7f64cbb`）合入后复核（第 ④ 步核对用）

PR #85/#83/#81/#82/#87/#88 合入后（仅新增文档、证据与验证脚本，未改被测业务代码），组长在 `main @ 6347679` 与最终 `main @ 7f64cbb` 独立工作树复跑（`7f64cbb` 相对 `6347679` 仅新增 PR #88 的 05 文档与 CT-006~010 证据目录），证据 `plugin_core/evidence/d5_regression/final_main/`（`suites.log` / `suites_7f64cbb.log`）：

| 项目 | 命令 | 结果 | 证据 |
|---|---|---|---|
| 全量回归 | `python -m unittest discover -s tests` / `ui_params/tests` / `post_export/tests -t .` | `tests` **60/60**、`ui_params` **66/66**、`post_export` **38/38** = **164/164** OK | `suites.log` |
| 求解器回归 / 驱动调用 | `verify_regression.py` / `verify_driver_call.py` | **5/5** / **12/12** | `suites.log` |
| 主窗口冒烟 | `AppBeamBridge.exe -uismoke out/uis` | 退出码 0、`ok=true`，4/4 用例（`post_rc=0,0,3,-1`） | `ui_smoke_report.json`、`uismoke/gui_*.png` |
| 无界面回归 | `AppBeamBridge.exe -nogui -in fixtures/req_simple_uniform.json -out ...` | 退出码 0，与 `fixtures/res_simple_uniform.json` 逐字段一致（忽略 `meta.elapsed_ms`） | `nogui_res.json`、`nogui_stdout.txt` |
| 各角色证据脚本复跑 | `ui_params/evidence/d5_form_regression/run_form_regression.py`；`ui_params/evidence/d5_ct_mainwindow/run_ct.py`；`model_solver/verify_d5_numeric.py`；`post_export/evidence/d5_regression/run_d5_regression.py`；`model_solver/evidence/d5_sim_external/post_export/run_ct.py` | 表单 **59/59**；CT-001~005 **P 2/F 1/阻塞 2**（34/34、31/32、11/11、5/5、10/10）；数值 **116/116**；后处理链路 **93/93**；post_export CT **5/5 P** | `evidence_rerun.log` |
| 王嘉程 CT-006~010 证据 | `post_export/evidence/d5_sim_external_model_solver/run_ct.py` | **97/97**（组长在 PR #88 `70a1c8d` 工作树复跑 97/97；`6347679..7f64cbb` 仅 05 文档与证据目录，未改被测代码） | PR #88（`7f64cbb`） |

说明：CT-003/CT-004 在马法镇本机因无 Qt 5.14.2/MSVC/FastCAE 构建树标阻塞（不计通过率分母）；组长在构建机 `main @ 6347679` 实跑 `-uismoke` 4/4 `ok=true`、`-nogui` 与 fixtures 一致，**阻塞项已由构建机实跑闭环**，马法镇报告中的产物复核（11/11、5/5）与构建机实跑结果一致。

## 6. 组长模拟外组复核：`ui_params`（CT-016~CT-020；补充表 v8 对齐复核另列）

- 测试人：王鹏博（组长，**模拟外组**身份；**组内模拟外组测试，非真实第三方**）
- 依据：`ui_params/README.md`、`python ui_params/req_cli.py --help`、`python ui_params/param_ui.py --help`、`--form-spec` 输出与 CLI/Web 中文提示（不读 `ui_params/` 源码、不询问作者）
- 证据目录：`plugin_core/evidence/d5_sim_external/ui_params/`
  - 汇总：`CT_REPORT.md`（主表 CT-016~CT-020 共 32 项 + 补充表 v8 对齐 4 项逐条：输入/命令/期望/实际/结论/证据）、`ct_results.json`、`v8_align_results.json`
  - 输入：`inputs/`（18 份构造 JSON）；输出：`outputs/`；终端记录：`transcripts/`；复跑脚本：`run_ct.py`（主表，`main`）、`run_ct_v8_align.py`（v8 对齐，`v1.0` 克隆）、`build_report.py`
- 主表被测版本：`main` @ `448e079`；补充表 v8 对齐复核：全新浅克隆 `v1.0` @ `3eaffff`（与清单 v8 一致）

主表（CT-016~CT-020，`main @ 448e079`）：

| 复核编号 | 覆盖内容 | 检查项 | 结果 | 关键实测 |
|---|---|---|---|---|
| CT-016 | `--spec` 合法输入 | 3 | 通过 | `spec_valid_form.json`（字符串数值 `"20"`/`"3e10"`/`"21"`）→ 退出码 0、`--check` 0、`report.ok=true`、`n_points=21`（int）；最小表单（省略 `schema_version`/`solver`，悬臂 `nu=0`、`x=0`）→ 补全 `schema_version=1.0`、默认 `analytic/101`；`valid_boundary.json`（`x=0`/`x=L`/`nu=0`/`n_points=5`）→ 退出码 0、`--check` 0 |
| CT-017 | 缺字段 | 7 | 通过 | 缺 `bridge`、缺 `bridge.E`、缺 `cases`、`cases=[]`、工况缺 `kind`、`uniform` 缺 `q`、`point` 缺 `P/x`：均退出码 2、`E_MISSING_FIELD`/`E_INVALID_VALUE`、中文逐项、不写/不覆盖目标文件（哨兵校验）、`report.ok=false` |
| CT-018 | `L/b/h/E≤0`、`nu` 越界、多问题汇总 | 8 | 通过 | `L=0`、`b=-0.3`、`h=0`、`E=0`、`nu=0.5`、`nu=-0.1`、`E="abc"`：均退出码 2、`E_INVALID_VALUE` 指向对应字段；`spec_invalid_common.json` 一次列出 **12 项**问题（含 `E_INVALID_LOAD_X`） |
| CT-019 | `q/P≤0`、`x` 越界 | 6 | 通过 | `q=0`/`q=-5000`/`P=0`/`P=-100` → 退出码 2、`E_INVALID_VALUE`；`x=-1`/`x=25 (L=20)` → 退出码 2、`E_INVALID_LOAD_X`；均不写/不覆盖文件 |
| CT-020 | 重复 id、非法 id、Web/表单行为 | 8 | 通过 | 重复 `LC1` → `E_INVALID_VALUE` 指向 `cases[1].id`；`id="bad id"`/17 位/`"LC1\n"` → 退出码 2；`--form-spec` 元数据齐全；`--case-map` 显示名与无 `name` 回退 `id`；`continuous` → `E_UNSUPPORTED_TYPE`；`param_ui.py`：`/api/bootstrap` 200、`GET /` 200 含表单、`/api/validate` 合法 `ok=true`/非法 4 项中文逐项/仅 `x=25>L` 报 `E_INVALID_LOAD_X`、`/api/export` 非法不写文件/合法写出合法 `req.json` |

**补充表 v8 对齐复核（按杨喆清单 v8 中涉及 `ui_params` 的 4 条原命令，在全新 `v1.0` 克隆上复跑，4/4 通过；仅作补充记录，不改变主口径）：**

| 补充表 v8-CT | 命令/输入 | 期望 | 实测 | 结论 |
|---|---|---|---|---|
| v8-CT-020 | `req_cli.py --preset combo --out out/ct020_req.json`；再 `--check` | 两条命令退出码 0；`req.json` 含 LC1~LC4 | rc=[0, 0]；cases=LC1~LC4 | P |
| v8-CT-024 | `req_cli.py --spec ui_params/examples/invalid_multi_errors.json --out out/ct024_req.json` | 退出码 2；6 条中文逐项（含 `E_INVALID_VALUE`/`E_INVALID_LOAD_X`）；不生成 `req.json` | rc=2；issues=6；codes=`E_UNSUPPORTED_TYPE, E_INVALID_VALUE×3, E_INVALID_LOAD_X, E_INVALID_VALUE`；`req_exists=False` | P |
| v8-CT-025 | `python -X utf8 ui_params/req_cli.py --form-spec > out/ct025_form_spec.json` | 退出码 0；合法 UTF-8 JSON；键与约束齐全 | rc=0；9188 字节合法 UTF-8；`bridge_types`=3、`bridge_fields`=5、`case_kinds`=2、`solver_methods`=2、`n_points` 5~10001 默认 101、id 1~16、`0≤nu<0.5` | P |
| v8-CT-026 | `req_cli.py --spec ui_params/examples/d3_form_strings.json --out out/ct026_req.json --report out/ct026_report.json`；再 `--case-map out/ct026_req.json` | 两条命令退出码 0；`report` 含 `ok/issues/summary/cases/case_map` 且 `ok=true`、`issues=[]`；`LC1→全跨均布`、`LC2→LC2` | rc=[0, 0]；`report.ok=True`、`issues=[]`、键齐全；`case_map={'LC1': '全跨均布', 'LC2': 'LC2'}` | P |

**结果：主表 CT-016~CT-020 共 32/32 通过，补充表 v8 对齐复核 4/4 通过（合计 36/36 项检查），本段新发现缺陷 0（BUG-023 由马法镇在 CT-002 登记，见第 8、9 节）。**

观察（非缺陷，备查）：
- Web 表单 `/api/validate` 在 `L` 本身非法（如 `L=-5`）时只报 `bridge.L`，不再展开该工况的 `x` 越界；`L` 有效时 `x=25>L` 单独报 `cases[0].x / E_INVALID_LOAD_X`。属依赖关系下的合理收敛。
- `--spec` 失败时目标文件不写/不覆盖（全部失败用例以哨兵文件核对内容未变）。
- 补充表 v8 对齐复核中 `--form-spec` 按清单要求使用 `python -X utf8` 重定向；默认 GBK 重定向问题与清单第 3 节说明一致。

## 7. 杨喆清单 v9 核对（补充记录）、过程合规闭环与各角色 CT 回填

**（1）杨喆汇总结果（PR #81 修订版 `28c889a`，已 Approve 合入 `6701db0`；Issue #80 已同步）**

- 清单 v9 5.1 主口径 CT-001~CT-020（Issue #78 §2，P 17 / F 1 / 阻塞 2，BUG-023 #86）；5.2 补充表 v8-CT-001~CT-027 非主表（引用写“补充表 v8-CT-xxx”）：`v1.0 @ 3eaffff` 全新浅克隆，**P 27 / F 0 / 阻塞 0**，通过率 100.0%；抽查复现 4/4 一致（`spotcheck.txt/json`）。
- 杨喆主口径抽查复核（`main @ 0f13f68` 全新克隆，`main_spotcheck/`）：**CT-001/006/011/016 复跑 4/4 与各角色记录逐项一致**。
- `docs/03_软件测试报告.md` v0.2、`docs/04_软件质量改进报告.md` v0.2 已按主口径重写第 5 节与缺陷统计（D5 新缺陷 BUG-023 计入，累计 23 条、22/23 关闭、高/中 6/6），均注明“**组内模拟外组测试（非真实第三方）**”。
- 观察项（编号只写“补充表 v8-CT-xxx”或“O-MS-xx”）：O-01（补充表 v8-CT-019，输出目录不存在时退出码 3、原因可读，但 stderr 后半句为 Python 英文异常，低，责任人黄训涛，D6 前中文化）；O-02（补充表 v8-CT-015，清单命令不带 `--out` 不落盘 JSON，低，责任人杨喆，D6 取数统一带 `--out`）；O-MS-01~03（王嘉程 CT-006~010 观察项，见第 9 节）。**不单独开 BUG**，记入 `docs/04` / 分派表跟踪。
- 已知缺陷：`v1.0` 上 BUG-003（非 ASCII id）、BUG-004（`meta` 非对象）仍可复现（`main` 已由 PR #61 修复），不在 CT 范围内，按已知缺陷备注、不重复登记。

**（2）过程合规（已闭环）**

- 组长核对发现：`tests/evidence/cross_test_2026-12-22_sim/` 中补充表 v8-CT-001~CT-027 的日志时间戳集中在 14:43:28~14:43:39、路径均在杨喆本机 `out/sim_ext/...`，即 27 条由杨喆在同一环境脚本化生成；而清单 v8 第 5 节与 Issue #80 曾将执行人标注为四名成员本人。**执行人归属与证据生成人不一致**。
- 闭环：杨喆在 PR #81 修订版（`28c889a`）的清单 v9 5.2 节、`docs/03` 第 5 节、`docs/04`、Issue #80 中已如实改写为“**27 条由杨喆统一脚本化执行留痕（14:42~14:44，本机 `out/sim_ext`）、各成员复核确认**”；主口径 CT-001~020 由各成员本人在本人环境实跑并给出模块证据目录（马法镇 PR #87、王嘉程 PR #88、黄训涛 PR #84、王鹏博 PR #79）。组长复验 PR #81 修订版通过并 Approve 合入，**过程合规问题关闭**。
- 组长另按 v8 原命令在 `v1.0` 复跑 v8-CT-001~007 **7/7 P**，证据 `plugin_core/evidence/d5_sim_external/v8_wpb_ct001_007/`。

**（3）黄训涛 CT-011~CT-015 回填（Issue #78 主口径，已完成）**

- 执行人：黄训涛（负责 `model_solver`，以模拟外组身份测 `post_export`，不测本人模块）；被测版本 `main @ 448e079`；只依据 `post_export/README.md` 与 `post_export.py --help`。
- 结果：**CT-011~CT-015 共 5 条全部 P（F 0 / 阻塞 0），检查项 106/106，新缺陷 0**。CT-011 正常导出（rc 0，6 文件、CSV 无 BOM/CRLF/表头 `x,M,V,w,sigma`，78/78）；CT-012 顶层 `ok=false`（rc 2、`E_TOP_LEVEL_NOT_OK`、不建目录，6/6）；CT-013 部分成功（LC1 导出 6 文件、LC2 跳过、rc 2，11/11）；CT-014 结果文件不存在（rc 2、`E_FILE_NOT_FOUND`、不建目录，6/6）；CT-015 数组不等长（rc 2、警告跳过、不建目录，5/5）。
- 证据：`model_solver/evidence/d5_sim_external/post_export/`（PR #84，`07f5899`）：`CT_REPORT.md`、`ct_results.json`、`transcripts/CT-011~CT-015.txt`、`outputs/`、`screenshots/`、`run_ct.py`。
- 组长核对：报告、证据与 Issue #78 §7 回填一致，**回填通过**；黄训涛明确按 Issue #78 分工执行，其 v8-CT-020~027 段不属主口径任务。组长在 `main @ 6347679` 复跑 `run_ct.py` **5/5 P**（`plugin_core/evidence/d5_regression/final_main/evidence_rerun.log`）。

**（4）马法镇 CT-001~CT-005 回填（Issue #78 主口径，已完成）**

- 执行人：马法镇（负责 `ui_params`，以模拟外组身份测主窗口/`plugin_core`）；干净克隆 `main @ 448e079`，依据 `docs/05_操作说明.md` 与 `plugin_core/README.md`；本机无 Qt 5.14.2/MSVC，未启动 `AppBeamBridge.exe`。
- 结果：**CT-001 P（34/34）、CT-002 F（31/32 → BUG-023 #86）、CT-003 阻塞（本机无 GUI 构建环境；构建机产物复核 11/11）、CT-004 阻塞（本机无 GUI 构建环境；等价 CLI + 构建机产物复核 5/5）、CT-005 P（10/10）**；执行 3 条 P 2 / F 1，阻塞 2 条不计通过率分母；**新缺陷 1：BUG-023（#86，低）**。
- 证据：`ui_params/evidence/d5_ct_mainwindow/`（PR #87，已合入 `6347679`）：`CT_REPORT.md`、`results.json`、`run_ct.py`、`transcripts/CT-001~005.txt`、`panels/`、`build_machine_ref/`。
- 组长核对：在 `main @ 6347679` 复跑 `run_ct.py` 结果一致（CT-001 P 34/34、CT-002 F 31/32、CT-003 阻塞 11/11、CT-004 阻塞 5/5、CT-005 P 10/10）；**阻塞项由组长在构建机 `main @ 6347679` 实跑 `-uismoke`（rc=0、`ok=true`、4/4）与 `-nogui`（与 fixtures 一致）闭环**，证据 `plugin_core/evidence/d5_regression/final_main/`。**回填通过**。

**（5）王嘉程 CT-006~CT-010 回填（Issue #78 主口径，已完成，PR #88 已合入 `7f64cbb`）**

- 执行人：王嘉程（负责 `post_export`，以模拟外组身份测 `model_solver` CLI）；被测代码 `main @ 448e079`（`448e079..0f13f68` 无改动）；依据 `model_solver/README.md`、`docs/data_contract.md`、`docs/05_操作说明.md`、`--help` 与中文提示。
- 结果：**CT-006~CT-010 共 5 条全部 P（F 0 / 阻塞 0），检查项 97/97，新缺陷 0**（CT-006 基本契约 7/7、CT-007 `beam_fem`+`meta.error`+收敛 9/9、CT-008 `n_points` 5~10001/缺省/非法 20/20、CT-009 集中力 `x` 边界与支座容差 19/19、CT-010 异常退出与错误处理 42/42）。观察项 O-MS-01~03（不单独开 BUG，见第 9 节）。
- 证据：`post_export/evidence/d5_sim_external_model_solver/`（PR #88，已合入 `7f64cbb`）：`CT_REPORT.md`、`ct_results.json`、`run_ct.py`、`inputs/`、`outputs/`、`transcripts/`。
- 组长评审：CT 证据通过；`docs/05_操作说明.md` v0.2 中 OBS-01 写成“非缺陷”与已登记 BUG-023（#86）冲突，要求修订为“取值按 DC-03 约定、摘要/SVG 位置标注矛盾登记 BUG-023 整改中”；王嘉程提交 `70a1c8d` 已按此对齐，组长复验并在 `70a1c8d` 工作树复跑 `run_ct.py` **97/97**，Approve 合入 `7f64cbb`。**回填通过**。

## 8. 全员 CT / BUG 汇总（Issue #78 主口径 CT-001~CT-020，定稿）

| 角色 | CT 段 | 执行 | P | F | 阻塞 | 新 BUG | 证据路径 / 合入状态 |
|---|---|---|---|---|---|---|---|
| 马法镇 | CT-001~CT-005 | 3 | 2 | 1 | 2 | 1（BUG-023 #86） | `ui_params/evidence/d5_ct_mainwindow/`（PR #87 已合入 `6347679`；检查项 34/34、31/32、11/11、5/5、10/10；阻塞项构建机实跑闭环） |
| 王嘉程 | CT-006~CT-010 | 5 | 5 | 0 | 0 | 0 | `post_export/evidence/d5_sim_external_model_solver/`（PR #88 已合入 `7f64cbb`；检查项 97/97；观察项 O-MS-01~03） |
| 黄训涛 | CT-011~CT-015 | 5 | 5 | 0 | 0 | 0 | `model_solver/evidence/d5_sim_external/post_export/`（PR #84 已合入 `0f13f68`；检查项 106/106） |
| 王鹏博（组长） | CT-016~CT-020 | 5 | 5 | 0 | 0 | 0 | `plugin_core/evidence/d5_sim_external/ui_params/`（PR #79；检查项 32/32） |
| **合计** | **CT-001~CT-020** | **18（+阻塞 2）** | **17** | **1** | **2** | **1（BUG-023）** | 执行 18 条通过率 **17/18 = 94.4%**；阻塞 2 条构建机实跑通过；检查项 **325/326**（马法镇 90/91、王嘉程 97/97、黄训涛 106/106、王鹏博 32/32；唯一未过为 CT-002 中与 BUG-023 相关的 1 项） |
| 杨喆（抽查复核） | CT-001/006/011/016 | 4 | 4 | 0 | 0 | — | `tests/evidence/cross_test_2026-12-22_sim/main_spotcheck/`（PR #81 已合入 `6701db0`）：4/4 与各角色记录一致 |
| 补充记录（非主表） | 补充表 v8-CT-001~CT-027 | 27 | 27 | 0 | 0 | 0 | `tests/evidence/cross_test_2026-12-22_sim/`（杨喆统一脚本化执行留痕、各成员复核确认，清单 v9 5.2 节） |
| 组长复核（补充） | 补充表 v8 对齐 4 条 + v8-CT-001~007 | 4 + 7 | 11 | 0 | 0 | 0 | `plugin_core/evidence/d5_sim_external/ui_params/`、`.../v8_wpb_ct001_007/` |

> 累计缺陷口径（与 `docs/03` v0.4、`docs/04` v0.4 一致）：BUG-001~BUG-023 共 23 条（高 0 / 中 6 / 低 17），`main` **23/23 已关闭（100%）**，高/中 6/6 关闭；D5 新增 1 条（BUG-023，低，**2026-12-22 整改复验关闭**，见第 11 节）。

## 9. D5 缺陷分派表（D6 派工依据）与发群稿

### 9.1 分派表（Issue #78 §8 定稿，逐条已落 Issue / 责任人 / 严重程度 / 期限）

| 编号 | 类型 | 模块 | 现象（复现命令/输入） | 严重程度 | 责任人 | 整改期限 | Issue / 跟踪 |
|---|---|---|---|---|---|---|---|
| **BUG-023** | 缺陷 | `model_solver`（主责）+ `post_export`（协同） | 悬臂自由端集中力（`req_cli.py --preset cantilever_tip` → `solve.py` → `post_export.py`）：`res.json` 的 `V` 序列 11 点恒 50000，但 `extrema.V_min=0`；`LC3_summary.txt`/`LC3_V.svg` 标 `V_min=0 @ x=0.00 m（采样点）` 与 `V[0]=50000` 自相矛盾；主窗口极值表 `V_min=0` 与 V 曲线不一致。不影响 M/w/sigma 主极值与 CSV | 低 | **黄训涛**（主责：确认自由端突变口径，使 `V_min` 与位置/序列一致并补单测）；**王嘉程**（协同：摘要/SVG 极值位置与取值口径一致，不得把 `extrema` 值与采样点 `argmin` 混用） | **2026-12-23（D6 首日）** 提交整改 PR（关联 #86）并复验关闭 | #86（`类型:缺陷`+`严重程度:低`+`阶段:D5`，已指派 thanatoswebkit） |
| O-01 | 观察项 | `model_solver` | 输出目录不存在时退出码 3、原因可读，但 stderr 后半句为 Python 英文异常（`[Errno 2] No such file or directory`），未完全中文化 | 低 | 黄训涛 | D6 前（2026-12-23） | 不单独开 BUG；`docs/04` 跟踪 |
| O-02 | 观察项 | `tests` | `batch_runner.py --repeat 3` 不带 `--out` 只打印 stdout、不落盘 JSON | 低 | 杨喆 | D6（2026-12-23） | 不单独开 BUG；D6 取数统一带 `--out out/batch_stats.json` |
| O-MS-02 | 文档建议 | `docs/data_contract.md` / `model_solver/README.md` | 契约把 `E_INVALID_JSON` 描述为“JSON 语法错”，请求顶层非对象（`[]`/`"x"`/`5`）也返回 `E_INVALID_JSON` | 低（非缺陷） | 黄训涛（model_solver README）；契约改动由组长在 D6 统一评估 | D6 首日（2026-12-23） | 不单独开 BUG；记入 `docs/04` |
| O-MS-03 | 文档建议 | `model_solver/README.md` | DC-06 写 V-003 FEM 极值相对偏差 ≤3.0e-11，实测 M/w/σ 满足、`rel_err_V_extrema=4.545e-11` 在 §5 表上界 ≤6e-11 内但高于 3.0e-11；建议措辞对齐 §5 表 | 低（非缺陷） | 黄训涛 | D6 首日（2026-12-23） | 不单独开 BUG；记入 `docs/04` |
| O-MS-01 | 观察项 | `model_solver` | 错误码分类与 `ui_params` 严格口径的差异与 `STRICT_CHECK_DIFF.md` §2.1/§2.3 逐条一致（D4 已文档化） | — | 无需整改（已文档化） | — | 不单独开 BUG；`docs/04` 备注 |

> 说明：`OBS-01`（05 操作说明观察项）即 BUG-023，不重复编号；`docs/05_操作说明.md` v0.2 的 OBS-01 表述已在 PR #88 `70a1c8d` 修订为与 BUG-023 一致并合入 `7f64cbb`。

### 9.2 群消息发群稿（“D5 缺陷分派表”，可直接复制）

```text
【D5 集中测试收尾 & 缺陷分派表（2026-12-22，D6 派工依据）】
一、回归实际通过数（最终 main @ 7f64cbb，组长复跑）
- tests 60/60、ui_params 66/66、post_export 38/38 = 164/164（100%）；verify_regression 5/5、verify_driver_call 12/12；-uismoke 4/4 ok、-nogui 与 fixtures 一致。
- 证据：plugin_core/evidence/d5_regression/final_main/；各成员回帖一致（马法镇 164+表单 59/59、黄训涛 164+数值 116/116、王嘉程 164+链路 93/93、杨喆基线 164/164）。
二、模拟外组 CT（主口径 Issue #78：CT-001~020，组内模拟外组测试，非真实第三方）
- 马法镇 CT-001~005：P 2 / F 1 / 阻塞 2（CT-003/004 本机无 Qt/MSVC；构建机 -uismoke 4/4、-nogui 一致已闭环）
- 王嘉程 CT-006~010：5/5 P（97/97）
- 黄训涛 CT-011~015：5/5 P（106/106）
- 王鹏博 CT-016~020：5/5 P（32/32）
- 合计：执行 18 条，P 17 / F 1（通过率 17/18=94.4%），阻塞 2（构建机复核通过）；杨喆抽查 CT-001/006/011/016 4/4 一致。
- 补充表 v8-CT-001~027（非主表，杨喆统一脚本化执行留痕、各成员复核确认）：27/27 P。
- 新缺陷 1 条：BUG-023（#86）。
三、D5 缺陷分派表（D6 派工依据，责任人/严重程度/期限）
1) BUG-023 [model_solver，协同 post_export] 悬臂自由端集中力 V_min=0 与 V 序列/曲线不一致，摘要/SVG 标 x=0.00m（采样点）自相矛盾｜严重程度：低｜主责：黄训涛；协同：王嘉程｜期限：2026-12-23（D6 首日）提交整改 PR 并复验关闭｜Issue #86。
2) O-01 [model_solver] 输出目录不存在时 stderr 后半句英文异常｜低｜黄训涛｜D6 前中文化｜不单独开 BUG，docs/04 跟踪。
3) O-02 [tests] batch_runner --repeat 3 不带 --out 不落盘｜低｜杨喆｜D6 取数统一带 --out｜不单独开 BUG。
4) O-MS-02 [契约/README] 顶层非对象也返回 E_INVALID_JSON，措辞需补一句｜非缺陷｜黄训涛（README）｜D6 首日｜不单独开 BUG。
5) O-MS-03 [model_solver/README] DC-06 误差上界措辞与 §5 表对齐（V 极值 ≤6e-11）｜非缺陷｜黄训涛｜D6 首日｜不单独开 BUG。
6) O-MS-01 [model_solver] 错误码分类差异与 STRICT_CHECK_DIFF 一致，已文档化，无需整改。
四、文档与证据
- docs/03 v0.2、docs/04 v0.2（PR #81 已合入 6701db0）：已注明“组内模拟外组测试（非真实第三方）”，BUG-023 计入，累计 23 条、22/23 关闭、高/中 6/6。
- PR 合入： #85(78f9778)、#83(7e84c1c)、#81(6701db0)、#82(274da12)、#87(6347679)、#88(7f64cbb)、#84(0f13f68)；PR #79（组长记录）待非作者 Approve 后合入。
五、退出条件与 D6 准入
- 全量回归 164/164 核对一致 ✅；CT-001~020 全部执行并回填（执行 18 + 阻塞 2 构建机闭环）✅；新缺陷全部登记并分派（BUG-023 #86）✅；D5 缺陷分派表已发群 ✅；03/04 已注明“组内模拟外组测试（非真实第三方）”✅。
- 结论：D5 退出条件满足，宣布进入 D6。D6 首日优先：BUG-023 整改复验（黄训涛主责、王嘉程协同）、O-01/O-MS-02/O-MS-03 闭环、PR #79 合入；D6 末打 v2.0 tag。
```

## 10. 退出条件核对与 D6 准入（第 ⑤ 步最终确认）

- [x] 全量回归实际通过数核对一致：`tests` 60 / `ui_params` 66 / `post_export` 38 = **164/164**（最终 `main @ 7f64cbb` 组长复跑，`suites_7f64cbb.log`；D5 基线 `main @ 448e079` 与杨喆 D5 基线一致；`v1.0` 基线 144/144 与 D3 证据逐字段一致；马法镇、黄训涛、王嘉程回帖均为 164/164）
- [x] 模拟外组 CT-001~CT-020 全部执行并回填：4/4 角色已回填——马法镇 CT-001~005（P 2 / F 1 / 阻塞 2，构建机 `-uismoke`/`-nogui` 实跑闭环）、王嘉程 CT-006~010（5/5 P）、黄训涛 CT-011~015（5/5 P）、王鹏博 CT-016~020（5/5 P）；杨喆主口径抽查 **CT-001/006/011/016 4/4 一致**
- [x] 过程合规闭环：杨喆 PR #81 修订版已按 Issue #78 口径改写清单 v9 / `docs/03` v0.2 / `docs/04` v0.2 / Issue #80，并如实写明补充表 27 条“杨喆统一脚本化执行留痕、各成员复核确认”；组长 Approve 合入 `6701db0`
- [x] 新发现缺陷全部登记并分派：**BUG-023**（#86）已登记，低，黄训涛主责、王嘉程协同、期限 2026-12-23（D6 首日）；观察项 O-01/O-02/O-MS-01~03 已定责任人/期限并落分派表（第 9 节）
- [x] “D5 缺陷分派表”已定稿并落 Issue #78 §8、第 9 节发群稿（发群后即作为 D6 派工依据）
- [x] `docs/03` v0.2、`docs/04` v0.2 注明“组内模拟外组测试（非真实第三方）”（PR #81 已核对）
- **结论：D5 退出条件全部满足，宣布进入 D6（2026-12-23 起）。**
- **D5 收尾闭环（2026-12-22，第 11 节）**：PR #79 已合入 `1828c8c`；PR #90/#91 整改 BUG-023 并关闭 #86；PR #89 闭环 O-02；O-01/O-MS-02/O-MS-03 随 PR #90 与 `docs/data_contract.md` 闭环；最终 `main @ de86116` 全量 **168/168**（`tests` 60 / `ui_params` 66 / `post_export` 42）、`run_d6_bug023.py` 9/9、`test_bug023_cantilever_tip.py` 3/3、`-uismoke` 4/4、`-nogui` 与 fixtures 一致，证据 `plugin_core/evidence/d5_regression/final_d5/`。**D5 集中测试已收尾；D6 尚未启动。**

## 11. D5 收尾整改闭环（2026-12-22 16:55）

**（1）整改 PR 与复验**

| PR | 提交人 | 内容 | 合入提交 | 组长复验 |
|---|---|---|---|---|
| #90 | 黄训涛 | `model_solver`：`extrema` 仅对“V 极值只在突变另一侧”的工况增补可选位置 `V_max_x`/`V_min_x`（`cantilever_tip`：`V_max=50000, V_max_x=0.0, V_min=0, V_min_x=20.0`；其余工况输出逐字段不变）；新增 `test_bug023_cantilever_tip.py`（3 项）；O-01 OSError 中文化（保留 errno、退出码口径不变）；O-MS-02/O-MS-03 README 对齐；`verification_report.json` 仅增 V-003 位置字段 | `f9f1dbf` | `tests` 60/60、`ui_params` 66/66、`post_export` 38/38、单测 3/3、RG 5/5、driver 12/12、数值 116/116、两 fixtures 逐字段一致 |
| #91 | 王嘉程 | `post_export`：摘要/SVG 按 `extrema` 位置字段标注——`V_min = 0 N @ x = 20.00 m（突变另一侧约定值，README DC-03）`，不再误标 `x=0.00 m（采样点）`；旧 `res.json` 兜底“位置未提供（突变另一侧约定值，README DC-03）”；`LC3.csv` sha256 `741337b9…` 不变；新增回归 4 项（38→42）；`docs/05_操作说明.md` v0.3 | `ef72709` | `post_export` 42/42、`run_error_cases` 6/6、链路 `run_d5_regression` 93/93、CT-006~010 97/97、`run_d6_bug023.py` **9/9**（#90+#91 合并树） |
| #89 | 杨喆 | `tests/batch_runner.py` 未传 `--out` 默认落盘 `out/batch_stats.json`（新增 `--no-out`）；`tests/README.md`、`cross_test_checklist.md` v10、`tests/evidence/d5_wrapup/`；`docs/03`、`docs/04` v0.3（O-02 闭环） | `de86116` | `tests` 60/60；无 `--out` 默认落盘 / 显式 `--out` / `--no-out` 不写文件 / `--repeat 2` 4/4 通过 |

**（2）最终基线 `main @ de86116` 组长复跑（干净工作树，证据 `plugin_core/evidence/d5_regression/final_d5/`）**

- 全量回归：`tests` **60/60**、`ui_params` **66/66**、`post_export` **42/42** = **168/168** OK
- `model_solver.test_bug023_cantilever_tip` **3/3**；`verify_regression.py` **5/5**；`verify_driver_call.py` **12/12**；`verify_d5_numeric.py` **116/116 PASS**（报告逐字节可复现）
- `post_export/evidence/d6_bug023/run_d6_bug023.py` **9/9 PASS**（摘要 `V_max = 5.000e+04 N @ x = 0.00 m`、`V_min = 0 N @ x = 20.00 m（突变另一侧约定值，README DC-03）`；`LC3_V.svg` 同标注、纵轴 `0 ~ 5.00e+04`；`--case LC3` CSV 逐字节一致）
- `post_export/evidence/d5_regression/run_d5_regression.py` **93/93**；`ui_params/evidence/d5_form_regression` **59/59**；CT-006~010 证据脚本 **97/97**（#90+#91 合并树复跑）
- 构建机 `-uismoke` **4/4** `ok=true`（`post_rc=0,0,3,-1`）；`-nogui` 与 `fixtures/res_simple_uniform.json` 逐字段一致（忽略 `meta.elapsed_ms`）

**（3）观察项与缺陷闭环**

- **BUG-023（#86）**：2026-12-22 组长复验通过并关闭（completed）；累计 BUG-001~023 共 23 条，**23/23 关闭（100%）**，高/中 6/6。
- **O-01**：PR #90 中文化并保留 errno，`verify_driver_call.py` 12/12 复验；**O-02**：PR #89 默认落盘 `out/batch_stats.json`；**O-MS-02**：PR #90 `model_solver/README.md` §3 + 组长同步 `docs/data_contract.md` 错误码措辞；**O-MS-03**：PR #90 README DC-06 对齐 §5 表（V 极值 ≤6e-11）。四项均闭环，记入 `docs/04` v0.4。
- 文档同步：`docs/03`、`docs/04` v0.4、`docs/data_contract.md`（可选 `V_max_x`/`V_min_x` 说明）、`README.md`、`docs/质量计划.md` v0.9、本记录 v0.6。

## 12. 修订记录

| 版本 | 日期 | 修改人 | 说明 |
|---|---|---|---|
| v0.1 | 2026-12-22 | 王鹏博 | 建立 D5 记录：范围/基线、群消息（14:45 发令稿）、时间表与节点、模拟外组角色与 CT 编号段、规则；组长回归（`main @ 448e079` 164/164、RG 5/5、driver 12/12、`-uismoke` 4/4、`-nogui` 一致）；组长模拟外组 `ui_params` CT-016~CT-020（32 项检查全过、0 缺陷） |
| v0.2 | 2026-12-22 | 王鹏博 | 对齐杨喆发布的清单 v8（PR #81 / Issue #80）：记录 v8 原命令复跑（4/4）与本人段 CT-001~007（7/7）；补第 7 节过程合规提示（执行人归属与证据生成人不一致，待各成员本人复跑或如实表述） |
| v0.3 | 2026-12-22 | 王鹏博 | 按组长口径裁定改以 **Issue #78 §2 为主口径（CT-001~CT-020）**，撤回 v0.2“主表以 v8 为准”，v8 CT-001~CT-027 降为补充记录（引用写“补充表 v8-CT-xxx”），组长 `ui_params` 复核恢复记作 CT-016~CT-020；回填黄训涛 CT-011~015（5/5 P、检查项 106/106、新 BUG 0，证据 PR #84）；补登 BUG-023（#86）并落分派表（黄训涛主责/王嘉程协同，期限 2026-12-23）；更新第 3、4、7~10 节 |
| v0.4 | 2026-12-22 | 王鹏博 | D5 第 ④⑤ 步收尾定稿：最终 `main @ 6347679` 复核 164/164、RG 5/5、driver 12/12、`-uismoke` 4/4、`-nogui` 一致，各角色证据脚本复跑一致（新增第 5.1 节与 `plugin_core/evidence/d5_regression/final_main/`）；CT-001~020 全员回填定稿（P 17 / F 1 / 阻塞 2，执行 18 条通过率 94.4%，构建机闭环阻塞项；新 BUG 1：BUG-023）；过程合规闭环（PR #81 修订版合入）；第 9 节定稿“D5 缺陷分派表”+ 发群稿（BUG-023、O-01、O-02、O-MS-01~03）；第 10 节退出条件全部满足，宣布进 D6 |
| v0.5 | 2026-12-22 | 王鹏博 | PR #88 修订后合入（`7f64cbb`，05 v0.2 OBS-01 对齐 BUG-023、CT-006~010 证据 97/97）；最终 `main @ 7f64cbb` 复跑 164/164、RG 5/5、driver 12/12（`suites_7f64cbb.log`），CT-006~010 回填通过；更新第 1、3~5、7~10 节基线为 `7f64cbb` |
| v0.6 | 2026-12-22 | 王鹏博 | D5 收尾整改闭环（最终 `main @ de86116`）：PR #90（`f9f1dbf`，BUG-023 主责 + O-01/O-MS-02/03）、PR #91（`ef72709`，BUG-023 协同 + 05 v0.3）、PR #89（`de86116`，O-02 + 清单 v10）合入；#86 复验关闭，累计 23/23 关闭；最终基线复跑 168/168（`tests` 60 / `ui_params` 66 / `post_export` 42）、`run_d6_bug023.py` 9/9、单测 3/3、RG 5/5、driver 12/12、数值 116/116、`-uismoke` 4/4、`-nogui` 一致（新增第 11 节与 `plugin_core/evidence/d5_regression/final_d5/`）；D5 收尾完成，D6 未启动 |
