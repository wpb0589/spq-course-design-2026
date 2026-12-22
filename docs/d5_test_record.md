# D5 集中测试工作记录（组长：组织、回归、模拟外组测试与缺陷分派）

- 日期：2026-12-22（D5）
- 被测版本：`main` @ `448e079`（D4 整改全部合入后的 D5 基线）；对照 `v1.0` tag @ `3eaffff`（D3 交付基线，交叉测试清单 v8 的被测版本）
- 记录人：王鹏博（组长）　测试汇总：杨喆（测试与质量度量）
- 说明：本文件是 D5 集中测试的**组织记录与组长执行证据**（供 `docs/03_软件测试报告.md`、`docs/04_软件质量改进报告.md` 引用）；`docs/03`、`docs/04` 由杨喆主笔成稿（PR #81，`test/d5-sim-cross`）。

## 1. 测试范围与基线

| 项目 | 内容 |
|---|---|
| 测试范围 | 全量自动化回归（`tests` 60、`ui_params` 66、`post_export` 38，合计 164 条）+ 求解器回归/驱动/收敛脚本 + 主窗口 `-uismoke`/`-nogui` + D5 模拟外组交叉测试（杨喆清单 v8：CT-001~CT-027；组长另做 `ui_params` 复核 L-CT-016~L-CT-020） |
| 组织方式 | **不找真实外组，组内成员扮演外组互测**（组内模拟外组测试，**非真实第三方**）；`docs/03_软件测试报告.md`、`docs/04_软件质量改进报告.md` 均已如实写明 |
| 缺陷编号 | D5 新缺陷从 **BUG-023** 续编（D4 已用至 BUG-022；BUG-003/004 等已知缺陷不重复登记） |
| 对照基线 | `v1.0` tag @ `3eaffff`：`tests` 53 / `ui_params` 60 / `post_export` 31 = 144/144（`tests/evidence/v1.0_baseline.md`） |
| 跟踪 Issue | #78（D5 集中测试组织、CT/BUG 汇总与缺陷分派）；#80（杨喆 D5 汇总）；PR #79（本记录）、PR #81（杨喆清单 v8 + 03/04 报告） |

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

> **编号口径更正（14:40 已发布 v8）**：杨喆在 14:40 已通过 PR #81 发布 `tests/cross_test_checklist.md` **v8**，其 CT 编号段按“不测本人模块”交叉分工为：王鹏博 CT-001~CT-007、马法镇 CT-008~CT-014、王嘉程 CT-015~CT-019、黄训涛 CT-020~CT-027、杨喆抽查复核。本条第 2 节 14:45 发令稿的“模块分工口径 CT-001~CT-020”与之**编号段重叠、含义不同**。处理口径见第 4 节：**D5 交叉测试主表以 v8 的 CT-001~CT-027 为准**（已回填、有证据、`docs/03`/`docs/04` 已引用）；组长 `ui_params` 5 条复核改记 **L-CT-016~L-CT-020**（L=组长复核），避免与 v8 撞号。

## 3. 时间表与节点跟踪

