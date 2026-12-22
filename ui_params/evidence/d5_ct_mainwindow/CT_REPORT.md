# D5 模拟外组测试报告：主窗口 / `plugin_core` 端到端（CT-001~CT-005）

> **性质声明：本次为组内模拟外组测试（非真实第三方）。** 按课程与 D5 进度安排，不邀请真实第三方小组；由本组 4 名成员交叉扮演外组测试员，测试非本人负责模块。本文所有结论、汇总与对外引用均须保持“**组内模拟外组测试（非真实第三方）**”表述，不得写成真实外组/第三方测试。
>
> - 执行人：**马法镇**（负责 `ui_params/` 参数界面与校验；本次被测对象为**主窗口 / `plugin_core`**，不测本人模块）
> - 被测基线：`main @ 448e079`（干净克隆，工作区无改动）
> - 执行时间：2026-12-22 15:09（GMT+8；脚本记录 UTC 07:09:33）
> - 依据文档（仅公开文档与程序提示，不读 `plugin_core/` 源码）：`docs/05_操作说明.md` 初稿 v0.1（PR #85，head `25fb719`）、根 `README.md`、`plugin_core/README.md`、`docs/data_contract.md` v1.0
> - 证据目录：`ui_params/evidence/d5_ct_mainwindow/`（`run_ct.py`、`render_panels.py`、`results.json`、`transcripts/`、`inputs/`、`outputs/`、`panels/`、`build_machine_ref/`）

## 0. 结果速览

| 编号 | 内容 | 结果 | 检查项 | 说明 |
|---|---|---|---|---|
| CT-001 | 两页窗口闭环①：简支梁全跨均布（`LC1 · 全跨均布`，V-001） | **P** | 34/34 | 生成 `req.json` → 校验 → 求解 → 极值表/4 张 SVG → 导出 CSV（全量与 `--case LC1`）全部通过，V-001 理论误差 ≤ 1e-12 |
| CT-002 | 两页窗口闭环②：悬臂梁自由端集中力（`LC3 · 自由端集中力`，V-003） | **F** | 31/32 | 主链路与 V-003 主极值通过；**1 项低严重度缺陷**：极值表 `V_min=0` 与 `V` 序列/曲线（恒 +50000）不一致 → **BUG-023**（Issue #86） |
| CT-003 | `-uismoke` 4 用例（`simply_uniform`/`cantilever_tip`/`post_fail`/`invalid_input`） | **阻塞**（构建机产物复核 11/11 通过） | 11/11（复核） | 本机无 Qt 5.14.2 / MSVC / FastCAE 构建树，无法构建/执行 `AppBeamBridge.exe`；对 PR #79 构建机产物做黑盒复核，4 用例与文档一致 |
| CT-004 | `-nogui` 无界面回归（`fixtures/res_simple_uniform.json` 逐字段一致） | **阻塞**（等价 CLI + 构建机产物复核 5/5 通过） | 5/5（复核） | 本机等价 `solve.py` 与 fixtures 逐字段一致（忽略 `meta.elapsed_ms`）；构建机 `nogui_res.json` 与 fixtures 一致 |
| CT-005 | 异常输入提示（填错值/越界/重复 id/空工况/坏 JSON/`continuous` + 后处理异常） | **P** | 10/10 | 退出码、错误码、字段路径、中文提示与 05 手册 §5.1/§8 一致；失败不写/不覆盖 `req.json`；无 Traceback |

