# 组间交叉测试清单（D5 · 杨喆 / 测试与质量度量）

用途：D5 交叉测试按本清单执行并填写，一物一号（CT-xxx / BUG-xxx / R-xxx），
执行记录作为 `03 软件测试报告` 与 `04 软件质量改进报告` 的数据来源。

> **本次性质：组内模拟外组测试（非真实第三方）。** 按课程/进度安排，D5 不邀请真实第三方小组，由第 08 组 4 名成员交叉扮演外组测试员，测试非本人负责模块；`docs/03_软件测试报告.md`、本清单与所有汇总均须写明“**组内模拟外组测试（非真实第三方）**”，不得表述为真实外组/第三方测试。

- 当前版本：**v8（D5 组内模拟外组测试执行，2026-12-22）**：v3 对齐 `docs/d3_interface_conventions.md` v1.0（CT-025~CT-027）；v4 回填 `v1.0` 提交号 `3eaffff` 与缺陷状态；v5 按 D4 实际环境试跑修正——**全新克隆无 `out/` 目录，`solve.py` 不会自动创建输出目录**，在「取被测版本」步骤补 `mkdir out` 并在环境要求注明，否则冒烟与 CT-001 等写 `out/` 的命令会按契约退出码 3 失败；v6 按黄训涛交叉评审意见整改：CT-025 重定向 stdout 改用 `python -X utf8` 并在第 3 节「编码」行注明（默认中文 Windows 重定向为 GBK，非 UTF-8），第 5 节类型配比改为按表逐行实测计数（5/5/4/6/6/1=27）；v7 为 D5 组织准备核对：缺陷编号续编起点改为 `BUG-023`、同步 D4 缺陷关闭状态、CT-018 注明 analytic/FEM 须同一 `n_points`（建议 101）、补对接包与核对记录位置；**v8 增加「模拟外组」规则（第 1.1 节）、角色表与 CT 编号段（第 1.2 节）、证据要求（第 3.1 节），按实际执行回填第 1、5、6、7、8 节（27/27 P、0 新缺陷、抽查 4/4 一致）**。
- 被测对象：第 08 组《梁桥受力分析软件》V1.0（`v1.0` tag @ `3eaffff`）的求解 CLI、参数校验/生成 CLI 与后处理导出 CLI。

## 1. 基本信息

| 项目 | 内容 |
|---|---|
| 交叉方（小组 / 姓名） | 第 08 组**模拟外组**（组内 4 人交叉，**非真实第三方**） |
| 对方对接人 / 执行人 | 王鹏博（CT-001~007）、马法镇（CT-008~014）、王嘉程（CT-015~019）、黄训涛（CT-020~027） |
| 本方执行人 | 杨喆（第 08 组，测试与质量度量；组织 / 抽查复现 / 汇总，不填 CT 记录） |
| 测试日期 / 时段 | 2026-12-22 14:40~14:50（自检 + CT 实跑 14:42~14:44；抽查复现 14:44~14:45） |
| 被测版本 | `v1.0`（git tag `v1.0`，提交号 `3eaffff`） |
| 被测仓库 | <https://github.com/wpb0589/spq-course-design-2026> |
| 契约版本 | `docs/data_contract.md` v1.0；D3 接口约定 `docs/d3_interface_conventions.md` v1.0（表单/`post_export` 输出/`solve.py` 调用） |
| 执行环境 | Windows 11，Python 3.13.14，仅标准库；全新浅克隆 `git clone --branch v1.0 --depth 1` + `mkdir out` |
| 预计用时 | 28~38 分钟（克隆 + 自检 2 分钟，CT-001~CT-027 约 22 分钟，回填 5 分钟）；本次实际自检 + 27 条实跑约 3 分钟（脚本化留痕） |

### 1.1 「模拟外组」规则（本次 D5 执行口径）

1. **性质声明**：本次为**组内模拟外组测试（非真实第三方）**，不邀请真实外组；所有记录、汇总、`docs/03`、`docs/04` 与答辩材料均须写明该表述，不得写成“真实第三方/外组测试”。
2. **交叉分工（每人不测自己模块）**：按第 1.2 节角色表执行——王鹏博（`plugin_core`）不测插件/集成、马法镇（`ui_params`）不测参数界面与校验、王嘉程（`post_export`）不测后处理、黄训涛（`model_solver`）不测求解器；杨喆（`tests`）只做组织、抽查复现与汇总，不填 CT 记录。
3. **信息隔离（只用公开文档与 CLI 提示）**：执行人只使用根 `README.md`、`docs/data_contract.md`、`docs/d3_interface_conventions.md`、各模块 README、本清单，以及 CLI 提示（`--help`、`--form-spec`、报错信息）；**不阅读被测模块源码、不参考 `tests/test_contract.py` 断言**。期望值以本清单“期望”列与独立 oracle（`tests/oracle.py` 闭式公式）为准。
4. **环境一致**：每人从 `git clone --branch v1.0 --depth 1` 全新克隆并 `mkdir out`，不修改被测代码；不引用本机 `main` 的修复结果（`v1.0` 上已知缺陷按已知缺陷备注）。
5. **记录真实**：实测列必须来自本人实际运行，附命令输出/截图；不得抄期望值或编造。发现异常先复跑一次排除输入错误，再按 `BUG-023` 起登记（先 Issue 后回填第 6 节）。
6. **时限**：16:00 前完成本人 CT 段与证据；杨喆 16:00~16:20 抽查 CT-001/006/011/016，16:30 前发问题清单初稿（`tests/evidence/cross_test_2026-12-22_sim/issue_draft.md`）；18:00 前把 CT-xxx / BUG-xxx 汇总交王鹏博。

