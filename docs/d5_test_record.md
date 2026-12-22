# D5 集中测试工作记录（组长：组织、回归、模拟外组测试与缺陷分派）

- 日期：2026-12-22（D5）
- 被测版本：`main` @ `448e079`（D4 整改全部合入后的 D5 基线）；对照 `v1.0` tag @ `3eaffff`（D3 交付基线，组间清单 144/144）
- 记录人：王鹏博（组长）　测试汇总：杨喆（测试与质量度量）
- 说明：本文件是 D5 集中测试的**组织记录与组长执行证据**（供 `docs/03_软件测试报告.md`、`docs/04_软件质量改进报告.md` 引用）；`docs/03`、`docs/04` 由杨喆主笔成稿。

## 1. 测试范围与基线

| 项目 | 内容 |
|---|---|
| 测试范围 | 全量自动化回归（`tests` 60、`ui_params` 66、`post_export` 38，合计 164 条）+ 求解器回归/驱动/收敛脚本 + 主窗口 `-uismoke`/`-nogui` + D5 模拟外组交叉测试 CT-001~CT-020（4 个角色各 5 条，杨喆抽查复核） |
| 组织方式 | **不找真实外组，组内成员扮演外组互测**（组内模拟外组测试，**非真实第三方**）；`docs/03_软件测试报告.md` 如实写明 |
| 缺陷编号 | D5 新缺陷从 **BUG-023** 续编（D4 已用至 BUG-022；BUG-003/004 等已知缺陷不重复登记） |
| 对照基线 | `v1.0` tag @ `3eaffff`：`tests` 53 / `ui_params` 60 / `post_export` 31 = 144/144（`tests/evidence/v1.0_baseline.md`） |
| 跟踪 Issue | #78（D5 集中测试组织、CT/BUG 汇总与缺陷分派） |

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

## 3. 时间表与节点跟踪

| 时间 | 节点 | 责任 | 状态（截至 14:50） |
|---|---|---|---|
| 14:45 | 群内发令：范围、时间表、角色与 CT 编号段、规则 | 王鹏博 | 文本已备（见第 2 节），待发群 |
| 14:45–15:00 | 全员同步 `main` 并跑各自回归（基线 164/164） | 全员 | 组长已完成（见第 5 节）；其余成员待回帖 |
| 15:00 | 发布 D5 模拟外组 CT 表与记录模板 | 杨喆 | 待发布 |
| 15:00–16:00 | 模拟外组互测（4 人各 5 条 CT）+ 杨喆抽查复核 | 全员 | 组长 `ui_params` 段已完成（见第 6 节）；其余待执行 |
| 16:00–16:20 | 发现即登记 BUG-023+ Issue（当天发现当天登记） | 发现人 / 杨喆 | 组长段 0 缺陷；其余待回填 |
| 16:20–16:40 | 全员回归结果 + CT/BUG 汇总到组长 | 杨喆 | 待汇总 |
| 16:40–17:10 | 组长核对回归通过数与 CT/BUG 清单，定责任人/严重程度/期限，落 Issue，发“D5 缺陷分派表” | 王鹏博 | 待执行 |
| 17:10–17:50 | 缺陷修复与复验 | 责任人 | 待执行 |
| 18:00 | 退出条件核对，宣布进 D6 | 王鹏博 | 待确认 |

## 4. 模拟外组角色、CT 编号段与规则

