# D5 组内模拟外组测试组织与对接包（杨喆 / 测试与质量度量）

> **性质声明：本次为组内模拟外组测试（非真实第三方）。** D5 不邀请真实第三方小组，由第 08 组 4 名成员按 Issue #78 §2 分工测试非本人负责模块；`docs/03`、`docs/04`、本文件与所有汇总均须写明“**组内模拟外组测试（非真实第三方）**”，不得表述为真实外组/第三方测试。

- 编制时间：2026-12-22（D5），**v9（按组长 Issue #78 口径裁定与 PR #81 评审修订）**
- 被测版本：主口径 `main @ 448e079`（D5 基线）；补充表 v8 `v1.0` annotated tag @ `3eaffff`
- 清单：`tests/cross_test_checklist.md` **v9**（5.1 主口径 CT-001~CT-020 + 5.2 补充表 v8-CT-001~CT-027）
- 组织 / 抽查 / 汇总：杨喆（tests；主口径角色为抽查复核）；组长王鹏博（发令、验收、缺陷分派）
- 主口径执行人（Issue #78 §2）：马法镇（CT-001~005，主窗口/`plugin_core`）、王嘉程（CT-006~010，`model_solver`）、黄训涛（CT-011~015，`post_export`）、王鹏博（CT-016~020，`ui_params`）
- 主口径结果：**P 17 / F 1 / 阻塞 2**（执行 18 条，通过率 94.4%）；**新缺陷 1 条：BUG-023（#86）**；杨喆主口径抽查 CT-001/006/011/016 **4/4 一致**（`tests/evidence/cross_test_2026-12-22_sim/main_spotcheck/`）
- 补充表 v8 结果（不并列为主表）：补充表 v8-CT-001~CT-027 共 27 条，**P 27 / F 0 / 阻塞 0**、0 新缺陷、观察项 O-01/O-02；**27 条由杨喆统一脚本化执行留痕（14:42~14:44，本机 `out/sim_ext`）、各成员复核确认**；证据 `tests/evidence/cross_test_2026-12-22_sim/`

---

## 1. 口径与规则（清单 v9 第 1.1 节摘要）

1. **性质**：组内模拟外组测试（非真实第三方），不邀请真实外组；所有材料必须注明。
2. **主口径分工（Issue #78 §2，按被测模块分工）**：见第 2 节上表；每人均测非本人负责模块；各成员在本人环境执行并留存证据；杨喆只做抽查复核与汇总。
3. **补充表规则（v8，不并列为主表）**：v8 按“不测本人模块”分四段（v8-CT-001~027），与主口径编号段重叠、含义不同；仅作补充交叉执行记录保留，引用写“**补充表 v8-CT-xxx**”；其 27 条为**杨喆统一脚本化执行留痕、各成员复核确认**，不表述为成员本人执行。
4. **信息隔离（只用公开文档与 CLI 提示）**：只用根 `README.md`、`docs/data_contract.md`、`docs/d3_interface_conventions.md`、`docs/05_操作说明.md`、各模块 README、清单，以及 `--help` / `--form-spec` / 报错信息；**不读被测模块源码、不询问作者**；期望值以清单“期望”列与独立 oracle 闭式公式为准。
5. **环境一致**：主口径 `main @ 448e079` 干净克隆 + `mkdir out`；补充表 `v1.0 @ 3eaffff` 全新克隆 + `mkdir out`；均不改被测代码。
6. **记录真实**：实测列来自实际运行并附命令输出/截图；执行人归属必须与证据生成人一致；异常先复跑排除输入错误，再按 `BUG-023` 起登记（先 Issue 后回填清单第 6 节）。
7. **时限**：主口径各成员 16:00 前提交本人 CT 段与证据；杨喆 16:00~16:20 抽查复核；18:00 前汇总交王鹏博。

## 2. 角色表与 CT 编号段

**（1）主口径（Issue #78 §2，D5 统稿口径）**