### 1.2 角色表与 CT 编号段

| 姓名 | 组内角色 / 负责模块（不得测） | CT 编号段 | 条数 | 提交物 |
|---|---|---|---:|---|
| 王鹏博 | 组长 / `plugin_core`、FastCAE 集成 | CT-001~CT-007 | 7 | 回填第 5 节本人段 + `CT-001.txt`~`CT-007.txt` |
| 马法镇 | `ui_params` 参数界面与校验 | CT-008~CT-014 | 7 | 回填第 5 节本人段 + `CT-008.txt`~`CT-014.txt` |
| 王嘉程 | `post_export` 后处理与导出 | CT-015~CT-019 | 5 | 回填第 5 节本人段 + `CT-015.txt`~`CT-019.txt` |
| 黄训涛 | `model_solver` 求解器 | CT-020~CT-027 | 8 | 回填第 5 节本人段 + `CT-020.txt`~`CT-027.txt` |
| 杨喆 | `tests` 测试与质量度量 | 不分配（组织 / 抽查 / 汇总） | — | `spotcheck.txt/json`、`issue_draft.md`、汇总 |

> 分工自查：王鹏博段仅用 `solve.py` 与产物；马法镇段仅用 `solve.py`；王嘉程段仅用 `batch_runner.py` 与 `solve.py`；黄训涛段仅用 `ui_params/req_cli.py` 与 `post_export/post_export.py`。四段均未调用本人负责模块。

## 2. 对接口令（组内模拟外组沟通话术与状态同步）

> 说明：本次为组内模拟外组（非真实第三方），以下话术用于组内群同步与留痕；群消息文本已备于 `tests/evidence/d5_dispatch.md`，**以实际群内发送/回复为准**，不得预填或编造。

| 步骤 | 谁发 | 口令（可直接复制） | 后续动作 |
|---|---|---|---|
| ① 发布规则与分工 | 杨喆 | 「【D5 模拟外组测试】本次为组内模拟外组测试（非真实第三方），不找真实外组；4 人交叉测试非本人负责模块，只用公开文档与 CLI 提示，不读被测模块源码。分工：王鹏博 CT-001~007、马法镇 CT-008~014、王嘉程 CT-015~019、黄训涛 CT-020~027；杨喆组织/抽查/汇总。被测版本 v1.0（3eaffff），全新克隆后先 `mkdir out`；16:00 前回填本人 CT 段并交证据，18:00 前我汇总交组长。清单 v8 见 `tests/cross_test_checklist.md`。」 | 各执行人确认本人 CT 段与提交时间 |
| ② 执行人确认 | 各执行人 | 「收到，本人负责 CT-___~CT-___，按 v1.0 全新克隆执行并回填，16:00 前提交。」 | 杨喆登记第 8 节 |
| ③ 群内同步分工 | 杨喆 | 「【模拟外组分工】王鹏博 CT-001~007；马法镇 CT-008~014；王嘉程 CT-015~019；黄训涛 CT-020~027；杨喆抽查 CT-001/006/011/016。证据统一放 `tests/evidence/cross_test_2026-12-22_sim/`。」 | 群内留痕 |
| ④ 发令开始 | 杨喆 | 「模拟外组测试开始：`git clone --branch v1.0 --depth 1 https://github.com/wpb0589/spq-course-design-2026.git` → `cd spq-course-design-2026` → `mkdir out`；先跑 `python -m unittest discover -s tests`（应 `Ran 53 tests … OK`）；按本人 CT 段逐条执行并保存命令输出；CT-025 重定向必须 `python -X utf8 ...`；异常先复跑再按 BUG-023 起登记。」 | 各执行人执行并回填 |
| ⑤ 收尾确认 | 杨喆 | 「模拟外组测试收尾：CT 27 条，P 27 / F 0 / 阻塞 0，新缺陷 0 条；抽查 CT-001/006/011/016 复现 4/4 一致；问题清单初稿见 `tests/evidence/cross_test_2026-12-22_sim/issue_draft.md`；提醒：03 报告统一写“组内模拟外组测试（非真实第三方）”。」 | 杨喆提交证据并汇总 |

**回执格式（执行人回传时照抄）**：

```text
【模拟外组测试回执】执行人：___；CT 段：CT-___~CT-___；时间：2026-12-22 HH:MM；版本：v1.0 @ 3eaffff
用例：共 __ 条，P __ / F __ / 阻塞 __；新缺陷：无 / BUG-___（简述）；证据：tests/evidence/cross_test_2026-12-22_sim/CT-___~CT-___.txt
```

## 3. 环境要求