| 模拟外组角色 | 被测对象 | CT 编号段 | 测试要点（按 README/`--help` 黑盒） |
|---|---|---|---|
| 马法镇 | 主窗口 / `plugin_core` | CT-001~CT-005 | 两页窗口闭环：表单→`req.json`→求解→极值表/SVG→导出 CSV；`-uismoke` 4 用例；`-nogui` 回归；异常提示 |
| 王嘉程 | `model_solver` | CT-006~CT-010 | `solve.py --in --out [--vtk]` 契约/退出码/错误码、V-001~V-003 数值、`beam_fem`、`meta.error`/收敛、坏 JSON/缺字段/越界 |
| 黄训涛 | `post_export` | CT-011~CT-015 | `--res --outdir [--case]` 导出 CSV/SVG/摘要、异常用例、`ok=false`/坏 JSON、`case_id` 非法、单工况、`--no-plot`/`--no-csv` |
| 王鹏博（组长） | `ui_params` | CT-016~CT-020 | `--spec` 合法、缺字段、`L/b/h/E≤0`、`q/P≤0`、`x` 越界、重复 id、Web/表单行为（`--form-spec`/`--case-map`/`param_ui.py`） |
| 杨喆 | 抽查复核 | — | 抽查各角色证据与回填记录，复核 CT/BUG 汇总，汇总进 `docs/03`、`docs/04` |

规则：
1. 只用 README（根 `README.md` 与各模块 README）、05 操作说明、`--help` 与程序提示判定期望；**不读被测模块源码、不询问作者**。
2. 真实执行，记录命令、输入、期望/实际、退出码与证据路径（截图/日志）。
3. 发现问题**当天登记** Issue（`BUG-023` 起，标签 `类型:缺陷` + `严重程度:*` + `阶段:D5`，指派责任人）；已知缺陷不重复登记。
4. 只改本人负责目录；组长只改 `plugin_core/` 与组长维护的 `docs/` 公共文档，不替别人改代码。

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

## 6. 组长模拟外组测试：`ui_params`（CT-016~CT-020）

- 测试人：王鹏博（组长，**模拟外组**身份；组内模拟外组测试，非真实第三方）
- 依据：`ui_params/README.md`、`python ui_params/req_cli.py --help`、`python ui_params/param_ui.py --help`、`--form-spec` 输出与 CLI/Web 中文提示（不读 `ui_params/` 源码）
- 证据目录：`plugin_core/evidence/d5_sim_external/ui_params/`
  - 汇总：`CT_REPORT.md`（32 项检查逐条：输入/命令/期望/实际/结论/证据）、`ct_results.json`（机读）
  - 输入：`inputs/`（18 份构造 JSON）；输出：`outputs/`（req/report/Web 导出）；终端记录：`transcripts/`；复跑脚本：`run_ct.py`

| CT | 覆盖内容 | 检查项 | 结果 | 关键实测 |
|---|---|---|---|---|
| CT-016 | `--spec` 合法输入 | 3 | 通过 | `spec_valid_form.json`（字符串数值 `"20"`/`"3e10"`/`"21"`）→ 退出码 0、`--check` 0、`report.ok=true`、`n_points=21`（int）；最小表单（省略 `schema_version`/`solver`，悬臂 `nu=0`、`x=0`）→ 补全 `schema_version=1.0`、默认 `analytic/101`；`valid_boundary.json`（`x=0`/`x=L`/`nu=0`/`n_points=5`）→ 退出码 0、`--check` 0 |
| CT-017 | 缺字段 | 7 | 通过 | 缺 `bridge`、缺 `bridge.E`、缺 `cases`、`cases=[]`、工况缺 `kind`、`uniform` 缺 `q`、`point` 缺 `P/x`：均退出码 2、`E_MISSING_FIELD`/`E_INVALID_VALUE`、中文逐项、不写/不覆盖目标文件（哨兵校验）、`report.ok=false` |
| CT-018 | `L/b/h/E≤0`、`nu` 越界、多问题汇总 | 8 | 通过 | `L=0`、`b=-0.3`、`h=0`、`E=0`、`nu=0.5`、`nu=-0.1`、`E="abc"`：均退出码 2、`E_INVALID_VALUE` 指向对应字段；`spec_invalid_common.json` 一次列出 **12 项**问题（含 `E_INVALID_LOAD_X`） |
| CT-019 | `q/P≤0`、`x` 越界 | 6 | 通过 | `q=0`/`q=-5000`/`P=0`/`P=-100` → 退出码 2、`E_INVALID_VALUE`；`x=-1`/`x=25 (L=20)` → 退出码 2、`E_INVALID_LOAD_X`；均不写/不覆盖文件 |
| CT-020 | 重复 id、非法 id、Web/表单行为 | 8 | 通过 | 重复 `LC1` → `E_INVALID_VALUE` 指向 `cases[1].id`；`id="bad id"`/17 位/`"LC1\n"` → 退出码 2；`--form-spec` 元数据齐全（`bridge_types` 3 且 `continuous` 置灰、`case_kinds` 2、`solver_methods` 2、`n_points` 5~10001 默认 101、`id` 1~16、`0≤nu<0.5`）；`--case-map` 显示名与无 `name` 回退 `id`；`continuous` → `E_UNSUPPORTED_TYPE`；`param_ui.py`：`/api/bootstrap` 200、`GET /` 200 含表单、`/api/validate` 合法 `ok=true`/非法 4 项中文逐项/仅 `x=25>L` 报 `E_INVALID_LOAD_X`、`/api/export` 非法不写文件/合法写出合法 `req.json` |

