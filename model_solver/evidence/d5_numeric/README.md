# D5 数值正确性验证证据（model_solver）

> 执行人：黄训涛　基线：`main` @ `448e079`　执行日期：2026-12-22
> 关联：Issue #78（D5 集中测试）、PR #82（`model_solver/verify_d5_numeric.py`）

## 1. 复跑

仓库根目录，仅标准库（约 1 分钟；中文输出建议 `set PYTHONUTF8=1`）：

```bat
python model_solver/verify_d5_numeric.py --out out/d5_numeric_report.json
```

脚本会重新生成 `out/d5_numeric_report.json` 并打印 5 个分节结果；本目录 `d5_numeric_report.json` 是本机实跑归档（116/116 PASS）。

## 2. 结果摘要

| 分节 | 通过/总数 | 关键实测 |
|---|---:|---|
| 报告可复现（`verify_convergence.py` 重跑 vs 仓库 `verification_report.json`） | 1/1 | JSON 与字节均一致（D5 当次 16868 字节；BUG-023 后报告为 16919 字节，2026-12-23 在最终 `main @ 86f557a` 复跑仍 116/116、逐字节一致） |
| 标准算例 V-001~V-003（`n_points=101`，analytic/beam_fem） | 13/13 | 解析极值最大 5.12e-12；FEM 极值最大 4.55e-11；零值绝对最大 4.91e-7 N·m；数组最大 1.90e-7；V-001 收敛阶 p = 4.000~4.005 |
| `n_points` 扫描（5~10001 × 3 算例） | 63/63 | 极值误差不随点数变化；数组最大 1.91e-7 |
| 集中力位置边界（简支 16 + 悬臂 17；P=100 kN、n_points=101） | 33/33 | 容差 δ=2e-11 m 内严格零内力；容差外第一点 x=2.1e-11 m 归一差 1.46e-16（简支）；`meta.error` 最大 4.624e-3（悬臂 x=2.1e-11 的 w，极小响应归一放大，非缺陷） |
| 非法边界（`n_points=4/10002`；`x=-1e-12/L+1e-12` × 两种桥型） | 6/6 | 顶层 `E_INVALID_VALUE` / 工况级 `E_INVALID_LOAD_X`，rc=2 |
| **合计** | **116/116** | 退出码 0 |

## 3. 本目录文件

| 文件 | 说明 |
|---|---|
| `d5_numeric_report.json` | `verify_d5_numeric.py` 的完整逐项报告（期望/实测/判定） |
| `figures/fig1_v001_convergence.{svg,png}` | 图 1：V-001 网格加密收敛（双对数；数据源 `model_solver/verification_report.json`） |
| `figures/fig2_position_boundary.{svg,png}` | 图 2：集中力位置边界 FEM-解析归一差（数据源 `d5_numeric_report.json`） |

图表由 `output/d5_charts/make_charts.py`（随 03 章节草稿交付）生成；该脚本只读取上述两份 JSON。

> D7 定稿（2026-12-23，`main @ 86f557a`）：`python model_solver/verify_d5_numeric.py` 复跑 **116/116 PASS**；`model_solver/verification_report.json` 16919 B、sha256 `2a74acf5…`，重跑逐字节一致。本目录 `d5_numeric_report.json` 为 D5 当次归档（对应 16868 字节报告），数据结论不变。