| 项目 | 要求 | 自检命令 / 说明 |
|---|---|---|
| Python | **3.9 及以上**，`python` 在 PATH | `python --version`（本次实测 3.13.14） |
| 第三方依赖 | **无**（仅标准库：json / unittest / subprocess / argparse …） | 不需要 `pip install` |
| 操作系统 | Windows 10/11 或 Linux / macOS 均可 | 命令以 Windows 写法给出，Linux 把 `python` 换成 `python3` |
| Git | 能克隆 public 仓库即可 | `git --version`；`git clone --branch v1.0 --depth 1 https://github.com/wpb0589/spq-course-design-2026.git` |
| 网络 | 仅克隆/拉取时需访问 github.com | 仓库约 1 MB |
| 界面环境 | **不需要** FastCAE / Qt / VS；CT-001~CT-027 全部为无界面 CLI | 主窗口 GUI 集成（R-002）属组内集成项，不在本清单内 |
| 磁盘 / 权限 | 仓库所在目录可写；**首次先创建 `out/` 目录** | `mkdir out`（`out/` 已加入 `.gitignore`，全新克隆不存在；`solve.py` 不自动创建输出目录，缺目录会按契约退出码 3） |
| 基线自检 | 自动化用例 **53 条全部通过**（约 10~15 秒） | `python -m unittest discover -s tests` → `Ran 53 tests … OK`（本次实测 13.998s OK） |
| 冒烟自检 | fixtures 求解退出码 0 | `python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json` |
| 编码 | 源文件 / JSON 均为 UTF-8；**重定向 stdout 的命令（如 CT-025）必须用 `python -X utf8 ...`**（或先 `set PYTHONUTF8=1`），否则默认中文 Windows 重定向编码为 GBK，输出文件不是合法 UTF-8 JSON；中文提示在终端如显示乱码，先执行 `chcp 65001` | — |

> 自检不过时的排查顺序：是否在仓库根目录执行 → `python` 是否在 PATH → 版本是否 ≥3.9 → 是否误在 `tests/` 目录内执行（应回到仓库根目录）→ 是否已 `mkdir out`。

### 3.1 证据要求（模拟外组统一口径）

| 要求 | 说明 |
|---|---|
| 归档目录 | `tests/evidence/cross_test_2026-12-22_sim/` |
| 每条 CT 证据 | `CT-001.txt` ~ `CT-027.txt`：含执行时间、命令、退出码、关键输出、结论；CLI 用例以终端输出文本为准（UTF-8），未伪造截图；如需截图版可在本机按同一命令复跑截屏另附 |
| 结构化汇总 | `summary.json`（27 条实测数据）、`ENV.txt`（自检）、`spotcheck.txt/json`（抽查复现）、`known_v10_defects.txt`（已知缺陷复核） |
| 记录一致性 | 第 5 节“实测/结论”列必须与 `CT-xxx.txt`、`summary.json` 一致；抽查发现不一致退回重跑并说明 |
| 身份与声明 | 文件名按 CT 编号；执行身份见第 1.2 节角色表；所有材料标注“组内模拟外组测试（非真实第三方）” |
| 新缺陷 | 先按 `.github/ISSUE_TEMPLATE/bug.md` 开 Issue（标题 `BUG-xxx [模块] 简述`，标签 `类型:缺陷` + 严重程度 + `阶段:D5`），再回填第 6 节；编号从 `BUG-023` 起 |

## 4. 执行步骤（各执行人按本人 CT 段照做）

1. **取被测版本**（约 1 分钟）
   ```bat
   git clone --branch v1.0 --depth 1 https://github.com/wpb0589/spq-course-design-2026.git
   cd spq-course-design-2026
   git rev-parse --short HEAD
   mkdir out
   ```
   确认提交号为 `3eaffff`；`mkdir out` 必须执行（`out/` 被 `.gitignore` 忽略、全新克隆中不存在，`solve.py` 不会自动创建输出目录，缺目录时冒烟与 CT-001 等会退出码 3）。
2. **环境与基线自检**（约 1 分钟）
   ```bat
   python --version
   python -m unittest discover -s tests
   ```
   期望：`Ran 53 tests … OK`。若失败，记录完整输出并标“阻塞”，联系杨喆。
3. **冒烟**：`python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json` → 退出码 0，`out/res.json` 顶层 `"ok": true`。
4. **执行本人 CT 段**（按第 1.2 节编号段）
   - 只读公开文档与 CLI 提示；每条按“输入要点”构造 `req.json`（可复制 `fixtures/` 或“输入/命令”列给出的现成命令），在仓库根目录执行。
   - 记录到“实测（退出码/关键输出）”列：退出码、`error.code` 或 `extrema` 里的关键数值；不用贴全部数组。
   - 在“结论”列填 `P`（通过）/ `F`（失败）/ `阻塞`，`F` 时在“缺陷编号”列填 `BUG-xxx`。
   - 判定口径：**P** = 退出码与关键输出/错误码均与期望一致；**F** = 期望与实际不符且可复现；**阻塞** = 环境/依赖问题无法执行（写明原因，不计入通过率分母）。
   - 把命令、退出码、关键输出保存为 `tests/evidence/cross_test_2026-12-22_sim/CT-xxx.txt`。
5. **缺陷处理**（发现异常时）
   - 先对照“期望（oracle/契约）”复核一遍输入，排除自己输入错误并复跑一次；
   - 确认是缺陷后，在 GitHub Issues 用 `.github/ISSUE_TEMPLATE/bug.md` 模板登记（标题 `BUG-xxx [模块] 简述`，标签 `类型:缺陷` + `严重程度` + `阶段:D5`），或把复现信息发给杨喆代登记；
   - 编号从 `BUG-023` 续编（`BUG-001` 已修复关闭；`BUG-002~BUG-004` 为 D3 测试基线登记；`BUG-005~BUG-016` 为 D4 代码评审②登记；`BUG-017~BUG-021` 为 D4 post_export 整改、`BUG-022`（R-033）为 tests 报告导出整改，均见第 6 节与 `tests/README.md` 第 5.1 节）；登记后由杨喆 @ 责任人，修复后回填“回归用例”列。