- **汇总**：执行 3 条（CT-001/002/005）→ **P 2 / F 1 / 阻塞 0**；另 2 条（CT-003/004）因**本机环境**标“阻塞”（不计入通过率分母），附构建机证据复核 2/2 一致。
- **新缺陷 1 条**：**BUG-023** [Issue #86](https://github.com/wpb0589/spq-course-design-2026/issues/86)（严重程度：低；主责 `model_solver` @thanatoswebkit，协同 `post_export` @688688wang，已通知 @wpb0589）。

## 1. 环境、口径与如实说明

| 项目 | 内容 |
|---|---|
| 干净目录 | `git clone https://github.com/wpb0589/spq-course-design-2026.git` → `HEAD 448e079`（`git status --porcelain` 为空）；`mkdir out`；脚本只写 `out/ct_mw/` |
| 运行环境 | Windows 11，Python 3.13.14（仅标准库）；`tests` 套件自检 60/60 通过（`transcripts/ENV.txt`） |
| GUI 构建环境 | **本机无 Qt 5.14.2、无 MSVC Build Tools、无 FastCAE 构建树，无法构建或启动 `AppBeamBridge.exe`**（与 D3/D4 一致）；`docs/05_操作说明.md` 初稿 §4 亦注明其 GUI 章节引自 `plugin_core/README.md` 构建机记录 |
| 执行方式 | 主窗口“参数/工况表单 → `req_cli.py --spec` 校验生成 `req.json` → `solve.py` → `post_export.py` → 极值/曲线/CSV”与 05 手册 §5 方式 B 同一条命令链；CT-001/002/005 用**干净克隆实跑**该链路；主窗口 GUI 的 `-uismoke`/`-nogui` 以 **PR #79 构建机产物**（`build_machine_ref/`，生成时间 2026-12-22T14:40:04，来源 `docs/d5-test-record @ d08e686`）做**黑盒复核**，不计为本机执行 |
| 截图口径 | `panels/*.png` 为**同链路实跑产物渲染面板（非 AppBeamBridge.exe 窗口截图）**，页内显著标注；构建机真实 GUI 截图 4 张引用自 `build_machine_ref/uismoke/gui_*.png`（`gui_simply_uniform`、`gui_cantilever_tip`、`gui_post_fail`、`gui_invalid_input`），非本次执行 |
| 编号口径 | 本次为 D5 14:45 发令稿“模块分工口径”下马法镇的 **CT-001~CT-005（主窗口 / `plugin_core` 专项）**。注意与杨喆 PR #81 `tests/cross_test_checklist.md` v8 的 CT-001~CT-027（主表，其中 CT-001~007 为 `solve.py` 数值/边界用例）**同号不同义**；组长 `docs/d5_test_record.md` §4 已说明两套口径互不混用。对外引用建议写作“CT-001~CT-005（主窗口/`plugin_core` 模拟外组专项，马法镇）”或 `M-CT-001~M-CT-005`，避免与 v8 主表撞号 |

## 2. CT-001：主窗口闭环①——简支梁全跨均布（V-001）

- **输入**：`--preset simple_uniform`（简支梁 `L=20 m, b=0.3 m, h=0.8 m, E=3e10 Pa`，工况 `LC1 · 全跨均布`，`q=10000 N/m`，`analytic`，`n_points=11`），请求文件留档 `inputs/req_simple_uniform.json`。
- **步骤与命令（仓库根目录）**：

```bat
python ui_params/req_cli.py --preset simple_uniform --out out/ct_mw/req_su.json --report out/ct_mw/report_su.json
python ui_params/req_cli.py --check out/ct_mw/req_su.json
python ui_params/req_cli.py --case-map out/ct_mw/req_su.json
python model_solver/solve.py --in out/ct_mw/req_su.json --out out/ct_mw/res_su.json
python post_export/post_export.py --res out/ct_mw/res_su.json --outdir out/ct_mw/post_su
python post_export/post_export.py --res out/ct_mw/res_su.json --outdir out/ct_mw/export_lc1 --case LC1
```

- **期望 vs 实际**：

| 检查点 | 期望（05 手册 / 契约 / 闭式解） | 实际 | 判定 |
|---|---|---|---|
| 退出码（6 步） | 全部 0 | 0 / 0 / 0 / 0 / 0 / 0 | P |
| 生成 `req.json` | `[OK] 已生成`；简支 / 1 工况 / `n_points=11` / `analytic`；`--report ok=true` | 与期望一致；`req.json` 字段符合 05 §7.1 | P |
| `--check` / `--case-map` | `[OK] 校验通过`；显示名 `LC1 → 全跨均布` | 一致 | P |
| `solve.py` | 静默退出码 0，`ok=true`，11 点 `x∈[0,20]`，9 键极值 | 一致 | P |
| V-001 极值 | `M_max=qL²/8=500000 @x=10`；`w_max=5qL⁴/(384EI)=0.054253472222`；`V=±100000`；`sigma_max=15625000` | `M_max=500000.0`、`w_max=0.054253472222`、`V_max=100000.0`、`V_min=-100000.0`、`sigma_max=15624999.999999996`；相对误差 ≤ 1e-12 | P |
| 后处理产物 | `LC1.csv`、`LC1_{M,V,w,sigma}.svg`、`LC1_summary.txt` 共 6 文件；CSV 表头 `x,M,V,w,sigma`、11 行、UTF-8 无 BOM、逐格与 `res.json` 一致；4 张 SVG 合法 XML `960×540`、无脚本/外链、含极值标注与“关键极值”；summary 有 6 项极值且只用 `LC1` | 全部符合；CSV 逐格最大相对差 3.0e-16 | P |
| 导出当前工况 CSV | `--case LC1` 生成 6 文件，CSV 与全量一致 | 6 文件，`LC1.csv` 字节一致 | P |
| 面板/截图 | — | `panels/ct001_simply_uniform.png`（非 GUI 截图渲染）；构建机 GUI 参考 `build_machine_ref/uismoke/gui_simply_uniform.png`（显示 `LC1 · 全跨均布`、极值表与 M 曲线） | — |

- **结论**：**CT-001 P（34/34）**。证据：`transcripts/CT-001.txt`、`results.json`、`outputs/ct001_post_su/`、`panels/ct001_simply_uniform.png`。

## 3. CT-002：主窗口闭环②——悬臂梁自由端集中力（V-003）→ BUG-023

- **输入**：`--preset cantilever_tip`（悬臂梁 `L=20 m`，工况 `LC3 · 自由端集中力`，`point P=50000 N @ x=20 m`，`analytic`，`n_points=11`），请求留档 `inputs/req_cantilever_tip.json`。
- **步骤与命令**：同 CT-001，将预设/工况/id 替换为 `cantilever_tip` / `LC3`（`--out out/ct_mw/req_ct.json`、`res_ct.json`、`post_ct`、`export_lc3`）。
- **期望 vs 实际**：

| 检查点 | 期望 | 实际 | 判定 |
|---|---|---|---|
| 退出码（6 步） | 全部 0 | 0 / 0 / 0 / 0 / 0 / 0 | P |
| `req.json` / `--case-map` | 悬臂 / `LC3` / `P=50000` / `x=20` / `n=11`；显示名 `LC3 → 自由端集中力` | 一致 | P |
| V-003 极值 | `M_min=-PL=-1e6 @x=0`；`w_max=PL³/(3EI)=0.347222222222 @x=20`；`sigma_max=3.125e7`；`M_max=0 @x=20`；`V_max=50000` | `M_min=-1000000.0`、`M_min_x=0.0`、`w_max=0.347222222222`、`w_max_x=20.0`、`sigma_max=31249999.999999993`、`M_max=0.0 @x=20.0`、`V_max=50000.0` | P |
| 产物 / 导出 CSV | 6 文件；CSV 11 行逐格一致；4 SVG 合法；summary 完整；`--case LC3` 与全量 CSV 一致 | 全部符合（CSV 最大相对差 2.98e-16） | P |
| **极值表 `V_min` 与 V 序列/曲线一致性** | `V_min` 与 `V` 序列一致；或按契约“集中力/支反力作用点取左极限、极值计入突变两侧”把自由端外侧 0 计入时，其位置应为 `x=20 m`（自由端外侧）且摘要/SVG 不得把 0 标在 `x=0 m` 采样点 | `extrema.V_min=0.0`，但 `V` 序列 11 点全为 `50000.0`（min=max=50000）；`LC3_summary.txt` 为 `V_min = 0 N @ x = 0.00 m（采样点）`（数值取 `extrema`、位置取采样点 argmin，自相矛盾）；`LC3_V.svg` 纵轴 4.60e4~5.40e4、曲线恒 `+50000` 却标注 `V_min = 0 N @ x = 0.00 m`；构建机 `gui_cantilever_tip.png` 极值表 `V_min (N)=0` | **F → BUG-023** |

- **缺陷登记（BUG-023 / Issue #86）**：
  - 标题：`BUG-023 [model_solver] 悬臂自由端集中力 V_min=0 与 V 序列/曲线不一致（极值表显示 0，曲线恒 +50000）`
  - 标签：`类型:缺陷`、`严重程度:低`、`阶段:D5`；Assignee：`thanatoswebkit`（`model_solver`）；协同 `688688wang`（`post_export` 摘要/SVG 标注）、知会 `wpb0589`。
  - 链接：https://github.com/wpb0589/spq-course-design-2026/issues/86
  - 说明：与 `docs/05_操作说明.md` 初稿 §9.2 观察项 **OBS-01** 为同一现象；此前仅为观察项、未建 Issue，现按 D5 规则正式编号登记，建议 `model_solver` 先明确自由端边界突变口径（`V_min` 取左极限 50000 还是计入外侧 0 并给出位置 `x=20 m`），`post_export` 再统一 summary/SVG 极值位置来源，避免 `extrema` 值与采样点 argmin 混用；主窗口极值表随 `res.json` 自动恢复一致。不影响 M/w/sigma 主极值与 CSV 数值。
- **结论**：**CT-002 F（31/32；主链路通过，1 项低缺陷 BUG-023）**。证据：`transcripts/CT-002.txt`、`results.json`、`outputs/ct002_post_ct/`、`panels/ct002_cantilever_tip.png`、`build_machine_ref/uismoke/gui_cantilever_tip.png`。

## 4. CT-003：`-uismoke` 4 用例（本机阻塞；构建机产物复核 11/11）

- **环境限制**：本机无 Qt 5.14.2 / MSVC / FastCAE 构建树，无法执行 `AppBeamBridge.exe -uismoke out/ui_smoke`（标“阻塞”，不计入通过率分母）。
- **复核对象**：PR #79 构建机产物 `plugin_core/evidence/d5_regression/uismoke/`，归档副本 `build_machine_ref/uismoke/`（`ui_smoke_report.json`、`gui_*.png`、`post_simply_uniform/`、`post_cantilever_tip/`、`smoke_req_*.json`、`smoke_res_*.json`；来源 `docs/d5-test-record @ d08e686`，报告生成时间 `2026-12-22T14:40:04`）。
- **复核结果（逐项与 05 手册 §4.3、`plugin_core/README.md` §3.2/§5 对照）**：

| 用例 | 期望（README/05） | 构建机产物实读 | 判定 |
|---|---|---|---|
| 顶层 | 退出码 0、`ok=true`、4 用例顺序 `simply_uniform`/`cantilever_tip`/`post_fail`/`invalid_input` | `ok=true`，4 用例顺序一致 | P |
| `simply_uniform` | `post_rc=0`、`files_ok=true`、`preset_source=form-spec`、`preset_match_spec=true`、`LC1` CSV+4 SVG+summary | 全部符合；6 文件齐全，CSV 11 行、表头正确，4 SVG 合法；截图 `gui_simply_uniform.png`（115,203 B） | P |
| `cantilever_tip` | 同上，`LC3` 产物齐全 | 全部符合；6 文件齐全，CSV 11 行、4 SVG 合法；截图 `gui_cantilever_tip.png`（111,599 B） | P（`V_min=0` 见 BUG-023） |
| `post_fail` | 求解成功但后处理失败，`post_rc=3`，状态栏含“后处理失败（退出码 3）” | `post_rc=3`、`expect_post_fail=true`、`status="求解成功但后处理失败（退出码 3），详见日志"`；截图 `gui_post_fail.png`（57,456 B） | P |
| `invalid_input` | 被拒绝、不写 `req.json`、stderr 2 条 `[E_INVALID_VALUE]`（`bridge.L`、`bridge.nu`） | `req_written=false`、`post_rc=-1`；summary 含 `bridge.L`（-5）与 `bridge.nu`（0.6）两条；截图 `gui_invalid_input.png`（59,521 B） | P |

- **备注**：构建机截图与 `ui_smoke_report.json` 为组长王鹏博在构建机实跑产物（PR #79），本次仅做产物/字段/文件级黑盒复核与目视核对（4 张 PNG 已查看），**不是本机执行**。
- **结论**：**CT-003 阻塞（本机无 GUI 构建环境）；产物复核 11/11 通过**。证据：`transcripts/CT-003.txt`、`build_machine_ref/uismoke/`。

## 5. CT-004：`-nogui` 无界面回归（本机阻塞；等价 CLI + 构建机产物复核 5/5）

- **环境限制**：无法执行 `AppBeamBridge.exe -nogui -in fixtures/req_simple_uniform.json -out out/nogui_res.json`（标“阻塞”）。
- **本机等价 CLI（05 §5.2 文档命令）**：`python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/ct_mw/nogui_equiv_res.json` → 退出码 0、静默；结果与 `fixtures/res_simple_uniform.json` 逐字段一致（忽略 `meta.elapsed_ms`）。
- **构建机产物复核**：`build_machine_ref/nogui_res.json` 与 fixtures 逐字段一致（忽略 `meta.elapsed_ms`），顶层 `ok=true`、`results[0].case_id=LC1`；`nogui_stdout.txt` 显示 `求解器退出码: 0`、`M_max=500000`、`w_max=0.05425347222`、`sigma_max=15625000`、`结论: 主流程完成：成功`。
- **结论**：**CT-004 阻塞（本机无 GUI 构建环境）；等价 CLI 与构建机产物复核 5/5 通过**。证据：`transcripts/CT-004.txt`、`build_machine_ref/nogui_res.json`、`nogui_stdout.txt`。

## 6. CT-005：异常输入提示与表单示例

- **输入文件**：`inputs/form_bad_L5_nu06.json`、`form_bad_x25.json`、`form_unsupported_continuous.json`、`form_duplicate_id.json`、`form_empty_cases.json`、`form_bad_json.json`（每个失败用例先写入哨兵文件，核对失败后**未被覆盖**）。
- **命令与结果（摘录，完整原文见 `transcripts/CT-005.txt`）**：

| 场景 | 退出码 | 报告 `(field, code)` | 中文提示（stderr 摘录） | 判定 |
|---|---|---|---|---|
| `L=-5, nu=0.6`（05 §5.1 同款） | 2 | `bridge.L/E_INVALID_VALUE`、`bridge.nu/E_INVALID_VALUE` | `[校验失败] …（共 2 项问题）：1. [E_INVALID_VALUE] bridge.L：跨径 L 必须大于 0（单位 m），当前为 -5；2. [E_INVALID_VALUE] bridge.nu：泊松比 nu 必须满足 0 ≤ nu < 0.5，当前为 0.6` | P |
| 集中力 `x=25 > L=20` | 2 | `cases[0].x/E_INVALID_LOAD_X` | `[E_INVALID_LOAD_X] cases[0].x：集中力位置 x=25 超出梁长范围 [0, 20]（m）` | P |
| `bridge.type=continuous` | 2 | `bridge.type/E_UNSUPPORTED_TYPE` | `[E_UNSUPPORTED_TYPE] bridge.type：连续梁（continuous）为 v1.1 预留，当前版本不支持，请选择简支梁或悬臂梁` | P |
| 重复 id `LC1` | 2 | `cases[1].id/E_INVALID_VALUE` | `工况编号 id 重复：LC1（与第 1 个工况相同）` | P |
| `cases=[]` | 2 | `cases/E_MISSING_FIELD` | `工况列表 cases 为空，至少需要添加 1 个工况` | P |
| 坏 JSON | 2 | `(全局)/E_INVALID_JSON` | `[校验失败] … 无法解析（共 1 项问题）：1. [E_INVALID_JSON] 全局：文件 … 不是合法的 JSON：第 1 行第 40 列，Expecting property name enclosed in double quotes` | P |
| 合法表单示例 `--spec ui_params/examples/d3_form_strings.json` | 0 | — | `[OK] 已生成 … 工况 2 个；n_points=21；method=beam_fem`；`--case-map`：`LC1→全跨均布`、`LC2→LC2`（无名回退） | P |
| 后处理结果文件缺失 | 2 | — | `[错误] 结果文件不存在：out\ct_mw\not_exists_res.json。请确认求解已完成，或检查结果文件路径是否正确。（E_FILE_NOT_FOUND）`；未创建输出目录 | P |
| 后处理输出目录被同名文件占用（`post_fail` 同型） | 3 | — | `[错误] 无法创建输出目录：out\ct_mw\post_blocker（[WinError 183] …）。请检查路径是否合法、是否有写权限。` | P |

- 以上失败用例均满足：stdout 为空、`--report` `ok=false`/`exit_code=2`、无 Traceback、已有 `req.json` 哨兵未被覆盖；主窗口弹窗/状态栏对应提示由构建机 `gui_invalid_input.png`（状态栏“输入校验失败（退出码 2），未生成 req.json”）与 `gui_post_fail.png`（“求解成功但后处理失败（退出码 3），详见日志”）交叉确认。
- **结论**：**CT-005 P（10/10）**。证据：`transcripts/CT-005.txt`、`panels/ct005_invalid_inputs.png`。

## 7. 缺陷与观察项

| 编号 | 模块 | 现象 | 严重程度 | 状态/处理 | Issue |
|---|---|---|---|---|---|
| BUG-023 | `model_solver`（协同 `post_export`） | 悬臂自由端集中力 `V_min=0` 与 `V` 序列/曲线（恒 +50000）不一致；summary/SVG 标注 `V_min=0 @ x=0.00 m（采样点）` 自相矛盾；主窗口极值表 `V_min=0` | 低 | 已登记、已指派 @thanatoswebkit；待 `model_solver` 确认边界口径并修复，`post_export` 同步摘要/SVG 位置标注，修复后回归 CT-002 | [#86](https://github.com/wpb0589/spq-course-design-2026/issues/86) |

- 除 BUG-023 外，本轮未发现其他缺陷（`V_min` 以外的主链路、极值、CSV/SVG/摘要、`-uismoke`/`-nogui` 产物、异常提示均符合文档）；未重复登记已知缺陷（BUG-003/004 等非本次范围）。
- 需上游同步：组长 `docs/d5_test_record.md` 当前写“本轮新缺陷 0，BUG-023 保留未使用”，已因本次主窗口 CT 更新为 **BUG-023 已使用（#86）**，建议组长/杨喆在 `docs/d5_test_record.md`、`docs/03`、`docs/04` 与 Issue #78 汇总中同步该缺陷与 CT-001~005 结果。

## 8. 复跑方式

```bat
python ui_params/evidence/d5_ct_mainwindow/run_ct.py --clean-dir <干净克隆目录>
python ui_params/evidence/d5_ct_mainwindow/render_panels.py
```

- 缺省 `--clean-dir` 时脚本会自动 `git clone` main 到 `out/d5_ct_mainwindow/clean_spq`；基线以 `results.json` 中 `clean_dir_head` 为准（本次 `448e079`）。
- 脚本只写干净克隆的 `out/ct_mw/` 与证据目录；transcript 已脱敏（`<clean>`/`<repo>`/`<python>`/`<home>`），不包含本机用户路径。
- 构建机证据副本见 `build_machine_ref/README.md`；GUI 构建机截图引用自 PR #79，本次未在本机重跑 exe。

## 9. 回执（按 D5 回执格式）

```text
【模拟外组测试回执】执行人：马法镇；段：主窗口/plugin_core CT-001~CT-005（模块分工口径）；时间：2026-12-22 15:09；
版本：main @ 448e079（干净克隆）；用例：共 5 条，P 2 / F 1 / 阻塞 2；新缺陷：BUG-023（#86，低，V_min=0 与 V 序列/曲线不一致）；
证据：ui_params/evidence/d5_ct_mainwindow/（CT_REPORT.md、results.json、transcripts/、panels/）。
```
