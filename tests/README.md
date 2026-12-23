# tests/ — 测试与质量度量（杨喆负责）

本目录只放**测试资产**：自动化用例、独立理论解 oracle、批量耗时统计、测试报告导出脚本与交叉测试模板。
测试一律通过 `docs/data_contract.md` v1.0 的 CLI 契约（`--in/--out/--vtk` 与 `res.json` 字段）做**黑盒**断言，
不 import `model_solver`；期望值只来自契约与 `tests/oracle.py` 的闭式解，**绝不用求解器自身输出当期望**。

## 1. 文件说明

| 文件 | 作用 |
|---|---|
| `test_contract.py` | 自动化用例主文件：54 条用例（TC-001~TC-053、TC-061），覆盖接口与集成、边界值、异常、数值正确性（analytic + beam_fem）；TC-061 为 BUG-023 极值位置一致性回归（D6） |
| `test_report_export.py` | `report_export.py` 的纯函数单测（7 条，TC-054~TC-060）：版本标签 `default_label`、环境行 tag 优先、`--all-suites` 全量口径、通过率口径 `passed/total`（T4-03）、执行命令行与标签来源渲染（T4-04）、子套件失败重试与输出尾部保留（R-033，TC-059/TC-060） |
| `oracle.py` | 独立理论解 oracle：只按材料力学闭式公式计算期望极值，不依赖求解器 |
| `batch_runner.py` | 批量工况运行与耗时统计脚本（墙钟耗时、退出码、通过率）；**默认落盘 `out/batch_stats.json`**（未指定 `--out` 也写出，含 `generated_at`/`args`/`summary`/`details`；仅打印加 `--no-out`）——O-02 整改 |
| `report_export.py` | 测试执行汇总与质量指标导出脚本：跑全部用例 + V-001~V-003 误差表 + FEM 收敛 + 批量耗时，写 JSON/Markdown；环境行在精确 tag 匹配时写 `git <tag> @ <commit>`，`--all-suites` 可另实跑 `ui_params`/`post_export` 给出全量口径，子套件失败时自动重跑 1 次并把失败输出尾部写入报告（R-033） |
| `evidence/test_report.md` / `.json` | **V2.0 测试报告**（`v2.0` tag @ `8311882`，环境行 `git v2.0 @ 8311882`、`dirty=false`，第 1 节附 `--all-suites` 全量 175 条口径：tests 61 / ui_params 72 / post_export 42；D6 于 2026-12-22 17:45:32 以 `python tests/report_export.py --label V2.0 --repeat 3 --all-suites` 重生成） |
| `evidence/v1.0_report.md` / `.json` | V1.0 基线测试报告另存归档（`v1.0` tag @ `3eaffff`，环境行 `git v1.0 @ 3eaffff`，全量 144 条口径；D6 覆盖生成 V2.0 报告前从 `test_report.*` 原样另存，保持 V1.0 证据可查） |
| `evidence/v1.0_baseline.md` | V1.0 测试基线记录：全量测试数（tests 53 / ui_params 60 / post_export 31）、批量耗时、V-001~V-003 误差与缺陷状态 |
| `evidence/d5_main_report.md` / `.json` | D5 集中测试基线报告（`main` + R-033 修复后在 `test/d5-baseline` 生成）：tests 60 / ui_params 66 / post_export 38 = 164 条全过、V-001~V-003 误差与批量耗时（D5 实测取数） |
| `evidence/d5_baseline.md` | D5 基线记录：V1.0 复核（与 D3 证据逐项一致）+ main 全量回归 + 理论算例结果 + 与 D4 差异说明 |
| `evidence/d5_dispatch.md` | D5 组内模拟外组测试组织与对接包（v9）：按 Issue #78 主口径 CT-001~CT-020 的分工、时间表、发全员消息（可直接复制）、补充表 v8 说明与过程合规声明 |
| `evidence/cross_test_2026-12-22_sim/` | D5 **组内模拟外组测试（非真实第三方）**证据：`README.md`、`ENV.txt`、`CT-001.txt`~`CT-027.txt`（**补充表 v8-CT**，杨喆统一脚本化执行留痕、各成员复核确认）、`summary.json`、`spotcheck.txt/json`（补充表 v8 抽查 4/4 一致）、`main_spotcheck/`（**主口径抽查复核 CT-001/006/011/016 4/4 一致**）、`known_v10_defects.txt`、`issue_draft.md`（问题清单初稿：主口径 BUG-023 + 补充表 0 新缺陷 + 观察项 O-01/O-02） |
| `evidence/d6_reproduce.md` | D6 / V2.0 可复现命令清单（环境与同步、三套件、V2.0 报告、批量统计、理论算例、BUG/O 项复验、数据→报告章节映射） |
| `evidence/d6_bug023_verify.txt` | D6 首日 BUG-023 与 O-01 独立复验原始输出（`main @ d754b63`，2026-12-22 17:11：复现链、`extrema` 位置字段、摘要/SVG 标注、`LC3.csv` sha256、O-01 中文提示、TC-061） |
| `evidence/d6_v2_verify.txt` | D6 V2.0 取数与缺陷/观察项复验原始输出（`v2.0` @ `8311882`，2026-12-22 17:46：三套件 61/72/42、V2.0 报告关键内容、批量统计、收敛阶、BUG-003/004/023/024 与 O-01/O-MS-02/O-MS-03 复验） |
| `evidence/d6_v2_batch_stats.json` | V2.0 批量统计归档（在 `v2.0` @ `8311882` 上用 `python tests/batch_runner.py --repeat 3 --out out/batch_stats.json` 复跑，2026-12-23 00:04:02；4/4 通过、14 工况，`avg_ms=187.438`、范围 182.038~197.170） |
| `evidence/d7_final/` | **D7 最终证据归档（v0.7 定稿，2026-12-23）**：`README.md`（归档清单与可复现命令）、`v2.0_test_report.{md,json}`、`v1.0_report.json`、`v2.0_batch_stats.json`（均为原件只读副本）、`defect_ledger.md`（BUG-001~024 清单）、`ct_summary.md`（CT-001~020 + v8-CT 汇总与截图索引）、`ENV.txt`、`SHA256SUMS.txt`、`defense_notes.md`（答辩片段：测试设计/指标对比/缺陷根因） |
| `cross_test_checklist.md` | 组间交叉测试清单（**v12**，D6 收尾）：5.1 主口径 CT-001~CT-020（Issue #78 §2，各成员本人执行，P 17 / F 1 / 阻塞 2，BUG-023 已关闭）；5.2 补充表 v8-CT-001~CT-027（杨喆脚本化留痕、各成员复核确认，不并列为主表）；模拟外组规则、角色表与 CT 编号段、对接口令、环境要求（含编码/`-X utf8`）、证据要求（3.1）、执行步骤（含 `mkdir out`）、BUG-xxx 登记表（BUG-001~BUG-024，全部关闭）、结论表与沟通记录表 |
| `README.md` | 本文件：运行方法、测试设计说明、用例清单、缺陷记录 |

## 2. 运行方法与报告生成

```bat
:: 全量自动化用例（V2.0 / main 61 条，应显示 OK；D5 基线 60 条；v1.0 tag 上为 53 条）
python -m unittest discover -s tests -v

:: 批量工况运行与耗时统计（默认内置 4 个批次；取数统一带 --out）
python tests/batch_runner.py --repeat 3 --out out/batch_stats.json

:: 不写 --out 也会默认落盘 out/batch_stats.json；仅看 stdout 时加 --no-out
python tests/batch_runner.py --repeat 3
python tests/batch_runner.py --repeat 3 --no-out

:: 一键生成测试报告（写 tests/evidence/test_report.json 与 test_report.md）
python tests/report_export.py
```

- 只依赖 Python 标准库（3.9+），不启动 FastCAE 界面，可在任意机器/CI 上跑。
- 单条用例也可单独跑：`python -m unittest tests.test_contract.TestBeamFem -v`（在仓库根目录执行）。

### 报告生成方式（`tests/report_export.py`）

- **默认命令**：在仓库根目录运行 `python tests/report_export.py`，脚本会实际执行 `tests/` 下全部用例、
  调用求解器复核 V-001~V-003（analytic 与 beam_fem 对照 `tests/oracle.py`）、运行 `batch_runner` 统计批量耗时，
  然后覆盖写入 `tests/evidence/test_report.json` 和 `tests/evidence/test_report.md`；报告中的用例数、通过率、
  误差、收敛阶与耗时全部来自本次运行，不手工填写。