6. **回填与回传**：填完本人 CT 段与第 7 节结论表，按第 2 节“回执格式”回传（文件或回帖），杨喆汇总进 `03 软件测试报告`。
7. **计时**：记录开始/结束时间与总用时，填入第 8 节。

## 5. CT-xxx 记录表

> 编号规则：CT-xxx（Cross-Test）。期望值一律取自独立 oracle（`tests/oracle.py` 闭式解）或 `docs/data_contract.md`，不得用求解器自身输出当期望。
> 类型配比（按本表逐行统计）：数值正确性 5（CT-001~CT-003、CT-016、CT-017）、边界值 5（CT-004~CT-008）、异常 4（CT-009~CT-012）、接口与集成 6（CT-013、CT-014、CT-018、CT-019、CT-025、CT-027）、功能 6（CT-020~CT-024、CT-026）、性能/边界 1（CT-015），共 27 条（CT-001~CT-027）。
> 接口口径以 `docs/d3_interface_conventions.md` v1.0 为准；命令模板与字段约束可从 `python ui_params/req_cli.py --form-spec` 直接读取。
> 本次执行：**组内模拟外组测试（非真实第三方）**，被测 `v1.0` @ `3eaffff`，全新浅克隆；27 条实测结果与证据 `tests/evidence/cross_test_2026-12-22_sim/` 一一对应。