| 时间 | 节点 | 责任 | 状态（截至 15:05） |
|---|---|---|---|
| 14:40 | 发布 D5 模拟外组 CT 表（清单 v8）并脚本化执行 CT-001~CT-027、抽查复现 | 杨喆 | 已完成：PR #81（`1ba4981`）、Issue #80；27/27 P、0 新缺陷、抽查 4/4 一致 |
| 14:45 | 群内发令：范围、时间表、角色与 CT 编号段、规则 | 王鹏博 | 文本已备（见第 2 节），待发群；CT 段以 v8 为准（见第 4 节更正） |
| 14:45–15:00 | 全员同步 `main` 并跑各自回归（基线 164/164） | 全员 | 组长已完成（第 5 节）；杨喆 D5 基线 164/164 已完成；其余成员待回帖 |
| 14:41–15:00 | 组长模拟外组测 `ui_params`（L-CT-016~L-CT-020）+ 按 v8 复跑 ui_params 相关 4 条 + 本人在 v1.0 复跑 CT-001~007 | 王鹏博 | 已完成：主表 32/32、v8 对齐 4/4、CT-001~007 7/7（第 6、7 节） |
| 15:00–16:00 | 模拟外组互测与证据补齐（各成员本人证据） | 全员 | 待各成员按 v8 段补本人环境证据（见第 7 节过程合规提示） |
| 16:00–16:20 | 发现即登记 BUG-023+ Issue（当天发现当天登记） | 发现人 / 杨喆 | 目前新缺陷 0（BUG-023 未使用）；观察项 O-01/O-02 不单独开 BUG |
| 16:20–16:40 | 全员回归结果 + CT/BUG 汇总到组长 | 杨喆 | 汇总已就绪（Issue #80 / PR #81）；待各成员本人证据补齐 |
| 16:40–17:10 | 组长核对回归通过数与 CT/BUG 清单，定责任人/严重程度/期限，落 Issue，发“D5 缺陷分派表” | 王鹏博 | 待执行（第 9 节） |
| 17:10–17:50 | 缺陷修复与复验 | 责任人 | 待执行（新缺陷 0 时核对观察项 O-01/O-02 的 D6 跟踪） |
| 18:00 | 退出条件核对，宣布进 D6 | 王鹏博 | 待确认（第 10 节） |

## 4. 模拟外组角色、CT 编号段与规则（两套口径的核对）

**（1）杨喆发布并已执行的清单 v8（`tests/cross_test_checklist.md` v8，PR #81，主表口径）**

| 执行人（v8 角色） | 负责模块（不得测） | CT 编号段 | 条数 | 结果 | 证据（`tests/evidence/cross_test_2026-12-22_sim/`） |
|---|---|---|---:|---|---|
| 王鹏博 | `plugin_core`、FastCAE 集成 | CT-001~CT-007 | 7 | 7/7 P | `CT-001.txt`~`CT-007.txt`；组长本人复跑证据另见第 7 节 |
| 马法镇 | `ui_params` | CT-008~CT-014 | 7 | 7/7 P | `CT-008.txt`~`CT-014.txt` |
| 王嘉程 | `post_export` | CT-015~CT-019 | 5 | 5/5 P | `CT-015.txt`~`CT-019.txt` |
| 黄训涛 | `model_solver` | CT-020~CT-027 | 8 | 8/8 P | `CT-020.txt`~`CT-027.txt` |
| 杨喆 | `tests`（组织/抽查/汇总） | 不分配 | — | 抽查 4/4 一致 | `spotcheck.txt/json`、`issue_draft.md` |

**（2）组长 14:45 发令稿的模块分工口径（组长复核表，编号加前缀 L）**

| 组长复核（L-CT） | 被测对象 | 内容 | 与 v8 表对应 |
|---|---|---|---|
| L-CT-016~L-CT-020 | `ui_params` | `--spec` 合法、缺字段、`L/b/h/E≤0`、`q/P≤0`、`x` 越界、重复 id、Web/表单行为 | v8 CT-020/024/025/026（黄训涛执行）+ CT-004/005/006/008/010（solve.py 侧） |

规则（两表一致）：
1. 只用 README（根 `README.md` 与各模块 README）、05 操作说明、`--help`、`--form-spec` 与程序提示判定期望；**不读被测模块源码、不询问作者**。
2. 真实执行，记录命令、输入、期望/实际、退出码与证据路径（截图/日志）。
3. 发现问题**当天登记** Issue（`BUG-023` 起，标签 `类型:缺陷` + `严重程度:*` + `阶段:D5`，指派责任人）；已知缺陷不重复登记。
4. 只改本人负责目录；组长只改 `plugin_core/` 与组长维护的 `docs/` 公共文档，不替别人改代码。
5. 编号引用：对外材料（`docs/03`、`docs/04`、答辩）**只用 v8 的 CT-001~CT-027**；引用组长复核时写“L-CT-016~L-CT-020（组长复核）”。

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

