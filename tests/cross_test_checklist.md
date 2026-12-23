# 组间交叉测试清单（D5 · 杨喆 / 测试与质量度量）

用途：D5 交叉测试按本清单执行并填写，一物一号（CT-xxx / BUG-xxx / R-xxx），
执行记录作为 `03 软件测试报告` 与 `04 软件质量改进报告` 的数据来源。

> **本次性质：组内模拟外组测试（非真实第三方）。** 按课程/进度安排，D5 不邀请真实第三方小组，由第 08 组 4 名成员交叉扮演外组测试员；`docs/03_软件测试报告.md`、本清单与所有汇总均须写明“**组内模拟外组测试（非真实第三方）**”，不得表述为真实外组/第三方测试。

- 当前版本：**v12（D6 收尾同步：`v2.0` 已打 tag、BUG-024 整改关闭、V2.0 数据回填，2026-12-22）**：
  - **v12 变更**：`v2.0` annotated tag @ `8311882` 已打出；BUG-024（#94）由 PR #98（`3796219` 先补 6 项红灯回归 + `4fb141b` 修复）经组长 Approve 合入 `main @ c891b38`，`ui_params` 66→72，组长复验并于 #94 回帖关闭，杨喆在 `v2.0 @ 8311882` 独立复验通过（`tests/evidence/d6_v2_verify.txt`）；V2.0 实测 `tests` 61/61、`ui_params` 72/72、`post_export` 42/42 = **175/175（100.0%）**，缺陷 **24/24 关闭（100%，高/中 6/6）**；`docs/03` v0.6 §10、`docs/04` v0.6 §8 已按实测回填。
  - **v11（仍有效）**：BUG-023（#86）由 PR #90（黄训涛主责）+ PR #91（王嘉程协同）整改、组长复验关闭；杨喆在 `main @ d754b63` 独立复验（`tests/evidence/d6_bug023_verify.txt`）并补 `tests` 回归用例 **TC-061**（`tests` 60→61）；O-01/O-MS-02/O-MS-03（PR #90）与 O-02（PR #89）全部闭环；D6 报告骨架与可复现命令见 `docs/03` v0.5、`docs/04` v0.5、`tests/evidence/d6_reproduce.md`。
  - **v10（仍有效）**：**O-02 闭环**：补充表 v8-CT-015 命令统一为 `python tests/batch_runner.py --repeat 3 --out out/batch_stats.json`；`batch_runner.py` 已改为**未传 `--out` 也默认落盘 `out/batch_stats.json`**（仅打印加 `--no-out`），证据 `tests/evidence/d5_wrapup/o02_batch_runner.txt`、`tests/README.md` 第 12 节。
  - **v9 口径（仍有效）**：D5 统稿以 **Issue #78 §2 分工与 CT-001~CT-020** 为准（马法镇 CT-001~005 测主窗口/`plugin_core`、王嘉程 CT-006~010 测 `model_solver`、黄训涛 CT-011~015 测 `post_export`、王鹏博 CT-016~020 测 `ui_params`、杨喆抽查复核）；本清单 v8 的“不测本人模块”CT-001~CT-027 **仅作补充交叉执行记录保留**，引用时写“**补充表 v8-CT-xxx**”，不得称为主表，不得与主口径 CT-xxx 混用。
  - **过程合规**：补充表 v8-CT-001~CT-027 的 27 条日志为**杨喆统一脚本化执行留痕（2026-12-22 14:42~14:44，本机 `out/sim_ext`）、各成员复核确认**，不表述为各成员本人执行；主口径 CT-001~CT-020 由各成员在本人环境按 Issue #78 分工实跑并留存证据（PR #79/#84/#87/#88 均已合入）。
  - **缺陷统计**：D5 新缺陷 **BUG-023**（#86，马法镇主口径 CT-002 发现，低，黄训涛主责/王嘉程协同，期限 2026-12-23）；补充表 v8-CT 未新增缺陷。
  - 历史版本：v3 对齐 `docs/d3_interface_conventions.md` v1.0（v8-CT-025~027）；v4 回填 `v1.0` 提交号 `3eaffff`；v5 补 `mkdir out`（`solve.py` 不建输出目录）；v6 整改 T4-01/T4-06（`-X utf8` 重定向、类型配比逐行统计）；v7 缺陷续编起点改 `BUG-023`、CT-018 同 `n_points`；v8 增加模拟外组规则/角色表/证据要求并回填 27 条实测（作为补充表保留）；v9 按组长 Issue #78 / PR #81 评审裁定改主口径 CT-001~020 与补充表 v8-CT，过程合规按实表述。
- 被测对象：第 08 组《梁桥受力分析软件》；主口径被测版本 `main` @ `448e079`（D5 基线；当前 `main` `0f13f68` 仅叠加 PR #84 证据目录，被测代码未变），补充表 v8 被测版本 `v1.0` tag @ `3eaffff`。

## 1. 基本信息

| 项目 | 内容 |
|---|---|
| 交叉方（小组 / 姓名） | 第 08 组**模拟外组**（组内 4 人交叉，**非真实第三方**） |
| 主口径执行人（Issue #78 §2） | 马法镇（CT-001~005）、王嘉程（CT-006~010）、黄训涛（CT-011~015）、王鹏博（CT-016~020） |
| 补充表 v8 执行/复核 | 执行：杨喆统一脚本化执行留痕（本机 `out/sim_ext`）；复核确认：王鹏博、马法镇、王嘉程、黄训涛（各成员已确认，组长另按原命令复跑 v8-CT-001~007 7/7 与 ui_params 4/4） |
| 本方执行人 | 杨喆（第 08 组，测试与质量度量；主口径角色为抽查复核，不填主口径 CT 记录） |
| 测试日期 / 时段 | 主口径 2026-12-22 14:41~15:20（各成员本人环境实跑）；补充表 v8 2026-12-22 14:42~14:45（杨喆脚本化留痕）；杨喆主口径抽查复核 15:23~15:27 |
| 被测版本 | 主口径 `main` @ `448e079`；补充表 v8 `v1.0` tag @ `3eaffff` |
| 被测仓库 | <https://github.com/wpb0589/spq-course-design-2026> |
| 契约版本 | `docs/data_contract.md` v1.0；D3 接口约定 `docs/d3_interface_conventions.md` v1.0（表单/`post_export` 输出/`solve.py` 调用） |
| 执行环境 | Windows 11，Python 3.13.14，仅标准库；主口径 `main` 干净克隆（`mkdir out`），补充表 `git clone --branch v1.0 --depth 1`（`mkdir out`） |
| 跟踪 Issue | #78（D5 集中测试组织、CT/BUG 汇总与缺陷分派）；#80（杨喆 D5 汇总）；#86（BUG-023）；PR #81（本清单 + 03/04 报告）、PR #79/#84/#87/#88（各角色 CT 证据） |

### 1.1 「模拟外组」规则（D5 执行口径）

1. **性质声明**：本次为**组内模拟外组测试（非真实第三方）**，不邀请真实外组；所有记录、汇总、`docs/03`、`docs/04` 与答辩材料均须写明该表述，不得写成“真实第三方/外组测试”。
2. **主口径分工（Issue #78 §2，按被测模块分工）**：马法镇测主窗口/`plugin_core`（CT-001~005）、王嘉程测 `model_solver`（CT-006~010）、黄训涛测 `post_export`（CT-011~015）、王鹏博测 `ui_params`（CT-016~020）；杨喆只做抽查复核、汇总与报告，不填主口径 CT 记录。每人测的均为非本人负责模块。
3. **补充表规则（v8，不并列为主表）**：v8 的“每人不测自己模块”CT-001~CT-027 与 Issue #78 分工编号段冲突，仅作补充交叉执行记录保留，引用时写“**补充表 v8-CT-xxx**”；其 27 条由**杨喆统一脚本化执行留痕、各成员复核确认**。
4. **信息隔离（只用公开文档与 CLI 提示）**：执行人只使用根 `README.md`、`docs/data_contract.md`、`docs/d3_interface_conventions.md`、`docs/05_操作说明.md`、各模块 README、本清单，以及 CLI 提示（`--help`、`--form-spec`、报错信息）；**不阅读被测模块源码、不询问作者**。期望值以本清单“期望”列与独立 oracle（`tests/oracle.py` 闭式公式）为准。
5. **环境一致**：主口径在 `main @ 448e079` 干净克隆上执行（`mkdir out`，不改被测代码）；补充表在全新 `v1.0` 克隆上执行；`v1.0` 上已知缺陷（BUG-003/004）按已知缺陷备注，不重复登记。
6. **记录真实**：实测列必须来自实际运行并附命令输出/截图；不得抄期望值或编造；执行人归属必须与证据生成人一致（谁执行谁留痕，统一脚本化执行的须如实注明）。
7. **缺陷登记**：发现异常先复跑一次排除输入错误，确认后当天按 `BUG-023` 起开 Issue（先 Issue 后回填第 6 节）；不重复登记已知缺陷。