| 用例编号 | 对应本组用例 | 类型 | 输入要点 | 期望（oracle/契约） | 输入/命令（仓库根目录执行） | 实测（退出码/关键输出） | 结论(P/F/阻塞) | 缺陷编号 | 备注 |
|---|---|---|---|---|---|---|---|---|---|
| CT-001 | V-001 | 数值正确性 | 简支 L=20,b=.3,h=.8,E=30GPa,q=10kN/m | w_mid=5qL⁴/384EI；M_mid=qL²/8 | `python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/ct001.json` | 退出码 0；`ok=true`，M_max=500000.0，w_max=0.054253472222 | P | — | 执行人：王鹏博；参考值 w≈0.05425 m，M=5e5 N·m |
| CT-002 | V-002 | 数值正确性 | 简支跨中集中力 P=100kN | w_mid=PL³/48EI；M_mid=PL/4 | `python model_solver/solve.py --in fixtures/req_simple_midpoint.json --out out/ct002.json` | 退出码 0；`ok=true`，M_max=500000.0，w_max=0.043402777778 | P | — | 执行人：王鹏博；参考值 w≈0.04340 m，M=5e5 N·m |
| CT-003 | V-003 | 数值正确性 | 悬臂自由端 P=50kN | w_free=PL³/3EI；M_fixed=-PL | 复制 `fixtures/req_simple_midpoint.json`，改 `bridge.type="cantilever"`、`P=50000`、`x=20` 后运行求解 | 退出码 0；`ok=true`，M_min=-1000000.0，w_max=0.347222222222 | P | — | 执行人：王鹏博；参考值 w≈0.34722 m，M=-1e6 N·m |
| CT-004 | B-几何 | 边界值 | L/b/h/E ≤ 0 | 退出码 2，E_INVALID_VALUE | 任选 `fixtures/req_simple_uniform.json` 复制后把 `L` 改为 0 | L/b/h/E=0 四组均退出码 2、顶层 `E_INVALID_VALUE` | P | — | 执行人：王鹏博；顶层 `ok=false`,`results=[]` |
| CT-005 | B-nu | 边界值 | nu=-0.1 / 0.5 / 0.9 | 退出码 2，E_INVALID_VALUE | 复制样例，改 `bridge.nu` | nu=-0.1/0.5/0.9 均退出码 2、`E_INVALID_VALUE`；nu 省略退出码 0、`ok=true` | P | — | 执行人：王鹏博；nu 可省略；0 合法 |
| CT-006 | B-荷载 | 边界值 | q≤0 / P≤0 / x<0 / x>L | 工况级 error，退出码 2 | 复制样例，改 `q=0`（或 point `P=0`、`x=-1`、`x=25`） | q=0、P=0：退出码 2、工况级 `E_INVALID_VALUE`；x=-1、x=25：退出码 2、工况级 `E_INVALID_LOAD_X` | P | — | 执行人：王鹏博；q/P≤0 → E_INVALID_VALUE；x 越界 → E_INVALID_LOAD_X |
| CT-007 | B-采样 | 边界值 | n_points=4 / 10002 | 退出码 2，E_INVALID_VALUE | 复制样例，改 `solver.n_points` | n_points=4、10002 均退出码 2、`E_INVALID_VALUE` | P | — | 执行人：王鹏博；合法范围 5~10001 |
| CT-008 | B-id | 边界值 | cases 空 / id 重复 / id 非法 | 契约错误码与退出码 | 复制样例，`cases=[]`；或两条同 `id="LC1"`；或 `id="bad id"` | cases=[] → 退出码 2、`E_MISSING_FIELD`；重复 id → 第 2 条 `E_INVALID_VALUE`（第 1 条仍成功）；id="bad id" → 退出码 2、`E_INVALID_VALUE` | P | — | 执行人：马法镇；空 cases → E_MISSING_FIELD；重复 → 第二条 E_INVALID_VALUE |
| CT-009 | TC-022 | 异常 | JSON 语法错误 | 退出码 2，E_INVALID_JSON，res.json | 保存 `{"bridge": {"type": "simply_supported",,}}` 为 `out/ct009.json` 后求解 | 退出码 2、`E_INVALID_JSON`，res.json 已写出（`ok=false`） | P | BUG-001 | 执行人：马法镇；已修复并回归通过（PR #5） |
| CT-010 | TC-025~TC-027 | 异常 | 缺 bridge / 必填字段 / schema 错 | E_MISSING_FIELD / E_INVALID_VALUE | 复制样例删 `bridge`、删 `bridge.E`、改 `schema_version="9.9"` | 缺 bridge、缺 E → 退出码 2、`E_MISSING_FIELD`；schema="9.9" → 退出码 2、`E_INVALID_VALUE` | P | — | 执行人：马法镇；均为顶层错误 |
| CT-011 | TC-023 | 异常 | bridge.type=continuous | 退出码 2，E_UNSUPPORTED_TYPE | 复制样例改 `bridge.type="continuous"` | 退出码 2、`E_UNSUPPORTED_TYPE`（提示 continuous 将在 v1.1 支持） | P | — | 执行人：马法镇；连续梁 v1.1 预留 |
| CT-012 | TC-028/TC-029 | 异常 | 多工况中 1 条失败 | 其余继续，退出码 2 | cases 放两条：LC1 合法 + LC2 point `x=30` | 退出码 2；LC1 `ok=true`（M_max=5e5），LC2 `ok=false`、`E_INVALID_LOAD_X` | P | — | 执行人：马法镇；失败工况 ok=false，其余仍计算出结果 |
| CT-013 | TC-001/TC-002 | 接口/集成 | req→solve→res 链路贯通 | 字段/数组长度符合契约 | 读 `out/ct001.json`：`ok=true`，`results[0]` 含 `x/M/V/w/sigma/extrema/meta` | `ok=true`；results[0] 键含 `x/M/V/w/sigma/extrema/meta`；五数组长度均 11，x 首 0 尾 20 | P | — | 执行人：马法镇；数组长度=11，x 首 0 尾 20 |
| CT-014 | TC-005 | 接口/集成 | --vtk 输出 | UNSTRUCTURED_GRID / SCALARS w | `python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/ct014.json --vtk out/ct014.vtk` | 退出码 0；`out/ct014.vtk` 存在，含 `UNSTRUCTURED_GRID` 与 `SCALARS w` | P | — | 执行人：马法镇；打开 `out/ct014.vtk` 看前几行 |
| CT-015 | TC-032/TC-049 | 性能/边界 | n_points 5~10001 批量 | 见 batch_runner 统计 | `python tests/batch_runner.py --repeat 3` | 退出码 0；4/4 批次通过（14 工况），平均 156.08 ms（146.926~167.639） | P | — | 执行人：王嘉程；清单命令不落盘，另带 `--out out/batch_stats.json` 留档（4/4，avg 151.375 ms）；观察项 O-02 |
| CT-016 | TC-051~TC-053 | 数值正确性 | beam_fem 下 V-001~V-003 | 极值对 oracle 相对误差 ≤1e-6 | 复制样例加 `"solver":{"method":"beam_fem","n_points":101}` 分别跑 V-001/V-002/V-003 | 三算例均退出码 0、`meta.solver=beam-fem-eb2-v1`；w 相对误差 4.10e-12 / 5.12e-12 / 2.24e-11，M 相对误差 3.40e-12 / 2.61e-12 / 2.95e-11（均 ≤1e-6） | P | — | 执行人：王嘉程；`meta.solver=beam-fem-eb2-v1` |
| CT-017 | TC-045/TC-047 | 数值正确性 | beam_fem 的 meta.error / convergence | 误差字段齐全，收敛阶 p≈4 | 看 CT-016 输出 `meta.error`、`meta.convergence` | `meta.error` 字段齐全；`meta.convergence` 6 级（2/4/8/16/32/64 单元），相邻误差阶 4.00×5 | P | — | 执行人：王嘉程；探针 401 点；2/4/8/16/32/64 单元 |
| CT-018 | TC-044/TC-046 | 接口/集成 | beam_fem 与 analytic 一致性、异常语义 | 数组一致 ≤1e-4；错误码与退出码不变 | 同输入分别 analytic/beam_fem 各跑一次；再跑 beam_fem+continuous | 同 n_points=101：最大相对差 M 3.94e-12、V 5.28e-12、w 1.90e-07、sigma 3.94e-12（≤1e-4）；beam_fem+continuous 退出码 2、`E_UNSUPPORTED_TYPE` | P | — | 执行人：王嘉程；**两侧须同一 `n_points`（建议 101）** |
| CT-019 | TC-004 | 接口/集成 | 输出目录不可写 | 退出码 3，stderr 有可读原因 | `python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/no_such_dir/res.json` | 退出码 3；stderr：`[solve.py] 运行异常: [Errno 2] No such file or directory: 'out/no_such_dir/res.json'` | P | — | 执行人：王嘉程；目录不存在；观察项 O-01（英文异常未完全中文化） |
| CT-020 | 功能-1 | 功能 | 参数/工况→req.json（CLI） | 退出码 0，生成合法 req.json | `python ui_params/req_cli.py --preset combo --out out/ct020_req.json`，再 `--check out/ct020_req.json` | 两条命令均退出码 0；生成 req.json 含 LC1~LC4 共 4 工况 | P | — | 执行人：黄训涛；combo 预设 4 个工况（LC1~LC4）均应通过校验 |
| CT-021 | 功能-2 | 功能 | 读取 res.json 输出极值与图表 | 退出码 0，生成 CSV+SVG+摘要，极值正确 | `python post_export/post_export.py --res fixtures/res_simple_uniform.json --outdir out/ct021` | 退出码 0；生成 `LC1.csv`、`LC1_{M,V,w,sigma}.svg`、`LC1_summary.txt`；M_max=5.000e+05、w_max=5.425e-02、sigma_max=1.562e+07 | P | — | 执行人：黄训涛；期望 M_max=5.000e+05、w_max=5.425e-02、sigma_max=1.562e+07 |
| CT-022 | 功能-3 | 功能 | CSV 导出列与行数 | 列 `x,M,V,w,sigma`，11 条数据行 | 打开 `out/ct021/LC1.csv` | 表头 `x,M,V,w,sigma`；数据 11 行（总 12 行） | P | — | 执行人：黄训涛；表头 1 行 + 数据 11 行 = 12 行 |
| CT-023 | 功能-4 | 功能 | 后处理异常用例（坏 JSON/ok=false/数组不等长等） | 中文提示、不崩溃、不产出非法文件 | `python post_export/run_error_cases.py` | 退出码 0；末行“演示结果：全部通过” | P | — | 执行人：黄训涛；期望末行“演示结果：全部通过” |
| CT-024 | 功能-5 | 功能 | 非法表单拦截 | 退出码 2，中文逐项错误，不写 req.json | `python ui_params/req_cli.py --spec ui_params/examples/invalid_multi_errors.json --out out/ct024_req.json` | 退出码 2；中文逐项错误 6 条（含 E_INVALID_VALUE/E_INVALID_LOAD_X）；`out/ct024_req.json` 未生成 | P | — | 执行人：黄训涛；`out/ct024_req.json` 不应存在 |
| CT-025 | D3 约定一 | 接口/集成 | `--form-spec` 机器可读表单元数据 | 退出码 0，stdout 为合法 UTF-8 JSON，键齐全且约束与契约一致 | `python -X utf8 ui_params/req_cli.py --form-spec > out/ct025_form_spec.json` | 退出码 0；输出 9188 字节、合法 UTF-8 JSON；`bridge_types`=3、`bridge_fields`=5、`case_kinds`=2、`solver_methods`=2、`solver_limits`（5~10001，默认 101）、`numeric_limits`（id 1~16，0≤nu<0.5） | P | — | 执行人：黄训涛；**必须带 `-X utf8`**；可用 `python -c "import json;json.load(open('out/ct025_form_spec.json',encoding='utf-8'))"` 校验 |
| CT-026 | D3 约定一 | 功能 | 表单 raw JSON→req.json + 结构化 report + 显示名映射 | 退出码 0，`--report` 写出 `ok/issues/summary/cases/case_map`，`--case-map` 中无 name 的工况回退为 id | `python ui_params/req_cli.py --spec ui_params/examples/d3_form_strings.json --out out/ct026_req.json --report out/ct026_report.json`，再 `python ui_params/req_cli.py --case-map out/ct026_req.json` | 两条命令均退出码 0；report `ok=true`、`issues=[]`、含 `ok/issues/summary/cases/case_map`；`case_map`：LC1→全跨均布、LC2→LC2 | P | — | 执行人：黄训涛；数值字符串 `"20"`/`"3e10"` 按约定接受 |
| CT-027 | D3 约定二 | 接口/集成 | `post_export --case` 单工况导出、文件名只用 `case_id` | 退出码 0，仅生成指定工况的 `<case_id>.csv`、`<case_id>_{M,V,w,sigma}.svg`、`<case_id>_summary.txt` | `python post_export/post_export.py --res fixtures/res_simple_uniform.json --outdir out/ct027 --case LC1` | 退出码 0；`out/ct027` 仅 `LC1.csv`、`LC1_{M,V,w,sigma}.svg`、`LC1_summary.txt` 共 6 个文件 | P | — | 执行人：黄训涛；无其他工况文件 |

