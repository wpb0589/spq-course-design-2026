# 组间交叉测试清单（D5 · 杨喆 / 测试与质量度量）

用途：D5 与其他小组交叉执行测试用例时按本清单执行并填写，一物一号（CT-xxx / BUG-xxx / R-xxx），
执行记录作为 `03 软件测试报告` 与 `04 软件质量改进报告` 的数据来源。

- 当前版本：**v7（D5 组织准备，2026-12-22）**：v3 对齐 `docs/d3_interface_conventions.md` v1.0（CT-025~CT-027）；v4 回填 `v1.0` 提交号 `3eaffff` 与缺陷状态；v5 按 D4 实际环境试跑修正——**全新克隆无 `out/` 目录，`solve.py` 不会自动创建输出目录**，在「取被测版本」步骤补 `mkdir out` 并在环境要求注明，否则冒烟与 CT-001 等写 `out/` 的命令会按契约退出码 3 失败；v6 按黄训涛交叉评审意见整改：CT-025 重定向 stdout 改用 `python -X utf8` 并在第 3 节「编码」行注明（默认中文 Windows 重定向为 GBK，非 UTF-8），第 5 节类型配比改为按表逐行实测计数（5/5/4/6/6/1=27）。v7 为 D5 集中测试与组间交叉测试做核对：**缺陷编号续编起点改为 `BUG-023`**（D4 评审整改已占用 BUG-017~021，R-033/BUG-022 为 tests 报告导出整改），同步 D4 缺陷关闭状态；CT-018 注明 analytic/FEM 比对须同一 `n_points`（建议 101）；补充 D5 对接包与核对记录位置（`tests/evidence/d5_dispatch.md`、`d5_baseline.md`）。`【待填】` 项在实际沟通/执行后回填，**不得预填或编造**。
- 被测对象：第 08 组《梁桥受力分析软件》V1.0（`v1.0` tag）的求解 CLI、参数校验/生成 CLI 与后处理导出 CLI。

## 1. 基本信息

| 项目 | 内容 |
|---|---|
| 交叉方（小组 / 姓名） | 【待填】 |
| 对方对接人 / 执行人 | 【待填】 |
| 本方执行人 | 杨喆（第 08 组，测试与质量度量） |
| 测试日期 / 时段 | 【待填】 |
| 被测版本 | `v1.0`（git tag `v1.0`，提交号 `3eaffff`） |
| 被测仓库 | <https://github.com/wpb0589/spq-course-design-2026> |
| 契约版本 | `docs/data_contract.md` v1.0；D3 接口约定 `docs/d3_interface_conventions.md` v1.0（表单/`post_export` 输出/`solve.py` 调用） |
| 预计用时 | 28~38 分钟（克隆 + 自检 2 分钟，CT-001~CT-027 约 22 分钟，回填 5 分钟） |

## 2. 对接口令（沟通话术与状态同步）

> 说明：以下口令用于对齐双方进度，**以群里/私聊的真实回复为准**；对接小组与对接人由组长在群里给出后回填第 1、8 节。
> 每到一个状态在群里同步一句，并回填第 8 节“沟通记录表”。