## 6. 组长模拟外组复核：`ui_params`（L-CT-016~L-CT-020，含 v8 对齐复核）

- 测试人：王鹏博（组长，**模拟外组**身份；**组内模拟外组测试，非真实第三方**）
- 依据：`ui_params/README.md`、`python ui_params/req_cli.py --help`、`python ui_params/param_ui.py --help`、`--form-spec` 输出与 CLI/Web 中文提示（不读 `ui_params/` 源码、不询问作者）
- 证据目录：`plugin_core/evidence/d5_sim_external/ui_params/`
  - 汇总：`CT_REPORT.md`（主表 32 项 + v8 对齐 4 项逐条：输入/命令/期望/实际/结论/证据）、`ct_results.json`、`v8_align_results.json`
  - 输入：`inputs/`（18 份构造 JSON）；输出：`outputs/`；终端记录：`transcripts/`；复跑脚本：`run_ct.py`（主表，`main`）、`run_ct_v8_align.py`（v8 对齐，`v1.0` 克隆）、`build_report.py`
- 主表被测版本：`main` @ `448e079`；v8 对齐复核：全新浅克隆 `v1.0` @ `3eaffff`（与清单 v8 一致）

主表（L-CT-016~L-CT-020，`main @ 448e079`）：

| 复核编号 | 覆盖内容 | 检查项 | 结果 | 关键实测 |
|---|---|---|---|---|
| L-CT-016 | `--spec` 合法输入 | 3 | 通过 | `spec_valid_form.json`（字符串数值 `"20"`/`"3e10"`/`"21"`）→ 退出码 0、`--check` 0、`report.ok=true`、`n_points=21`（int）；最小表单（省略 `schema_version`/`solver`，悬臂 `nu=0`、`x=0`）→ 补全 `schema_version=1.0`、默认 `analytic/101`；`valid_boundary.json`（`x=0`/`x=L`/`nu=0`/`n_points=5`）→ 退出码 0、`--check` 0 |
| L-CT-017 | 缺字段 | 7 | 通过 | 缺 `bridge`、缺 `bridge.E`、缺 `cases`、`cases=[]`、工况缺 `kind`、`uniform` 缺 `q`、`point` 缺 `P/x`：均退出码 2、`E_MISSING_FIELD`/`E_INVALID_VALUE`、中文逐项、不写/不覆盖目标文件（哨兵校验）、`report.ok=false` |
| L-CT-018 | `L/b/h/E≤0`、`nu` 越界、多问题汇总 | 8 | 通过 | `L=0`、`b=-0.3`、`h=0`、`E=0`、`nu=0.5`、`nu=-0.1`、`E="abc"`：均退出码 2、`E_INVALID_VALUE` 指向对应字段；`spec_invalid_common.json` 一次列出 **12 项**问题（含 `E_INVALID_LOAD_X`） |
| L-CT-019 | `q/P≤0`、`x` 越界 | 6 | 通过 | `q=0`/`q=-5000`/`P=0`/`P=-100` → 退出码 2、`E_INVALID_VALUE`；`x=-1`/`x=25 (L=20)` → 退出码 2、`E_INVALID_LOAD_X`；均不写/不覆盖文件 |
| L-CT-020 | 重复 id、非法 id、Web/表单行为 | 8 | 通过 | 重复 `LC1` → `E_INVALID_VALUE` 指向 `cases[1].id`；`id="bad id"`/17 位/`"LC1\n"` → 退出码 2；`--form-spec` 元数据齐全；`--case-map` 显示名与无 `name` 回退 `id`；`continuous` → `E_UNSUPPORTED_TYPE`；`param_ui.py`：`/api/bootstrap` 200、`GET /` 200 含表单、`/api/validate` 合法 `ok=true`/非法 4 项中文逐项/仅 `x=25>L` 报 `E_INVALID_LOAD_X`、`/api/export` 非法不写文件/合法写出合法 `req.json` |