- **版本标签**：报告里的「版本标签」默认不写死版本号。脚本取当前 git 精确 tag（`git describe --tags --exact-match`）；
  仓库尚无 tag 时，回退为 `分支名@短提交号`（如 `fix/tests-report-version@dee27a1`）；工作区有已跟踪文件改动时追加 `-dirty`。
  仅在需要对比历史版本时才手工指定，例如 `python tests/report_export.py --label V1.0`。
- **可选参数**：`--repeat N` 让批量耗时每批重复 N 次取平均（默认 1）；`--no-batch` 跳过批量耗时；
  `--all-suites` 另实跑 `ui_params` / `post_export` 模块套件并在第 1 节给出全量回归表（`tests` + 两套件 + 合计）；
  `--out <path>` / `--md <path>` 改写输出路径。
- **环境行**：`git_info()` 取当前分支/提交/精确 tag；`render_md()` 在精确 tag 匹配时环境行写 `git <tag> @ <commit>`（分支仍保留在 JSON 的 `environment.git.branch`），无 tag 时写 `git <branch> @ <commit>`，工作区有未提交改动时追加说明。
- **通过率口径**（T4-03）：`passed_rate = passed / total`，跳过（skipped）与预期失败（expected_failure）**不计为通过**，JSON 中附 `passed_rate_basis` 说明；套件是否 OK 由 `tests.ok`（无 failed/error/unexpected_success）判定，不受跳过影响。
- **执行命令留痕**（T4-04）：报告 JSON 记录本次实际参数 `args`（`sys.argv[1:]`）与 `label_source`（`manual`/`auto`），Markdown 首部按实际参数渲染「执行命令」行并标注版本标签来源（手工 `--label` 或自动取 git）。
- **子套件失败留痕**（R-033 / BUG-022）：`--all-suites` 的子套件（`ui_params` / `post_export`）返回码非 0 时自动重跑 1 次并记录 `retried`/`first_returncode`；仍失败时把输出尾部（最后 2000 字符）写入 JSON 的 `output_tail`，在 Markdown 全量回归表下方与终端同时展示，避免“偶发 FAIL 无法定位”。
- **刷新流程**：代码或用例变更后重新运行默认命令，检查报告首部「生成时间 / 版本标签 / git 分支@提交」与本次提交一致，
  再将 `tests/evidence/test_report.{md,json}` 一并提交。报告只反映实际运行结果，未打 v1.0 tag 前不应手工标注为 V1.0/V2.0。

## 3. 测试设计说明

| 项目 | 做法 |
|---|---|
| 被测入口 | 只通过子进程调用 `python model_solver/solve.py --in <req.json> --out <res.json> [--vtk ...]`，校验退出码 + `res.json` |
| 期望值来源 | `docs/data_contract.md` 的字段/错误码/退出码约定 + `tests/oracle.py` 的理论解；不使用求解器输出反推期望 |
| 容差 | analytic 极值相对误差 ≤ 1e-6；FEM 极值相对误差 ≤ 1e-6（期望为 0 的项改用同量纲量级 × 1e-6 的绝对容差）；FEM 与 analytic 数组相对误差 ≤ 1e-4 |
| 网格/位置边界 | `n_points` 合法上下界 5 与 10001；`x` 取 0、L、L±ε、跨中、偏心（a=4 m 需插点、a=10.01 m 落在单元内走等效节点力分支） |
| 异常与健壮性 | 坏 JSON、顶层非对象、缺文件、缺字段、类型错误（布尔/字符串冒充数值）、未知枚举值、不可写输出目录 |
| 部分失败语义 | 多工况中单条失败：失败工况写 `ok=false` + `error`，其余工况继续计算，整体退出码 2 |
| 收敛性 | 校验 `beam_fem` 的 `meta.convergence`：2/4/8/16/32/64 单元挠度误差单调下降，相邻加密误差阶 p=4±0.15（三次 Hermite，O(h⁴)） |

## 4. 用例清单（61 条）

> 类型对照任务书硬指标：接口与集成 12 条（≥2，含 `test_report_export.py` 7 条）、边界值 16 条（≥2）、异常 10 条（≥3）、数值正确性 23 条（≥3，含 D6 TC-061），合计 61 条（≥15）。
> 功能测试（参数界面、后处理导出）由马法镇 `ui_params/tests/`、王嘉程 `post_export/` 用例及 D5 组间交叉测试承担。

### 4.1 接口与集成（TestFixtures / TestCli / TestReportExport，12 条）

| 编号 | 用例方法 | 设计要点与期望 |
|---|---|---|
| TC-001 | `test_fixture_pair_matches_solver` | fixtures 成对样例与 solve.py 实跑结果一致（忽略 meta.elapsed_ms）。 |
| TC-002 | `test_result_arrays_shape` | 样例结果数组长度/端点/极值字段集合符合契约。 |
| TC-003 | `test_success_exit_code_zero` | 全部工况成功时顶层 ok=true、退出码 0。 |
| TC-004 | `test_unwritable_output_returns_3` | 无法写出结果文件（输出目录不存在）：退出码 3，进程不崩溃。 |
| TC-005 | `test_vtk_output` | --vtk 输出可选的线网格 VTK，含 w 标量场。 |
| TC-054 | `test_default_label_prefers_exact_tag` | `default_label`：有精确 tag 用 tag（`v1.0`）、dirty 追加 `-dirty`、无 tag 回退 `分支@提交`、detached 用 `detached@提交`。 |
| TC-055 | `test_render_md_env_line_uses_tag_when_exact_match` | `render_md` 环境行：精确 tag 匹配时写 `git v1.0 @ 3eaffff`（不显示特性分支名），无 tag 时写 `git 分支 @ 提交`，dirty 追加说明。 |
| TC-056 | `test_render_md_other_suites_counts_and_footnote` | 第 1 节口径：未传 `--all-suites` 时脚注说明只统计 `tests/` 套件；传入时列另两套件实跑计数与全量合计。 |
| TC-057 | `test_passed_rate_excludes_skipped_and_expected_failure` | 通过率口径（T4-03）：`passed / total`，跳过与预期失败不计为通过；`tests_ok` 只看失败/错误/意外通过；渲染口径说明。 |
| TC-058 | `test_render_md_command_line_and_label_source` | 执行命令行与标签来源（T4-04）：按实际 `args` 渲染命令行、标注手工/自动标签；含空格参数加引号；旧报告无字段时向后兼容。 |
| TC-059 | `test_run_other_suites_retry_and_output_tail` | 子套件失败留痕（R-033）：失败自动重跑 1 次并记录 `retried`/`first_returncode`；仍失败保留 `output_tail`（截断末 2000 字符）；成功路径不重试。 |
| TC-060 | `test_render_md_other_suites_failure_output_and_retry_note` | R-033 渲染：全量回归表标注「FAIL（重试 1 次仍失败）」/「OK（重试 1 次后通过）」，失败输出尾部在 Markdown 中可见。 |

### 4.2 边界值（TestBoundaryValues，16 条）