| 步骤 | 谁发 | 口令（可直接复制） | 对方/后续动作 |
|---|---|---|---|
| ① 发起对接 | 杨喆 | 「@___ 同学你好，我是第 08 组杨喆（测试）。按课程要求 D5 要做一次组间交叉测试：我们出一份 27 条用例的清单（`tests/cross_test_checklist.md`），你方用 28~38 分钟按清单跑一遍并回填“实测/结论”两列即可，不需要读我们代码、不需要装 FastCAE，只要 Python。方便的话请回我：可参与日期 + 具体时间段 + 执行人姓名，我按你的时间把 tag 和命令发你。」 | 对方回复时间与执行人 |
| ② 确认时间 | 对方 | 「收到，我们组 ___ 可在 X 月 X 日 HH:MM–HH:MM 参与，执行人 ___，环境 Python 3.x / Windows（或 Linux）。」 | 杨喆登记第 8 节并回复确认 |
| ③ 群内同步 | 杨喆 | 「【D5 交叉测试对接】对接小组：第 __ 组；对接人：___；约定时间：X 月 X 日 HH:MM；执行人：___；方式：群/私聊。到点发清单与命令。」 | 群内留痕 |
| ④ 发令开始 | 杨喆 | 「交叉测试开始：仓库 https://github.com/wpb0589/spq-course-design-2026 ，`git checkout v1.0`（提交号 3eaffff），清单见 `tests/cross_test_checklist.md` 第 4 节；按 CT-001~CT-027 逐条执行，把“实测（退出码/关键输出）”和“结论 P/F/阻塞”回填，异常按第 6 节登记 BUG-xxx 并回传，辛苦！」 | 对方执行并回填 |
| ⑤ 收尾确认 | 杨喆 | 「交叉测试收尾：CT 共 __ 条，通过 __ / 失败 __ / 阻塞 __，新登记缺陷 __ 条（BUG-xxx），结论见清单第 7 节；感谢 ___ 同学配合，回执已归档 `tests/evidence/`。」 | 杨喆提交证据并关闭 Issue |

**回执格式（对方回传时照抄）**：

```text
【交叉测试回执】小组：第 __ 组；执行人：___；时间：X 月 X 日 HH:MM–HH:MM；版本：v1.0 @ ______
用例：共 27 条，P __ / F __ / 阻塞 __；新缺陷：BUG-___（简述）；附件：回填后的 cross_test_checklist.md 或终端输出
```

## 3. 环境要求

| 项目 | 要求 | 自检命令 / 说明 |
|---|---|---|
| Python | **3.9 及以上**，`python` 在 PATH | `python --version` |
| 第三方依赖 | **无**（仅标准库：json / unittest / subprocess / argparse …） | 不需要 `pip install` |
| 操作系统 | Windows 10/11 或 Linux / macOS 均可 | 命令以 Windows 写法给出，Linux 把 `python` 换成 `python3` |
| Git | 能克隆 public 仓库即可（也可由杨喆发 zip） | `git --version`；`git clone --branch v1.0 --depth 1 https://github.com/wpb0589/spq-course-design-2026.git` |
| 网络 | 仅克隆/拉取时需访问 github.com | 仓库约 1 MB |
| 界面环境 | **不需要** FastCAE / Qt / VS；CT-001~CT-027 全部为无界面 CLI | 主窗口 GUI 集成（R-002）属组内集成项，不在组间清单内；若对方已构建 `AppBeamBridge.exe`，可加测 `-nogui` 回归（备注说明） |
| 磁盘 / 权限 | 仓库所在目录可写；**首次先创建 `out/` 目录** | `mkdir out`（`out/` 已加入 `.gitignore`，全新克隆不存在；`solve.py` 不自动创建输出目录，缺目录会按契约退出码 3） |
| 基线自检 | 自动化用例 **53 条全部通过**（约 10 秒） | `python -m unittest discover -s tests` → `Ran 53 tests … OK` |
| 冒烟自检 | fixtures 求解退出码 0 | `python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json` |
| 编码 | 源文件 / JSON 均为 UTF-8；**重定向 stdout 的命令（如 CT-025）必须用 `python -X utf8 ...`**（或先 `set PYTHONUTF8=1`），否则默认中文 Windows 重定向编码为 GBK，输出文件不是合法 UTF-8 JSON；中文提示在终端如显示乱码，先执行 `chcp 65001` | — |

> 自检不过时的排查顺序：是否在仓库根目录执行 → `python` 是否在 PATH → 版本是否 ≥3.9 → 是否误在 `tests/` 目录内执行（应回到仓库根目录）。

## 4. 执行步骤（对方照做）