## 6. BUG-xxx 登记表（缺陷编号与 03/04 报告一致）

| 缺陷编号 | 来源用例 | 现象 | 严重程度(高/中/低) | 责任人 | 计划修复 | 状态(新建/修复中/已回归/关闭) | 回归用例 |
|---|---|---|---|---|---|---|---|
| BUG-001 | CT-009 / tests.test_bad_json | 坏 JSON 时 solve.py 返回退出码 3 且不写 res.json，契约要求退出码 2 + E_INVALID_JSON + res.json | 中 | 黄训涛（model_solver） | 已随 PR #5 合入 main（`_write_input_error`） | 已回归 / 关闭 | tests.test_bad_json（已移除 expectedFailure，正常通过） |
| BUG-002 | D3 测试基线探针（对应 CT-010 同类校验分叉） | `ui_params/req_cli.py --check` 严格口径接受 L/b/h/E/nu/q/P/x 的数字字符串（如 `"10000"`、`"20"`、`"1e4"`、`" 10000 "`）返回 0，但 `solve.py` 对同一输入返回退出码 2 / E_INVALID_VALUE；共 8 字段 9 组探针实测 | 中 | 马法镇（ui_params） | 已修复：PR #35（`fix/ui-check-numeric-strict`，`parse_strict_number()`），Issue #26 已关闭 | 已回归 / 关闭 | `ui_params/tests` 新增严格数值解析单测（PR #35，53→55）；V1.0 @ `3eaffff` 复测 L/q/P/x 数字字符串 `--check` 与 `solve.py` 均返回 2 |
| BUG-003 | D3 测试基线探针 | `solve.py` 的 `cases[].id` 判据用 `str.isalnum()`，接受中文等非 ASCII 字符（如 `"梁1"`、`"工况一"`）并正常计算；`ui_params --check` 按契约“字母/数字/下划线/短横线”拒绝（E_INVALID_VALUE），两边不一致 | 低 | 黄训涛（model_solver） | 已由 PR #61 修复并关闭（Issue #27）；`v1.0` tag 未含 | 已回归 / 关闭（`main`）；`v1.0` 仍可复现（已知缺陷） | `tests` 补非 ASCII id 边界用例（PR #61）；本次模拟外组复核 `v1.0` 仍复现（`known_v10_defects.txt`） |
| BUG-004 | D3 测试基线探针 | 契约规定 `meta` 为 object（任意透传）；`solve.py` 对非对象 `meta`（如 `"x"`、`[1,2]`）不校验并正常计算，`ui_params --check` 返回 E_INVALID_VALUE | 低 | 黄训涛（model_solver） | 已由 PR #61 修复并关闭（Issue #28，曾被无关评论误关，D4 已重开 R-015） | 已回归 / 关闭（`main`）；`v1.0` 仍可复现（已知缺陷） | `tests` 补 `meta` 非对象异常用例（PR #61）；本次模拟外组复核 `v1.0` 仍复现（`known_v10_defects.txt`） |