| 编号 | 用例方法 | 设计要点与期望 |
|---|---|---|
| TC-006 | `test_bridge_dimensions_non_positive` | L / b / h / E ≤ 0 均为全局 E_INVALID_VALUE，退出码 2。 |
| TC-007 | `test_cases_empty` | cases 为空数组：全局 E_MISSING_FIELD，退出码 2。 |
| TC-008 | `test_cases_key_missing` | 缺少 cases 键：E_MISSING_FIELD，退出码 2。 |
| TC-009 | `test_duplicate_case_id` | 工况 id 重复：第二个工况 E_INVALID_VALUE，退出码 2，第一个仍成功；子用例覆盖「首个工况自身校验失败时其 id 仍计入已用 id」（T4-02，Issue #8 回归场景）。 |
| TC-010 | `test_invalid_case_id_format` | 工况 id 非法（超长/含空格）应报 E_INVALID_VALUE。 |
| TC-011 | `test_missing_load_fields` | 缺荷载字段：uniform 缺 q、point 缺 P 为 E_INVALID_VALUE；point 缺 x 为 E_INVALID_LOAD_X。 |
| TC-012 | `test_n_points_out_of_range` | n_points 越界（4 / 10002）：全局 E_INVALID_VALUE，退出码 2。 |
| TC-013 | `test_non_numeric_or_bool_bridge_values` | 非数值 / 布尔值冒充数值（true）应被拒绝：E_INVALID_VALUE。 |
| TC-014 | `test_nu_may_be_omitted` | nu 为可选字段：省略后仍应正常计算。 |
| TC-015 | `test_nu_out_of_range` | nu 必须满足 0 <= nu < 0.5。 |
| TC-016 | `test_point_at_supports_is_valid` | x = 0 与 x = L 是闭区间端点，应合法：荷载直接传入支座，梁内零内力。 |
| TC-017 | `test_point_load_P_non_positive` | 集中力 P ≤ 0：工况级 E_INVALID_VALUE，退出码 2。 |
| TC-018 | `test_point_x_above_L` | 集中力位置 x > L：E_INVALID_LOAD_X，退出码 2（含刚好超出 1e-6 的边界）。 |
| TC-019 | `test_point_x_negative` | 集中力位置 x < 0：E_INVALID_LOAD_X，退出码 2。 |
| TC-020 | `test_uniform_load_q_non_positive` | 均布荷载 q ≤ 0：工况级 E_INVALID_VALUE，退出码 2。 |
| TC-021 | `test_unknown_kind_and_method` | 未知工况类型 / 未知求解方法：E_INVALID_VALUE，退出码 2。 |

### 4.3 异常（TestExceptions，10 条）

| 编号 | 用例方法 | 设计要点与期望 |
|---|---|---|
| TC-022 | `test_bad_json` | JSON 语法错误：按契约应 E_INVALID_JSON / 顶层 ok=false / 退出码 2（BUG-001 回归用例）。 |
| TC-023 | `test_continuous_not_supported_yet` | 连续梁（continuous）为 v1.1 预留：返回 E_UNSUPPORTED_TYPE，退出码 2。 |
| TC-024 | `test_input_file_missing` | 请求文件不存在：不崩溃、写顶层错误、退出码 2。 |
| TC-025 | `test_missing_bridge` | 缺少 bridge：E_MISSING_FIELD，退出码 2。 |
| TC-026 | `test_missing_required_bridge_field` | bridge 缺少必填字段（L/b/h/E 逐一）：E_MISSING_FIELD。 |
| TC-027 | `test_missing_schema_version` | 缺少 schema_version：E_INVALID_VALUE，退出码 2。 |
| TC-028 | `test_partial_failure_keeps_good_case` | 两个工况中第二个越界失败：第一个仍成功，整体 ok=false，退出码 2。 |
| TC-029 | `test_partial_failure_multiple_cases_continue` | 三个工况中两端成功、中间失败：仍全部处理且退出码 2。 |
| TC-030 | `test_top_level_not_object` | 顶层是 JSON 数组而非对象：E_INVALID_JSON，退出码 2。 |
| TC-031 | `test_wrong_schema_version` | schema_version 非 1.0：E_INVALID_VALUE，退出码 2。 |

### 4.4 数值正确性 — 解析解（TestTheory，11 条）

| 编号 | 用例方法 | 设计要点与期望 |
|---|---|---|
| TC-032 | `test_n_points_boundaries` | n_points 合法上下界 5 与 10001 均应被接受，数组长度一致。 |
| TC-033 | `test_offcenter_point_load` | 非跨中集中力：a=4 m，核对特征弯矩与反力。 |
| TC-034 | `test_offcenter_right_half_via_oracle` | 集中力位于右半跨（a > L/2）时，oracle 与求解器一致。 |
| TC-035 | `test_sigma_equals_M_over_W_elementwise` | 逐点校验 sigma = M / W，验证截面应力换算的一致性。 |
| TC-036 | `test_v001_simple_uniform` | V-001 简支梁全跨均布：M=qL²/8、w=5qL⁴/(384EI)、V=±qL/2、σ=M/W。 |
| TC-037 | `test_v001_via_independent_oracle` | 用独立 oracle 交叉校验简支均布（几何不同于基线）。 |
| TC-038 | `test_v002_simple_midpoint` | V-002 简支梁跨中集中力：M=PL/4、w=PL³/(48EI)，极值位置在跨中。 |
| TC-039 | `test_v002_via_independent_oracle` | 独立 oracle 校验简支跨中集中力。 |
| TC-040 | `test_v003_and_cantilever_uniform_via_oracle` | V-003 与悬臂均布两种工况都用独立 oracle 校验。 |
| TC-041 | `test_v003_cantilever_tip` | V-003 悬臂梁自由端集中力：M_fixed=-PL、w_free=PL³/(3EI)、σ=abs(M)/W。 |
| TC-061 | `test_v003_v_extrema_position_consistent` | **BUG-023 回归（D6）**：悬臂自由端集中力 V 序列恒 +P、`extrema.V_min=0` 时，位置字段 `V_max_x=0.0`、`V_min_x=L=20.0`（突变另一侧，不得取采样点 `x[argmin(V)]=0`）；analytic 与 `beam_fem` 均自洽；其余工况（简支均布）不输出可选位置字段，fixtures 逐字段不变。 |

### 4.5 数值正确性 — 有限元（TestBeamFem，12 条，method=beam_fem）

| 编号 | 用例方法 | 设计要点与期望 |
|---|---|---|
| TC-042 | `test_fem_arrays_shape_and_sigma` | FEM：x/M/V/w/sigma 数组长度等于 n_points、x 等距含端点、sigma = M/W。 |
| TC-043 | `test_fem_cantilever_uniform_matches_oracle` | FEM：悬臂全跨均布极值应与 oracle 一致。 |
| TC-044 | `test_fem_consistent_with_analytic` | FEM 与 analytic 在同一采样网格上的数组应一致（相对误差 ≤ 1e-4）。 |
| TC-045 | `test_fem_convergence_fields_and_order` | FEM：meta.convergence 含 2/4/8/16/32/64 单元，V-001 挠度误差随加密单调下降且阶数≈4。 |
| TC-046 | `test_fem_error_handling_matches_analytic` | FEM 下输入校验语义不变：continuous → E_UNSUPPORTED_TYPE；越界 x → E_INVALID_LOAD_X；退出码 2。 |
| TC-047 | `test_fem_error_meta` | FEM：meta.error 字段齐全且相对解析参考解的误差在合理量级。 |
| TC-048 | `test_fem_load_near_node_fallback` | FEM：集中力距节点极近（10.01 m，<5% 单元长）走一致等效节点力分支，仍应满足 FEM 极值 ≤1e-6 的统一容差（T4-05 由 1e-4 收紧至 1e-6，实测最大 5.34e-7）。 |
| TC-049 | `test_fem_n_points_boundaries` | FEM：n_points=5 与 10001 两个边界都应成功且数组长度一致。 |
| TC-050 | `test_fem_offcenter_point_matches_oracle` | FEM：偏心集中力（a=4 m，节点不在默认网格上需插点）极值应与 oracle 一致。 |
| TC-051 | `test_fem_v001_uniform_matches_oracle` | FEM：简支全跨均布（V-001）极值应与 oracle 一致。 |
| TC-052 | `test_fem_v002_midpoint_matches_oracle` | FEM：简支跨中集中力（V-002）极值应与 oracle 一致。 |
| TC-053 | `test_fem_v003_cantilever_tip_matches_oracle` | FEM：悬臂自由端集中力（V-003）极值应与 oracle 一致。 |

## 5. 缺陷记录