1. **取被测版本**（约 1 分钟）
   ```bat
   git clone --branch v1.0 --depth 1 https://github.com/wpb0589/spq-course-design-2026.git
   cd spq-course-design-2026
   git rev-parse --short HEAD
   mkdir out
   ```
   确认提交号与第 1 节“被测版本”一致（`git log -1 --oneline` 应显示 `v1.0` 对应提交）；`mkdir out` 必须执行（`out/` 被 `.gitignore` 忽略、全新克隆中不存在，`solve.py` 不会自动创建输出目录，缺目录时冒烟与 CT-001 等会退出码 3）。
2. **环境与基线自检**（约 1 分钟）
   ```bat
   python --version
   python -m unittest discover -s tests
   ```
   期望：`Ran 53 tests … OK`。若失败，记录完整输出并标“阻塞”，联系杨喆。
3. **冒烟**：`python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json` → 退出码 0，`out/res.json` 顶层 `"ok": true`。
4. **逐条执行 CT-001~CT-027**（约 22 分钟）
   - 每条按“输入要点”构造 `req.json`（可复制 `fixtures/` 或第 5 节“输入/命令”列给出的现成命令），在仓库根目录执行。
   - 记录到“实测（退出码/关键输出）”列：退出码、`error.code` 或 `extrema` 里的关键数值；不用贴全部数组。
   - 在“结论”列填 `P`（通过）/ `F`（失败）/ `阻塞`，`F` 时在“缺陷编号”列填 `BUG-xxx`。
   - 判定口径：**P** = 退出码与关键输出/错误码均与期望一致；**F** = 期望与实际不符且可复现；**阻塞** = 环境/依赖问题无法执行（写明原因，不计入通过率分母）。
5. **缺陷处理**（发现异常时）
   - 先对照“期望（oracle/契约）”复核一遍输入，排除自己输入错误；
   - 确认是缺陷后，在 GitHub Issues 用 `.github/ISSUE_TEMPLATE/bug.md` 模板登记（标题 `BUG-xxx [模块] 简述`，标签 `类型:缺陷` + `严重程度` + `阶段:D5`），或把复现信息发给杨喆代登记；
   - 编号从 `BUG-023` 续编（`BUG-001` 已修复关闭；`BUG-002~BUG-004` 为 D3 测试基线登记；`BUG-005~BUG-016` 为 D4 代码评审②登记；`BUG-017~BUG-021` 为 D4 post_export 整改、`BUG-022`（R-033）为 tests 报告导出整改，均见第 6 节与 `tests/README.md` 第 5.1 节）；登记后由杨喆 @ 责任人，修复后回填“回归用例”列。
6. **回填与回传**：填完第 5 节明细表与第 7 节结论表，按第 2 节“回执格式”回传（文件或回帖），杨喆汇总进 `03 软件测试报告`。
7. **计时**：记录开始/结束时间与总用时，填入第 8 节。

## 5. CT-xxx 记录表

> 编号规则：CT-xxx（Cross-Test）。期望值一律取自独立 oracle（`tests/oracle.py` 闭式解）或 `docs/data_contract.md`，不得用求解器自身输出当期望。
> 类型配比（按本表逐行统计）：数值正确性 5（CT-001~CT-003、CT-016、CT-017）、边界值 5（CT-004~CT-008）、异常 4（CT-009~CT-012）、接口与集成 6（CT-013、CT-014、CT-018、CT-019、CT-025、CT-027）、功能 6（CT-020~CT-024、CT-026）、性能/边界 1（CT-015），共 27 条（CT-001~CT-027）。
> 接口口径以 `docs/d3_interface_conventions.md` v1.0 为准；命令模板与字段约束可从 `python ui_params/req_cli.py --form-spec` 直接读取。