**结果：5 条 CT（32 项检查）全部通过，新发现缺陷 0（未登记 BUG-023 及以后编号）。**

观察（非缺陷，备查）：
- Web 表单 `/api/validate` 在 `L` 本身非法（如 `L=-5`）时只报 `bridge.L`，不再展开该工况的 `x` 越界；`L` 有效时 `x=25>L` 单独报 `cases[0].x / E_INVALID_LOAD_X`。属依赖关系下的合理收敛。
- `--spec` 失败时目标文件不写/不覆盖（全部失败用例以哨兵文件核对内容未变）。

## 7. 全员 CT / BUG 汇总（待杨喆汇总回填）

| 模拟外组角色 | CT 段 | 执行 | P | F | 阻塞 | 新 BUG | 证据路径 |
|---|---|---|---|---|---|---|---|
| 马法镇 | CT-001~005 | 待回填 | | | | | |
| 王嘉程 | CT-006~010 | 待回填 | | | | | |
| 黄训涛 | CT-011~015 | 待回填 | | | | | |
| 王鹏博 | CT-016~020 | 5 | 5 | 0 | 0 | 0 | `plugin_core/evidence/d5_sim_external/ui_params/` |
| 杨喆（抽查复核） | 全段 | 待回填 | | | | | |
| 合计 | CT-001~020 | 待回填 | | | | | |

## 8. D5 缺陷分派表（D6 派工依据，待回填）

| BUG | 模块 | 现象（复现命令/输入） | 严重程度 | 责任人 | 整改期限 | Issue | 来源 CT |
|---|---|---|---|---|---|---|---|
| — | — | 待全员 CT/BUG 汇总到齐后逐条登记 | — | — | — | — | — |

## 9. 退出条件核对与 D6 准入（待回填）

- [ ] 全量回归实际通过数核对一致：`tests` 60 / `ui_params` 66 / `post_export` 38 = 164/164（组长已核对 `main @ 448e079`，与杨喆基线一致）
- [ ] 模拟外组 CT-001~CT-020 全部执行并回填，杨喆抽查复核完成（组长段 5/5 已回填）
- [ ] 新发现缺陷全部登记 Issue（BUG-023 起）并定责任人/严重程度/期限
- [ ] “D5 缺陷分派表”发群并作为 D6 派工依据
- [ ] `docs/03` 注明“组内模拟外组测试（非真实第三方）”

## 10. 修订记录

| 版本 | 日期 | 修改人 | 说明 |
|---|---|---|---|
| v0.1 | 2026-12-22 | 王鹏博 | 建立 D5 记录：范围/基线、群消息（14:45 发令稿）、时间表与节点、模拟外组角色与 CT 编号段、规则；组长回归（`main @ 448e079` 164/164、RG 5/5、driver 12/12、`-uismoke` 4/4、`-nogui` 一致）；组长模拟外组 `ui_params` CT-016~CT-020（32 项检查全过、0 缺陷） |