| 编号 | 来源用例 | 现象 | 严重程度 | 根因分析 | 修复 | 状态 |
|---|---|---|---|---|---|---|
| BUG-001 | TC-022 `test_bad_json` | 坏 JSON 时 solve.py 退出码 3 且不写 res.json，契约要求退出码 2 + E_INVALID_JSON + res.json | 中 | 桩实现里 `json.JSONDecodeError` 分支 `raise RequestError` 位于内层 try 之外，异常冒泡到顶层兜底 | 黄训涛在 `feat/beam-solver` 用 `_write_input_error()` 统一写顶层错误并返回 2，PR #5 合入 main | 已修复 / 已回归关闭 |
| BUG-002 | D3 基线探针（`ui_params --check` vs `solve.py`） | `req_cli.py --check` 严格口径接受 L/b/h/E/nu/q/P/x 的数字字符串（`"10000"`、`"20"`、`"1e4"` 等）并退出码 0，`solve.py` 对同一输入退出码 2 / E_INVALID_VALUE | 中 | `validator._check` 的 strict 分支只覆盖 `schema_version` 与 `solver.n_points`，数值字段统一走宽松的 `parse_number()`（字符串数值被转换） | 马法镇 `fix/ui-check-numeric-strict`（PR #35）新增 `parse_strict_number()`，严格口径拒绝数字字符串、表单 `--spec` 路径保留解析，已合入 main（Issue #26 已关闭） | 已修复 / 已回归关闭（v1.0 @ 3eaffff 复测 `--check` 对 L/q/P/x 数字字符串均返回 2，与 solve.py 一致） |
| BUG-003 | D3 基线探针 | `solve.py` 的 `cases[].id` 判据用 `str.isalnum()`，接受 `"梁1"`、`"工况一"` 等非 ASCII 字符并正常计算；`ui_params --check` 按契约“字母/数字/下划线/短横线”拒绝 | 低 | 契约“字母/数字”按 ASCII 理解，`str.isalnum()` 对 Unicode 字母/数字也返回 True，两边判据不一致 | 已由 PR #61 修复并关闭（Issue #27）；`v1.0` tag 未含 | 已回归 / 关闭（`main`）；`v1.0` 仍可复现（已知缺陷，D5 模拟外组复核） |
| BUG-004 | D3 基线探针 | 契约规定 `meta` 为 object；`solve.py` 对非对象 `meta`（`"x"`、`[1,2]`）不校验并正常计算，`ui_params --check` 返回 E_INVALID_VALUE | 低 | `solve.py` 入口校验未覆盖 `meta` 类型，与契约/`ui_params` 不一致 | 已由 PR #61 修复并关闭（Issue #28，曾被无关评论误关闭，D4 已重开 R-015） | 已回归 / 关闭（`main`）；`v1.0` 仍可复现（已知缺陷，D5 模拟外组复核） |

- 回归方式：`test_bad_json` 原先标记 `@unittest.expectedFailure` 记录缺陷，main 修复后已移除标记并正常通过（见 `test_contract.py` 中该用例的 docstring）。
- 新增缺陷一律先在本表与 `cross_test_checklist.md` 的缺陷登记表登记 BUG-xxx，修复后保留回归用例。

### 5.1 D4 代码评审②登记缺陷（跨模块，Issue 留痕；tests/ 侧整改见 BUG-011）

| 编号 | 模块 | 摘要 | 严重程度 | 责任人 | Issue | 状态 |
|---|---|---|---|---|---|---|
| BUG-005（R-006） | model_solver | `solve.py` 对 `solver: []/""/0/false` 静默按缺省接受，与 `--check` 口径分叉 | 中 | 黄训涛 | #43 | 已关闭（PR #61 整改复验） |
| BUG-006（R-007） | ui_params | 严格口径把空白串判为 missing（`nu:""` 被 `--check` 接受） | 中 | 马法镇 | #44 | 已关闭（PR #62 整改复验） |
| BUG-007（R-008） | post_export | `case_id` 未校验，含 `../` 时写出到 `--outdir` 之外 | 中 | 王嘉程 | #45 | 已关闭（PR #60 整改复验） |
| BUG-008（R-009） | ui_params | `--report` 写出失败在失败分支被忽略，退出码 2 而非 3 | 低 | 马法镇 | #46 | 已关闭（PR #62 整改复验） |
| BUG-009（R-010） | plugin_core | 后处理失败时状态栏仍显示“运行成功”，`-uismoke` 未纳入后处理退出码 | 低 | 王鹏博 | #47 | 已关闭（PR #69 整改复验） |
| BUG-010（R-011） | plugin_core | 主窗口硬编码预设与 `ui_params/presets.py` 重复 | 低 | 王鹏博 | #48 | 已关闭（PR #69 整改复验） |
| BUG-011（R-012） | tests | V1.0 报告环境行只显示特性分支未显示 tag；汇总仅 53 条未说明全量 144 条口径 | 低 | 杨喆 | #49 | 已关闭（PR #59 合入 `6835bfa`：环境行 `git v1.0 @ 3eaffff`、`--all-suites` 全量 144 条、新增 TC-054~058） |
| BUG-012（R-013） | 提交规范 | 马法镇 4 个 D1 提交邮箱未绑定 GitHub 账号 | 低 | 马法镇 | #50 | 已关闭（回帖确认 + `.mailmap`/`docs/贡献归属核对说明.md`，PR #75） |
| BUG-013（R-014） | 流程 | v1.0 相关 PR 未完整套用 PR 模板；PR #40 合并提交悬空 | 低 | 王鹏博 | #51 | 已关闭（整改 PR 模板四栏齐全；#40 由 #42 补回） |
| BUG-014（R-015） | Issue 管理 | Issue #28 被无关评论误关闭（已重开） | 低 | 王鹏博 | #52 | 已关闭（已重开并随 PR #61 修复关闭） |
| BUG-015（R-016） | model_solver | README 第 5 节 V-001~V-003 误差上界（≤4e-12/≤3e-12/≤3e-11）与 `verification_report.json` 实测不符（4.184e-12/6.534e-12/4.545e-11） | 低 | 黄训涛 | #56 | 已关闭（PR #61 整改复验） |
| BUG-016（R-017） | model_solver | 集中力 `x` 在支座容差区间（`0<x≤2e-11` 或 `L-2e-11≤x<L`）解析与 FEM 口径不一致，`meta.error` 报 100% | 低 | 黄训涛 | #57 | 已关闭（PR #61 整改复验） |
| BUG-017（R-018） | post_export | 顶层/单工况 `ok` 非布尔被当成功导出 6 文件 | 中 | 王嘉程 | #63 | 已关闭（PR #60 整改复验，`post_export` 31→38） |
| BUG-018（R-019） | post_export | SVG `aria-label` 未转义双引号，`case_id` 含 `"` 时生成非法 XML | 低 | 王嘉程 | #64 | 已关闭（PR #60 整改复验） |
| BUG-019（R-020） | post_export | 写出失败丢失错误码 `E_WRITE_FAILED` | 低 | 王嘉程 | #65 | 已关闭（PR #60 整改复验） |
| BUG-020（R-021） | post_export | 主窗口对接核验表行号与源码不一致 | 低 | 王嘉程 | #66 | 已关闭（PR #60 整改复验） |
| BUG-021（R-022） | post_export | README/证据中“待王鹏博确认”表述过时 | 低 | 王嘉程 | #67 | 已关闭（PR #60 整改复验） |
| BUG-022（R-033） | tests | `--all-suites` 子套件失败时不保留输出、偶发 `ui_params` rc=1 无法定位 | 低 | 杨喆 | #71 | 已关闭（PR #73 整改复验：失败自动重跑 1 次并标注 `retried`/`first_returncode`，保留输出尾部 `output_tail`，新增 TC-059/TC-060） |
| BUG-023 | model_solver（协同 post_export） | 悬臂自由端集中力（主口径 CT-002，`cantilever_tip`）：`res.json` 的 `V` 序列恒 50000，但 `extrema.V_min=0`，`LC3_summary.txt`/`LC3_V.svg` 标 `V_min=0 @ x=0.00 m（采样点）`，主窗口极值表 `V_min=0` 与 V 曲线不一致 | 低 | 黄训涛（主责）/王嘉程（协同） | #86 | 已修复 / 已回归关闭（PR #90 `f9f1dbf` + PR #91 `ef72709`，2026-12-22；`tests` 新增回归用例 TC-061，`tests` 60→61；杨喆独立复验见 `tests/evidence/d6_bug023_verify.txt`） |
| BUG-024 | D6 缺陷审计（极端输入健壮性） | `ui_params` 对极大整数（`OverflowError`）、超长数字串（`ValueError`）、超长整数字面量/深层嵌套 JSON（`ValueError`/`RecursionError`）、全角数字未捕获异常：打印 Traceback、退出码 1、`--report` 未写出、Web `/api/validate` 断连，与 `--spec` 冻结口径（退出码 2、中文错误、不打印 Traceback）不一致 | 低 | 马法镇（ui_params） | #94 | 已修复 / 已回归关闭（PR #98：`3796219` 先补 6 项红灯回归 + `4fb141b` 修复，经组长 Approve 合入 `main @ c891b38`，`ui_params` 66→72；组长复验并于 #94 回帖关闭；杨喆在 `v2.0 @ 8311882` 独立复验 5 类极端输入均 rc=2、无 Traceback、不写 `req.json`，证据 `tests/evidence/d6_v2_verify.txt`） |