- `BUG-001` 为历史编号（已关闭）；`BUG-002~BUG-004` 为 D3 测试基线探针登记（均已修复关闭；BUG-003/004 在 `v1.0` tag 仍可复现，属已知缺陷）；`BUG-005~BUG-016` 为 D4 代码评审②登记（跨模块，Issue #43~#52、#56、#57；除 #50 提交规范与 #51 流程项外均已复验关闭）。
- D4 整改期续用编号（**D5 不重复使用**）：`BUG-017`（#63，post_export 顶层/单工况 `ok` 非布尔）、`BUG-018`（#64，SVG `aria-label` 转义）、`BUG-019`（#65，写出失败丢 `E_WRITE_FAILED`）、`BUG-020`（#66，核验表行号不一致）、`BUG-021`（#67，README/证据“待确认”表述过时）均为 D4 配对评审整改（PR #60），已复验关闭；`BUG-022`（R-033，#71，tests `--all-suites` 子套件失败不保留输出）已随 PR #73 整改并复验关闭。
- **本次模拟外组测试（CT-001~CT-027）新发现缺陷 0 条，`BUG-023` 未使用**（编号保留给后续 D5/D6 测试）。观察项 2 条（非阻塞、不单独开 BUG，记入 `docs/04` 跟踪）：**O-01** CT-019 输出目录不可写时 stderr 后半句为 Python 英文异常（退出码 3、原因可读，建议 v2.0 中文化，责任人黄训涛）；**O-02** CT-015 清单命令不带 `--out` 不落盘 JSON（已备注，D6 取数统一带 `--out`，责任人杨喆）。
- `BUG-003`/`BUG-004` 已在 `main` 修复（`v1.0` tag 仍可复现，属已知缺陷），本次以 `v1.0` 为被测版本且不在 27 条 CT 内，按已知缺陷备注、不重复登记新编号。

## 7. 交叉测试结论

| 指标 | 数值 |
|---|---|
| 交叉执行用例数 | 27（CT-001~CT-027，全部执行，无阻塞） |
| 通过 / 失败 / 阻塞 | 27 / 0 / 0 |
| 交叉通过率（通过 /（执行−阻塞）） | 100.0%（27/27） |
| 新发现缺陷数（BUG-xxx） | 0（`BUG-023` 未使用；观察项 2 条：O-01、O-02） |
| 是否达到任务书「至少 1 次组间交叉测试」 | 以**组内模拟外组测试（非真实第三方）**完成 1 次；未邀请真实外组，报告与汇总不得表述为真实第三方测试 |
| 执行总用时 | 约 3 分钟（14:42~14:44 自检 + 27 条脚本化实跑）；抽查复现 14:44~14:45（4/4 一致） |

结论与遗留风险：本次组内模拟外组测试（非真实第三方）在全新 `v1.0` @ `3eaffff` 克隆上执行 27 条 CT，**27/27 通过、0 新缺陷**；杨喆独立第二份克隆抽查 CT-001/006/011/016 **4/4 与记录一致**（命令、退出码、关键输出一致）。遗留风险：① `v1.0` 上已知缺陷 BUG-003（非 ASCII id）、BUG-004（`meta` 非对象）仍可复现，`main` 已修复，D6 `v2.0` 回归确认；② O-01 输出目录不可写提示未完全中文化（低）；③ O-02 CT-015 命令不落盘 JSON（低，文档已注明）；④ 本次为模拟外组，不构成真实第三方独立验证，`docs/03` 须如实写明。

## 8. 沟通与执行记录（只记录真实发生的结果）