### 1.2 角色表与 CT 编号段

**（1）主口径：Issue #78 §2 分工与 CT-001~CT-020（D5 统稿、`docs/03`/`docs/04` 与对外材料一律采用）**

| 姓名 | 组内角色 / 负责模块（不得测） | 被测对象（模拟外组） | CT 编号段 | 条数 | 当前结果 | 证据 / 合入状态 |
|---|---|---|---|---:|---|---|
| 马法镇 | `ui_params` 参数界面与校验 | 主窗口 / `plugin_core` | CT-001~CT-005 | 5 | P 2 / F 1（BUG-023）/ 阻塞 2（CT-003/004 本机无构建树，构建机产物复核 11/11、5/5 一致） | `ui_params/evidence/d5_ct_mainwindow/`（PR #87，待合入） |
| 王嘉程 | `post_export` 后处理与导出 | `model_solver` CLI | CT-006~CT-010 | 5 | 5/5 P（检查项 97/97，新缺陷 0，观察项 3 条） | `post_export/evidence/d5_sim_external_model_solver/`（PR #88，待合入） |
| 黄训涛 | `model_solver` 求解器 | `post_export` | CT-011~CT-015 | 5 | 5/5 P（检查项 106/106，新缺陷 0） | `model_solver/evidence/d5_sim_external/post_export/`（PR #84，已合入 `07f5899`） |
| 王鹏博 | 组长 / `plugin_core`、FastCAE 集成 | `ui_params` | CT-016~CT-020 | 5 | 5/5 P（检查项 32/32，新缺陷 0） | `plugin_core/evidence/d5_sim_external/ui_params/`（PR #79，待合入） |
| 杨喆 | `tests` 测试与质量度量 | 抽查复核（各角色证据） | — | — | 主口径 CT-001/006/011/016 抽查复现 **4/4 与记录一致** | `tests/evidence/cross_test_2026-12-22_sim/main_spotcheck/` |

> 主口径合计：CT-001~CT-020 共 20 条；**P 17 / F 1 / 阻塞 2**；已执行 18 条（通过率 17/18 = 94.4%，阻塞不计入分母）；新缺陷 **1 条（BUG-023，#86）**。马法镇 CT-001~005 中 CT-003/CT-004 因本机无 Qt 5.14.2/MSVC/FastCAE 构建树标阻塞（已对构建机 PR #79 产物做黑盒复核 2/2 一致），待组长在 #78 确认是否按构建机产物记通过。

**（2）补充记录：清单 v8 的“不测本人模块”CT-001~CT-027（PR #81，`1ba4981`；与主口径编号段重叠、含义不同，不并列为主表）**

| 执行/复核 | 负责模块（不得测） | v8 CT 编号段 | 条数 | v8 结果 | 说明 |
|---|---|---|---:|---|---|
| 杨喆脚本化留痕；王鹏博复核确认 | `plugin_core`、FastCAE 集成 | 补充表 v8-CT-001~007 | 7 | 7/7 P | 组长另按 v8 原命令在 `v1.0` 复跑 7/7，证据 `plugin_core/evidence/d5_sim_external/v8_wpb_ct001_007/` |
| 杨喆脚本化留痕；马法镇复核确认 | `ui_params` | 补充表 v8-CT-008~014 | 7 | 7/7 P | 组长另复跑 ui_params 相关 4 条 4/4（`.../ui_params/v8_align_results.json`） |
| 杨喆脚本化留痕；王嘉程复核确认 | `post_export` | 补充表 v8-CT-015~019 | 5 | 5/5 P | 观察项 O-01（v8-CT-019）、O-02（v8-CT-015） |
| 杨喆脚本化留痕；黄训涛复核确认 | `model_solver` | 补充表 v8-CT-020~027 | 8 | 8/8 P | 黄训涛已按主口径实跑 CT-011~015（5/5 P，PR #84），其 v8 段不属主口径任务 |
| 杨喆（组织 / 抽查 / 汇总） | `tests` | 不分配 | — | 抽查 4/4 一致 | `spotcheck.txt/json`（v8-CT-001/006/011/016） |

> 编号引用规则：对外材料以主口径 **CT-001~CT-020** 为准；引用 v8 时写“补充表 v8-CT-xxx”。两表编号段重叠但含义不同（如主口径 CT-001 是马法镇测主窗口简支全跨均布，补充表 v8-CT-001 是求解器 V-001），**严禁混用**。按内容的大致对应关系（非逐条等价）见 `docs/d5_test_record.md` §4 与 `plugin_core/evidence/d5_sim_external/ui_params/CT_REPORT.md` §1（示例：主口径 CT-016 ↔ 补充表 v8-CT-026/020；CT-017 ↔ v8-CT-010/024；CT-018 ↔ v8-CT-004/005/024；CT-019 ↔ v8-CT-006/024；CT-020 ↔ v8-CT-008/025/026）。

## 2. 对接口令（组内模拟外组沟通话术与状态同步）

> 说明：本次为组内模拟外组（非真实第三方），以下话术用于组内群同步与留痕；群消息文本已备于 `tests/evidence/d5_dispatch.md` 与 `docs/d5_test_record.md` 第 2 节，**以实际群内发送/回复为准**，不得预填或编造。

| 步骤 | 谁发 | 口令（可直接复制） | 后续动作 |
|---|---|---|---|
| ① 发令（组长） | 王鹏博 | 「【D5 集中测试安排】被测版本 main @ 448e079；全量基线 tests 60 / ui_params 66 / post_export 38 = 164/164；组内模拟外组互测（非真实第三方）；分工（Issue #78 §2）：马法镇测主窗口/plugin_core CT-001~005、王嘉程测 model_solver CT-006~010、黄训涛测 post_export CT-011~015、王鹏博测 ui_params CT-016~020、杨喆抽查复核；只用 README、05 操作说明、--help 与程序提示；新缺陷 BUG-023 起登记。」 | 各执行人确认并同步 `main` |
| ② 执行人确认 | 各执行人 | 「收到，本人负责 CT-___~CT-___（被测 ___），按 Issue #78 §2 与 main @ 448e079 执行并回填证据路径。」 | 杨喆登记第 8 节 |
| ③ 发布清单与口径说明 | 杨喆 | 「清单 v9：D5 统稿以 Issue #78 主口径 CT-001~CT-020 为准；我 14:40 发的 v8 CT-001~027 仅作补充交叉执行记录（引用写“补充表 v8-CT-xxx”），其中 27 条由我统一脚本化执行留痕、请各位复核确认，不写成各位本人执行。主口径证据放各人模块证据目录。」 | 群内留痕 |
| ④ 抽查复核通知 | 杨喆 | 「主口径抽查复核完成：在全新 main @ 0f13f68 克隆复跑 CT-001/006/011/016，4/4 与各角色记录一致（`tests/evidence/cross_test_2026-12-22_sim/main_spotcheck/`）。」 | 回填 Issue #78 §7 |
| ⑤ 汇总与收尾 | 杨喆 | 「D5 汇总（Issue #78 口径）：CT-001~020 共 20 条，P 17 / F 1 / 阻塞 2（CT-003/004 本机无构建树，构建机产物复核一致）；新缺陷 BUG-023（#86，马法镇 CT-002，低，黄训涛主责/王嘉程协同，期限 2026-12-23）；补充表 v8-CT 27/27 P、0 新缺陷（杨喆脚本化留痕、各成员复核确认）；03/04 已注明“组内模拟外组测试（非真实第三方）”。」 | 回填 Issue #78、更新 Issue #80、提交 PR #81 |

**回执格式（执行人回传时照抄）**：

```text
【模拟外组测试回执】执行人：___；主口径 CT 段：CT-___~CT-___（被测 ___）；时间：2026-12-22 HH:MM；版本：main @ 448e079
用例：共 __ 条，P __ / F __ / 阻塞 __；新缺陷：无 / BUG-___（简述）；证据：<模块>/evidence/d5_.../（命令、输出/截图）
```

## 3. 环境要求