### 5.2 交叉评审意见整改（黄训涛 → tests/，PR #41 review）

> 黄训涛对 `tests/` 的 6 条意见（T4-01~T4-06）已逐条复现核实**全部属实**，在 `fix/d4-tests-review`（PR #59）整改并补用例；属评审意见而非独立缺陷，暂以 T4 编号留痕（R 编号续编待组长确认）。

| 意见 | 严重程度 | 位置 | 问题 | 整改 | 状态 |
|---|---|---|---|---|---|
| T4-01 | 中 | `cross_test_checklist.md` CT-025、第 3 节编码行 | 默认中文 Windows 下 `python ui_params/req_cli.py --form-spec > out/ct025_form_spec.json` 重定向为 GBK，输出非合法 UTF-8（实测 8710 字节，`json.load` 失败）；`-X utf8` 后 9188 字节合法 UTF-8 | CT-025 命令改 `python -X utf8 ...`，备注加 UTF-8 校验命令；第 3 节「编码」行注明重定向须 `-X utf8`（或 `set PYTHONUTF8=1`） | 已整改（清单 v6） |
| T4-02 | 低 | `test_contract.py` TC-009 | 只覆盖「首条成功、第二条重复」，未覆盖 Issue #8 的「首条失败工况 id 仍占用已用 id」 | `test_duplicate_case_id` 增加 `subTest("首个工况失败仍占用 id")`：`q=-5` + 同 id `q=10000`，断言两条均失败且第二条 message 含「重复」 | 已整改 |
| T4-03 | 低 | `report_export.py` `passed_rate` | `(total-bad)/total` 把 skipped/expected_failure 计入通过 | 改为 `pass_rate(counts,total) = passed/total`，JSON 附 `passed_rate_basis` 与 `ok` 字段；MD 注明口径；新增 TC-057 | 已整改 |
| T4-04 | 低 | `report_export.py` MD 执行命令 | 硬编码 `python tests/report_export.py`，未记录实际参数 | JSON 增 `args`（`sys.argv[1:]`）与 `label_source`（manual/auto）；MD 按实际参数渲染命令行并标注标签来源；新增 TC-058 | 已整改 |
| T4-05 | 低 | `test_contract.py` TC-048 | 用 `rel=1e-4` 与 README「FEM 极值 ≤1e-6」不一致，实测均 ≤1e-6（最大 5.34e-7） | `rel` 收紧为 `1e-6`，注释注明实测值 | 已整改 |
| T4-06 | 低 | `cross_test_checklist.md` 第 5 节、版本号 | 类型配比 12+6+4+3+1+8=34≠27；文件头/README 版本不一致 | 配比改为逐行统计 5/5/4/6/6/1=27；清单统一 v6，README 同步 | 已整改（清单 v6） |

## 6. 质量度量口径（供 04 质量改进报告取数）

| 指标 | 取数方式 |
|---|---|
| 测试通过率 | `report_export.py` → `tests.counts` / `passed_rate`（口径 `passed / total`，跳过与预期失败不计为通过） |
| 缺陷数量 / 修复率 | `cross_test_checklist.md` 缺陷登记表（BUG-xxx 计数与状态） |
| 数值计算误差 | `report_export.py` → `theory[*].rel_err`（V-001~V-003 对 oracle 的相对误差，analytic 与 beam_fem 分列） |
| 收敛阶 | `res.json` → `meta.convergence`（`report_export.py` 自动算相邻加密误差阶 p） |
| 运行效率 | `batch_runner.py` / `report_export.py` → `batch.summary`（单批平均、最小、最大毫秒） |
| 可维护性 | 用例数、单用例平均耗时、脚本是否零第三方依赖、用例失败定位信息是否含期望/实测值 |

## 7. D5 组间交叉测试准备（2026-12-22）

- 清单已升级为 v7（`tests/cross_test_checklist.md`）：对接口令（第 2 节）、环境要求（第 3 节，v6 注明重定向编码须 `-X utf8`）、执行步骤（第 4 节，v5 补 `mkdir out`）、CT-001~CT-027（功能用例 CT-020~CT-024 + D3 接口约定用例 CT-025~CT-027，CT-025 命令带 `-X utf8`；v7 给 CT-018 注明两侧同 `n_points`）、BUG 登记表（BUG-002 起；D4 已用 BUG-005~022，**D5 从 BUG-023 续编**）、沟通与执行记录表（第 8 节）。对接小组与时间由组长在群里给出后回填第 1、8 节，**只记录真实沟通结果**。
- v3 对齐 `docs/d3_interface_conventions.md` v1.0（main `21107f2`）：CT-025 校验 `req_cli.py --form-spec` 元数据 JSON，CT-026 校验 `--spec/--out/--report` 与 `--case-map` 显示名回退，CT-027 校验 `post_export.py --case` 只生成 `<case_id>.*`（6 个文件）；三条命令均已在 `21107f2` 实测可跑，期望值取自约定文档与实测输出口径，实测列仍为 `【待填】` 等交叉方执行后回填。
- 同步基线（`main` @ `21107f2`，含 PR #24/#25/#29/#30）复跑：`tests` 53/53、`ui_params` 53/53、`post_export` 29/29 全过；BUG-002~004 在 `21107f2` 仍可复现（未修复，状态仍为「新建」）。
- D3 基线探针新登记 3 个缺陷：BUG-002（中，`--check` 接受数字字符串，马法镇）、BUG-003（低，`solve.py` 接受非 ASCII 工况 id，黄训涛）、BUG-004（低，`solve.py` 未校验 `meta` 非对象，黄训涛），均已按 bug 模板登记 Issue 并在清单与上表留痕。

## 8. V1.0 基线（2026-12-22，`v1.0` tag @ `3eaffff`）

- 测试报告已在 `v1.0` 提交上用 `python tests/report_export.py --label V1.0 --repeat 3 --all-suites` 重生成（D4 整改 R-012/BUG-011 与 T4-03/T4-04 后再次重生成，采集时间 11:01:56）：`tests/evidence/test_report.{md,json}` 版本标签 **V1.0**（`label_source=manual`，`args=["--label","V1.0","--repeat","3","--all-suites"]`），环境行 `git v1.0 @ 3eaffff`（`git.tag=v1.0`、`git.commit=3eaffff`、`dirty=false`），第 1 节后附 `--all-suites` 全量回归表（53+60+31=144 条）；`main` 在打 tag 后仅多文档/证据提交，为让报告提交号与 `v1.0` 一致，报告在 `v1.0` 提交上生成。
- 全量测试数（V1.0 实测）：`tests` **53/53**、`ui_params` **60/60**、`post_export` **31/31**，合计 **144/144** 全过。任务卡原写的 ui_params 49 / post_export 29 为 D2 时点数，V1.0 实际以实测为准（ui_params 经 PR #24 与 PR #37 增至 60，post_export 经 D3 收尾增至 31）。
- 批量耗时（V1.0 基线，每批重复 3 次取平均）：4/4 批次通过；当前 `test_report.json`（T4 整改后重生成，11:01:56）单批平均 **124.492 ms**（117.163~133.278 ms），首次采集（10:28:22）为 223.594 ms、第一次重生成（10:56:03）为 128.175 ms，差异为机器负载波动，三次数值均记入 `v1.0_baseline.md` 第 2 节。
- 明细、V-001~V-003 误差表与缺陷状态见 `tests/evidence/v1.0_baseline.md`；BUG-002 已修复关闭（PR #35），BUG-003/004 转入 D4/D5；R-012/BUG-011（#49）已在本分支整改（报告环境行 + `--all-suites` 全量口径 + TC-054~058）。

## 9. D4 代码评审②复核记录（2026-12-22，`main` @ `232025c`）

### 9.1 v1.0 基线与 evidence 复核