**v8 对齐复核（按杨喆清单 v8 中涉及 `ui_params` 的 4 条原命令，在全新 `v1.0` 克隆上复跑，4/4 通过）：**

| v8 CT | 命令/输入 | 期望 | 实测 | 结论 |
|---|---|---|---|---|
| CT-020 | `req_cli.py --preset combo --out out/ct020_req.json`；再 `--check` | 两条命令退出码 0；`req.json` 含 LC1~LC4 | rc=[0, 0]；cases=LC1~LC4 | P |
| CT-024 | `req_cli.py --spec ui_params/examples/invalid_multi_errors.json --out out/ct024_req.json` | 退出码 2；6 条中文逐项（含 `E_INVALID_VALUE`/`E_INVALID_LOAD_X`）；不生成 `req.json` | rc=2；issues=6；codes=`E_UNSUPPORTED_TYPE, E_INVALID_VALUE×3, E_INVALID_LOAD_X, E_INVALID_VALUE`；`req_exists=False` | P |
| CT-025 | `python -X utf8 ui_params/req_cli.py --form-spec > out/ct025_form_spec.json` | 退出码 0；合法 UTF-8 JSON；键与约束齐全 | rc=0；9188 字节合法 UTF-8；`bridge_types`=3、`bridge_fields`=5、`case_kinds`=2、`solver_methods`=2、`n_points` 5~10001 默认 101、id 1~16、`0≤nu<0.5` | P |
| CT-026 | `req_cli.py --spec ui_params/examples/d3_form_strings.json --out out/ct026_req.json --report out/ct026_report.json`；再 `--case-map out/ct026_req.json` | 两条命令退出码 0；`report` 含 `ok/issues/summary/cases/case_map` 且 `ok=true`、`issues=[]`；`LC1→全跨均布`、`LC2→LC2` | rc=[0, 0]；`report.ok=True`、`issues=[]`、键齐全；`case_map={'LC1': '全跨均布', 'LC2': 'LC2'}` | P |

**结果：主表 32/32 + v8 对齐 4/4 = 36/36 全部通过，新发现缺陷 0（未登记 BUG-023 及以后编号）。**

观察（非缺陷，备查）：
- Web 表单 `/api/validate` 在 `L` 本身非法（如 `L=-5`）时只报 `bridge.L`，不再展开该工况的 `x` 越界；`L` 有效时 `x=25>L` 单独报 `cases[0].x / E_INVALID_LOAD_X`。属依赖关系下的合理收敛。
- `--spec` 失败时目标文件不写/不覆盖（全部失败用例以哨兵文件核对内容未变）。
- v8 对齐复核中 `--form-spec` 按清单要求使用 `python -X utf8` 重定向；默认 GBK 重定向问题与清单第 3 节说明一致。

## 7. 杨喆发布 CT 表（v8）核对与过程合规提示

**（1）杨喆汇总结果（PR #81 / Issue #80，组长已核对 `tests/cross_test_2026-12-22_sim/`）**

- 被测版本 `v1.0` @ `3eaffff` 全新浅克隆；CT-001~CT-027 共 27 条，**P 27 / F 0 / 阻塞 0**，通过率 100.0%；新缺陷 **0**（`BUG-023` 未使用）；抽查复现 CT-001/006/011/016 **4/4 一致**（`spotcheck.txt/json`）。
- 观察项：O-01（CT-019 输出目录不可写时 stderr 后半句为 Python 英文异常，退出码 3、原因可读，低，责任人黄训涛，D6 中文化）；O-02（CT-015 清单命令不带 `--out` 不落盘 JSON，低，责任人杨喆，D6 取数统一带 `--out`）。**不单独开 BUG**，记入 `docs/04` 跟踪。
- 已知缺陷：`v1.0` 上 BUG-003（非 ASCII id）、BUG-004（`meta` 非对象）仍可复现（`main` 已由 PR #61 修复），不在 CT 范围内，按已知缺陷备注、不重复登记。
- 清单 v8 已回填；`docs/03_软件测试报告.md` v0.1、`docs/04_软件质量改进报告.md` v0.1 均注明“**组内模拟外组测试（非真实第三方）**”。