| 项目 | 要求 | 自检命令 / 说明 |
|---|---|---|
| Python | **3.9 及以上**，`python` 在 PATH | `python --version`（本次实测 3.13.14） |
| 第三方依赖 | **无**（仅标准库：json / unittest / subprocess / argparse …） | 不需要 `pip install` |
| 操作系统 | Windows 10/11 或 Linux / macOS 均可 | 命令以 Windows 写法给出，Linux 把 `python` 换成 `python3` |
| Git | 能克隆 public 仓库即可 | `git --version`；`git clone --depth 1 --branch main https://github.com/wpb0589/spq-course-design-2026.git`（主口径）或 `--branch v1.0`（补充表 v8） |
| 网络 | 仅克隆/拉取时需访问 github.com | 仓库约 1 MB |
| 界面环境 | 补充表 v8 全部为无界面 CLI，**不需要** FastCAE / Qt / VS；主口径 CT-003/CT-004（`-uismoke`/`-nogui`）需构建机执行 `AppBeamBridge.exe`，本机无 Qt 5.14.2/MSVC/FastCAE 构建树时标“阻塞”并引用构建机产物复核 | 主窗口 GUI 集成（R-002）属组内集成项 |
| 磁盘 / 权限 | 仓库所在目录可写；**首次先创建 `out/` 目录** | `mkdir out`（`out/` 已加入 `.gitignore`，全新克隆不存在；`solve.py` 不自动创建输出目录，缺目录会按契约退出码 3） |
| 基线自检 | 主口径 `main`：自动化用例 **60 条**全部通过；补充表 `v1.0`：**53 条**全部通过 | `python -m unittest discover -s tests` → `Ran 60 tests … OK`（main）/ `Ran 53 tests … OK`（v1.0，本次实测 13.998s OK） |
| 冒烟自检 | fixtures 求解退出码 0 | `python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json` |
| 编码 | 源文件 / JSON 均为 UTF-8；**重定向 stdout 的命令（如 `--form-spec > out/xxx.json`）必须用 `python -X utf8 ...`**（或先 `set PYTHONUTF8=1`），否则默认中文 Windows 重定向编码为 GBK，输出文件不是合法 UTF-8 JSON；中文提示在终端如显示乱码，先执行 `chcp 65001` | — |

> 自检不过时的排查顺序：是否在仓库根目录执行 → `python` 是否在 PATH → 版本是否 ≥3.9 → 是否误在 `tests/` 目录内执行（应回到仓库根目录）→ 是否已 `mkdir out`。

### 3.1 证据要求（主口径与补充表统一口径）

| 要求 | 说明 |
|---|---|
| 主口径证据归档 | 各角色本人模块证据目录：`ui_params/evidence/d5_ct_mainwindow/`（CT-001~005）、`post_export/evidence/d5_sim_external_model_solver/`（CT-006~010）、`model_solver/evidence/d5_sim_external/post_export/`（CT-011~015）、`plugin_core/evidence/d5_sim_external/ui_params/`（CT-016~020）；每条含命令/输入、期望/实际、退出码、输出或截图、结论，并有可复跑脚本 |
| 补充表证据归档 | `tests/evidence/cross_test_2026-12-22_sim/`：`CT-001.txt`~`CT-027.txt`（**杨喆统一脚本化执行留痕**，时间 14:43:28~14:43:39）、`summary.json`、`ENV.txt`、`spotcheck.txt/json`（v8 抽查 4/4）、`main_spotcheck/`（主口径抽查 4/4）、`known_v10_defects.txt` |
| 记录一致性 | 第 5 节“实测/结论”列必须与证据文件、Issue #78 §7 回填一致；抽查发现不一致退回重跑并说明 |
| 身份与声明 | 执行人归属必须与证据生成人一致：主口径按 Issue #78 分工由各成员本人执行；补充表 v8 如实写“杨喆统一脚本化执行留痕、各成员复核确认”；所有材料标注“组内模拟外组测试（非真实第三方）” |
| 新缺陷 | 先按 `.github/ISSUE_TEMPLATE/bug.md` 开 Issue（标题 `BUG-xxx [模块] 简述`，标签 `类型:缺陷` + 严重程度 + `阶段:D5`），再回填第 6 节；编号从 `BUG-023` 起 |

## 4. 执行步骤

1. **取被测版本**（约 1 分钟）
   ```bat
   git clone --depth 1 --branch main https://github.com/wpb0589/spq-course-design-2026.git
   cd spq-course-design-2026
   git rev-parse --short HEAD
   mkdir out
   ```
   主口径确认被测代码为 `main @ 448e079`（当前 `main` 若为 `0f13f68` 等后续提交，须确认仅叠加证据/文档、被测模块未变）；补充表 v8 用 `--branch v1.0`，提交号 `3eaffff`。`mkdir out` 必须执行（`out/` 被 `.gitignore` 忽略、全新克隆中不存在，`solve.py` 不会自动创建输出目录，缺目录时冒烟与写 `out/` 的命令会退出码 3）。
2. **环境与基线自检**（约 1 分钟）
   ```bat
   python --version
   python -m unittest discover -s tests
   ```
   期望：主口径 `Ran 60 tests … OK`；补充表 `Ran 53 tests … OK`。若失败，记录完整输出并标“阻塞”，联系杨喆。
3. **冒烟**：`python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json` → 退出码 0，`out/res.json` 顶层 `"ok": true`。
4. **执行本人 CT 段**（主口径按 Issue #78 §2 编号段；补充表 v8 按第 5.2 节）
   - 只读公开文档与 CLI 提示；每条按“输入要点”构造 `req.json`（可复制 `fixtures/` 或“输入/命令”列给出的现成命令），在仓库根目录执行。
   - 记录到“实测（退出码/关键输出）”列：退出码、`error.code` 或 `extrema` 里的关键数值；不用贴全部数组。
   - 在“结论”列填 `P`（通过）/ `F`（失败）/ `阻塞`，`F` 时在“缺陷编号”列填 `BUG-xxx`。
   - 判定口径：**P** = 退出码与关键输出/错误码均与期望一致；**F** = 期望与实际不符且可复现；**阻塞** = 环境/依赖问题无法执行（写明原因，不计入通过率分母）。
   - 把命令、退出码、关键输出保存到本人模块证据目录（主口径）或 `tests/evidence/cross_test_2026-12-22_sim/CT-xxx.txt`（补充表）。
5. **缺陷处理**（发现异常时）
   - 先对照“期望（oracle/契约）”复核一遍输入，排除自己输入错误并复跑一次；
   - 确认是缺陷后，在 GitHub Issues 用 `.github/ISSUE_TEMPLATE/bug.md` 模板登记（标题 `BUG-xxx [模块] 简述`，标签 `类型:缺陷` + `严重程度` + `阶段:D5`），或把复现信息发给杨喆代登记；
   - 编号从 `BUG-023` 续编（`BUG-001` 已修复关闭；`BUG-002~BUG-004` 为 D3 测试基线登记；`BUG-005~BUG-016` 为 D4 代码评审②登记；`BUG-017~BUG-021` 为 D4 post_export 整改、`BUG-022`（R-033）为 tests 报告导出整改，均见第 6 节与 `tests/README.md` 第 5.1 节）；**`BUG-023`（#86）已由马法镇主口径 CT-002 登记**；登记后由杨喆 @ 责任人，修复后回填“回归用例”列。
6. **回填与回传**：填完本人 CT 段与第 7 节结论表，按第 2 节“回执格式”回传（文件或回帖），杨喆汇总进 Issue #78 与 `03 软件测试报告`。
7. **计时**：记录开始/结束时间与总用时，填入第 8 节。

## 5. CT-xxx 记录表

### 5.1 主口径 CT-001~CT-020（Issue #78 §2，D5 统稿口径）

> 被测版本 `main @ 448e079`；依据：根 `README.md`、`docs/05_操作说明.md`、各模块 README、`--help` 与程序提示（不读被测源码）。结果与证据路径取自 Issue #78 §7、各角色 `CT_REPORT.md` 与 PR 证据；**PR #87/#88/#79 待合入，合入后由组长复验并回填 Issue #78**。

