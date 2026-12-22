# 自动化测试执行与质量指标报告

- 生成时间：2026-12-22 14:40:32　版本标签：main@448e079（手工指定 --label）
- 环境：Python 3.13.14，Windows 11，git main @ 448e079
- 执行命令：`python tests/report_export.py --repeat 3 --all-suites --label main@448e079 --out plugin_core/evidence/d5_regression/d5_regression_report.json --md plugin_core/evidence/d5_regression/d5_regression_report.md`（数据来自实际运行，非手工填写）

## 1. 测试执行汇总

| 指标 | 数值 |
|---|---|
| 用例总数 | 60 |
| 通过 | 60 |
| 失败 | 0 |
| 错误 | 0 |
| 跳过 | 0 |
| 预期失败 | 0 |
| 通过率 | 100.0% |
| 用例总耗时 | 17.02 s |

> 通过率口径：通过 / 用例总数（`passed / total`，跳过与预期失败不计为通过；见 `tests.passed_rate_basis`）。

全量回归（`tests/` 套件 + 模块套件，同机同次执行）：

| 套件 | 用例数 | 结果 | 耗时 s |
|---|---:|---|---:|
| tests（本报告第 1 节） | 60 | OK | 17.02 |
| ui_params | 66 | OK | 24.71 |
| post_export | 38 | OK | 1.23 |
| 合计 | 164 | — | — |

> 口径说明：第 1 节只统计 `tests/` 套件（60 条）；上表为同次 `--all-suites` 实跑的另两套模块套件，全量合计 164 条。

## 2. 分类覆盖（对照任务书硬指标）

| 测试类型 | 任务书要求 | 本套件用例数 | 达标 |
|---|---:|---:|---|
| 接口与集成 | ≥2 | 12 | 是 |
| 边界值 | ≥2 | 16 | 是 |
| 异常 | ≥3 | 10 | 是 |
| 数值正确性 | ≥3 | 22 | 是 |
| 合计 | ≥15 | 60 | 是 |

## 3. V-001 ~ V-003 理论解误差（对照独立 oracle）

| 算例 | 方法 | 状态 | M_max 误差 | w_max 相对误差 | V_max 相对误差 | sigma_max 相对误差 |
|---|---|---|---:|---:|---:|---:|
| V-001 简支梁全跨均布 q | analytic | OK | 0.00e+00 | 4.10e-12 | 0.00e+00 | 0.00e+00 |
| V-001 简支梁全跨均布 q | beam_fem | OK | 3.40e-12 | 4.10e-12 | 4.18e-12 | 3.40e-12 |
| V-002 简支梁跨中集中力 P | analytic | OK | 0.00e+00 | 5.12e-12 | 0.00e+00 | 0.00e+00 |
| V-002 简支梁跨中集中力 P | beam_fem | OK | 2.61e-12 | 5.12e-12 | 6.53e-12 | 2.61e-12 |
| V-003 悬臂梁自由端集中力 P | analytic | OK | 0.0e+00（绝对） | 6.40e-13 | 0.00e+00 | 0.00e+00 |
| V-003 悬臂梁自由端集中力 P | beam_fem | OK | 4.9e-07（绝对） | 2.24e-11 | 4.55e-11 | 2.95e-11 |

> 理论基准：V-001 `M=qL²/8, w=5qL⁴/(384EI)`；V-002 `M=PL/4, w=PL³/(48EI)`；V-003 `M=-PL, w=PL³/(3EI)`；`σ=M/W`，`I=bh³/12`，`W=bh²/6`。

## 4. beam_fem 误差字段与单元加密收敛（摘自 res.json 的 meta）

| 算例 | meta.error.rel_err_w_max | meta.error.rel_err_M | meta.error.abs_err_w_max_x |
|---|---:|---:|---:|
| V-001 | 3.35e-12 | 3.94e-12 | 3.18e-12 |
| V-002 | 3.28e-12 | 3.12e-12 | 2.55e-12 |
| V-003 | 2.35e-11 | 2.95e-11 | 0.00e+00 |

V-001 单元加密收敛（挠度相对误差，探针网格 401 点）：