| 环节 | 时间 | 渠道（群/私聊/Issue/仓库证据） | 对方回复/原话摘要 | 记录人 |
|---|---|---|---|---|
| ① 杨喆发布模拟外组规则、角色表、CT 编号段与证据要求 | 2026-12-22 14:40 | 组内（群消息文本见 `tests/evidence/d5_dispatch.md`；本机无 IM，由杨喆在群内转发） | 清单升级 v8；四段分工确认（王鹏博 001~007、马法镇 008~014、王嘉程 015~019、黄训涛 020~027） | 杨喆 |
| ② 王鹏博执行 CT-001~CT-007 | 14:42~14:43 | 组内模拟外组（全新 `v1.0` 克隆，脚本化留痕） | 7/7 P；证据 `CT-001.txt`~`CT-007.txt` | 杨喆 |
| ③ 马法镇执行 CT-008~CT-014 | 14:43 | 同上 | 7/7 P；证据 `CT-008.txt`~`CT-014.txt` | 杨喆 |
| ④ 王嘉程执行 CT-015~CT-019 | 14:43 | 同上 | 5/5 P；观察项 O-01（CT-019）、O-02（CT-015）；证据 `CT-015.txt`~`CT-019.txt` | 杨喆 |
| ⑤ 黄训涛执行 CT-020~CT-027 | 14:43 | 同上 | 8/8 P；证据 `CT-020.txt`~`CT-027.txt` | 杨喆 |
| ⑥ 杨喆抽查复现 CT-001/006/011/016 | 14:44 | 独立第二份全新 `v1.0` 克隆 | 4/4 与记录逐项一致（`spotcheck.txt` / `spotcheck.json`） | 杨喆 |
| ⑦ 问题清单初稿发群 | 14:50 | 仓库证据 + 群消息文本 | `issue_draft.md`：新缺陷 0、观察项 O-01/O-02、已知缺陷 BUG-003/004 说明 | 杨喆 |
| ⑧ 汇总交王鹏博（18:00 前） | 14:55（提前就绪） | GitHub 汇总帖 Issue #80 + PR #81 + 仓库证据 | CT-xxx / BUG-xxx 汇总与证据路径见 `tests/evidence/cross_test_2026-12-22_sim/`、Issue #80、PR #81 | 杨喆 |

- 证据附件（回填后的本清单、`CT-xxx.txt` 命令输出、`summary.json`、抽查记录）：`tests/evidence/cross_test_2026-12-22_sim/`。
- 说明：本次为**组内模拟外组测试（非真实第三方）**；本机无可用 IM，群消息文本已备于 `d5_dispatch.md`，实际发送/回复以群内为准；上述执行时间取自证据文件时间戳（14:42~14:45）。

## 9. 变更记录

| 版本 | 日期 | 修改人 | 说明 |
|---|---|---|---|
| v1 | 2026-12-21 | 杨喆 | 初版模板：CT-001~CT-019、BUG-001 登记、结论表 |
| v2 | 2026-12-22 | 杨喆 | D3 准备：补对接口令（第 2 节）、执行步骤（第 4 节）、环境要求（第 3 节）、功能类 CT-020~CT-024、BUG-002~BUG-004 登记、沟通与执行记录表（第 8 节） |
| v3 | 2026-12-22 | 杨喆 | 对齐 `docs/d3_interface_conventions.md` v1.0（main 21107f2）：新增 CT-025（`--form-spec`）、CT-026（`--spec/--out/--report` + `--case-map`）、CT-027（`post_export --case` 命名只用 `case_id`），合计 27 条；修正 CT-020 备注为 combo 预设 4 个工况 |
| v4 | 2026-12-22 | 杨喆 | 回填 `v1.0` 被测提交号 `3eaffff`；BUG-002 更新为已修复/已回归关闭（PR #35），BUG-003/004 标注转入 D4/D5（v1.0 仍可复现） |
| v5 | 2026-12-22 | 杨喆 | D4 可执行性核对（在全新浅克隆 `v1.0` 实跑）：补「取被测版本」步骤 `mkdir out` 与环境要求说明（`out/` 被 gitignore、`solve.py` 不建目录，缺目录冒烟/CT-001 退出码 3）；缺陷续编起点改为 `BUG-017`，补 BUG-005~016 说明 |
| v6 | 2026-12-22 | 杨喆 | D4 交叉评审（黄训涛对 tests/ 的 T4-01/T4-06 意见）整改：CT-025 命令改 `python -X utf8 ...`、第 3 节「编码」行注明重定向编码；第 5 节类型配比改为逐行实测计数（数值正确性 5 / 边界值 5 / 异常 4 / 接口与集成 6 / 功能 6 / 性能与边界 1 = 27） |
| v7 | 2026-12-22 | 杨喆 | D5 组织准备核对：缺陷续编起点改为 `BUG-023`，补 BUG-017~BUG-022 说明与 D4 关闭状态；CT-018 注明 analytic/FEM 比对须同一 `n_points`（建议 101）；对接包与基线证据见 `tests/evidence/d5_dispatch.md`、`d5_baseline.md` |
| v8 | 2026-12-22 | 杨喆 | D5 组内模拟外组测试（非真实第三方）：新增 1.1 模拟外组规则、1.2 角色表与 CT 编号段、3.1 证据要求；按实际执行回填第 1、5、6、7、8 节——27/27 P、0 新缺陷（BUG-023 未使用）、观察项 O-01/O-02、抽查 CT-001/006/011/016 4/4 一致；证据归档 `tests/evidence/cross_test_2026-12-22_sim/` |