| 编号 | 角色 | 被测对象 / 主题 | 检查项 | 结论 | 关键实测 / 缺陷 | 证据 |
|---|---|---|---:|---|---|---|
| CT-001 | 马法镇 | 主窗口/`plugin_core` 两页闭环①：简支全跨均布（V-001） | 34/34 | **P** | `--preset simple_uniform` → `--check` → `--case-map`（LC1→全跨均布）→ `solve.py` → `post_export`（6 文件）→ `--case LC1`；极值与闭式解误差 ≤1e-12，CSV 逐格一致，SVG 合法含极值标注 | `ui_params/evidence/d5_ct_mainwindow/`（PR #87） |
| CT-002 | 马法镇 | 两页闭环②：悬臂自由端集中力（V-003） | 31/32 | **F** | 主链路 6 步退出码 0，M/w/sigma 与闭式解一致；**极值表 `V_min=0` 与 V 序列/曲线（恒 50000）不一致，`LC3_summary.txt`/`LC3_V.svg` 标 `V_min=0 @ x=0.00 m（采样点）`** → **BUG-023（#86）** | 同上（CT-002、`transcripts/CT-002.txt`） |
| CT-003 | 马法镇 | `-uismoke` 4 用例（`simply_uniform`/`cantilever_tip`/`post_fail`/`invalid_input`） | 11/11（构建机产物复核） | **阻塞** | 本机无 Qt 5.14.2/MSVC/FastCAE 构建树，未声称本机执行 exe；对 PR #79 构建机产物黑盒复核 11/11（4 用例字段/产物/截图、`post_rc=3`、`invalid_input` 不写 req） | 同上（`build_machine_ref/uismoke/`） |
| CT-004 | 马法镇 | `-nogui` 无界面回归（与 fixtures 逐字段一致） | 5/5（等价 CLI + 构建机产物复核） | **阻塞** | 本机等价 `solve.py` 与 fixtures 一致（忽略 `meta.elapsed_ms`）；构建机 `nogui_res.json` 与 fixtures 一致 | 同上 |
| CT-005 | 马法镇 | 异常输入提示（填错值/越界/重复 id/空工况/坏 JSON/`continuous` + 后处理异常） | 10/10 | **P** | 退出码、错误码、字段路径、中文提示符合 05 手册 §5.1/§8；失败不写/不覆盖 `req.json`；无 Traceback | 同上（`transcripts/CT-005.txt`） |
| CT-006 | 王嘉程 | `solve.py` 基本契约（fixtures 一致、res 结构、`--vtk`、`--help`/缺参、空格中文路径） | 7/7 | **P** | 两 fixtures 与 `fixtures/res_*.json` 逐字段一致（忽略 `elapsed_ms`）；`meta.solver=analytic-stub-v0`；`--vtk` ASCII legacy `POINTS 11 float` | `post_export/evidence/d5_sim_external_model_solver/`（PR #88） |
| CT-007 | 王嘉程 | `beam_fem` + `meta.error`（21 字段）+ 收敛（V-001~V-003） | 9/9 | **P** | V-001 `rel_err_w=1.901e-7`、内力/应力/极值 ≤5.28e-12；V-002 `rel_err_w=3.313e-12`；V-003 `rel_err_w=2.351e-11`、`rel_err_V_extrema=4.545e-11`；p=4.00；`verify_convergence.py` 与 `verification_report.json` 逐字节一致 | 同上 |
| CT-008 | 王嘉程 | `n_points` 5~10001 / 缺省 101 / 非法值 | 20/20 | **P** | 5/6/11/101/10001 合法（等距含 0/L）；省略/`null`/仅 method 缺省 101；9 个非法值全部 rc=2 + 顶层 `E_INVALID_VALUE` + `results=[]` | 同上 |
| CT-009 | 王嘉程 | 集中力 `x` 边界与支座容差（2e-11） | 19/19 | **P** | `x=0`/`L`、`1e-11`/`2e-11`（≤容差）→ 零响应；`2.1e-11` → `M_max=2.1e-6`（解析/FEM 一致，`max_abs_err_M=5.7e-18`）；越界 `x=-1/25/20.0000001` → rc=2 工况级 `E_INVALID_LOAD_X` | 同上 |
| CT-010 | 王嘉程 | 异常退出与错误处理 | 42/42 | **P** | 缺文件/空文件/坏 JSON/根非对象 → rc=2 顶层 `E_INVALID_JSON`；缺 `bridge`/`cases`/`cases=[]` → `E_MISSING_FIELD`；`continuous` → `E_UNSUPPORTED_TYPE`；`solver`/`meta` 非对象 → `E_INVALID_VALUE`；输出目录不存在 → rc=3（观察 O-01 复现） | 同上 |
| CT-011 | 黄训涛 | `post_export` 正常导出：SVG/CSV 文件名与内容 | 78/78 | **P** | 退出码 0，6 文件固定；CSV 无 UTF-8 BOM、Windows CRLF、表头 `x,M,V,w,sigma`、12 行（表头+11 数据） | `model_solver/evidence/d5_sim_external/post_export/`（PR #84，已合入） |
| CT-012 | 黄训涛 | 顶层 `ok=false`：中文错误、退出码 2、不产出文件 | 6/6 | **P** | rc=2、`E_TOP_LEVEL_NOT_OK`、不建目录 | 同上 |
| CT-013 | 黄训涛 | 部分成功：LC1 正常导出、LC2 失败跳过、退出码 2 | 11/11 | **P** | LC1 导出 6 文件、LC2 跳过、rc=2 | 同上 |
| CT-014 | 黄训涛 | 结果文件不存在：中文错误、退出码 2、不产出文件 | 6/6 | **P** | rc=2、`E_FILE_NOT_FOUND`、不建目录 | 同上 |
| CT-015 | 黄训涛 | 数组不等长：中文警告、退出码 2、不产出文件 | 5/5 | **P** | rc=2、警告跳过、不建目录 | 同上 |
| CT-016 | 王鹏博 | `ui_params --spec` 合法输入（字符串数值规范化、最小表单补默认、边界） | 3/3 | **P** | `spec_valid_form.json`（`"20"`/`"3e10"`/`"21"`）→ rc=0、`--check` 0、`report.ok=true`、`n_points=21`（int）；最小表单补 `schema_version=1.0`、默认 `analytic/101`；`valid_boundary.json` → rc=0 | `plugin_core/evidence/d5_sim_external/ui_params/`（PR #79） |
| CT-017 | 王鹏博 | 缺字段（`bridge`/`E`/`cases`/`cases=[]`/`kind`/`q`/`P,x`） | 7/7 | **P** | 均 rc=2、`E_MISSING_FIELD`/`E_INVALID_VALUE`、中文逐项、不写/不覆盖目标文件、`report.ok=false` | 同上 |
| CT-018 | 王鹏博 | `L/b/h/E≤0`、`nu` 越界、多问题一次列出 | 8/8 | **P** | `L=0`、`b=-0.3`、`h=0`、`E=0`、`nu=0.5/-0.1`、`E="abc"` → rc=2、`E_INVALID_VALUE` 指向字段；`spec_invalid_common.json` 一次列出 12 项 | 同上 |
| CT-019 | 王鹏博 | `q/P≤0`、`x` 越界 | 6/6 | **P** | `q=0/-5000`、`P=0/-100` → rc=2、`E_INVALID_VALUE`；`x=-1/25` → rc=2、`E_INVALID_LOAD_X`；不写/不覆盖文件 | 同上 |
| CT-020 | 王鹏博 | 重复 id、非法 id、Web/表单行为 | 8/8 | **P** | 重复 `LC1` → `E_INVALID_VALUE` 指向 `cases[1].id`；`id="bad id"`/17 位/`"LC1\n"` → rc=2；`--form-spec` 元数据齐全；`--case-map` 显示名与回退 `id`；`continuous` → `E_UNSUPPORTED_TYPE`；`param_ui.py` `/api/bootstrap` 200、`/api/validate`、`/api/export` 合法写出/非法不写 | 同上 |

- 主口径汇总：**20 条，P 17 / F 1 / 阻塞 2**（执行 18 条，通过率 17/18 = 94.4%）；新缺陷 **1 条：BUG-023**（#86）；观察项：O-01（来自补充表 v8-CT-019，见第 6 节）、王嘉程 CT 段观察项 3 条（非阻塞，见其 `CT_REPORT.md` §8）、组长 ui_params 段观察 1 条（`L` 非法时不再展开 `x` 越界，合理收敛）。
- 杨喆主口径抽查复核（15:23~15:27，全新 `main @ 0f13f68` 克隆）：**CT-001、CT-006、CT-011、CT-016 复跑 4/4 与记录一致**——CT-001 五步退出码全 0、`M_max=500000.0`、`w_max=0.054253472222`（与闭式解相对误差 4.10e-12）、6 文件、CSV 无 BOM/CRLF/表头一致；CT-006 两 fixtures 与 `fixtures/res_*.json` 逐字段一致（忽略 `meta`）；CT-011 rc=0、6 文件、CSV 无 BOM/CRLF/表头 `x,M,V,w,sigma`；CT-016 rc=0/0、`report.ok=true`、`issues=[]`、`n_points=21`（int）。证据 `tests/evidence/cross_test_2026-12-22_sim/main_spotcheck/`（`logs/ENV.txt`、`CT-001/006/011/016.txt`、`summary.json`）。

### 5.2 补充表 v8-CT-001~CT-027（补充交叉执行记录，非主表）

