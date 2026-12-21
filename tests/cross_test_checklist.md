# 组间交叉测试清单模板（杨喆 / 测试与质量度量）

用途：D5 与其他小组（或组内结对）交叉执行测试用例时填写，一物一号（BUG-xxx / R-xxx），
执行记录作为 03 软件测试报告与 04 软件质量改进报告的数据来源。Copy 本模板后按批次填写。

## 1. 基本信息

| 项目 | 内容 |
|---|---|
| 交叉方（小组 / 姓名） | 【待填】 |
| 本方执行人 | 杨喆 |
| 测试日期 | 【待填】 |
| 被测版本 | V1.0（tag v1.0） / V2.0（tag v2.0）— 圈选 |
| 环境 | Python 3.9+；Windows / Linux；无界面 CLI |
| 调用命令 | `python model_solver/solve.py --in <req.json> --out <res.json>` |
| 契约版本 | docs/data_contract.md v1.0 |

## 2. 交叉执行用例表

编号规则：CT-xxx（Cross-Test）。期望值一律取自独立 oracle（tests/oracle.py）或契约，
不得用求解器自身输出当期望。

| 用例编号 | 对应本组用例 | 类型 | 输入要点 | 期望（oracle/契约） | 实测 | 结论(P/F/阻塞) | 缺陷编号 | 备注 |
|---|---|---|---|---|---|---|---|---|
| CT-001 | V-001 | 数值正确性 | 简支 L=20,b=.3,h=.8,E=30GPa,q=10kN/m | w_mid=5qL⁴/384EI；M_mid=qL²/8 | 【待填】 | 【待填】 | — | |
| CT-002 | V-002 | 数值正确性 | 简支跨中集中力 P=100kN | w_mid=PL³/48EI；M_mid=PL/4 | 【待填】 | 【待填】 | — | |
| CT-003 | V-003 | 数值正确性 | 悬臂自由端 P=50kN | w_free=PL³/3EI；M_fixed=-PL | 【待填】 | 【待填】 | — | |
| CT-004 | B-几何 | 边界值 | L/b/h/E ≤ 0 | 退出码 2，E_INVALID_VALUE | 【待填】 | 【待填】 | — | |
| CT-005 | B-nu | 边界值 | nu=-0.1 / 0.5 / 0.9 | 退出码 2，E_INVALID_VALUE | 【待填】 | 【待填】 | — | |
| CT-006 | B-荷载 | 边界值 | q≤0 / P≤0 / x<0 / x>L | 工况级 error，退出码 2 | 【待填】 | 【待填】 | — | |
| CT-007 | B-采样 | 边界值 | n_points=4 / 10002 | 退出码 2，E_INVALID_VALUE | 【待填】 | 【待填】 | — | |
| CT-008 | B-id | 边界值 | cases 空 / id 重复 / id 非法 | 契约错误码与退出码 | 【待填】 | 【待填】 | — | |
| CT-009 | TC-022 | 异常 | JSON 语法错误 | 退出码 2，E_INVALID_JSON，res.json | 【待填】 | 【待填】 | BUG-001 | 已修复并回归通过（PR #5） |
| CT-010 | TC-025~TC-027 | 异常 | 缺 bridge / 必填字段 / schema 错 | E_MISSING_FIELD / E_INVALID_VALUE | 【待填】 | 【待填】 | — | |
| CT-011 | TC-023 | 异常 | bridge.type=continuous | 退出码 2，E_UNSUPPORTED_TYPE | 【待填】 | 【待填】 | — | |
| CT-012 | TC-028/TC-029 | 异常 | 多工况中 1 条失败 | 其余继续，退出码 2 | 【待填】 | 【待填】 | — | |
| CT-013 | TC-001/TC-002 | 接口/集成 | req→solve→res 链路贯通 | 字段/数组长度符合契约 | 【待填】 | 【待填】 | — | |
| CT-014 | TC-005 | 接口/集成 | --vtk 输出 | UNSTRUCTURED_GRID / SCALARS w | 【待填】 | 【待填】 | — | |
| CT-015 | TC-032/TC-049 | 性能/边界 | n_points 5~10001 批量 | 见 batch_runner 统计 | 【待填】 | 【待填】 | — | |
| CT-016 | TC-051~TC-053 | 数值正确性 | beam_fem 下 V-001~V-003 | 极值对 oracle 相对误差 ≤1e-6 | 【待填】 | 【待填】 | — | 见 `TestBeamFem` |
| CT-017 | TC-045/TC-047 | 数值正确性 | beam_fem 的 meta.error / convergence | 误差字段齐全，收敛阶 p≈4 | 【待填】 | 【待填】 | — | 探针 401 点 |
| CT-018 | TC-044/TC-046 | 接口/集成 | beam_fem 与 analytic 一致性、异常语义 | 数组一致 ≤1e-4；错误码与退出码不变 | 【待填】 | 【待填】 | — | |
| CT-019 | TC-004 | 接口/集成 | 输出目录不可写 | 退出码 3，stderr 有可读原因 | 【待填】 | 【待填】 | — | |

## 3. 缺陷登记表（缺陷编号与报告一致）

| 缺陷编号 | 来源用例 | 现象 | 严重程度(高/中/低) | 责任人 | 计划修复 | 状态(新建/修复中/已回归/关闭) | 回归用例 |
|---|---|---|---|---|---|---|---|
| BUG-001 | CT-009 / tests.test_bad_json | 坏 JSON 时 solve.py 返回退出码 3 且不写 res.json，契约要求退出码 2 + E_INVALID_JSON + res.json | 中 | 黄训涛（model_solver） | 已随 PR #5 合入 main（`_write_input_error`） | 已回归 / 关闭 | tests.test_bad_json（已移除 expectedFailure，正常通过） |

## 4. 交叉测试结论

| 指标 | 数值 |
|---|---|
| 交叉执行用例数 | 【待填】 |
| 通过 / 失败 / 阻塞 | 【待填】 |
| 交叉通过率 | 【待填】 |
| 新发现缺陷数 | 【待填】 |
| 是否达到任务书「至少 1 次组间交叉测试」 | 是（勾选） |

结论与遗留风险：【待填】