| 用例编号 | 对应本组用例 | 类型 | 输入要点 | 期望（oracle/契约） | 输入/命令（仓库根目录执行） | 实测（退出码/关键输出） | 结论(P/F/阻塞) | 缺陷编号 | 备注 |
|---|---|---|---|---|---|---|---|---|---|
| CT-001 | V-001 | 数值正确性 | 简支 L=20,b=.3,h=.8,E=30GPa,q=10kN/m | w_mid=5qL⁴/384EI；M_mid=qL²/8 | `python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/ct001.json` | 【待填】 | 【待填】 | — | 参考值 w≈0.05425 m，M=5e5 N·m |
| CT-002 | V-002 | 数值正确性 | 简支跨中集中力 P=100kN | w_mid=PL³/48EI；M_mid=PL/4 | `python model_solver/solve.py --in fixtures/req_simple_midpoint.json --out out/ct002.json` | 【待填】 | 【待填】 | — | 参考值 w≈0.04340 m，M=5e5 N·m |
| CT-003 | V-003 | 数值正确性 | 悬臂自由端 P=50kN | w_free=PL³/3EI；M_fixed=-PL | 复制 `fixtures/req_simple_midpoint.json`，改 `bridge.type="cantilever"`、`P=50000`、`x=20` 后运行求解 | 【待填】 | 【待填】 | — | 参考值 w≈0.34722 m，M=-1e6 N·m |
| CT-004 | B-几何 | 边界值 | L/b/h/E ≤ 0 | 退出码 2，E_INVALID_VALUE | 任选 `fixtures/req_simple_uniform.json` 复制后把 `L` 改为 0 | 【待填】 | 【待填】 | — | 顶层 `ok=false`,`results=[]` |
| CT-005 | B-nu | 边界值 | nu=-0.1 / 0.5 / 0.9 | 退出码 2，E_INVALID_VALUE | 复制样例，改 `bridge.nu` | 【待填】 | 【待填】 | — | nu 可省略；0 合法 |
| CT-006 | B-荷载 | 边界值 | q≤0 / P≤0 / x<0 / x>L | 工况级 error，退出码 2 | 复制样例，改 `q=0`（或 point `P=0`、`x=-1`、`x=25`） | 【待填】 | 【待填】 | — | q/P≤0 → E_INVALID_VALUE；x 越界 → E_INVALID_LOAD_X |
| CT-007 | B-采样 | 边界值 | n_points=4 / 10002 | 退出码 2，E_INVALID_VALUE | 复制样例，改 `solver.n_points` | 【待填】 | 【待填】 | — | 合法范围 5~10001 |
| CT-008 | B-id | 边界值 | cases 空 / id 重复 / id 非法 | 契约错误码与退出码 | 复制样例，`cases=[]`；或两条同 `id="LC1"`；或 `id="bad id"` | 【待填】 | 【待填】 | — | 空 cases → E_MISSING_FIELD；重复 → 第二条 E_INVALID_VALUE |
| CT-009 | TC-022 | 异常 | JSON 语法错误 | 退出码 2，E_INVALID_JSON，res.json | 保存 `{"bridge": {"type": "simply_supported",,}}` 为 `out/ct009.json` 后求解 | 【待填】 | 【待填】 | BUG-001 | 已修复并回归通过（PR #5） |
| CT-010 | TC-025~TC-027 | 异常 | 缺 bridge / 必填字段 / schema 错 | E_MISSING_FIELD / E_INVALID_VALUE | 复制样例删 `bridge`、删 `bridge.E`、改 `schema_version="9.9"` | 【待填】 | 【待填】 | — | 均为顶层错误 |
| CT-011 | TC-023 | 异常 | bridge.type=continuous | 退出码 2，E_UNSUPPORTED_TYPE | 复制样例改 `bridge.type="continuous"` | 【待填】 | 【待填】 | — | 连续梁 v1.1 预留 |
| CT-012 | TC-028/TC-029 | 异常 | 多工况中 1 条失败 | 其余继续，退出码 2 | cases 放两条：LC1 合法 + LC2 point `x=30` | 【待填】 | 【待填】 | — | 失败工况 ok=false，其余仍计算出结果 |
| CT-013 | TC-001/TC-002 | 接口/集成 | req→solve→res 链路贯通 | 字段/数组长度符合契约 | 读 `out/ct001.json`：`ok=true`，`results[0]` 含 `x/M/V/w/sigma/extrema/meta` | 【待填】 | 【待填】 | — | 数组长度=11，x 首 0 尾 20 |
| CT-014 | TC-005 | 接口/集成 | --vtk 输出 | UNSTRUCTURED_GRID / SCALARS w | `python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/ct014.json --vtk out/ct014.vtk` | 【待填】 | 【待填】 | — | 打开 `out/ct014.vtk` 看前几行 |
| CT-015 | TC-032/TC-049 | 性能/边界 | n_points 5~10001 批量 | 见 batch_runner 统计 | `python tests/batch_runner.py --repeat 3` | 【待填】 | 【待填】 | — | 期望 4/4 批次通过，记录平均 ms |
| CT-016 | TC-051~TC-053 | 数值正确性 | beam_fem 下 V-001~V-003 | 极值对 oracle 相对误差 ≤1e-6 | 复制样例加 `"solver":{"method":"beam_fem","n_points":101}` 分别跑 V-001/V-002/V-003 | 【待填】 | 【待填】 | — | `meta.solver=beam-fem-eb2-v1` |
| CT-017 | TC-045/TC-047 | 数值正确性 | beam_fem 的 meta.error / convergence | 误差字段齐全，收敛阶 p≈4 | 看 CT-016 输出 `meta.error`、`meta.convergence` | 【待填】 | 【待填】 | — | 探针 401 点；2/4/8/16/32/64 单元 |
| CT-018 | TC-044/TC-046 | 接口/集成 | beam_fem 与 analytic 一致性、异常语义 | 数组一致 ≤1e-4；错误码与退出码不变 | 同输入分别 analytic/beam_fem 各跑一次；再跑 beam_fem+continuous | 【待填】 | 【待填】 | — | **两侧须同一 `n_points`（建议 101）**，否则数组长度不同无法比对（D4 实测 n_points=101 时 V-001 极值一致，`rel max|dM|≈3.9e-12`） |
| CT-019 | TC-004 | 接口/集成 | 输出目录不可写 | 退出码 3，stderr 有可读原因 | `python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/no_such_dir/res.json` | 【待填】 | 【待填】 | — | 目录 `out/no_such_dir` 不存在 |
| CT-020 | 功能-1 | 功能 | 参数/工况→req.json（CLI） | 退出码 0，生成合法 req.json | `python ui_params/req_cli.py --preset combo --out out/ct020_req.json`，再 `--check out/ct020_req.json` | 【待填】 | 【待填】 | — | combo 预设 4 个工况（LC1~LC4）均应通过校验 |
| CT-021 | 功能-2 | 功能 | 读取 res.json 输出极值与图表 | 退出码 0，生成 CSV+SVG+摘要，极值正确 | `python post_export/post_export.py --res fixtures/res_simple_uniform.json --outdir out/ct021` | 【待填】 | 【待填】 | — | 期望 M_max=5.000e+05、w_max=5.425e-02、sigma_max=1.562e+07 |
| CT-022 | 功能-3 | 功能 | CSV 导出列与行数 | 列 `x,M,V,w,sigma`，11 条数据行 | 打开 `out/ct021/LC1.csv` | 【待填】 | 【待填】 | — | 表头 1 行 + 数据 11 行 = 12 行 |
| CT-023 | 功能-4 | 功能 | 后处理异常用例（坏 JSON/ok=false/数组不等长等） | 中文提示、不崩溃、不产出非法文件 | `python post_export/run_error_cases.py` | 【待填】 | 【待填】 | — | 期望末行“演示结果：全部通过” |
| CT-024 | 功能-5 | 功能 | 非法表单拦截 | 退出码 2，中文逐项错误，不写 req.json | `python ui_params/req_cli.py --spec ui_params/examples/invalid_multi_errors.json --out out/ct024_req.json` | 【待填】 | 【待填】 | — | `out/ct024_req.json` 不应存在 |
| CT-025 | D3 约定一 | 接口/集成 | `--form-spec` 机器可读表单元数据 | 退出码 0，stdout 为合法 UTF-8 JSON，键齐全且约束与契约一致 | `python -X utf8 ui_params/req_cli.py --form-spec > out/ct025_form_spec.json` | 【待填】 | 【待填】 | — | 期望含 `bridge_types`(3)/`bridge_fields`(5)/`case_kinds`(2)/`solver_methods`(2)/`solver_limits`(5~10001,默认101)/`numeric_limits`(id 1~16, 0≤nu<0.5)；**必须带 `-X utf8`**（默认中文 Windows 重定向为 GBK，`json.load` 按 UTF-8 读取会失败）；可用 `python -c "import json;json.load(open('out/ct025_form_spec.json',encoding='utf-8'))"` 校验 |
| CT-026 | D3 约定一 | 功能 | 表单 raw JSON→req.json + 结构化 report + 显示名映射 | 退出码 0，`--report` 写出 `ok/issues/summary/cases/case_map`，`--case-map` 中无 name 的工况回退为 id | `python ui_params/req_cli.py --spec ui_params/examples/d3_form_strings.json --out out/ct026_req.json --report out/ct026_report.json`，再 `python ui_params/req_cli.py --case-map out/ct026_req.json` | 【待填】 | 【待填】 | — | 期望 `ok=true`、`issues=[]`、`case_map` 中 LC1→全跨均布、LC2→LC2（无 name 回退 id）；数值字符串 `"20"`/`"3e10"` 按约定接受 |
| CT-027 | D3 约定二 | 接口/集成 | `post_export --case` 单工况导出、文件名只用 `case_id` | 退出码 0，仅生成指定工况的 `<case_id>.csv`、`<case_id>_{M,V,w,sigma}.svg`、`<case_id>_summary.txt` | `python post_export/post_export.py --res fixtures/res_simple_uniform.json --outdir out/ct027 --case LC1` | 【待填】 | 【待填】 | — | 期望 `out/ct027` 只有 `LC1.csv`、`LC1_{M,V,w,sigma}.svg`、`LC1_summary.txt` 共 6 个文件，无其他工况文件 |