> 编号规则：补充表 CT-xxx（Cross-Test）。期望值一律取自独立 oracle（`tests/oracle.py` 闭式解）或 `docs/data_contract.md`，不得用求解器自身输出当期望。
> 类型配比（按本表逐行统计）：数值正确性 5（v8-CT-001~003、016、017）、边界值 5（v8-CT-004~008）、异常 4（v8-CT-009~012）、接口与集成 6（v8-CT-013、014、018、019、025、027）、功能 6（v8-CT-020~024、026）、性能/边界 1（v8-CT-015），共 27 条。
> **执行归属（过程合规修订）**：本表 27 条由**杨喆统一脚本化执行留痕**（2026-12-22 14:42~14:44，本机 `out/sim_ext`，日志时间戳 14:43:28~14:43:39），**各成员复核确认**；不表述为各成员本人执行。被测 `v1.0` @ `3eaffff`，全新浅克隆；证据 `tests/evidence/cross_test_2026-12-22_sim/` 一一对应。引用时写“补充表 v8-CT-xxx”。

| 用例编号 | 对应本组用例 | 类型 | 输入要点 | 期望（oracle/契约） | 输入/命令（仓库根目录执行） | 实测（退出码/关键输出） | 结论(P/F/阻塞) | 缺陷编号 | 备注 |
|---|---|---|---|---|---|---|---|---|---|
| 补充表 v8-CT-001 | V-001 | 数值正确性 | 简支 L=20,b=.3,h=.8,E=30GPa,q=10kN/m | w_mid=5qL⁴/384EI；M_mid=qL²/8 | `python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/ct001.json` | 退出码 0；`ok=true`，M_max=500000.0，w_max=0.054253472222 | P | — | 杨喆脚本化留痕；王鹏博复核确认 |
| 补充表 v8-CT-002 | V-002 | 数值正确性 | 简支跨中集中力 P=100kN | w_mid=PL³/48EI；M_mid=PL/4 | `python model_solver/solve.py --in fixtures/req_simple_midpoint.json --out out/ct002.json` | 退出码 0；`ok=true`，M_max=500000.0，w_max=0.043402777778 | P | — | 杨喆脚本化留痕；王鹏博复核确认 |
| 补充表 v8-CT-003 | V-003 | 数值正确性 | 悬臂自由端 P=50kN | w_free=PL³/3EI；M_fixed=-PL | 复制 `fixtures/req_simple_midpoint.json`，改 `bridge.type="cantilever"`、`P=50000`、`x=20` 后运行求解 | 退出码 0；`ok=true`，M_min=-1000000.0，w_max=0.347222222222 | P | — | 杨喆脚本化留痕；王鹏博复核确认 |
| 补充表 v8-CT-004 | B-几何 | 边界值 | L/b/h/E ≤ 0 | 退出码 2，E_INVALID_VALUE | 任选 `fixtures/req_simple_uniform.json` 复制后把 `L` 改为 0 | L/b/h/E=0 四组均退出码 2、顶层 `E_INVALID_VALUE` | P | — | 杨喆脚本化留痕；王鹏博复核确认；顶层 `ok=false`,`results=[]` |
| 补充表 v8-CT-005 | B-nu | 边界值 | nu=-0.1 / 0.5 / 0.9 | 退出码 2，E_INVALID_VALUE | 复制样例，改 `bridge.nu` | nu=-0.1/0.5/0.9 均退出码 2、`E_INVALID_VALUE`；nu 省略退出码 0、`ok=true` | P | — | 杨喆脚本化留痕；王鹏博复核确认；nu 可省略；0 合法 |
| 补充表 v8-CT-006 | B-荷载 | 边界值 | q≤0 / P≤0 / x<0 / x>L | 工况级 error，退出码 2 | 复制样例，改 `q=0`（或 point `P=0`、`x=-1`、`x=25`） | q=0、P=0：退出码 2、工况级 `E_INVALID_VALUE`；x=-1、x=25：退出码 2、工况级 `E_INVALID_LOAD_X` | P | — | 杨喆脚本化留痕；王鹏博复核确认 |
| 补充表 v8-CT-007 | B-采样 | 边界值 | n_points=4 / 10002 | 退出码 2，E_INVALID_VALUE | 复制样例，改 `solver.n_points` | n_points=4、10002 均退出码 2、`E_INVALID_VALUE` | P | — | 杨喆脚本化留痕；王鹏博复核确认；合法范围 5~10001 |
| 补充表 v8-CT-008 | B-id | 边界值 | cases 空 / id 重复 / id 非法 | 契约错误码与退出码 | 复制样例，`cases=[]`；或两条同 `id="LC1"`；或 `id="bad id"` | cases=[] → 退出码 2、`E_MISSING_FIELD`；重复 id → 第 2 条 `E_INVALID_VALUE`（第 1 条仍成功）；id="bad id" → 退出码 2、`E_INVALID_VALUE` | P | — | 杨喆脚本化留痕；马法镇复核确认 |
| 补充表 v8-CT-009 | TC-022 | 异常 | JSON 语法错误 | 退出码 2，E_INVALID_JSON，res.json | 保存 `{"bridge": {"type": "simply_supported",,}}` 为 `out/ct009.json` 后求解 | 退出码 2、`E_INVALID_JSON`，res.json 已写出（`ok=false`） | P | BUG-001 | 杨喆脚本化留痕；马法镇复核确认；BUG-001 已修复并回归通过（PR #5） |
| 补充表 v8-CT-010 | TC-025~TC-027 | 异常 | 缺 bridge / 必填字段 / schema 错 | E_MISSING_FIELD / E_INVALID_VALUE | 复制样例删 `bridge`、删 `bridge.E`、改 `schema_version="9.9"` | 缺 bridge、缺 E → 退出码 2、`E_MISSING_FIELD`；schema="9.9" → 退出码 2、`E_INVALID_VALUE` | P | — | 杨喆脚本化留痕；马法镇复核确认 |
| 补充表 v8-CT-011 | TC-023 | 异常 | bridge.type=continuous | 退出码 2，E_UNSUPPORTED_TYPE | 复制样例改 `bridge.type="continuous"` | 退出码 2、`E_UNSUPPORTED_TYPE`（提示 continuous 将在 v1.1 支持） | P | — | 杨喆脚本化留痕；马法镇复核确认 |
| 补充表 v8-CT-012 | TC-028/TC-029 | 异常 | 多工况中 1 条失败 | 其余继续，退出码 2 | cases 放两条：LC1 合法 + LC2 point `x=30` | 退出码 2；LC1 `ok=true`（M_max=5e5），LC2 `ok=false`、`E_INVALID_LOAD_X` | P | — | 杨喆脚本化留痕；马法镇复核确认 |
| 补充表 v8-CT-013 | TC-001/TC-002 | 接口/集成 | req→solve→res 链路贯通 | 字段/数组长度符合契约 | 读 `out/ct001.json`：`ok=true`，`results[0]` 含 `x/M/V/w/sigma/extrema/meta` | `ok=true`；results[0] 键含 `x/M/V/w/sigma/extrema/meta`；五数组长度均 11，x 首 0 尾 20 | P | — | 杨喆脚本化留痕；马法镇复核确认 |
| 补充表 v8-CT-014 | TC-005 | 接口/集成 | --vtk 输出 | UNSTRUCTURED_GRID / SCALARS w | `python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/ct014.json --vtk out/ct014.vtk` | 退出码 0；`out/ct014.vtk` 存在，含 `UNSTRUCTURED_GRID` 与 `SCALARS w` | P | — | 杨喆脚本化留痕；马法镇复核确认 |
| 补充表 v8-CT-015 | TC-032/TC-049 | 性能/边界 | n_points 5~10001 批量 | 见 batch_runner 统计（默认落盘 `out/batch_stats.json`） | `python tests/batch_runner.py --repeat 3 --out out/batch_stats.json` | 退出码 0；4/4 批次通过（14 工况），平均 156.08 ms（146.926~167.639）；`out/batch_stats.json` 含 `args`/`summary`/`details` | P | — | 杨喆脚本化留痕；王嘉程复核确认；观察项 O-02 **已闭环**（v10：`batch_runner.py` 缺省也落盘 `out/batch_stats.json`，仅打印加 `--no-out`；实测证据 `tests/evidence/d5_wrapup/o02_batch_runner.txt`） |
| 补充表 v8-CT-016 | TC-051~TC-053 | 数值正确性 | beam_fem 下 V-001~V-003 | 极值对 oracle 相对误差 ≤1e-6 | 复制样例加 `"solver":{"method":"beam_fem","n_points":101}` 分别跑 V-001/V-002/V-003 | 三算例均退出码 0、`meta.solver=beam-fem-eb2-v1`；w 相对误差 4.10e-12 / 5.12e-12 / 2.24e-11，M 相对误差 3.40e-12 / 2.61e-12 / 2.95e-11（均 ≤1e-6） | P | — | 杨喆脚本化留痕；王嘉程复核确认 |
| 补充表 v8-CT-017 | TC-045/TC-047 | 数值正确性 | beam_fem 的 meta.error / convergence | 误差字段齐全，收敛阶 p≈4 | 看 CT-016 输出 `meta.error`、`meta.convergence` | `meta.error` 字段齐全；`meta.convergence` 6 级（2/4/8/16/32/64 单元），相邻误差阶 4.00×5 | P | — | 杨喆脚本化留痕；王嘉程复核确认 |
| 补充表 v8-CT-018 | TC-044/TC-046 | 接口/集成 | beam_fem 与 analytic 一致性、异常语义 | 数组一致 ≤1e-4；错误码与退出码不变 | 同输入分别 analytic/beam_fem 各跑一次；再跑 beam_fem+continuous | 同 n_points=101：最大相对差 M 3.94e-12、V 5.28e-12、w 1.90e-07、sigma 3.94e-12（≤1e-4）；beam_fem+continuous 退出码 2、`E_UNSUPPORTED_TYPE` | P | — | 杨喆脚本化留痕；王嘉程复核确认；两侧须同一 `n_points`（建议 101） |
| 补充表 v8-CT-019 | TC-004 | 接口/集成 | 输出目录不可写 | 退出码 3，stderr 有可读原因 | `python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/no_such_dir/res.json` | 退出码 3；stderr：`[solve.py] 运行异常: [Errno 2] No such file or directory: 'out/no_such_dir/res.json'` | P | — | 杨喆脚本化留痕；王嘉程复核确认；观察项 O-01（英文异常未完全中文化） |
| 补充表 v8-CT-020 | 功能-1 | 功能 | 参数/工况→req.json（CLI） | 退出码 0，生成合法 req.json | `python ui_params/req_cli.py --preset combo --out out/ct020_req.json`，再 `--check out/ct020_req.json` | 两条命令均退出码 0；生成 req.json 含 LC1~LC4 共 4 工况 | P | — | 杨喆脚本化留痕；黄训涛复核确认 |
| 补充表 v8-CT-021 | 功能-2 | 功能 | 读取 res.json 输出极值与图表 | 退出码 0，生成 CSV+SVG+摘要，极值正确 | `python post_export/post_export.py --res fixtures/res_simple_uniform.json --outdir out/ct021` | 退出码 0；生成 `LC1.csv`、`LC1_{M,V,w,sigma}.svg`、`LC1_summary.txt`；M_max=5.000e+05、w_max=5.425e-02、sigma_max=1.562e+07 | P | — | 杨喆脚本化留痕；黄训涛复核确认 |
| 补充表 v8-CT-022 | 功能-3 | 功能 | CSV 导出列与行数 | 列 `x,M,V,w,sigma`，11 条数据行 | 打开 `out/ct021/LC1.csv` | 表头 `x,M,V,w,sigma`；数据 11 行（总 12 行） | P | — | 杨喆脚本化留痕；黄训涛复核确认 |
| 补充表 v8-CT-023 | 功能-4 | 功能 | 后处理异常用例（坏 JSON/ok=false/数组不等长等） | 中文提示、不崩溃、不产出非法文件 | `python post_export/run_error_cases.py` | 退出码 0；末行“演示结果：全部通过” | P | — | 杨喆脚本化留痕；黄训涛复核确认 |
| 补充表 v8-CT-024 | 功能-5 | 功能 | 非法表单拦截 | 退出码 2，中文逐项错误，不写 req.json | `python ui_params/req_cli.py --spec ui_params/examples/invalid_multi_errors.json --out out/ct024_req.json` | 退出码 2；中文逐项错误 6 条（含 E_INVALID_VALUE/E_INVALID_LOAD_X）；`out/ct024_req.json` 未生成 | P | — | 杨喆脚本化留痕；黄训涛复核确认 |
| 补充表 v8-CT-025 | D3 约定一 | 接口/集成 | `--form-spec` 机器可读表单元数据 | 退出码 0，stdout 为合法 UTF-8 JSON，键齐全且约束与契约一致 | `python -X utf8 ui_params/req_cli.py --form-spec > out/ct025_form_spec.json` | 退出码 0；输出 9188 字节、合法 UTF-8 JSON；`bridge_types`=3、`bridge_fields`=5、`case_kinds`=2、`solver_methods`=2、`solver_limits`（5~10001，默认 101）、`numeric_limits`（id 1~16，0≤nu<0.5） | P | — | 杨喆脚本化留痕；黄训涛复核确认；必须带 `-X utf8` |
| 补充表 v8-CT-026 | D3 约定一 | 功能 | 表单 raw JSON→req.json + 结构化 report + 显示名映射 | 退出码 0，`--report` 写出 `ok/issues/summary/cases/case_map`，`--case-map` 中无 name 的工况回退为 id | `python ui_params/req_cli.py --spec ui_params/examples/d3_form_strings.json --out out/ct026_req.json --report out/ct026_report.json`，再 `python ui_params/req_cli.py --case-map out/ct026_req.json` | 两条命令均退出码 0；report `ok=true`、`issues=[]`、含 `ok/issues/summary/cases/case_map`；`case_map`：LC1→全跨均布、LC2→LC2 | P | — | 杨喆脚本化留痕；黄训涛复核确认 |
| 补充表 v8-CT-027 | D3 约定二 | 接口/集成 | `post_export --case` 单工况导出、文件名只用 `case_id` | 退出码 0，仅生成指定工况的 `<case_id>.csv`、`<case_id>_{M,V,w,sigma}.svg`、`<case_id>_summary.txt` | `python post_export/post_export.py --res fixtures/res_simple_uniform.json --outdir out/ct027 --case LC1` | 退出码 0；`out/ct027` 仅 `LC1.csv`、`LC1_{M,V,w,sigma}.svg`、`LC1_summary.txt` 共 6 个文件 | P | — | 杨喆脚本化留痕；黄训涛复核确认 |