| 姓名 | 组内角色 / 负责模块（不得测） | 被测对象（模拟外组） | CT 编号段 | 条数 | 结果 | 证据（模块证据目录 / PR） |
|---|---|---|---|---|---:|---|---|
| 马法镇 | `ui_params` 参数界面与校验 | 主窗口 / `plugin_core` | CT-001~CT-005 | 5 | P 2 / F 1（BUG-023）/ 阻塞 2 | `ui_params/evidence/d5_ct_mainwindow/`（PR #87） |
| 王嘉程 | `post_export` 后处理与导出 | `model_solver` CLI | CT-006~CT-010 | 5 | 5/5 P（97/97） | `post_export/evidence/d5_sim_external_model_solver/`（PR #88） |
| 黄训涛 | `model_solver` 求解器 | `post_export` | CT-011~CT-015 | 5 | 5/5 P（106/106） | `model_solver/evidence/d5_sim_external/post_export/`（PR #84，已合入） |
| 王鹏博 | 组长 / `plugin_core`、FastCAE 集成 | `ui_params` | CT-016~CT-020 | 5 | 5/5 P（32/32） | `plugin_core/evidence/d5_sim_external/ui_params/`（PR #79） |
| 杨喆 | `tests` 测试与质量度量 | 抽查复核 | — | — | 抽查 CT-001/006/011/016 4/4 一致 | `tests/evidence/cross_test_2026-12-22_sim/main_spotcheck/` |

**（2）补充表 v8（不并列为主表；证据在 `tests/evidence/cross_test_2026-12-22_sim/`）**

| 执行/复核 | 负责模块（不得测） | v8 CT 编号段 | 条数 | 证据文件 |
|---|---|---|---:|---|
| 杨喆脚本化留痕；王鹏博复核确认 | `plugin_core`、FastCAE 集成 | 补充表 v8-CT-001~007 | 7 | `CT-001.txt`~`CT-007.txt` |
| 杨喆脚本化留痕；马法镇复核确认 | `ui_params` 参数界面与校验 | 补充表 v8-CT-008~014 | 7 | `CT-008.txt`~`CT-014.txt` |
| 杨喆脚本化留痕；王嘉程复核确认 | `post_export` 后处理与导出 | 补充表 v8-CT-015~019 | 5 | `CT-015.txt`~`CT-019.txt` |
| 杨喆脚本化留痕；黄训涛复核确认 | `model_solver` 求解器 | 补充表 v8-CT-020~027 | 8 | `CT-020.txt`~`CT-027.txt` |
| 杨喆（组织 / 抽查 / 汇总） | `tests` 测试与质量度量 | 不分配 | — | `spotcheck.txt/json`、`summary.json`、`issue_draft.md` |

## 3. 发全员消息（可直接复制）

**① 口径修订说明（按组长 Issue #78 裁定与 PR #81 评审）**

```text
【D5 交叉测试口径修订｜组内模拟外组测试（非真实第三方）】
按组长 Issue #78 裁定：D5 统稿以 Issue #78 §2 分工与 CT-001~CT-020 为准（按被测模块分工）：
  · 马法镇：CT-001~CT-005（测主窗口 / plugin_core）
  · 王嘉程：CT-006~CT-010（测 model_solver）
  · 黄训涛：CT-011~CT-015（测 post_export）
  · 王鹏博：CT-016~CT-020（测 ui_params）
  · 杨喆：抽查复核、汇总 CT/BUG 并回填 Issue #78 / docs/03 / docs/04
我 14:40 发的清单 v8 CT-001~CT-027（不测本人模块）与上述编号段重叠、含义不同，仅作“补充表 v8-CT-xxx”保留，不并列为主表；v8 的 27 条由我统一脚本化执行留痕、请各位复核确认，不写成各位本人执行。主口径证据请放各人模块证据目录，按 Issue #78 回填。
```

**② 主口径抽查复核结果（发群）**

