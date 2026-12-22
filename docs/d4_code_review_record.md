# D4 代码评审②工作记录（组长主审 + 配对交叉评审 + 过程质量证据）

- 评审类型：代码评审②（D4 正式评审，交叉对审 + 组长主审架构与集成）
- 评审日期：2026-12-22（D4）
- 评审基线：`main` @ `232025c`（`v1.0` annotated tag 指向 `3eaffff`，其后 PR #39/#41/#42 为文档与测试证据）
- 记录人：王鹏博（组长）　主笔归档：马法镇（写入 `docs/02_软件评审报告.md` 第 4 节）
- 说明：本文件是 D4 代码评审②的**工作记录与过程质量证据**（供 04 报告取数、供 02 主笔汇总）；`docs/02` 第 4 节由主笔按本记录汇总填写，签字栏由各成员本人手签。

## 1. 评审范围、配对与期限（D4 当日公布）

- **对象**：`v1.0` 相关 PR/提交——`plugin_core` 集成（#25）、`ui_params` 表单接口（#24/#35/#37/#38）、`model_solver` 修复与验收（#33/#5）、`post_export` 接入（#32/#36/#14）、`tests` 新增与 V1.0 证据（#29/#31/#41），以及配套文档 PR（#30/#34/#39/#40/#42）。
- **配对**：马法镇 ↔ 王嘉程；黄训涛 ↔ 杨喆；组长王鹏博主审架构与集成（全部 16 个 PR）。
- **期限**：当天（2026-12-22）完成评审留痕；整改期限见第 4 节台账（多为 D5 前 2026-12-23，流程类当日）。
- **要求**：每人当天至少对配对对象留 1 条 GitHub Review（Approve / Request changes / Comment），不自我 Approve；意见一物一号（`R-xxx`），可跟踪、可验证。

## 2. 组长主审执行记录（16 个 PR）

审查维度：契约与错误码/退出码、输入边界与异常处理、是否只改本人目录、提交规范与作者归属、测试覆盖、可读性与重复逻辑、PR 模板。

| PR | 内容 | 作者 | Review（组长主审，Comment） | 发现 |
|---|---|---|---|---|
| #24 | `ui_params` D3 集成接口（`--form-spec/--report/--case-map`） | 马法镇 | [#pullrequestreview-6452228608](https://github.com/wpb0589/spq-course-design-2026/pull/24#pullrequestreview-6452228608) | R-009、R-014 |
| #25 | `plugin_core` 主窗口两页闭环（路线 A） | 王鹏博（自审） | [#pullrequestreview-6452228877](https://github.com/wpb0589/spq-course-design-2026/pull/25#pullrequestreview-6452228877) | R-010、R-011、R-014 |
| #29 | 交叉测试清单 v2、BUG-002~004 登记 | 杨喆 | [#pullrequestreview-6452229006](https://github.com/wpb0589/spq-course-design-2026/pull/29#pullrequestreview-6452229006) | R-015（#28 误关闭，已重开） |
| #31 | 交叉测试清单 v3（CT-025~CT-027） | 杨喆 | [#pullrequestreview-6452229129](https://github.com/wpb0589/spq-course-design-2026/pull/31#pullrequestreview-6452229129) | R-014 |
| #32 | `post_export` 稳定调用约定与 R-002 证据 | 王嘉程（组长代开 PR） | [#pullrequestreview-6452229268](https://github.com/wpb0589/spq-course-design-2026/pull/32#pullrequestreview-6452229268) | R-008、R-014 |
| #33 | `model_solver` 外部进程调用验收脚本 | 黄训涛（组长代开 PR） | [#pullrequestreview-6452229391](https://github.com/wpb0589/spq-course-design-2026/pull/33#pullrequestreview-6452229391) | R-006、R-014 |
| #35 | `ui_params` 严格口径拒绝数字字符串（BUG-002） | 马法镇 | [#pullrequestreview-6452229597](https://github.com/wpb0589/spq-course-design-2026/pull/35#pullrequestreview-6452229597) | R-007、R-014 |
| #36 | `post_export` 主窗口对接与 `id→name` 证据 | 王嘉程 | [#pullrequestreview-6452229769](https://github.com/wpb0589/spq-course-design-2026/pull/36#pullrequestreview-6452229769) | R-014 |
| #37 | `ui_params` 冻结 `--spec` v1.0 接口 | 马法镇 | [#pullrequestreview-6452229962](https://github.com/wpb0589/spq-course-design-2026/pull/37#pullrequestreview-6452229962) | R-014 |
| #38 | `ui_params` R-002/R-003 核验证据包 | 马法镇 | [#pullrequestreview-6452230125](https://github.com/wpb0589/spq-course-design-2026/pull/38#pullrequestreview-6452230125) | R-014 |
| #41 | V1.0 测试报告证据刷新与基线归档（关 R-004） | 杨喆 | [#pullrequestreview-6452230270](https://github.com/wpb0589/spq-course-design-2026/pull/41#pullrequestreview-6452230270) | R-012、R-014 |
| #30 | 三样接口约定汇总 `docs/d3_interface_conventions.md` | 王鹏博（自审） | [#pullrequestreview-6452230462](https://github.com/wpb0589/spq-course-design-2026/pull/30#pullrequestreview-6452230462) | R-014 |
| #34 | R-001~R-003 复验关闭与 D3 收尾同步 | 王鹏博（自审） | [#pullrequestreview-6452230699](https://github.com/wpb0589/spq-course-design-2026/pull/34#pullrequestreview-6452230699) | R-014 |
| #39 | `v1.0` 收尾文档与基线同步 | 王鹏博（自审） | [#pullrequestreview-6452230994](https://github.com/wpb0589/spq-course-design-2026/pull/39#pullrequestreview-6452230994) | R-014 |
| #40 | `docs/02` 主笔补充 R-002/R-003 证据（v0.8） | 马法镇（组长代提 PR） | [#pullrequestreview-6452231191](https://github.com/wpb0589/spq-course-design-2026/pull/40#pullrequestreview-6452231191) | R-014（悬空提交 `7cab644`） |
| #42 | 补回 PR #40 的 `docs/02` v0.8 修订 | 王鹏博（自审） | [#pullrequestreview-6452231436](https://github.com/wpb0589/spq-course-design-2026/pull/42#pullrequestreview-6452231436) | R-014 |