## 6. BUG-xxx 登记表（缺陷编号与 03/04 报告一致）

| 缺陷编号 | 来源用例 | 现象 | 严重程度(高/中/低) | 责任人 | 计划修复 | 状态(新建/修复中/已回归/关闭) | 回归用例 |
|---|---|---|---|---|---|---|---|
| BUG-001 | v8-CT-009 / tests.test_bad_json | 坏 JSON 时 solve.py 返回退出码 3 且不写 res.json，契约要求退出码 2 + E_INVALID_JSON + res.json | 中 | 黄训涛（model_solver） | 已随 PR #5 合入 main（`_write_input_error`） | 已回归 / 关闭 | tests.test_bad_json（已移除 expectedFailure，正常通过） |
| BUG-002 | D3 测试基线探针（对应 v8-CT-010 同类校验分叉） | `ui_params/req_cli.py --check` 严格口径接受 L/b/h/E/nu/q/P/x 的数字字符串返回 0，但 `solve.py` 对同一输入返回退出码 2 / E_INVALID_VALUE；共 8 字段 9 组探针实测 | 中 | 马法镇（ui_params） | 已修复：PR #35（`parse_strict_number()`），Issue #26 已关闭 | 已回归 / 关闭 | `ui_params/tests` 严格数值解析单测（53→55）；V1.0 复测数字字符串 `--check` 与 `solve.py` 均返回 2 |
| BUG-003 | D3 测试基线探针 | `solve.py` 的 `cases[].id` 判据用 `str.isalnum()`，接受中文等非 ASCII 字符并正常计算；`ui_params --check` 拒绝 | 低 | 黄训涛（model_solver） | 已由 PR #61 修复并关闭（Issue #27）；`v1.0` tag 未含 | 已回归 / 关闭（`main`）；`v1.0` 仍可复现（已知缺陷） | `tests` 补非 ASCII id 边界用例（PR #61）；补充表 v8 复核 `v1.0` 仍复现（`known_v10_defects.txt`） |
| BUG-004 | D3 测试基线探针 | 契约规定 `meta` 为 object；`solve.py` 对非对象 `meta` 不校验并正常计算，`ui_params --check` 返回 E_INVALID_VALUE | 低 | 黄训涛（model_solver） | 已由 PR #61 修复并关闭（Issue #28） | 已回归 / 关闭（`main`）；`v1.0` 仍可复现（已知缺陷） | `tests` 补 `meta` 非对象异常用例（PR #61）；补充表 v8 复核 `v1.0` 仍复现 |
| **BUG-023** | **主口径 CT-002**（马法镇，`cantilever_tip` 悬臂自由端集中力 V-003） | `res.json` 的 `V` 序列恒 50000，但 `extrema.V_min=0`；`LC3_summary.txt`/`LC3_V.svg` 标 `V_min=0 @ x=0.00 m（采样点）`，主窗口极值表 `V_min=0` 与 V 曲线/序列不一致（同 05 操作说明 OBS-01） | 低 | 黄训涛（主责：确认自由端突变口径，使 `V_min` 与位置/序列一致）；王嘉程（协同：摘要/SVG 极值位置与取值口径一致） | 已修复：PR #90（`model_solver`，`f9f1dbf`）+ PR #91（`post_export`，`ef72709`），#86 于 2026-12-22 关闭 | 已回归 / 关闭（`main @ d754b63` 杨喆独立复验：`V_max=50000.0, V_max_x=0.0, V_min=0.0, V_min_x=20.0`；摘要/SVG 标 `x = 20.00 m（突变另一侧约定值，README DC-03）`；`LC3.csv` sha256 `741337b9…` 不变；证据 `tests/evidence/d6_bug023_verify.txt`） | `tests` **TC-061** `test_v003_v_extrema_position_consistent`（D6，analytic + `beam_fem` 位置自洽、非触发工况不输出位置字段）；`model_solver/test_bug023_cantilever_tip.py` 3 项；`post_export/tests` 4 项；`post_export/evidence/d6_bug023/run_d6_bug023.py` 9/9 |
| **BUG-024** | D6 缺陷审计（马法镇，极端输入健壮性） | `ui_params` 对极大整数（`OverflowError`）、超长数字串（`ValueError`）、超长整数字面量/深层嵌套 JSON（`ValueError`/`RecursionError`）、全角数字未捕获异常：Traceback、退出码 1、`--report` 未写出、Web `/api/validate` 断连 | 低 | 马法镇（ui_params） | 已修复：PR #98（`3796219` 先补 6 项红灯回归 + `4fb141b` 修复）经组长 Approve 合入 `main @ c891b38`，`ui_params` 66→72，#94 于 2026-12-22 回帖关闭 | 已回归 / 关闭（`v2.0 @ 8311882` 杨喆独立复验：`L=10**400` → rc=2 `E_INVALID_VALUE`、`n_points` 5000 位数字串 → rc=2 `E_INVALID_VALUE`、5000 位整数字面量 → rc=2 `E_INVALID_JSON`、10000 层嵌套 → rc=2 `E_INVALID_JSON`、全角数字 `"２０"` → rc=2 `E_INVALID_VALUE`，均无 Traceback、不写 `req.json`；Web 由 `test_extreme_inputs_do_not_crash_server` 覆盖；证据 `tests/evidence/d6_v2_verify.txt`） | `ui_params/tests` 新增 6 项极端输入回归（`TestExtremeInputRobustness` 等，66→72）；`STRICT_CHECK_DIFF.md` §2.2 行 11~13 收敛为精确对齐断言 |