| 单元数 | h_max | rel_err_w | 相邻加密误差阶 p |
|---:|---:|---:|---:|
| 2 | 10 | 1.250e-02 | - |
| 4 | 5 | 7.813e-04 | 4.00 |
| 8 | 2.5 | 4.883e-05 | 4.00 |
| 16 | 1.25 | 3.042e-06 | 4.00 |
| 32 | 0.625 | 1.901e-07 | 4.00 |
| 64 | 0.3125 | 1.188e-08 | 4.00 |

## 5. 批量工况耗时统计

| 批次 | 工况数 | n_points | 平均耗时 ms | 退出码 | 结果 |
|---|---:|---:|---:|---:|---|
| builtin/n_points=11 | 4 | 11 | 186.563 | 0 | OK |
| builtin/n_points=101 | 4 | 101 | 196.297 | 0 | OK |
| builtin/n_points=501 | 4 | 501 | 196.228 | 0 | OK |
| builtin/cantilever | 2 | 101 | 182.494 | 0 | OK |

批次通过 4/4（100.0%），单批平均 190.395 ms，范围 182.494~196.297 ms（每批重复 3 次取平均）。

## 6. 逐用例执行明细

| 用例类 | 用例方法 | 结果 | 耗时 ms | 说明 |
|---|---|---|---:|---|
| TestBeamFem | test_fem_arrays_shape_and_sigma | 通过 | 221.5 | FEM：x/M/V/w/sigma 数组长度等于 n_points、x 等距含端点、sigma = M/W。 |
| TestBeamFem | test_fem_cantilever_uniform_matches_oracle | 通过 | 206.9 | FEM：悬臂全跨均布极值应与 oracle 一致。 |
| TestBeamFem | test_fem_consistent_with_analytic | 通过 | 389.8 | FEM 与 analytic 在同一采样网格上的数组应一致（相对误差 ≤ 1e-4）。 |
| TestBeamFem | test_fem_convergence_fields_and_order | 通过 | 197.7 | FEM：meta.convergence 含 2/4/8/16/32/64 单元，V-001 挠度误差随加密单调下降且阶数≈4。 |
| TestBeamFem | test_fem_error_handling_matches_analytic | 通过 | 380.0 | FEM 下输入校验语义不变：continuous → E_UNSUPPORTED_TYPE；越界 x → E_INVALID_LOAD_X；退出码 2。 |
| TestBeamFem | test_fem_error_meta | 通过 | 195.7 | FEM：meta.error 字段齐全且相对解析参考解的误差在合理量级。 |
| TestBeamFem | test_fem_load_near_node_fallback | 通过 | 196.5 | FEM：集中力距节点极近（10.01 m，<5% 单元长）走一致等效节点力分支，仍应满足精度。 |
| TestBeamFem | test_fem_n_points_boundaries | 通过 | 466.8 | FEM：n_points=5 与 10001 两个边界都应成功且数组长度一致。 |
| TestBeamFem | test_fem_offcenter_point_matches_oracle | 通过 | 221.6 | FEM：偏心集中力（a=4 m，节点不在默认网格上需插点）极值应与 oracle 一致。 |
| TestBeamFem | test_fem_v001_uniform_matches_oracle | 通过 | 194.3 | FEM：简支全跨均布（V-001）极值应与 oracle 一致。 |
| TestBeamFem | test_fem_v002_midpoint_matches_oracle | 通过 | 202.4 | FEM：简支跨中集中力（V-002）极值应与 oracle 一致。 |
| TestBeamFem | test_fem_v003_cantilever_tip_matches_oracle | 通过 | 196.8 | FEM：悬臂自由端集中力（V-003）极值应与 oracle 一致。 |
| TestBoundaryValues | test_bridge_dimensions_non_positive | 通过 | 1540.0 | L / b / h / E ≤ 0 均为全局 E_INVALID_VALUE，退出码 2。 |
| TestBoundaryValues | test_cases_empty | 通过 | 190.1 | cases 为空数组：全局 E_MISSING_FIELD，退出码 2。 |
| TestBoundaryValues | test_cases_key_missing | 通过 | 189.1 | 缺少 cases 键：E_MISSING_FIELD，退出码 2。 |
| TestBoundaryValues | test_duplicate_case_id | 通过 | 389.2 | 工况 id 重复：第二个工况 E_INVALID_VALUE，退出码 2，第一个仍成功。 |
| TestBoundaryValues | test_invalid_case_id_format | 通过 | 585.8 | 工况 id 非法（超长/含空格）应报 E_INVALID_VALUE。 |
| TestBoundaryValues | test_missing_load_fields | 通过 | 583.4 | 缺荷载字段：uniform 缺 q、point 缺 P 为 E_INVALID_VALUE；point 缺 x 为 E_INVALID_LOAD_X。 |
| TestBoundaryValues | test_n_points_out_of_range | 通过 | 591.3 | n_points 越界（4 / 10002）：全局 E_INVALID_VALUE，退出码 2。 |
| TestBoundaryValues | test_non_numeric_or_bool_bridge_values | 通过 | 826.7 | 非数值 / 布尔值冒充数值（true）应被拒绝：E_INVALID_VALUE。 |
| TestBoundaryValues | test_nu_may_be_omitted | 通过 | 193.0 | nu 为可选字段：省略后仍应正常计算。 |
| TestBoundaryValues | test_nu_out_of_range | 通过 | 582.5 | nu 必须满足 0 <= nu < 0.5。 |
| TestBoundaryValues | test_point_at_supports_is_valid | 通过 | 412.1 | x = 0 与 x = L 是闭区间端点，应合法：荷载直接传入支座，梁内零内力。 |
| TestBoundaryValues | test_point_load_P_non_positive | 通过 | 389.6 | 集中力 P ≤ 0：工况级 E_INVALID_VALUE，退出码 2。 |
| TestBoundaryValues | test_point_x_above_L | 通过 | 570.1 | 集中力位置 x > L：E_INVALID_LOAD_X，退出码 2（含刚好超出 1e-6 的边界）。 |
| TestBoundaryValues | test_point_x_negative | 通过 | 211.1 | 集中力位置 x < 0：E_INVALID_LOAD_X，退出码 2。 |
| TestBoundaryValues | test_uniform_load_q_non_positive | 通过 | 425.3 | 均布荷载 q ≤ 0：工况级 E_INVALID_VALUE，退出码 2。 |
| TestBoundaryValues | test_unknown_kind_and_method | 通过 | 383.4 | 未知工况类型 / 未知求解方法：E_INVALID_VALUE，退出码 2。 |
| TestCli | test_success_exit_code_zero | 通过 | 187.4 | 全部工况成功时顶层 ok=true、退出码 0。 |
| TestCli | test_unwritable_output_returns_3 | 通过 | 184.4 | 无法写出结果文件（输出目录不存在）：退出码 3，进程不崩溃。 |
| TestCli | test_vtk_output | 通过 | 192.2 | --vtk 输出可选的线网格 VTK，含 w 标量场。 |
| TestExceptions | test_bad_json | 通过 | 200.4 | JSON 语法错误：按契约应 E_INVALID_JSON / 顶层 ok=false / 退出码 2。 |
| TestExceptions | test_continuous_not_supported_yet | 通过 | 189.9 | 连续梁（continuous）为 v1.1 预留：返回 E_UNSUPPORTED_TYPE，退出码 2。 |
| TestExceptions | test_input_file_missing | 通过 | 190.1 | 请求文件不存在：不崩溃、写顶层错误、退出码 2。 |
| TestExceptions | test_missing_bridge | 通过 | 189.2 | 缺少 bridge：E_MISSING_FIELD，退出码 2。 |
| TestExceptions | test_missing_required_bridge_field | 通过 | 757.8 | bridge 缺少必填字段（L/b/h/E 逐一）：E_MISSING_FIELD。 |
| TestExceptions | test_missing_schema_version | 通过 | 187.3 | 缺少 schema_version：E_INVALID_VALUE，退出码 2。 |
| TestExceptions | test_partial_failure_keeps_good_case | 通过 | 186.4 | 两个工况中第二个越界失败：第一个仍成功，整体 ok=false，退出码 2。 |
| TestExceptions | test_partial_failure_multiple_cases_continue | 通过 | 190.6 | 三个工况中两端成功、中间失败：仍全部处理且退出码 2。 |
| TestExceptions | test_top_level_not_object | 通过 | 189.7 | 顶层是 JSON 数组而非对象：E_INVALID_JSON，退出码 2。 |
| TestExceptions | test_wrong_schema_version | 通过 | 191.1 | schema_version 非 1.0：E_INVALID_VALUE，退出码 2。 |
| TestFixtures | test_fixture_pair_matches_solver | 通过 | 432.1 | fixtures 成对样例与 solve.py 实跑结果一致（忽略 meta.elapsed_ms）。 |
| TestFixtures | test_result_arrays_shape | 通过 | 0.3 | 样例结果数组长度/端点/极值字段集合符合契约。 |
| TestReportExport | test_default_label_prefers_exact_tag | 通过 | 0.0 | 有精确 tag 用 tag；无 tag 回退 分支@提交；dirty 追加 -dirty。 |
| TestReportExport | test_passed_rate_excludes_skipped_and_expected_failure | 通过 | 0.1 | T4-03：通过率 = passed / total，跳过与预期失败不计为通过；OK 判定只看失败/错误/意外通过。 |
| TestReportExport | test_render_md_command_line_and_label_source | 通过 | 0.1 | T4-04：报告记录实际参数 args 与 label_source，Markdown 渲染实际命令行与标签来源。 |
| TestReportExport | test_render_md_env_line_uses_tag_when_exact_match | 通过 | 0.1 | 精确 tag 匹配时环境行写 `git <tag> @ <commit>`，不再显示特性分支名；无 tag 时保持分支@提交。 |
| TestReportExport | test_render_md_other_suites_counts_and_footnote | 通过 | 0.0 | 未传 --all-suites 时给出 tests 套件口径脚注；传入时列出另两套件实跑计数与全量合计。 |
| TestReportExport | test_render_md_other_suites_failure_output_and_retry_note | 通过 | 0.0 | R-033：全量回归表标注重试结果，失败子套件输出尾部在 Markdown 中可见。 |
| TestReportExport | test_run_other_suites_retry_and_output_tail | 通过 | 0.4 | R-033：子套件失败时自动重跑 1 次并记录 retried/first_returncode，仍失败保留输出尾部；成功路径不重试。 |
| TestTheory | test_n_points_boundaries | 通过 | 436.2 | n_points 合法上下界 5 与 10001 均应被接受，数组长度一致。 |
| TestTheory | test_offcenter_point_load | 通过 | 213.2 | 非跨中集中力：a=4 m，核对特征弯矩与反力。 |
| TestTheory | test_offcenter_right_half_via_oracle | 通过 | 202.6 | 集中力位于右半跨（a > L/2）时，oracle 与求解器一致。 |
| TestTheory | test_sigma_equals_M_over_W_elementwise | 通过 | 191.8 | 逐点校验 sigma = M / W，验证截面应力换算的一致性。 |
| TestTheory | test_v001_simple_uniform | 通过 | 188.1 | V-001 简支梁全跨均布：M=qL²/8、w=5qL⁴/(384EI)、V=±qL/2、σ=M/W。 |
| TestTheory | test_v001_via_independent_oracle | 通过 | 189.1 | 用独立 oracle 交叉校验简支均布（几何不同于基线）。 |
| TestTheory | test_v002_simple_midpoint | 通过 | 217.4 | V-002 简支梁跨中集中力：M=PL/4、w=PL³/(48EI)，极值位置在跨中。 |
| TestTheory | test_v002_via_independent_oracle | 通过 | 192.2 | 独立 oracle 校验简支跨中集中力。 |
| TestTheory | test_v003_and_cantilever_uniform_via_oracle | 通过 | 390.6 | V-003 与悬臂均布两种工况都用独立 oracle 校验。 |
| TestTheory | test_v003_cantilever_tip | 通过 | 196.2 | V-003 悬臂梁自由端集中力：M_fixed=-PL、w_free=PL³/(3EI)、σ=abs(M)/W。 |

## 7. 结论与遗留风险

- 自动化用例 60 条，通过率 100.0%，覆盖接口/集成、边界值、异常、数值正确性（含 analytic 与 beam_fem）。
- BUG-001（坏 JSON 返回退出码 3 且不写 res.json）已由黄训涛在 feat/beam-solver 修复，回归用例 tests.test_contract.TestExceptions.test_bad_json 已由预期失败转为通过。
- 遗留：continuous（连续梁）为 v1.1 预留，当前按契约返回 E_UNSUPPORTED_TYPE；功能测试（界面/后处理）由对应模块用例与组间交叉测试承担。