主审复核的本机实测（`main` @ `232025c`）：
- `python -m unittest discover -s tests` → 53/53 OK；`ui_params/tests` → 60/60 OK；`post_export/tests -t .` → 31/31 OK；
- `python model_solver/verify_driver_call.py` → 12/12 PASS；
- `git log 5deec05..main -- fixtures docs/data_contract.md` 为空（契约与 fixtures 未被破坏）；
- 逐提交核对 `--name-only`：各成员提交仅涉及本人目录（`plugin_core/`、`ui_params/`、`model_solver/`、`post_export/`、`tests/`），公共文档改动均来自组长。

## 3. 配对交叉评审（4 对全部到齐，5 条 Review）

| 评审人 | 被评审对象 | Review 链接 | 结论 | 意见（R-xxx） | 状态 |
|---|---|---|---|---|---|
| 马法镇 | 王嘉程 `post_export/`（PR #14 主件、PR #36 证据） | PR #14 [review 6452215359](https://github.com/wpb0589/spq-course-design-2026/pull/14#pullrequestreview-6452215359)（REQUEST_CHANGES）；PR #36 [review 6452215643](https://github.com/wpb0589/spq-course-design-2026/pull/36#pullrequestreview-6452215643)（Comment） | 要求整改后复验 / 文档修正 | PR #14：R-018（中，`ok` 非布尔）、R-019（低，aria-label）、R-020（低，`E_WRITE_FAILED`）；`case_id` 路径穿越与 R-008 同一并入。PR #36：R-021（低，行号）、R-022（低，过时“待确认”） | 已登记；PR #60 已合入（`d3df8b9`），R-018~R-022 复验关闭 |
| 王嘉程 | 马法镇 `ui_params/`（PR #24/#35/#37/#38） | PR #37 [review 6452222755](https://github.com/wpb0589/spq-course-design-2026/pull/37#pullrequestreview-6452222755)（Comment；清单 Issue #53） | 2 中 4 低，无阻塞性设计问题；2 中建议 D4 内修复 | D4-01→R-023（中）；D4-02→R-007（并入）；D4-03→R-009（并入）；D4-04→R-024；D4-05→R-025；D4-06→R-026 | 已登记；PR #62 已合入（`aa31e1e`），R-023~R-026 复验关闭（D4-02/D4-03 并入 R-007/R-009） |
| 黄训涛 | 杨喆 `tests/`（PR #29/#31/#41） | PR #41 [review 6452277659](https://github.com/wpb0589/spq-course-design-2026/pull/41#pullrequestreview-6452277659)（Comment；清单 Issue #58） | 通过（Comment），1 中 5 低 | T4-01→R-027（中）；T4-02~T4-06→R-028~R-032（低） | 已登记；PR #59 已合入（`6835bfa`），R-027~R-032 复验关闭 |
| 杨喆 | 黄训涛 `model_solver/`（PR #5 主件） | PR #5 [review 6452263137](https://github.com/wpb0589/spq-course-design-2026/pull/5#pullrequestreview-6452263137)（REQUEST_CHANGES） | 有条件通过（2 低 + 在案 3 项复测确认） | R-016（#56，误差上界）、R-017（#57，支座容差）；在案 R-006 / BUG-003 / BUG-004 复测确认，不另编号 | 已登记；PR #61 已合入（`1cc3390`），R-016/R-017 复验关闭 |