- `BUG-001` 为历史编号（已关闭）；`BUG-002~BUG-004` 为 D3 测试基线探针登记（均已修复关闭；BUG-003/004 在 `v1.0` tag 仍可复现，属已知缺陷）；`BUG-005~BUG-016` 为 D4 代码评审②登记（Issue #43~#52、#56、#57；除 #50 提交规范与 #51 流程项外均已复验关闭）。
- D4 整改期续用编号（**D5 不重复使用**）：`BUG-017`~`BUG-021`（#63~#67，PR #60）与 `BUG-022`（R-033，#71，PR #73）均已复验关闭。
- **D6 新缺陷 1 条：`BUG-024`（#94，低，`ui_params`，马法镇）——已整改复验关闭（2026-12-22，PR #98，`main @ c891b38`，`ui_params` 66→72；杨喆在 `v2.0 @ 8311882` 独立复验通过）**；D6 编号续编自 BUG-023，后续从 `BUG-025` 起；累计缺陷 **24 条（高 0 / 中 6 / 低 18），24/24 关闭（100%）**。
- **D5 新缺陷 1 条：`BUG-023`（#86，低，主口径 CT-002，黄训涛主责/王嘉程协同）——已整改复验关闭（2026-12-22，PR #90/#91）**；**补充表 v8-CT-001~CT-027 未新增缺陷**。观察项（非阻塞、不单独开 BUG，记入 `docs/04` 跟踪）：**O-01**（补充表 v8-CT-019；主口径 CT-010 也复现）输出目录不存在时 stderr 后半句为 Python 英文异常 → **已闭环（v11，PR #90：中文提示 + 保留 errno，退出码 3 不变）**；**O-02**（补充表 v8-CT-015）清单命令不带 `--out` 不落盘 JSON → **已闭环（v10，2026-12-22）**：`batch_runner.py` 缺省落盘 `out/batch_stats.json`、新增 `--no-out`，命令统一带 `--out`（责任人杨喆）；**O-MS-02/O-MS-03** 文档措辞与误差上界 → **已闭环（v11，PR #90 + 组长同步 `docs/data_contract.md`）**；王嘉程 CT 段观察项 3 条（O-MS-01 等，见其 `CT_REPORT.md` §8）。
- `BUG-003`/`BUG-004` 已在 `main` 修复（`v1.0` tag 仍可复现，属已知缺陷），主口径被测版本 `main @ 448e079` 上已不复现；不重复登记新编号。

## 7. 交叉测试结论

**（1）主口径 CT-001~CT-020（Issue #78 §2，D5 统稿口径）**

| 指标 | 数值 |
|---|---|
| 交叉执行用例数 | 20（CT-001~CT-020；其中执行 18、阻塞 2：CT-003/CT-004 本机无 Qt/MSVC/FastCAE 构建树，已对构建机产物复核 11/11、5/5 一致） |
| 通过 / 失败 / 阻塞 | 17 / 1 / 2 |
| 通过率（通过 /（执行−阻塞）） | 94.4%（17/18）；按全部 20 条计 85.0% |
| 新发现缺陷数（BUG-xxx） | **1（BUG-023，#86，低，黄训涛主责/王嘉程协同，期限 2026-12-23）** |
| 杨喆抽查复核 | 全新 `main @ 0f13f68` 克隆复跑 CT-001/006/011/016，**4/4 与记录一致**（`main_spotcheck/`） |

**（2）补充表 v8-CT-001~CT-027（补充交叉执行记录，非主表）**

| 指标 | 数值 |
|---|---|
| 执行用例数 | 27（补充表 v8-CT-001~CT-027，无阻塞） |
| 通过 / 失败 / 阻塞 | 27 / 0 / 0 |
| 通过率 | 100.0%（27/27） |
| 新发现缺陷数 | 0（补充表内未新增；`BUG-023` 由主口径 CT-002 登记） |
| 执行归属 | 杨喆统一脚本化执行留痕（14:42~14:44），各成员复核确认；组长另按 v8 原命令复跑 v8-CT-001~007 7/7、ui_params 相关 4 条 4/4 |
| 抽查复现 | 杨喆在独立第二份全新 `v1.0` 克隆复跑补充表 v8-CT-001/006/011/016，**4/4 与记录一致**（`spotcheck.txt/json`） |

结论与遗留风险：本次**组内模拟外组测试（非真实第三方）**在主口径 `main @ 448e079` 上执行 CT-001~CT-020：**17 P / 1 F / 2 阻塞**，发现 **BUG-023**（低，悬臂自由端集中力 `V_min` 与 V 序列/曲线不一致，已分派黄训涛主责、王嘉程协同，2026-12-23 整改复验）；补充表 v8-CT-001~CT-027（`v1.0` @ `3eaffff`）27/27 P、0 新缺陷，仅作补充记录保留。遗留风险：① BUG-023 待 D6 首日整改复验；② 主口径 CT-003/CT-004 本机阻塞，以构建机产物复核为准，待组长确认记法；③ `v1.0` 上已知缺陷 BUG-003/004（`main` 已修复）在 D6 `v2.0` 回归确认；④ O-01 观察项待 D6 前中文化（黄训涛），O-02 已闭环（v10：`batch_runner.py` 默认落盘 `out/batch_stats.json`）；⑤ 本次为模拟外组，不构成真实第三方独立验证，`docs/03` 须如实写明。

## 8. 沟通与执行记录（只记录真实发生的结果）