| 项目 | 任务卡/旧口径 | evidence（V1.0） | D4 实测复核 | 结论 |
|---|---|---|---|---|
| tests | 53 | 53/53（`test_report.{md,json}`） | 53/53 OK | 一致 |
| ui_params | 49（D2 旧数） | 60/60（`v1.0_baseline.md`、`test_report.md` 全量表） | 60/60 OK | evidence 与实测一致；49 为 D2 旧数 |
| post_export | 29（D2 旧数） | 31/31 | 31/31 OK | evidence 与实测一致；29 为 D2 旧数 |
| 合计 | — | 144/144 | 144/144 | 一致 |
| 报告标签/提交 | 与 `v1.0` 一致 | 标签 `V1.0`、`git.tag=v1.0`、`git.commit=3eaffff` | `git describe --tags --exact-match v1.0` = `3eaffff` | 一致 |
| V-001~V-003 误差 | ≤1e-6（用例容差） | analytic ≤6.40e-13、beam_fem ≤4.55e-11（`test_report.md` 第 3 节） | `report_export.py` 重跑到临时路径与 evidence 理论误差逐项一致；`verify_convergence.py` 重跑与 `verification_report.json` 逐字段一致；收敛阶 p=4.00 | 一致 |
| 批量耗时 | 4 批 | 首采 223.594 ms（164.299~266.491） | `report_export --repeat 3` 133.530 ms、`batch_runner --repeat 3` 126.571 ms；D4 重生成 V1.0 报告为 128.175 ms（124.797~136.158），T4 整改后重生成 124.492 ms（117.163~133.278） | 均 4/4 通过，随机器负载波动，已更新 `v1.0_baseline.md` 第 2 节 |

### 9.2 D5 交叉测试清单可执行性核对（实际环境）

- 按清单第 4 节在**全新浅克隆**（`git clone --branch v1.0 --depth 1`，HEAD `3eaffff`，Python 3.13.14）实跑：`python -m unittest discover -s tests` → 53/53 OK。
- 逐条执行 CT-001~CT-027 的命令：**27 条命令均可执行且关键输出与清单期望一致**（CT-001~CT-019 退出码/错误码/极值、CT-020 combo 4 工况、CT-021/022 CSV+SVG+11 行、CT-023 全部通过、CT-024 拦截且不写文件、CT-025 16 键元数据、CT-026 report/case_map 回退、CT-027 仅 6 个 `LC1.*` 文件）。
- **发现并修正一处清单缺陷（v5）**：全新克隆中 `out/` 不存在（被 `.gitignore` 忽略），`solve.py` 不自动创建输出目录，导致第 4 节步骤 3 冒烟与 CT-001 等写 `out/` 的命令按契约退出码 3 失败（`ui_params --out`、`post_export --outdir` 会自动建目录）。已在步骤 1 补 `mkdir out` 并在第 3 节环境要求注明；补 `mkdir out` 后冒烟退出码 0、`ok=true`、`M_max=500000`。
- 对接口令（第 2 节）为群聊话术模板，其中命令/提交号 `v1.0 @ 3eaffff` 已核对；实际群内发送与回执仍待 D5 对接人确定后记录（第 8 节保持 `【待填】`）。

### 9.3 D4 交叉评审（model_solver/，杨喆 → 黄训涛）

- 评审 Review 留痕：PR #5 https://github.com/wpb0589/spq-course-design-2026/pull/5#pullrequestreview-6452263137 （REQUEST_CHANGES，结论“有条件通过”）。
- 复现与核对：`verify_convergence.py` 重跑与 `verification_report.json` 逐字段一致；`verify_driver_call.py` 12/12 PASS；FEM 公式/边界/错误码/退出码/n_points 与集中力位置边界/重复 id 判重/数值误差与收敛统计均实测正确。
- 新登记：BUG-015（R-016，#56，README 误差上界与实测不符，低）、BUG-016（R-017，#57，集中力支座容差区间解析/FEM 口径不一致致 `meta.error` 报 100%，低）；在案复测确认：BUG-005（R-006，#43，中）、BUG-003（#27，低）、BUG-004（#28，低）。
- 可维护性建议（不单独编号）：`_section_props`/网格生成重复；`solve.py` 与 `ui_params/validator.py` 校验规则双份维护（建议单一来源或保留差分用例）；`error_metrics` 中 `scale_sigma` 变量复用可读性。

### 9.4 tests/ 侧整改（R-012 / BUG-011，Issue #49）

- `report_export.py`：`git_env_text()` 在精确 tag 匹配时环境行写 `git <tag> @ <commit>`；新增 `--all-suites` 实跑 `ui_params`/`post_export` 并在第 1 节给出全量回归表与合计；未传时脚注说明只统计 `tests/` 套件。
- 新增 `test_report_export.py`（TC-054~TC-056）锁定 `default_label`、环境行 tag 优先、`--all-suites` 口径；`tests` 53→56。提交 `168c394`，PR **#59**（已请求 @thanatoswebkit、@688688wang 评审）。
- 在 `v1.0` 提交（`3eaffff`）上用更新后的 `report_export.py --label V1.0 --repeat 3 --all-suites` 重生成 `tests/evidence/test_report.{md,json}`（被测代码/用例与 v1.0 一致，仍 53 条；全量 53+60+31=144）；`v1.0_baseline.md` 同步环境行与耗时说明。

### 9.5 黄训涛交叉评审意见整改（T4-01~T4-06，PR #59）

- 黄训涛在 PR #41 review（id 6452277659，结论「通过」）对 `tests/` 提出 6 条意见：T4-01（中，CT-025 重定向 GBK 非 UTF-8）、T4-02（低，TC-009 未覆盖「失败工况 id 仍占用」）、T4-03（低，通过率口径把 skipped/expected_failure 计入通过）、T4-04（低，MD 执行命令硬编码未记实际参数）、T4-05（低，TC-048 `rel=1e-4` 与 README ≤1e-6 不一致）、T4-06（低，清单类型配比文字 34≠27、版本号不一致）。逐条复现核实**全部属实**，详见第 5.2 节。
- 整改落点：`test_contract.py`（TC-009 增 subTest、TC-048 `rel=1e-6`）、`report_export.py`（`pass_rate=passed/total`、`tests.ok`、`args`/`label_source`、实际命令行与标签来源渲染）、`test_report_export.py`（新增 TC-057/TC-058，5 条）、`cross_test_checklist.md`（v6：CT-025 `-X utf8`、编码行、类型配比逐行统计）、本 README（v6/58 条同步）。
- `tests` 由 56 增至 **58 条**（TC-054~TC-058 共 5 条 `TestReportExport`）；`v1.0` 证据报告（在 `3eaffff` 上生成）中 `tests` 仍为 53 条（v1.0 时点的用例集），但报告已带 `args`/`label_source`/通过率口径与 `--all-suites` 全量 144 条口径。

## 10. D5 集中测试与组间交叉测试组织（2026-12-22）

- **基线同步（任务②）**：`main` 已同步至 `3f00e68`（D4 整改 PR #59~#62、#69、#72 合入）；本分支先修复 R-033（#71）后执行 `python tests/report_export.py --repeat 3 --all-suites --out tests/evidence/d5_main_report.json --md tests/evidence/d5_main_report.md`：`tests` **60/60**、`ui_params` **66/66**、`post_export` **38/38**，合计 **164/164** 全过；V-001~V-003 误差与收敛统计见报告第 3/4 节；详见 `tests/evidence/d5_baseline.md`。
- **V1.0 复核（任务②）**：在 `v1.0` tag @ `3eaffff` worktree 上复跑，`tests` 53/53、`ui_params` 60/60、`post_export` 31/31 = 144/144；V-001~V-003 误差与 D3 归档的 `tests/evidence/test_report.{md,json}` 逐字段一致（0 差异），批量耗时波动属机器负载；**`test_report.{md,json}` 保持 V1.0 证据不覆盖**，D5 报告另存 `d5_main_report.{md,json}`。
- **D5 基线相对 V1.0 的用例数变化**：`tests` 53→60（+TC-054~TC-060，D4/D5 新增报告导出回归）、`ui_params` 60→66（PR #62 补 D4-01~D4-06 回归 6 条）、`post_export` 31→38（PR #60 补 R-018~R-022 回归 7 条），均为评审整改新增用例，非功能回归。
- **R-033 / BUG-022（#71）整改**：`report_export.py` 的 `run_other_suites()` 拆出 `_run_suite()`；子套件 rc≠0 时自动重跑 1 次并记录 `retried`/`first_returncode`，仍失败则把输出尾部（末 2000 字符）写入 JSON `output_tail` 并在 MD/终端展示；新增 TC-059/TC-060，`tests` 58→60。
- **清单核对（任务①，v7）**：`cross_test_checklist.md` 升级 **v7**（BUG 续编起点 `BUG-023`、CT-018 注明两侧同 `n_points`、同步 D4 缺陷关闭状态）；对接包见 `tests/evidence/d5_dispatch.md`。
- **D5 模拟外组测试前复核（14:42~14:45）**：`main` @ `448e079` 全量 164/164（batch 160.748 ms）；`v1.0` 全量 144/144、理论误差与 `test_report.json` 逐字段 0 差异（batch 135.944 ms）；`verify_convergence` 与 `verification_report.json` 一致、`verify_driver_call` 12/12；详见 `d5_baseline.md` 第 6 节。