## 6. BUG-xxx 登记表（缺陷编号与 03/04 报告一致）

| 缺陷编号 | 来源用例 | 现象 | 严重程度(高/中/低) | 责任人 | 计划修复 | 状态(新建/修复中/已回归/关闭) | 回归用例 |
|---|---|---|---|---|---|---|---|
| BUG-001 | CT-009 / tests.test_bad_json | 坏 JSON 时 solve.py 返回退出码 3 且不写 res.json，契约要求退出码 2 + E_INVALID_JSON + res.json | 中 | 黄训涛（model_solver） | 已随 PR #5 合入 main（`_write_input_error`） | 已回归 / 关闭 | tests.test_bad_json（已移除 expectedFailure，正常通过） |
| BUG-002 | D3 测试基线探针（对应 CT-010 同类校验分叉） | `ui_params/req_cli.py --check` 严格口径接受 L/b/h/E/nu/q/P/x 的数字字符串（如 `"10000"`、`"20"`、`"1e4"`、`" 10000 "`）返回 0，但 `solve.py` 对同一输入返回退出码 2 / E_INVALID_VALUE；共 8 字段 9 组探针实测 | 中 | 马法镇（ui_params） | 已修复：PR #35（`fix/ui-check-numeric-strict`，`parse_strict_number()`），Issue #26 已关闭 | 已回归 / 关闭 | `ui_params/tests` 新增严格数值解析单测（PR #35，53→55）；V1.0 @ `3eaffff` 复测 L/q/P/x 数字字符串 `--check` 与 `solve.py` 均返回 2 |
| BUG-003 | D3 测试基线探针 | `solve.py` 的 `cases[].id` 判据用 `str.isalnum()`，接受中文等非 ASCII 字符（如 `"梁1"`、`"工况一"`）并正常计算；`ui_params --check` 按契约“字母/数字/下划线/短横线”拒绝（E_INVALID_VALUE），两边不一致 | 低 | 黄训涛（model_solver） | D3 未修复，转入 D4/D5（Issue #27） | 新建（v1.0 与 D4 `main` @ `232025c` 复测仍可复现） | 待补：`solve.py` 拒绝非 ASCII id 的边界用例 |
| BUG-004 | D3 测试基线探针 | 契约规定 `meta` 为 object（任意透传）；`solve.py` 对非对象 `meta`（如 `"x"`、`[1,2]`）不校验并正常计算，`ui_params --check` 返回 E_INVALID_VALUE | 低 | 黄训涛（model_solver） | D3 未修复，转入 D4/D5（Issue #28，曾被无关评论误关，D4 已重开 R-015） | 新建（v1.0 与 D4 `main` @ `232025c` 复测仍可复现） | 待补：`meta` 非对象的异常用例 |