| 环节 | 时间 | 渠道（群/私聊/Issue/仓库证据） | 对方回复/原话摘要 | 记录人 |
|---|---|---|---|---|
| ① 组长发令：D5 范围、时间表、Issue #78 §2 分工与 CT-001~020 | 14:45 | 组内群 + Issue #78（文本见 `docs/d5_test_record.md` 第 2 节） | 马法镇 CT-001~005、王嘉程 CT-006~010、黄训涛 CT-011~015、王鹏博 CT-016~020、杨喆抽查复核 | 王鹏博 |
| ② 杨喆发布清单 v8（模拟外组规则/角色表/证据要求）并脚本化执行 27 条 | 14:40~14:45 | PR #81（`1ba4981`）+ Issue #80 + 仓库证据 | 27 条由**杨喆统一脚本化执行留痕**（本机 `out/sim_ext`，14:43:28~14:43:39），各成员复核确认；组长 15:15 核对指出执行人归属需按实表述、口径以 Issue #78 为准 | 杨喆 |
| ③ 马法镇执行主口径 CT-001~CT-005（主窗口/`plugin_core`） | 15:09 | `ui_params/evidence/d5_ct_mainwindow/`（PR #87）+ Issue #86 | P 2 / F 1 / 阻塞 2；CT-002 发现 BUG-023（#86） | 马法镇 |
| ④ 王嘉程执行主口径 CT-006~CT-010（`model_solver`） | 15:0x | `post_export/evidence/d5_sim_external_model_solver/`（PR #88） | 5/5 P、97/97、0 新缺陷、观察项 3 条 | 王嘉程 |
| ⑤ 黄训涛执行主口径 CT-011~CT-015（`post_export`） | 14:55 | `model_solver/evidence/d5_sim_external/post_export/`（PR #84，已合入 `0f13f68`） | 5/5 P、106/106、0 新缺陷 | 黄训涛 |
| ⑥ 王鹏博执行主口径 CT-016~CT-020（`ui_params`） | 14:41 | `plugin_core/evidence/d5_sim_external/ui_params/`（PR #79） | 5/5 P、32/32、0 新缺陷；另按 v8 原命令复跑 v8-CT-001~007 7/7、ui_params 4/4 | 王鹏博 |
| ⑦ 杨喆主口径抽查复核 CT-001/006/011/016 | 15:23~15:27 | 全新 `main @ 0f13f68` 克隆（`tests/evidence/cross_test_2026-12-22_sim/main_spotcheck/`） | 4/4 与各角色记录逐项一致 | 杨喆 |
| ⑧ 组长核对与口径裁定（PR #81 CHANGES_REQUESTED） | 15:01 / 15:11 | PR #81 review + Issue #78 评论 | 统稿以 Issue #78 §2 为准、v8 降为补充表；BUG-023 计入 D5 新缺陷；过程合规须如实写“杨喆脚本化留痕、各成员复核确认” | 王鹏博 |
| ⑨ 杨喆按裁定修订（清单 v9、03/04、Issue #80、证据说明）并回帖 | 15:3x | PR #81 + Issue #80 + 仓库证据 | 待组长复验 Approve | 杨喆 |

- 证据附件：主口径见各角色模块证据目录；补充表见 `tests/evidence/cross_test_2026-12-22_sim/`（`CT-xxx.txt`、`summary.json`、`spotcheck.*`、`main_spotcheck/`）。
- 说明：本次为**组内模拟外组测试（非真实第三方）**；本机无可用 IM，群消息文本已备于 `d5_dispatch.md` 与 `docs/d5_test_record.md`，实际发送/回复以群内为准。

## 9. 变更记录

| 版本 | 日期 | 修改人 | 说明 |
|---|---|---|---|
| v1 | 2026-12-21 | 杨喆 | 初版模板：CT-001~CT-019、BUG-001 登记、结论表 |
| v2 | 2026-12-22 | 杨喆 | D3 准备：补对接口令（第 2 节）、执行步骤（第 4 节）、环境要求（第 3 节）、功能类 CT-020~CT-024、BUG-002~BUG-004 登记、沟通与执行记录表（第 8 节） |
| v3 | 2026-12-22 | 杨喆 | 对齐 `docs/d3_interface_conventions.md` v1.0（main 21107f2）：新增 CT-025~CT-027，合计 27 条；修正 CT-020 备注为 combo 预设 4 个工况 |
| v4 | 2026-12-22 | 杨喆 | 回填 `v1.0` 被测提交号 `3eaffff`；BUG-002 更新为已修复/已回归关闭（PR #35），BUG-003/004 标注转入 D4/D5（v1.0 仍可复现） |
| v5 | 2026-12-22 | 杨喆 | D4 可执行性核对（在全新浅克隆 `v1.0` 实跑）：补「取被测版本」步骤 `mkdir out` 与环境要求说明（`out/` 被 gitignore、`solve.py` 不建目录，缺目录冒烟/CT-001 退出码 3）；缺陷续编起点改为 `BUG-017`，补 BUG-005~016 说明 |
| v6 | 2026-12-22 | 杨喆 | D4 交叉评审（黄训涛对 tests/ 的 T4-01/T4-06 意见）整改：CT-025 命令改 `python -X utf8 ...`、第 3 节「编码」行注明重定向编码；第 5 节类型配比改为逐行实测计数（数值正确性 5 / 边界值 5 / 异常 4 / 接口与集成 6 / 功能 6 / 性能与边界 1 = 27） |
| v7 | 2026-12-22 | 杨喆 | D5 组织准备核对：缺陷续编起点改为 `BUG-023`，补 BUG-017~BUG-022 说明与 D4 关闭状态；CT-018 注明 analytic/FEM 比对须同一 `n_points`（建议 101）；对接包与基线证据见 `tests/evidence/d5_dispatch.md`、`d5_baseline.md` |
| v8 | 2026-12-22 | 杨喆 | D5 组内模拟外组测试（非真实第三方）：新增 1.1 模拟外组规则、1.2 角色表与 CT 编号段、3.1 证据要求；按实际执行回填第 1、5、6、7、8 节——27/27 P、0 新缺陷（BUG-023 未使用）、观察项 O-01/O-02、抽查 CT-001/006/011/016 4/4 一致；证据归档 `tests/evidence/cross_test_2026-12-22_sim/` |
| v10 | 2026-12-22 | 杨喆 | D5 收尾（O-02 闭环）：补充表 v8-CT-015 命令统一带 `--out out/batch_stats.json`；`batch_runner.py` 未传 `--out` 时默认落盘 `out/batch_stats.json`、新增 `--no-out`，证据 `tests/evidence/d5_wrapup/o02_batch_runner.txt`；`tests/README.md` 第 1/2/12 节、`docs/03` v0.3、`docs/04` v0.3 同步（不改用例数，`tests` 仍 60 条） |
| v9 | 2026-12-22 | 杨喆 | 按组长 PR #81 评审与 Issue #78 口径裁定修订：① 新增 5.1 主口径 CT-001~CT-020（Issue #78 §2；当前 P 17 / F 1 / 阻塞 2，新缺陷 BUG-023 #86），v8 的 CT-001~CT-027 改为 5.2 补充表（引用写“补充表 v8-CT-xxx”，不并列为主表，补内容对应关系）；② 过程合规：补充表 27 条如实写“杨喆统一脚本化执行留痕、各成员复核确认”，主口径由各成员本人实跑并给证据路径；③ 新增主口径抽查复核 CT-001/006/011/016 4/4 一致（`main_spotcheck/`）；④ BUG-023（#86）登记与分派、观察项更新；⑤ 重写第 1、2、7、8 节 |
| v11 | 2026-12-22 | 杨喆 | D6 首日同步：BUG-023（#86）整改关闭（PR #90/#91），杨喆在 `main @ d754b63` 独立复验并补 `tests` 回归用例 TC-061（`tests` 60→61），证据 `tests/evidence/d6_bug023_verify.txt`；O-01/O-MS-02/O-MS-03 闭环（PR #90），O-02 已闭环（v10）；§6 缺陷登记表与观察项说明同步；补登 D6 新缺陷 BUG-024（#94，低，`ui_params`，马法镇，整改中），后续从 BUG-025 起 |
| v12 | 2026-12-22 | 杨喆 | D6 收尾同步：`v2.0` annotated tag @ `8311882` 已打出；BUG-024（#94）由 PR #98 整改（`3796219` 红灯回归 + `4fb141b` 修复，`main @ c891b38`）、组长复验关闭，杨喆在 `v2.0` 独立复验通过（`tests/evidence/d6_v2_verify.txt`），`ui_params` 66→72；V2.0 实测 `tests` 61/61、`ui_params` 72/72、`post_export` 42/42 = 175/175（100.0%），缺陷 24/24 关闭（100%，高/中 6/6）；§6 缺陷登记表同步；`docs/03` v0.6 §10、`docs/04` v0.6 §8 已回填 |
| v13 | 2026-12-23 | 杨喆 | D7 定稿同步：`main @ 86f557a` 复核三套件 61/72/42；`docs/03`/`docs/04` v0.7 定稿（补学号、用例清单、环境、D7 复核）；最终证据归档 `tests/evidence/d7_final/`（V2.0 报告与批量统计副本、缺陷清单、CT 汇总、SHA256、可复现命令、答辩片段）；数字冻结 175/175、24/24、误差与 p=4.00 不变 |