## 11. D5 组内模拟外组测试执行（2026-12-22，清单 v9 / Issue #78 主口径）

> **性质：组内模拟外组测试（非真实第三方）**——不邀请真实外组，由本组 4 名成员按 Issue #78 §2 分工测试非本人负责模块，只用公开文档与 CLI 提示；`docs/03`、`docs/04` 已按此表述。

- **口径裁定（组长 Issue #78 / PR #81 评审）**：D5 统稿以 **Issue #78 §2 分工与 CT-001~CT-020** 为准——马法镇（CT-001~005，主窗口/`plugin_core`）、王嘉程（CT-006~010，`model_solver`）、黄训涛（CT-011~015，`post_export`）、王鹏博（CT-016~020，`ui_params`）、杨喆（抽查复核）；清单 v8 的“不测本人模块”CT-001~CT-027 仅作**补充交叉执行记录**保留，引用写“**补充表 v8-CT-xxx**”，不并列为主表。
- **主口径结果（各成员本人环境实跑，`main @ 448e079`）**：CT-001~CT-020 共 20 条，**P 17 / F 1 / 阻塞 2**（执行 18 条，通过率 94.4%）；新缺陷 **1 条：BUG-023**（#86，主口径 CT-002 马法镇发现，低，黄训涛主责/王嘉程协同，期限 2026-12-23）；CT-003/CT-004 本机无 Qt/MSVC/FastCAE 构建树标阻塞（构建机产物复核 11/11、5/5 一致）；证据在 `ui_params/evidence/d5_ct_mainwindow/`（PR #87）、`post_export/evidence/d5_sim_external_model_solver/`（PR #88）、`model_solver/evidence/d5_sim_external/post_export/`（PR #84，已合入）、`plugin_core/evidence/d5_sim_external/ui_params/`（PR #79）。
- **杨喆主口径抽查复核（15:23~15:27，全新 `main @ 0f13f68` 克隆）**：复跑 **CT-001/006/011/016 共 4 条，4/4 与各角色记录逐项一致**（命令、退出码、关键输出）；证据 `tests/evidence/cross_test_2026-12-22_sim/main_spotcheck/`（`logs/ENV.txt`、`CT-001/006/011/016.txt`、`summary.json`）。
- **补充表 v8（不并列为主表，过程合规修订）**：补充表 v8-CT-001~CT-027（`v1.0` @ `3eaffff` 全新克隆）27 条，**P 27 / F 0 / 阻塞 0**、0 新缺陷、观察项 O-01（v8-CT-019）/O-02（v8-CT-015）；27 条日志为**杨喆统一脚本化执行留痕（14:42~14:44，本机 `out/sim_ext`）、各成员复核确认**，不表述为各成员本人执行；杨喆在独立第二份克隆抽查 v8-CT-001/006/011/016 **4/4 一致**（`spotcheck.txt/json`）；组长另按 v8 原命令复跑 v8-CT-001~007 7/7、ui_params 相关 4 条 4/4。
- **证据归档**：`tests/evidence/cross_test_2026-12-22_sim/`（`README.md`、`ENV.txt`、`CT-001.txt`~`CT-027.txt`、`summary.json`、`spotcheck.txt/json`、`main_spotcheck/`、`known_v10_defects.txt`、`issue_draft.md`）；清单 v9 第 5.1（主口径）/5.2（补充表）、6、7、8 节已回填；`d5_dispatch.md` 已更新为 v9 对接包。
- **报告成稿**：`docs/03_软件测试报告.md`（v0.2）、`docs/04_软件质量改进报告.md`（v0.2）均注明“组内模拟外组测试（非真实第三方）”，并按 Issue #78 口径计入 BUG-023（合计 23 条，22/23 关闭）。

## 12. D5 收尾整改（2026-12-22，O-02）

| 项 | 内容 |
|---|---|
| 观察项 | **O-02**（低，补充表 v8-CT-015）：`tests/batch_runner.py --repeat 3` 不带 `--out` 只打印 stdout、不落盘 JSON，报告取数不便 |
| 整改 | `batch_runner.py` 新增默认落盘：未指定 `--out` 时写仓库根目录 `out/batch_stats.json`（父目录自动创建），JSON 增 `generated_at` 与 `args`（`cases`/`repeat`/`out`/`no_out`）；新增 `--no-out` 供仅打印场景；终端明确提示“已写出路径（未指定 `--out`，默认落盘）”。取数命令统一写 `--out out/batch_stats.json`（README 第 2 节、`docs/03` §2 已同步） |
| 实测 | ① 无 `--out`：`python tests/batch_runner.py --repeat 1` → 生成 `out/batch_stats.json`，键 `generated_at/args/summary/details`、`args.out=null`、4/4 通过；② 显式 `--out out/_o02/custom.json` → 写到指定路径、4/4 通过；③ `--no-out` → 不生成文件；④ `--repeat 3` 无 `--out` → `summary.repeat=3`、4/4 通过。证据见 `tests/evidence/d5_wrapup/o02_batch_runner.txt` |
| 文档同步 | `tests/cross_test_checklist.md` **v10**（补充表 v8-CT-015 命令补 `--out out/batch_stats.json` 并标注 O-02 已闭环）、`docs/03_软件测试报告.md` v0.3、`docs/04_软件质量改进报告.md` v0.3（O-02 标记已闭环） |
| 状态 | **已闭环**（不改动用例数，`tests` 仍 60 条） |
- **GitHub 留痕**：汇总 Issue **#80**（交王鹏博）https://github.com/wpb0589/spq-course-design-2026/issues/80 ；PR **#81**（`test/d5-sim-cross` → `main`）https://github.com/wpb0589/spq-course-design-2026/pull/81 ；BUG-023 **#86**；组织与分派 **#78**。

## 13. D6 / V2.0 测试与报告（2026-12-22 起）