```text
【主口径抽查复核】我在全新 main @ 0f13f68 克隆复跑 CT-001/006/011/016，4/4 与各角色记录一致：
- CT-001（马法镇，主窗口简支全跨均布）：5 步退出码 0，M_max=500000.0、w_max=0.054253472222（相对误差 4.10e-12），6 文件，CSV 无 BOM/CRLF/表头 x,M,V,w,sigma；
- CT-006（王嘉程，model_solver）：两 fixtures 与 fixtures/res_*.json 逐字段一致（忽略 meta）；
- CT-011（黄训涛，post_export）：rc=0，6 文件，CSV 无 BOM/CRLF/表头一致；
- CT-016（王鹏博，ui_params --spec）：rc=0/0，report.ok=true、issues=[]、n_points=21（int）。
证据：tests/evidence/cross_test_2026-12-22_sim/main_spotcheck/。
```

**③ 问题清单与汇总（18:00 前交王鹏博）**

```text
【D5 交叉测试汇总（Issue #78 口径）】组内模拟外组测试（非真实第三方）：
- 主口径 CT-001~CT-020 共 20 条：P 17 / F 1 / 阻塞 2（执行 18 条，通过率 94.4%）；CT-003/CT-004 本机无 Qt/MSVC/FastCAE 构建树标阻塞，已对构建机 PR #79 产物复核 11/11、5/5 一致。
- 新缺陷 1 条：BUG-023（#86，主口径 CT-002 马法镇发现，悬臂自由端集中力 V_min=0 与 V 序列/曲线不一致，低，黄训涛主责/王嘉程协同，期限 2026-12-23）。
- 补充表 v8-CT-001~CT-027（v1.0 @ 3eaffff）：27/27 P、0 新缺陷、观察项 O-01/O-02；由我统一脚本化执行留痕、各成员复核确认；抽查 4/4 一致。
- 证据：主口径见各角色模块证据目录（ui_params/evidence/d5_ct_mainwindow/、post_export/evidence/d5_sim_external_model_solver/、model_solver/evidence/d5_sim_external/post_export/、plugin_core/evidence/d5_sim_external/ui_params/）；补充表见 tests/evidence/cross_test_2026-12-22_sim/；Issue #80 / PR #81 / Issue #78 §7。
- 提醒：docs/03、docs/04 与所有汇总必须写“组内模拟外组测试（非真实第三方）”。
```

**④ 回执格式（各成员回传时照抄）**

```text
【模拟外组测试回执】执行人：___；主口径 CT 段：CT-___~CT-___（被测 ___）；时间：2026-12-22 HH:MM；版本：main @ 448e079
用例：共 __ 条，P __ / F __ / 阻塞 __；新缺陷：无 / BUG-___（简述）；证据：<模块>/evidence/d5_.../（命令、输出/截图）
```

## 4. 时间表（2026-12-22）

| 时间 | 事项 | 责任 | 状态 |
|---|---|---|---|
| 14:40 | 发布清单 v8（模拟外组规则/角色表/证据要求）并脚本化执行 27 条 | 杨喆 | 已完成（PR #81 `1ba4981`、Issue #80）；后按 Issue #78 降为补充表，执行归属如实修订为“杨喆脚本化留痕、各成员复核确认” |
| 14:45 | 组长发令：D5 范围、时间表、Issue #78 §2 分工与 CT-001~020 | 王鹏博 | 已完成（Issue #78；文本见 `docs/d5_test_record.md` 第 2 节） |
| 14:41~15:09 | 主口径四人各自实跑本人 CT 段并留存证据 | 马法镇、王嘉程、黄训涛、王鹏博 | 已完成：黄训涛 5/5 P（PR #84 已合入）、王鹏博 5/5 P（PR #79）、王嘉程 5/5 P（PR #88）、马法镇 P 2 / F 1 / 阻塞 2（PR #87，CT-002 登记 BUG-023） |
| 15:01~15:11 | 组长核对 PR #81 并提出口径/缺陷统计/过程合规修订意见 | 王鹏博 | 已完成（PR #81 CHANGES_REQUESTED + Issue #78 评论） |
| 15:23~15:27 | 杨喆主口径抽查复核 CT-001/006/011/016（全新 `main` 克隆） | 杨喆 | 已完成：4/4 与记录一致（`main_spotcheck/`） |
| 15:3x | 杨喆按裁定修订清单 v9、03/04 v0.2、Issue #80 与证据说明并回帖 | 杨喆 | 已完成，待组长复验 Approve |
| 18:00 前 | CT-xxx / BUG-xxx 汇总（附证据）交王鹏博 | 杨喆 | 已就绪（Issue #80 汇总帖 + PR #81 + 证据目录 + Issue #78 §7 回填） |

