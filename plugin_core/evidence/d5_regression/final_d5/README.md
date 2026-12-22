# D5 最终基线复核证据（`main @ de86116`，D5 收尾）

- 用途：D5 收尾闭环——PR #90（BUG-023 主责整改 + O-01/O-MS-02/03）、PR #91（BUG-023 协同整改 + 05 v0.3）、PR #89（O-02 + 清单 v10）合入后，组长在 `origin/main` 独立干净工作树（`out/d5/final_d5`）复跑全量回归、求解器验证、D5 证据脚本与构建机 `-uismoke`/`-nogui`。
- 说明：`main @ de86116` 相对 D5 主线基线 `448e079` 的代码改动仅为 BUG-023 整改（`model_solver/solve.py`、`model_solver/beam_fem.py`、`post_export/results.py`、`post_export/post_export.py`、`post_export/svg_plot.py`）与 O-01（`solve.py` 中文异常）；`fixtures/` 与其余工况输出未变。

| 文件 | 内容 |
|---|---|
| `suites.log` | `tests` **60/60**、`ui_params` **66/66**、`post_export` **42/42** = **168/168** OK；`model_solver.test_bug023_cantilever_tip` **3/3**；`verify_regression.py` **5/5**；`verify_driver_call.py` **12/12**；`verify_d5_numeric.py` **116/116 PASS**；`run_d6_bug023.py` **9/9**；`run_d5_regression.py` **93/93**；表单回归 **59/59** |
| `ui_smoke_report.json`、`uis/gui_*.png` | 构建机 `AppBeamBridge.exe -uismoke out/uis`：退出码 0、`ok=true`、4/4（`simply_uniform`、`cantilever_tip`、`post_fail`、`invalid_input`；`post_rc=0,0,3,-1`） |
| `nogui_res.json`、`nogui_stdout.txt` | 构建机 `-nogui -in fixtures/req_simple_uniform.json`：退出码 0，与 `fixtures/res_simple_uniform.json` 逐字段一致（忽略 `meta.elapsed_ms`） |

补充（本机输出未归档、已在 Issue #86 / PR #90/#91 回帖留痕）：
- `cantilever_tip` 摘要：`V_max = 5.000e+04 N     @ x = 0.00 m`；`V_min = 0 N     @ x = 20.00 m（突变另一侧约定值，README DC-03）`；
- `LC3_V.svg` 标注同摘要、纵轴 `0 ~ 5.00e+04`；`LC3.csv` sha256 `741337b969937b3bab4f8b6ffd9a2c8b9da1445accdd7d5f5326719931eb38d9`；
- `post_export/evidence/d5_regression/run_d5_regression.py` 输出的 `[FINDING] OBS-01` 为 D5 发现阶段的记录项（BUG-023，已整改关闭），脚本仍 93/93 通过。
