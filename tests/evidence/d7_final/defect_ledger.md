# D7 缺陷清单（BUG-001~BUG-024，共 24 条，24/24 已关闭）

> 归档时间：2026-12-23（D7 定稿，`main @ 86f557a`；代码基线 `v2.0` @ `8311882`）
> 数据来源：`tests/README.md` 第 5 节/5.1 节、`tests/cross_test_checklist.md` 第 6 节、GitHub Issue 台账（2026-12-23 核对：23 个 BUG Issue 全部 `closed/completed`，无 open BUG；BUG-001 为历史编号无独立 Issue）。
> 合计：**24 条（高 0 / 中 6 / 低 18），24/24 已修复关闭（100.0%），高/中 6/6（100.0%）**；`v1.0` 上 BUG-003/004 仍可复现（已知缺陷，`v2.0` 已不复现）。

## 1. 按阶段与严重程度

| 阶段 | 编号范围 | 数量 | 高 | 中 | 低 | 关闭 |
|---|---|---:|---:|---:|---:|---|
| D3 测试基线（含历史 BUG-001） | BUG-001~BUG-004 | 4 | 0 | 2 | 2 | 4/4 |
| D4 代码评审②（主审 + 配对评审） | BUG-005~BUG-016 | 12 | 0 | 3 | 9 | 12/12 |
| D4 整改期（`post_export` 等） | BUG-017~BUG-021 | 5 | 0 | 1 | 4 | 5/5 |
| D4 复验观察（R-033） | BUG-022 | 1 | 0 | 0 | 1 | 1/1 |
| D5 模拟外组测试（主口径 CT-002） | BUG-023 | 1 | 0 | 0 | 1 | 1/1 |
| D6 缺陷审计（极端输入健壮性） | BUG-024 | 1 | 0 | 0 | 1 | 1/1 |
| **合计** | — | **24** | **0** | **6** | **18** | **24/24** |

## 2. 逐条清单

| 编号 | 阶段 | 模块 | 摘要 | 严重程度 | Issue | 整改 / 关闭 | 回归用例 |
|---|---|---|---|---|---|---|---:|
| BUG-001 | D3 | model_solver | 坏 JSON 退出码 3 且不写 `res.json`，契约为退出码 2 + `E_INVALID_JSON` + 写 `res.json` | 中 | 历史编号 | PR #5（`_write_input_error()` 统一顶层错误） | TC-022 |
| BUG-002 | D3 | ui_params | `--check` 严格口径接受数字字符串，与 `solve.py` 不一致 | 中 | #26 | PR #35（`parse_strict_number()`） | ui_params 严格口径用例 |
| BUG-003 | D3 | model_solver | `cases[].id` 接受非 ASCII（`"梁1"`），与契约/界面不一致 | 低 | #27 | PR #61；`v1.0` 仍可复现（已知缺陷） | `verify_regression` RG-03 |
| BUG-004 | D3 | model_solver | `meta` 非对象未校验，`solve.py` 接受而 `--check` 拒绝 | 低 | #28 | PR #61；`v1.0` 仍可复现（已知缺陷） | `verify_regression` RG-04 |
| BUG-005 | D4 | model_solver | `solver` 为非对象假值（`[]`/`""`/`0`/`false`）被静默接受（R-006） | 中 | #43 | PR #61 | 回归用例 |
| BUG-006 | D4 | ui_params | 严格口径把空白串判为 missing（`nu:""` 被接受）（R-007） | 中 | #44 | PR #62 | 回归用例 |
| BUG-007 | D4 | post_export | `case_id` 未校验，含 `../` 时写出到 `--outdir` 之外（R-008） | 中 | #45 | PR #60 | 回归用例 |
| BUG-008 | D4 | ui_params | `--report` 写出失败在失败分支被忽略，退出码 2 而非 3（R-009） | 低 | #46 | PR #62 | 回归用例 |
| BUG-009 | D4 | plugin_core | 后处理失败时状态栏仍显示“运行成功”，`-uismoke` 未纳入后处理退出码（R-010） | 低 | #47 | PR #69 | `-uismoke` 4/4 |
| BUG-010 | D4 | plugin_core | 主窗口硬编码预设与 `ui_params/presets.py` 重复（R-011） | 低 | #48 | PR #69 | 回归用例 |
| BUG-011 | D4 | tests | V1.0 报告环境行未记录 tag、全量口径需对照（R-012） | 低 | #49 | PR #59（`git v1.0 @ 3eaffff`、`--all-suites` 全量 144 条） | TC-054~TC-058 |
| BUG-012 | D4 | 提交规范 | 马法镇 4 个 D1 提交邮箱未绑定 GitHub 账号（R-013） | 低 | #50 | 回帖确认 + `.mailmap`/`docs/贡献归属核对说明.md`（PR #75） | — |
| BUG-013 | D4 | 流程 | v1.0 相关 PR 未完整套用 PR 模板；PR #40 合并提交悬空（R-014） | 低 | #51 | 整改 PR 模板四栏齐全；#40 由 #42 补回 | — |
| BUG-014 | D4 | Issue 管理 | Issue #28（BUG-004）被无关评论误关闭（R-015） | 低 | #52 | 重开并随 PR #61 修复关闭 | — |
| BUG-015 | D4 | model_solver | README 第 5 节误差上界与 `verification_report.json` 实测不符（R-016） | 低 | #56 | PR #61 | 回归用例 |
| BUG-016 | D4 | model_solver | 集中力 `x` 在支座容差区间（≤2e-11 m）解析与 FEM 口径不一致（R-017） | 低 | #57 | PR #61 | `verify_regression` |
| BUG-017 | D4 | post_export | 顶层/单工况 `ok` 非布尔被当成功导出 6 文件（R-018） | 中 | #63 | PR #60（`post_export` 31→38） | 回归用例 |
| BUG-018 | D4 | post_export | SVG `aria-label` 未转义双引号（R-019） | 低 | #64 | PR #60 | 回归用例 |
| BUG-019 | D4 | post_export | 写出失败丢失错误码 `E_WRITE_FAILED`（R-020） | 低 | #65 | PR #60 | 回归用例 |
| BUG-020 | D4 | post_export | 主窗口对接核验表行号与源码不一致（R-021） | 低 | #66 | PR #60 | 回归用例 |
| BUG-021 | D4 | post_export | README/证据中“待王鹏博确认”表述过时（R-022） | 低 | #67 | PR #60 | 回归用例 |
| BUG-022 | D4 | tests | `--all-suites` 子套件失败不保留输出，偶发失败无法定位（R-033） | 低 | #71 | PR #73（失败自动重跑 1 次、`output_tail` 末 2000 字符） | TC-059/TC-060 |
| BUG-023 | D5 | model_solver（协同 post_export） | 悬臂自由端集中力 `extrema.V_min=0` 与 V 序列/曲线（恒 50000）不一致，摘要/SVG 标 `V_min=0 @ x=0.00 m（采样点）`（主口径 CT-002） | 低 | #86 | PR #90（`f9f1dbf`，可选位置字段 `V_max_x/V_min_x` + 单测 3 项）+ PR #91（`ef72709`，摘要/SVG 按位置标注 + 回归 4 项）；`post_export` 38→42 | TC-061 + `post_export` 4 条 |
| BUG-024 | D6 | ui_params | 极大整数/超长数字串/超长整数字面量/深层嵌套 JSON/全角数字触发未捕获异常（Traceback、退出码 1、`--report` 未写出、Web `/api/validate` 断连） | 低 | #94 | PR #98（`3796219` 先补 6 项红灯回归 + `4fb141b` 修复），`main @ c891b38`；`ui_params` 66→72；组长复验关闭，杨喆 `v2.0` 独立复验 | `ui_params` 极端输入 6 条 |