> R 编号分配与 Issue 映射已回写各 PR/Issue 评论：PR #14/#36/#37/#41/#5、Issue #53（映射表，comment-7935457834）、Issue #58（映射表，comment-7935458220）、Issue #43~#46/#56/#57/#27/#28。

## 4. 代码评审②问题台账（R-006~R-033，接续 R-001~R-005）

| 编号 | 对象（文件/PR） | 问题 | 严重程度 | 责任人 | 整改期限 | Issue | 状态 |
|---|---|---|---|---|---|---|---|
| R-006 | `model_solver/solve.py:105`（#33 范围） | `solver` 为非对象假值（`[]`/`""`/`0`/`false`）被 `req.get("solver") or {}` 静默当默认值接受（退出码 0），`ui_params --check` 拒绝（退出码 2），违反契约“solver 必须是对象” | 中 | 黄训涛 | D5 前（2026-12-23） | [#43](https://github.com/wpb0589/spq-course-design-2026/issues/43) | 已关闭：2026-12-22 复验：PR #61 合入（`1cc3390`），`verify_regression.py` RG-05 通过——`solver` 为 `[]`/`""`/`0`/`false` → 顶层 `E_INVALID_VALUE`（退出码 2）；#43 已回帖关闭 |
| R-007 | `ui_params/validator.py:169-171,478-479`（#35） | 严格口径把空白串判为 missing：`nu: ""`/`"   "`、`solver.method: null`/`"   "` 时 `--check` 退出 0 而 `solve.py` 退出 2（`E_INVALID_VALUE`）；`L: ""` 错误码不同 | 中 | 马法镇 | D5 前（2026-12-23） | [#44](https://github.com/wpb0589/spq-course-design-2026/issues/44) | 已关闭：2026-12-22 复验：PR #62 合入（`aa31e1e`），`nu="   "` 时 `--check` 与 `solve.py` 均退出 2；D4-02 并入本条；#44 已回帖关闭 |
| R-008 | `post_export/results.py:341`、`post_export.py:145`（#32 范围） | `case_id` 未做文件名校验：实测 `case_id="../escape_case"` 时 CSV/摘要在 `--outdir` 之外生成且退出码 0；Windows 非法字符报 `E_WRITE_FAILED`；非字符串 `case_id` 被 `str()` 后作文件名 | 中 | 王嘉程 | D5 前（2026-12-23） | [#45](https://github.com/wpb0589/spq-course-design-2026/issues/45) | 已关闭：2026-12-22 复验：PR #60 合入（`d3df8b9`），`case_id="../escaped"` → 退出 2、`--outdir` 未创建；`post_export` 31→38；#45 已回帖关闭 |
| R-009 | `ui_params/req_cli.py:198/207/241/252/266`（#24） | 失败分支 `emit_report()` 返回值未检查：校验失败 + `--report` 不可写时退出码仍 2（成功分支同场景返回 3），与“退出码 3 = 写出失败”不一致 | 低 | 马法镇 | D5 前（2026-12-23） | [#46](https://github.com/wpb0589/spq-course-design-2026/issues/46) | 已关闭：2026-12-22 复验：PR #62，`--check` 坏 JSON + `--report` 指向目录 → 退出 3；D4-03 并入本条；#46 已回帖关闭 |
| R-010 | `plugin_core/app/BeamBridgeMainWindow.cpp:638/919`（#25） | 后处理失败（`poRc≠0`）时状态栏仍显示“运行成功（退出码 0）”；`-uismoke` 的 `allOk` 只检查产物是否存在，未把 `poRc` 纳入判定，也未写入报告 | 低 | 王鹏博 | D5 前（2026-12-23） | [#47](https://github.com/wpb0589/spq-course-design-2026/issues/47) | 已关闭：2026-12-22 复验：PR #69 经非作者 Approve 后合入（`cef310e`），`-uismoke` 4/4（`post_fail` `post_rc=3`、状态栏红字提示并返回 false）、`-nogui` fixtures 一致；#47 已回帖关闭 |
| R-011 | `plugin_core/app/BeamBridgeMainWindow.cpp:378`（#25） | `applyPreset` 硬编码 V-001/V-003 预设，与 `ui_params/presets.py` 形成第二份数据来源（`--form-spec` 已输出 `presets[*].raw`），存在漂移风险 | 低 | 王鹏博 | D5 前（2026-12-23） | [#48](https://github.com/wpb0589/spq-course-design-2026/issues/48) | 已关闭：2026-12-22 复验：PR #69 合入（`cef310e`），`-uismoke` `preset_source=form-spec`、`preset_match_spec=true`；#48 已回帖关闭 |
| R-012 | `tests/evidence/test_report.md:4`、`tests/report_export.py`（#41） | V1.0 报告环境行只写 `git test/v1.0-evidence @ 3eaffff` 未记录 tag `v1.0`；汇总只含 `tests` 53 条，与 V1.0 全量 144 条口径需对照 `v1.0_baseline.md` 才不致误读 | 低 | 杨喆 | D5 前（2026-12-23） | [#49](https://github.com/wpb0589/spq-course-design-2026/issues/49) | 已关闭：2026-12-22 复验：PR #59 合入（`6835bfa`），报告环境行 `git v1.0 @ 3eaffff`、`--all-suites` 全量口径、`args`/`label_source`；`tests` 53→58；#49 已回帖关闭 |
| R-013 | 提交 `1c15e20`/`e0475be`/`37c169a`/`14941e3` | 马法镇 4 个 D1 提交作者邮箱 `mafazhen@users.noreply.github.com` 非 @ma24577 账号签发（其余 27 个提交用 `3367431381@qq.com`），GitHub 贡献统计可能漏计 | 低 | 马法镇 | D4 当日（2026-12-22） | [#50](https://github.com/wpb0589/spq-course-design-2026/issues/50) | 整改中：D4 提交已用绑定邮箱 `3367431381@qq.com`（PR #62 `aeeef01`/`1797060`）；历史 4 提交不改写，待马法镇回帖确认个人总结已说明归属后关闭（#50） |
| R-014 | PR #24/#25/#31/#32/#33/#35/#36/#37/#38/#41、#40 合并提交 | v1.0 相关 PR 普遍未完整套用 `.github/PULL_REQUEST_TEMPLATE.md`（缺“自查”勾选与“评审记录”栏）；#32/#33 由组长代开；PR #40 合并提交 `7cab644` 未进入 `main`（由 #42 补回） | 低 | 王鹏博 | D4 当日（2026-12-22） | [#51](https://github.com/wpb0589/spq-course-design-2026/issues/51) | 已关闭：2026-12-22 复验：PR #59~#61 与 #69 四栏齐全（#62 偏差已记录）；PR #59~#62 合并提交 `6835bfa`/`d3df8b9`/`1cc3390`/`aa31e1e` 均在 `main`；#51 已关闭 |
| R-015 | Issue #28（BUG-004） | #28 于 2026-12-22T02:37:22Z 被无关评论（PR #41/R-004 收尾记录误贴）关闭；复测 `meta="x"` 时 `solve.py` 仍退出 0、`--check` 退出 2，BUG-004 实际未修复 | 低 | 王鹏博 | D4 当日（2026-12-22） | [#52](https://github.com/wpb0589/spq-course-design-2026/issues/52) | 已关闭：2026-12-22 复验：#28 已重开 → PR #61 修复 → 复验回帖后关闭；本轮 16 个整改 Issue 均按“责任人回帖 → 非作者 Approve 合入 → 复验关闭”执行；#52 已关闭 |
| R-016 | `model_solver/README.md` 第 5 节（PR #5） | README 第 5 节 V-001~V-003 误差上界与 `verification_report.json` 实测不符（实测最大 4.184e-12 / 6.534e-12 / 4.545e-11） | 低 | 黄训涛 | D5 前（2026-12-23） | [#56](https://github.com/wpb0589/spq-course-design-2026/issues/56) | 已关闭：2026-12-22 复验：PR #61 RG-01 通过（`verify_convergence.py` 与 `verification_report.json` 逐字段一致，README §5 上界校正）；#56 已关闭 |
| R-017 | `model_solver/solve.py:178/229`、`beam_fem.py:85-89`（PR #5） | 集中力 `x` 在支座容差区间（≤2e-11 m）解析与 FEM 口径不一致，`meta.error` 报 `rel_err=1`（100%） | 低 | 黄训涛 | D5 前（2026-12-23） | [#57](https://github.com/wpb0589/spq-course-design-2026/issues/57) | 已关闭：2026-12-22 复验：PR #61 RG-02 通过（支座容差区间 analytic/beam_fem 极值一致，`meta.error` 无 `rel_err=1`）；#57 已关闭 |
| R-018 | `post_export/results.py:403-414,344`（PR #14） | 顶层/单工况 `ok` 非布尔（`"false"`/`0`/`null`）被当成功导出 6 文件 | 中 | 王嘉程 | D5 前（2026-12-23） | [#63](https://github.com/wpb0589/spq-course-design-2026/issues/63) | 已关闭：2026-12-22 复验：PR #60，顶层 `ok="false"` → 退出 2 `E_INVALID_VALUE` 且不写文件；单工况 `ok="true"` 跳过并警告；#63 已关闭 |
| R-019 | `post_export/svg_plot.py:250-252`（PR #14） | SVG `aria-label` 未转义双引号，`case_id` 含 `"` 时生成非法 XML | 低 | 王嘉程 | D5 前（2026-12-23） | [#64](https://github.com/wpb0589/spq-course-design-2026/issues/64) | 已关闭：2026-12-22 复验：PR #60 `aria-label` 转义双引号，`test_aria_label_escapes_double_quotes` 通过；#64 已关闭 |
| R-020 | `post_export/post_export.py:153-155`（PR #14） | 写出失败只打印消息，丢失 `E_WRITE_FAILED` | 低 | 王嘉程 | D5 前（2026-12-23） | [#65](https://github.com/wpb0589/spq-course-design-2026/issues/65) | 已关闭：2026-12-22 复验：PR #60 写出失败 stderr 含 `E_WRITE_FAILED`，`test_write_failure_reports_error_code` 通过；#65 已关闭 |
| R-021 | `post_export/evidence/d3_r003/mainwindow_contract_check.md:12`（PR #36） | 核验表行号范围与源码不一致（`populateResultArea` 实为 L667–L748 等） | 低 | 王嘉程 | D5 前（2026-12-23） | [#66](https://github.com/wpb0589/spq-course-design-2026/issues/66) | 已关闭：2026-12-22 复验：PR #60 `mainwindow_contract_check.md` 行号与 `main` 源码一致；#66 已关闭 |
| R-022 | `post_export/README.md` §3.2 等（PR #36） | “待王鹏博确认带工况名的截图”表述过时（Issue #6 已确认） | 低 | 王嘉程 | D5 前（2026-12-23） | [#67](https://github.com/wpb0589/spq-course-design-2026/issues/67) | 已关闭：2026-12-22 复验：PR #60 相关 README/证据“已确认”表述统一并注明 Issue #6；#67 已关闭 |
| R-023 | `ui_params/validator.py:56,361`（PR #37，D4-01） | `cases[].id` 正则 `$` 放行尾随换行，`--spec` 写出 `solve.py` 拒收的 `req.json` | 中 | 马法镇 | D5 前（2026-12-23） | [#53](https://github.com/wpb0589/spq-course-design-2026/issues/53)（D4-01） | 已关闭：2026-12-22 复验：PR #62，`id="LC1\n"` → `--spec` 退出 2 且不写文件；#53 已关闭 |
| R-024 | `ui_params/validator.py:51-65` vs `form_spec.py:12-122`（PR #37，D4-04） | 选项/边界常量两处重复维护，缺一致性约束 | 低 | 马法镇 | D5 前（2026-12-23） | [#53](https://github.com/wpb0589/spq-course-design-2026/issues/53)（D4-04） | 已关闭：2026-12-22 复验：PR #62 校验常量从 `form_spec.py` 派生 + 单源一致性测试；#53 已关闭 |
| R-025 | `ui_params` 严格 ↔ `solve.py`（PR #37，D4-05） | 跨模块口径差异未成文、“严格一致”表述过强（含 solve 侧 `project`/`name` 未校验等） | 低 | 马法镇（solve 侧黄训涛） | D5 前（2026-12-23） | [#53](https://github.com/wpb0589/spq-course-design-2026/issues/53)（D4-05） | 已关闭：2026-12-22 复验：PR #62 新增 `ui_params/STRICT_CHECK_DIFF.md` 与 18 行差分矩阵；`docs/d3_interface_conventions.md` v1.2 同步；#53 已关闭 |
| R-026 | `ui_params/tests/test_validator.py`（PR #37，D4-06） | D4-01~D4-05 分支及 `/api/presets` 缺测试 | 低 | 马法镇 | D5 前（2026-12-23） | [#53](https://github.com/wpb0589/spq-course-design-2026/issues/53)（D4-06） | 已关闭：2026-12-22 复验：PR #62 新增 6 个用例，`ui_params` 60→66；#53 已关闭 |
| R-027 | `tests/cross_test_checklist.md:119,55,64`（PR #41，T4-01） | CT-025 重定向在默认中文 Windows 为 GBK 字节（非 UTF-8），外部交叉组按清单执行会判 F | 中 | 杨喆 | D5 前（建议交叉测试发令前） | [#58](https://github.com/wpb0589/spq-course-design-2026/issues/58)（T4-01） | 已关闭：2026-12-22 复验：PR #59 清单 v6，CT-025 改 `python -X utf8` 并在第 3 节注明编码；#58 已关闭 |
| R-028 | `tests/test_contract.py:388-397`（PR #41，T4-02） | TC-009 未覆盖“失败工况 id 仍计入已用 id”原始回归场景 | 低 | 杨喆 | D5 前（2026-12-23） | [#58](https://github.com/wpb0589/spq-course-design-2026/issues/58)（T4-02） | 已关闭：2026-12-22 复验：PR #59 TC-009 增“首个工况失败仍占用 id”子用例；#58 已关闭 |
| R-029 | `tests/report_export.py:117-121`（PR #41，T4-03） | 通过率 `(total-bad)/total` 把 skipped/expected_failure 计为通过 | 低 | 杨喆 | D5 前（2026-12-23） | [#58](https://github.com/wpb0589/spq-course-design-2026/issues/58)（T4-03） | 已关闭：2026-12-22 复验：PR #59 通过率改 `passed/total`（`pass_rate` + `passed_rate_basis` + `tests.ok`）；#58 已关闭 |
| R-030 | `tests/report_export.py:303` → `test_report.md:5`（PR #41，T4-04） | MD 执行命令硬编码，未记录实际参数；JSON 无 `args`/`label_source` | 低 | 杨喆 | D5 前（2026-12-23） | [#58](https://github.com/wpb0589/spq-course-design-2026/issues/58)（T4-04） | 已关闭：2026-12-22 复验：PR #59 报告 JSON 增 `args`/`label_source`，MD 渲染实际执行命令；#58 已关闭 |
| R-031 | `tests/test_contract.py:642`（PR #41，T4-05） | TC-048 容差 `1e-4` 与 README/QG-02 `1e-6` 不一致 | 低 | 杨喆 | D5 前（2026-12-23） | [#58](https://github.com/wpb0589/spq-course-design-2026/issues/58)（T4-05） | 已关闭：2026-12-22 复验：PR #59 TC-048 容差收紧为 `1e-6`；#58 已关闭 |
| R-032 | `tests/cross_test_checklist.md:90,6,168`、`tests/README.md:15`（PR #41，T4-06） | 第 5 节类型配比计数错误（12+6+4+3+1+8≠27）；v3/v4 版本表述不一致 | 低 | 杨喆 | D5 前（2026-12-23） | [#58](https://github.com/wpb0589/spq-course-design-2026/issues/58)（T4-06） | 已关闭：2026-12-22 复验：PR #59 清单 v6 第 5 节类型配比逐行实测计数；#58 已关闭 |
| R-033 | `tests/report_export.py:run_other_suites`（PR #59） | `--all-suites` 子套件失败时不保留输出；复验期间 `ui_params` 3 次偶发 rc=1 无法定位（后续 15+ 次未复现） | 低 | 王鹏博 | D5 前（2026-12-23） | [#71](https://github.com/wpb0589/spq-course-design-2026/issues/71) | 已关闭：2026-12-22 复验：PR #73 合入（`5da521c`），`output_tail`（末 2000 字符）+ 自动重试 1 次（`retried`/`first_returncode`）；`tests` 58→60、全量 164/164；#71 已回帖关闭 |

> 编号说明：R-006~R-015 为组长主审发现（10 条：中 3 低 7）；R-016~R-017 为杨喆→黄训涛（2 条低）；R-018~R-022 为马法镇→王嘉程（1 中 4 低）；R-023~R-026 为王嘉程→马法镇新编号（1 中 3 低；D4-02/D4-03 并入 R-007/R-009）；R-027~R-032 为黄训涛→杨喆（1 中 5 低）。合计 **27 条（中 6、低 21）**；R-033 为复验观察新增 1 条（低），共 **28 条（中 6、低 22）**。所有问题已同步到对应 PR/Issue 评论（#53、#58 为交叉评审清单与映射表；#43~#46、#56、#57、#63~#67 为逐条跟踪）。

## 5. 过程合规检查

| 检查项 | 结果 | 证据/说明 |
|---|---|---|
| `protect-main` ruleset | 生效 | ruleset `30088189`（branch, active）：`pull_request`（`required_approving_review_count=1`、`dismiss_stale_reviews_on_push=true`、`required_review_thread_resolution=true`、`allowed_merge_methods=[squash, merge, rebase]`）+ `deletion` + `non_fast_forward`，`bypass_actors=[]` |
| PR + 非作者 Approve 流程 | 合规 | v1.0 相关 PR #24~#42 均为 PR 合入且至少 1 名非作者 Approve（PR 作者与 Approve 人不同）；组长自审 PR 未自我 Approve；整改 PR #59~#62 与 #73 均经组长（非作者）Approve 后合入（review 6452614407/6452614567/6452614689/6452614829/6453990645）；组长整改 PR #69 与文档 PR #54 经 @ma24577 Approve 后合入（review 6452727829/6452730397）；无自我 Approve |
| PR 模板使用 | 部分不合规（已登记整改） | 仅 #29 四栏齐全；其余缺“自查”/“评审记录”栏 → R-014（#51）；本批整改 PR #59~#61、#69、#73 严格套用四栏（#62 正文为自定义分节，偏差已记录）；文档 PR #54 套用四栏 |
| Issue 标签与模板 | 合规 | BUG-002~004、BUG-005~014、BUG-015~021 均带 `类型:*`、`严重程度:*`、`阶段:*` 标签并指派责任人；BUG-002（#26）修复关闭有效；BUG-003（#27）/BUG-004（#28）随 PR #61 修复并复验关闭；BUG-005~021（#43~#46、#49、#56、#57、#63~#67）与 #53/#58 均已复验关闭（16 个）；BUG-009/010（#47/#48）随 PR #69 合入并复验关闭；BUG-022（#71，R-033）随 PR #73 整改并复验关闭；BUG-012（#50，R-013）待马法镇回帖；其余 27/28 已关闭（可修复类 27/27） |
| 提交作者归属 | 基本合规（1 项偏差） | 提交作者名/邮箱：王鹏博（`wpb0589`，`2629055306@qq.com`）、马法镇（`ma24577`，`3367431381@qq.com`，4 个 D1 提交为 `mafazhen@users.noreply.github.com` → R-013/#50；D4 整改提交 `aeeef01`/`1797060` 已用绑定邮箱 `3367431381@qq.com`）、黄训涛（`2727055287@qq.com`）、王嘉程（`3886652870@qq.com`）、杨喆（`yangzhe@users.noreply.github.com`）；GitHub contributors：wpb0589 39、ma24577 27、yangzhe 8、thanatoswebkit 8、688688wang 7 |
| 目录边界 | 合规 | 逐提交 `--name-only` 核对：成员仅改本人目录；`fixtures/`、`docs/data_contract.md` 在 D3/D4 期间未被修改；整改 PR #59~#62 分别只改 `tests/`、`post_export/`、`model_solver/`、`ui_params/`；组长整改 PR #69 只改 `plugin_core/` 与 `docs/`；PR #73 只改 `tests/` |
| 合并提交进入 `main` | 1 项异常（已补回） | PR #40 合并提交 `7cab644` 未进入 `main`（`git merge-base --is-ancestor 7cab644 main` 返回 1），PR #42 补回 → R-014（#51） |

## 6. 过程质量指标取数（供 04 软件质量改进报告）

| 指标 | 取数口径 | 当前值（2026-12-22，整改复验后） |
|---|---|---|
| 代码评审次数 | GitHub PR Review（组长主审 + 成员配对 + 组长复验 Approve + 成员合入 Approve） | **26 次**（主审/配对/组长复验口径）：组长主审 16 次（16 个 PR，全部 Comment）+ 成员配对 5 条 Review（4 对全部完成：马法镇 2 条、王嘉程 1 条、黄训涛 1 条、杨喆 1 条；含 2 条 REQUEST_CHANGES）+ 组长对整改 PR 的复验 Approve 5 次（#59~#62 review 6452614407/6452614567/6452614689/6452614829、#73 review 6453990645）；另成员合入 Approve 2 次（@ma24577 对 #69 review 6452727829、#54 review 6452730397），GitHub Review 记录合计 28 条 |
| 代码评审问题数 | R-006 起台账条目 | **28 条**（中 6：R-006/R-007/R-008/R-018/R-023/R-027；低 22）；组长主审 10 条 + 交叉互审 17 条 + 复验观察 1 条（R-033） |
| 问题整改关闭率 | 已复验关闭 / 登记总数 | **27/28 = 96.4%** 已复验关闭（R-006~R-012、R-014~R-033）；可修复类 **27/27 = 100%**；仅 R-013（#50，提交作者邮箱流程项）待马法镇回帖确认个人总结后关闭；已关闭 27 条均在 D4 当日整改复验（2026-12-22） |
| 过程合规问题数 | 第 5 节不合规项 | 3 项（PR 模板、作者邮箱、悬空提交）+ Issue 误关闭 1 项，均已登记整改：PR 模板已按四栏执行、悬空提交已补回、Issue 误关闭已重开并纠正关闭流程、作者邮箱 D4 提交已绑定（历史 4 提交说明待回帖） |
| 整改验证覆盖 | 合入后 `main @ 5da521c` 复验 | `tests` 60/60、`ui_params` 66/66、`post_export` 38/38（合计 **164/164**）；`model_solver/verify_regression.py` 5/5、`verify_driver_call.py` 12/12；`-uismoke` 4/4（`ok=true`，PR #69 合入后复跑）、`-nogui` fixtures 一致；R-033 失败路径 mock 实测（`output_tail`/`retried`）通过 |

## 7. 交接与下一步

1. **整改复验结果（2026-12-22，`main @ 5da521c`）**：整改 PR #59（`6835bfa`）、#60（`d3df8b9`）、#61（`1cc3390`）、#62（`aa31e1e`）、组长整改 #69（`cef310e`）、#73（`5da521c`，含 R-033 与 D5 基线）全部合入；R-006~R-033 共 28 条中 **27 条已复验关闭**（R-006~R-012、R-014~R-033；可修复类 27/27），16 个整改 Issue（#27、#28、#43~#46、#49、#53、#56~#58、#63~#67）与 #47/#48/#71 均已回帖复验结论并关闭；三套用例 60/66/38 全绿（合计 164）、`verify_regression.py` 5/5、`verify_driver_call.py` 12/12、`-uismoke` 4/4。
2. **未闭环 1 条**：R-013（#50，低，流程项）——马法镇 4 个 D1 历史提交作者邮箱未绑定，D4 起已统一用绑定邮箱（`3367431381@qq.com`）；待 @ma24577 在 #50 回帖确认个人总结已说明归属后关闭。
3. **待办**：① 马法镇在 #50 回帖（R-013 关闭）；② 主笔马法镇将第 4 节 4.1~4.3 写入 `docs/02`（目前仍为预留模板，交接与最新状态见 Issue #55，材料见本记录第 1~6 节）；③ D5 交叉测试按 `tests/evidence/d5_dispatch.md`、清单 v7 发起（缺陷续编从 `BUG-023` 起）；④ 复验与指标数据交 04 报告引用；⑤ D6 末打 `v2.0` tag。