**（2）组长本人按 v8 分工复跑 CT-001~CT-007（补齐执行人归属）**

- 组长核对发现：`tests/evidence/cross_test_2026-12-22_sim/` 中 CT-001~CT-027 的日志时间戳集中在 14:43:28~14:43:39、路径均在杨喆本机 `out/sim_ext/...`，即 27 条由杨喆在同一环境脚本化生成；而清单 v8 第 5 节与 Issue #80 将执行人标注为四名成员本人（如 CT-001~CT-007 标注“执行人：王鹏博”）。**执行人归属与证据生成人不一致**，与“真实执行留痕”的要求有偏差。
- 组长处理：本人在全新浅克隆 `v1.0` @ `3eaffff` 上按 v8 命令逐条复跑 CT-001~CT-007，**7/7 通过**（CT-001 M_max=500000.0/w_max=0.054253472222；CT-002 M_max=500000.0/w_max=0.043402777778；CT-003 M_min=-1000000.0/w_max=0.347222222222；CT-004 L/b/h/E=0 均 rc=2 `E_INVALID_VALUE`；CT-005 nu=-0.1/0.5/0.9 均 rc=2 `E_INVALID_VALUE`、nu 省略 rc=0；CT-006 q=0/P=0 `E_INVALID_VALUE`、x=-1/x=25 `E_INVALID_LOAD_X`；CT-007 n_points=4/10002 `E_INVALID_VALUE`），证据：`plugin_core/evidence/d5_sim_external/v8_wpb_ct001_007/`（`CT_REPORT.md`、`ct001_007_results.json`、`run_ct001_007.py`、`logs/`、`inputs/`）。
- 待办（已在 PR #81 / Issue #80 回帖）：请 @ma24577（CT-008~014）、@688688wang（CT-015~019）、@thanatoswebkit（CT-020~027）各自在本人环境全新克隆 `v1.0` 复跑本人 CT 段并回帖本人证据；或由杨喆在清单 v8 第 8 节、`docs/03` 第 5 节如实写明“27 条由杨喆统一脚本化执行留痕、各成员复核确认”，二者取其一，避免“成员本人执行”的表述与证据不符。

## 8. 全员 CT / BUG 汇总

| 执行人（v8） | CT 段 | 执行 | P | F | 阻塞 | 新 BUG | 证据路径 |
|---|---|---|---|---|---|---|---|
| 王鹏博 | CT-001~CT-007 | 7 | 7 | 0 | 0 | 0 | `tests/evidence/cross_test_2026-12-22_sim/CT-001.txt`~`CT-007.txt`；本人复跑 `plugin_core/evidence/d5_sim_external/v8_wpb_ct001_007/` |
| 马法镇 | CT-008~CT-014 | 7 | 7 | 0 | 0 | 0 | `CT-008.txt`~`CT-014.txt`（待本人环境复跑确认） |
| 王嘉程 | CT-015~CT-019 | 5 | 5 | 0 | 0 | 0 | `CT-015.txt`~`CT-019.txt`（待本人环境复跑确认） |
| 黄训涛 | CT-020~CT-027 | 8 | 8 | 0 | 0 | 0 | `CT-020.txt`~`CT-027.txt`（待本人环境复跑确认） |
| 杨喆（抽查复核） | CT-001/006/011/016 | 4 | 4 | 0 | 0 | — | `spotcheck.txt/json`（4/4 一致） |
| 合计（v8 主表） | CT-001~CT-027 | 27 | 27 | 0 | 0 | 0 | `tests/evidence/cross_test_2026-12-22_sim/` |
| 组长复核（补充） | L-CT-016~L-CT-020（ui_params） | 5 条 / 36 项检查 | 36 | 0 | 0 | 0 | `plugin_core/evidence/d5_sim_external/ui_params/` |
| 组长复跑（补充） | v8 CT-001~CT-007 | 7 | 7 | 0 | 0 | 0 | `plugin_core/evidence/d5_sim_external/v8_wpb_ct001_007/` |