## 3. 按模块与根因（与 `docs/04` §4 一致）

| 模块 | 数量 | 编号 |
|---|---:|---|
| model_solver | 7 | BUG-001、003、004、005、015、016、023 |
| ui_params | 4 | BUG-002、006、008、024 |
| post_export | 6 | BUG-007、017、018、019、020、021 |
| plugin_core | 2 | BUG-009、010 |
| tests | 2 | BUG-011、022 |
| 流程 / 规范 | 3 | BUG-012、013、014 |

| 根因类别 | 数量 | 编号 |
|---|---:|---|
| 契约边界与口径分叉 | 9 | BUG-002、003、004、005、006、007、016、017、023 |
| 异常/错误路径处理 | 5 | BUG-001、008、018、019、024 |
| 文档/证据与实测不一致 | 4 | BUG-011、015、020、021 |
| 状态与交互一致性 | 2 | BUG-009、010 |
| 流程与规范 | 3 | BUG-012、013、014 |
| 可观测性不足 | 1 | BUG-022 |

## 4. 观察项（非缺陷，已全部闭环）

| 编号 | 内容 | 状态 |
|---|---|---|
| O-01 | 输出目录不存在时 stderr 后半句为 Python 英文异常（rc=3） | 已闭环：PR #90 中文化并保留 errno；`v2.0` 复验 rc=3、中文提示 `errno=2` |
| O-02 | 清单命令不带 `--out` 批量统计仅打印不落盘 | 已闭环：PR #89 `batch_runner.py` 缺省落盘 `out/batch_stats.json` + `--no-out` |
| O-MS-02 | `E_INVALID_JSON` 措辞未说明“顶层非对象” | 已闭环：PR #90 README §3 + 组长同步 `docs/data_contract.md` |
| O-MS-03 | `model_solver/README.md` DC-06 误差上界与 §5 表不一致 | 已闭环：PR #90 DC-06 对齐（V 极值 ≤6e-11） |