- `BUG-001` 为历史编号（已关闭）；`BUG-002~BUG-004` 为 D3 测试基线探针登记（BUG-002 已修复关闭；BUG-003/004 已随 D4 整改 PR #61 修复关闭）；`BUG-005~BUG-016` 为 D4 代码评审②登记（跨模块，Issue #43~#52、#56、#57；除 #50 提交规范与 #51 流程项外均已复验关闭）。
- D4 整改期续用编号（**D5 不重复使用**）：`BUG-017`（#63，post_export 顶层/单工况 `ok` 非布尔）、`BUG-018`（#64，SVG `aria-label` 转义）、`BUG-019`（#65，写出失败丢 `E_WRITE_FAILED`）、`BUG-020`（#66，核验表行号不一致）、`BUG-021`（#67，README/证据“待确认”表述过时）均为 D4 配对评审整改（PR #60），已复验关闭；`BUG-022`（R-033，#71，tests `--all-suites` 子套件失败不保留输出）随 D5 基线 PR 整改。
- 交叉测试期间新发现的缺陷继续按 `BUG-023` 起登记（先 Issue、后回填本表）；`BUG-003`/`BUG-004` 已在 `main` 修复（`v1.0` tag 仍可复现，属已知缺陷），D5 交叉测试以 `v1.0` 为被测版本时如仍观察到，按已知缺陷备注、不重复登记新编号。