## 9. D5 缺陷分派表（D6 派工依据，第 ④ 步核对后定稿）

| BUG | 模块 | 现象（复现命令/输入） | 严重程度 | 责任人 | 整改期限 | Issue | 来源 CT |
|---|---|---|---|---|---|---|---|
| — | — | 本轮新发现缺陷 **0**（BUG-023 未使用）；待第 ④ 步与全员回归/CT 清单核对后确认 | — | — | — | — | — |
| O-01（观察项） | `model_solver` | 输出目录不存在时退出码 3、原因可读，但 stderr 后半句为 Python 英文异常（`[Errno 2] No such file or directory`），未完全中文化 | 低 | 黄训涛 | D6 前 | 不单独开 BUG（`docs/04` 跟踪） | v8 CT-019 |
| O-02（观察项） | `tests` | `batch_runner.py --repeat 3` 不带 `--out` 只打印 stdout、不落盘 JSON；D6 取数统一带 `--out out/batch_stats.json` | 低 | 杨喆 | D6 | 不单独开 BUG（清单 v8 已备注） | v8 CT-015 |

## 10. 退出条件核对与 D6 准入（第 ⑤ 步最终确认）

- [x] 全量回归实际通过数核对一致：`tests` 60 / `ui_params` 66 / `post_export` 38 = **164/164**（组长 `main @ 448e079` 与杨喆 D5 基线一致；`v1.0` 基线 144/144 与 D3 证据逐字段一致）
- [x] 模拟外组 CT 全部执行并回填：v8 CT-001~CT-027 **27/27 P**、0 阻塞；杨喆抽查 4/4 一致；组长复核 L-CT-016~L-CT-020 **36/36**、v8 CT-001~007 本人复跑 **7/7**
- [ ] 各成员本人环境证据补齐（或清单/03 如实写明“杨喆统一脚本执行、成员复核确认”）——第 7 节，今日内
- [x] 新发现缺陷全部登记：本轮新缺陷 **0**，BUG-023 保留未使用；观察项 O-01/O-02 已定责任人/期限并记入 `docs/04`
- [ ] “D5 缺陷分派表”发群并作为 D6 派工依据（第 9 节，第 ④ 步定稿）
- [x] `docs/03`、`docs/04` 注明“组内模拟外组测试（非真实第三方）”（PR #81 已核对）

## 11. 修订记录

| 版本 | 日期 | 修改人 | 说明 |
|---|---|---|---|
| v0.1 | 2026-12-22 | 王鹏博 | 建立 D5 记录：范围/基线、群消息（14:45 发令稿）、时间表与节点、模拟外组角色与 CT 编号段、规则；组长回归（`main @ 448e079` 164/164、RG 5/5、driver 12/12、`-uismoke` 4/4、`-nogui` 一致）；组长模拟外组 `ui_params` CT-016~CT-020（32 项检查全过、0 缺陷） |
| v0.2 | 2026-12-22 | 王鹏博 | 对齐杨喆发布的清单 v8（PR #81 / Issue #80）：明确 CT 编号口径（主表 v8 CT-001~CT-027；组长 `ui_params` 复核改记 L-CT-016~L-CT-020）；组长按 v8 原命令在 `v1.0` 克隆复跑 ui_params 相关 4 条（4/4）与本人段 CT-001~007（7/7）；补第 7 节过程合规提示（执行人归属与证据生成人不一致，待各成员本人复跑或如实表述）；回填第 8~10 节汇总与退出条件 |