## 5. 清单 v9 核对记录（2026-12-22）

| 核对项 | 核对结果 | 依据 |
|---|---|---|
| 主口径编号与分工 | 与 Issue #78 §2 一致：马法镇 CT-001~005、王嘉程 CT-006~010、黄训涛 CT-011~015、王鹏博 CT-016~020、杨喆抽查复核 | 清单 1.2（1）、5.1；`docs/d5_test_record.md` §4 |
| 补充表 v8 标注 | 5.2 明确为“补充交叉执行记录，非主表”，引用写“补充表 v8-CT-xxx”，给出内容对应关系 | 清单 1.2（2）、5.2 |
| 过程合规 | 补充表 27 条写“杨喆统一脚本化执行留痕、各成员复核确认”；主口径各成员本人执行并给证据目录 | 清单 1.1、3.1、8；证据 `README.md` |
| 主口径结果 | CT-001~CT-020：P 17 / F 1 / 阻塞 2；BUG-023（#86）已登记并分派 | 清单 5.1、6；Issue #78 §7/#8；Issue #86 |
| 主口径抽查复核 | 全新 `main @ 0f13f68` 克隆复跑 CT-001/006/011/016：4/4 一致 | `tests/evidence/cross_test_2026-12-22_sim/main_spotcheck/` |
| 补充表 v8 抽查 | 独立第二份 `v1.0` 克隆复跑 v8-CT-001/006/011/016：4/4 一致 | `spotcheck.txt/json` |
| 版本一致性 | 清单头/第 9 节 v9；`tests/README.md` 同步 v9；`docs/03`/`docs/04` v0.2；`d5_dispatch.md` v9 | 本分支提交 |
| 缺陷编号 | D5 从 BUG-023 续编，已用 BUG-023（#86）；D5 后续从 BUG-024 续编 | 清单第 6 节；Issue #86 |

## 6. 执行记录归档与取数口径

- 主口径证据：`ui_params/evidence/d5_ct_mainwindow/`（CT-001~005）、`post_export/evidence/d5_sim_external_model_solver/`（CT-006~010）、`model_solver/evidence/d5_sim_external/post_export/`（CT-011~015）、`plugin_core/evidence/d5_sim_external/ui_params/`（CT-016~020）；抽查复核 `tests/evidence/cross_test_2026-12-22_sim/main_spotcheck/`。
- 补充表证据：`tests/evidence/cross_test_2026-12-22_sim/`（`README.md`、`ENV.txt`、`CT-001.txt`~`CT-027.txt`、`summary.json`、`spotcheck.txt/json`、`main_spotcheck/`、`known_v10_defects.txt`、`issue_draft.md`）。
- 记录与证据一致性：清单第 5 节“实测/结论”列与各角色 `CT_REPORT.md`、Issue #78 §7 回填一致；抽查由独立克隆复跑，4/4 一致。
- `docs/03_软件测试报告.md`（v0.2）、`docs/04_软件质量改进报告.md`（v0.2）按 Issue #78 主口径成稿并统一注明“**组内模拟外组测试（非真实第三方）**”。
- 说明：本机无可用 IM，群消息文本已备于第 3 节，由杨喆在群内转发；实际发送截图/回复按真实情况补入（不预填、不编造）。