## 7. 交叉测试结论

| 指标 | 数值 |
|---|---|
| 交叉执行用例数 | 【待填】 |
| 通过 / 失败 / 阻塞 | 【待填】 |
| 交叉通过率（通过 /（执行−阻塞）） | 【待填】 |
| 新发现缺陷数（BUG-xxx） | 【待填】 |
| 是否达到任务书「至少 1 次组间交叉测试」 | 【待填】 |
| 执行总用时 | 【待填】 |

结论与遗留风险：【待填】

## 8. 沟通与执行记录（只记录真实发生的结果）

| 环节 | 时间 | 渠道（群/私聊/Issue） | 对方回复/原话摘要 | 记录人 |
|---|---|---|---|---|
| 组长在群里给出对接小组与联系人 | 【待填】 | 群 | 【待填】 | 杨喆 |
| ① 发起对接（发出一段） | 【待填】 | 【待填】 | 【待填】 | 杨喆 |
| ② 对方确认可参与时间 | 【待填】 | 【待填】 | 【待填】 | 杨喆 |
| ③ 群内同步对接信息 | 【待填】 | 群 | 【待填】 | 杨喆 |
| ④ 发令并执行交叉测试 | 【待填】 | 【待填】 | 【待填】 | 杨喆 |
| ⑤ 回执与收尾 | 【待填】 | 【待填】 | 【待填】 | 杨喆 |

- 证据附件（回填后的本清单、终端输出/截图、群聊截图）：`tests/evidence/` 下按 `cross_test_<日期>_*` 命名归档【待填】。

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