- **同步基线**：`main` 已同步至 `d754b63`（含 PR #89/#90/#91/#92：O-02 与 BUG-023 整改、O-01/O-MS-02/O-MS-03 闭环、D5 收尾同步）。D6 分支 `docs/d6-v2-report` 仅改 `tests/`、`docs/03`、`docs/04`。
- **BUG-023（#86）独立复验（D6 首日，`main @ d754b63`）**：按 `req_cli --preset cantilever_tip` → `solve.py` → `post_export.py` 实跑：`extrema` 含 `V_max=50000.0, V_max_x=0.0, V_min=0.0, V_min_x=20.0`；`V` 序列 11 点恒 50000；`LC3_summary.txt`/`LC3_V.svg` 标 `V_min = 0 N @ x = 20.00 m（突变另一侧约定值，README DC-03）`；`LC3.csv` sha256 `741337b9…` 与修复前一致；原始输出见 `tests/evidence/d6_bug023_verify.txt`。O-01 复验：输出目录不存在时 stderr 中文提示并保留 `errno=2`、退出码 3；O-MS-02/O-MS-03 文档句已对齐（`docs/data_contract.md` 第 111 行、`model_solver/README.md` DC-06）。已在 Issue #86 回帖验证证据。
- **新增回归用例 TC-061**（`test_contract.py::TestTheory::test_v003_v_extrema_position_consistent`）：断言悬臂自由端集中力 `V_max_x=0.0`、`V_min_x=L=20.0`（不得取采样点 `x[argmin(V)]=0`）、analytic 与 `beam_fem` 均自洽、其余工况不输出可选位置字段。`tests` 60→**61** 条（接口与集成 12 / 边界值 16 / 异常 10 / 数值正确性 23），全量 `61/66/42 = 169`。
- **D6 骨架与命令清单**：`docs/03` v0.5 新增 §10（V2.0 测试汇总表模板）、`docs/04` v0.5 新增 §8（V1.0→V2.0 六项指标对比模板）；可复现命令与数据映射见 `tests/evidence/d6_reproduce.md`。
- **D6 新缺陷（D6 首日缺陷审计）**：**BUG-024**（#94，低，`ui_params`，马法镇）——极大整数/超长数字串/超长整数字面量/深层嵌套 JSON/全角数字触发未捕获异常（Traceback、退出码 1、`--report` 未写出、Web `/api/validate` 断连）。**已修复关闭**：PR #98（`3796219` 先补 6 项红灯回归 + `4fb141b` 修复）经组长 Approve 合入 `main @ c891b38`，`ui_params` 66→72；组长复验 72/72 并于 #94 回帖关闭；杨喆在 `v2.0 @ 8311882` 独立复验通过（`tests/evidence/d6_v2_verify.txt`）。累计缺陷 **24 条（高 0 / 中 6 / 低 18）、24/24 关闭（100%）**。
- **V2.0 取数与回填（`v2.0` annotated tag @ `8311882`，2026-12-22 17:44~17:46，`v2.0` 干净 worktree）**：
  - `python tests/report_export.py --label V2.0 --repeat 3 --all-suites` → 重生成 `tests/evidence/test_report.{md,json}`（生成时间 2026-12-22 17:45:32；标签 `V2.0`、环境行 `git v2.0 @ 8311882`、`dirty=false`、`args=["--label","V2.0","--repeat","3","--all-suites"]`）；V1.0 报告先另存 `tests/evidence/v1.0_report.{md,json}`。结果：`tests` **61/61**、`ui_params` **72/72**、`post_export` **42/42** = **175/175（100.0%）**，`retried=false`，同次耗时 15.23 / 22.79 / 1.15 s。
  - `python tests/batch_runner.py --repeat 3 --out out/batch_stats.json` → 4/4 通过（14 工况），`summary` 单批平均 **160.630 ms**（154.932~162.736 ms）；报告第 5 节另次 157.993 ms（152.982~160.088 ms）。
  - 理论算例：V-001~V-003 误差与 V1.0/D5 逐字段一致（analytic ≤6.40e-13、beam_fem ≤2.95e-11、`V_max` 4.55e-11、数组 1.90e-07、p=4.00）；`verify_driver_call.py` 12/12 PASS；`verify_convergence.py` 与 `verification_report.json` 一致。
  - 缺陷/观察项复验：BUG-003（非 ASCII id）→ rc=2 工况级 `E_INVALID_VALUE`、BUG-004（`meta=[1,2]`）→ rc=2 顶层 `E_INVALID_VALUE`，V2.0 不复现；BUG-023 位置标注一致、`LC3.csv` sha256 不变；BUG-024 五类极端输入均 rc=2、无 Traceback、不写 `req.json`；O-01 rc=3 中文 + `errno=2`；O-MS-02/O-MS-03 文档句对齐。原始输出 `tests/evidence/d6_v2_verify.txt`。
  - 报告回填：`docs/03` v0.6（§10 已回填 10.1~10.6）、`docs/04` v0.6（§8 六项指标已回填 8.1~8.4）；清单 `cross_test_checklist.md` **v12**。

## 14. D7 定稿与最终证据归档（2026-12-23）

- **同步与复核**：`main` 已同步至 `86f557a`（含 PR #100/#101/#102/#103/#104/#105，仅文档同步；代码基线仍为 `v2.0` @ `8311882`）。在 `main @ 86f557a` 重跑三套件：`tests` **61/61**、`ui_params` **72/72**、`post_export` **42/42** 均 OK（与 V2.0 报告一致）。
- **03/04 定稿（v0.7）**：`docs/03_软件测试报告.md` 与 `docs/04_软件质量改进报告.md` 升 v0.7 定稿——补学号 202400202023、D7 定稿基线、测试环境（Windows 11 10.0.26200 x64 / 32 逻辑核 / Python 3.13.14 仅标准库）、§3.1 用例清单（三套件 175 条 + 理论算例 3 + CT 20/27 的类型分布与覆盖重点）、交叉测试清单版本 v12；全部数字与 `tests/evidence/`、`model_solver/verification_report.json`、Issue 台账（23 个 BUG Issue 全部 closed/completed）逐项核对一致。
- **最终证据归档 `tests/evidence/d7_final/`**：V2.0 报告副本（`v2.0_test_report.{md,json}`，与 `test_report.*` sha256 一致）、V1.0 报告（`v1.0_report.json`）、批量统计副本（`v2.0_batch_stats.json`，与 `d6_v2_batch_stats.json` sha256 一致）、缺陷清单 `defect_ledger.md`、交叉测试汇总 `ct_summary.md`（含截图路径索引）、`ENV.txt`、`SHA256SUMS.txt`、可复现命令 `README.md`、答辩片段 `defense_notes.md`。
- **答辩片段**：`tests/evidence/d7_final/defense_notes.md`（测试设计 / V1.0→V2.0 六项指标对比 / 缺陷根因分析 / 可能提问速答）。
- **08 个人工作总结**：`202400202023_杨喆.pdf`（学号_姓名.pdf，仅提交组长打包，不入库）。
- **数字冻结**：`tests` 61、`ui_params` 72、`post_export` 42 = **175/175（100.0%）**；缺陷 **24/24 关闭（100.0%，高/中 6/6）**；V-001~V-003 误差与 p=4.00 不变；批量耗时 160.630 ms / 归档复跑 187.438 ms（均 4/4 通过）；主口径 CT-001~020 P 17/F 1/阻塞 2、补充表 27/27 P、抽查 4/4。

## 15. 多工况荷载组合与集中力绘图关键点回归（2026-12-23，`TestCombinationAndPlotPoints` 7 条）

- `tests/test_contract.py` 新增 `TestCombinationAndPlotPoints`（7 条，黑盒 CLI + 测试内独立闭式理论公式，不读取求解器输出当期望）：
  1. `test_offcenter_point_load_plot_points`：简支梁 `P=100000 N, x=7 m`（`n_points=11`，网格 0,2,…,20 不含 7）——`x/M/V/w/sigma` 仍 11 点等距；`extrema` 与 `oracle.simply_point_extrema` 一致（`M_max=455000 @7`、`w_max_x≈9.183346`）；`meta.plot_points` 含 `x=7` 左/右两条（`M=455000`，`V=65000/-35000`）与 `w_max` 点；`sigma_max_x=7`。
  2. `test_aligned_grid_point_load_has_no_plot_points`：全跨均布与 `x=10` 跨中集中力的关键点均在网格上，不输出 `plot_points` / `sigma_max_x`（兼容既有 fixtures）。
  3. `test_combination_analytic_linear_superposition`：`COMB1=LC1+LC2` 数组逐点等于闭式叠加；`extrema` `M_max=910000 @7`、`M_min=0`、`V_max=165000`、`V_min=-135000`、`w_max≈0.0925178 @9.65`（测试内黄金分割独立求极大）；`meta.solver=superposition-v1/combined/base_solver/terms`；`plot_points` 含 `x=7` 的 `V=95000/-5000` 与 `w_max` 点。
  4. `test_combination_factors_and_fem`：系数 `0.5/2.0` 正确（`M_max=1.1375e6`、`V_max=180000`、`V_min=-120000`）；`beam_fem` 组合与解析叠加一致（`M_max≈910000`、`V_max≈165000`、`V_min≈-135000`、`w_max≈0.0925`，`base_solver=beam-fem-eb2-v1`、`meta.error`、`plot_points`）。
  5. `test_combination_cantilever_superposition`：悬臂梁 `q=5000 + 端部 P=50000`（analytic/FEM）`M_min=-2e6@0`、`V_max=150000`、`V_min=0@20`（端部右侧约定）、`w_max=0.607638889@20`。
  6. `test_combination_validation_errors`：引用不存在工况/重复 id（工况名或组合名）/空 terms/非数值 factor/`combinations` 非数组 → 退出码 2、`ok=false`、`E_INVALID_VALUE` 或 `E_MISSING_FIELD`、`results=[]`。
  7. `test_combination_base_case_failure`：`LC2` 越界失败 → `LC1 ok`、`LC2 E_INVALID_LOAD_X`、`COMB1 ok=false / E_COMBINATION_BASE_FAILED`、退出码 2。
- 当前全量（`main` + 本轮改动）：`tests` **68/68**、`ui_params` **78/78**、`post_export` **45/45** = **191/191**（原 175 条不变、全部通过；V1.0/V2.0/D7 历史归档中的 175 为当时口径）。
