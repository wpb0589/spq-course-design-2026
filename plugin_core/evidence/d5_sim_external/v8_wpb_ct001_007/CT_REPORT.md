# D5 模拟外组测试报告 —— 杨喆 CT 表 v8 王鹏博段（CT-001~CT-007）

- 测试人：王鹏博（组长，模拟外组身份；**组内模拟外组测试，非真实第三方**）
- 被测版本：`v1.0` annotated tag @ `3eaffff`（全新浅克隆 `git clone --branch v1.0 --depth 1`，`mkdir out`）
- 执行时间：2026-12-22 15:00:21；Python 3.13.14
- 依据：`tests/cross_test_checklist.md` v8 第 5 节 CT-001~CT-007（杨喆发布）、根 `README.md`、`model_solver/README.md`、`solve.py --help` 与输出；只调用 `solve.py` 与产物，未调用本人负责的 `plugin_core`
- 结果：**7/7 通过**（CT-001~CT-007 全部 P），新缺陷 0
- 复跑：`python plugin_core/evidence/d5_sim_external/v8_wpb_ct001_007/run_ct001_007.py <v1.0 克隆目录>`

| CT | 命令 | 期望 | 实测 | 结论 | 日志 |
|---|---|---|---|---|---|
| CT-001 | `python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/ct001.json` | 退出码 0；ok=true，M_max=500000.0，w_max=0.054253472222 | rc=0 ok=True M_max=500000.0 w_max=0.054253472222 | PASS | logs/CT-001.txt |
| CT-002 | `python model_solver/solve.py --in fixtures/req_simple_midpoint.json --out out/ct002.json` | 退出码 0；ok=true，M_max=500000.0，w_max=0.043402777778 | rc=0 ok=True M_max=500000.0 w_max=0.043402777778 | PASS | logs/CT-002.txt |
| CT-003 | 构造悬臂 `type=cantilever,P=50000,x=20` → `solve.py --in out/ct003_cantilever.json --out out/ct003.json` | 退出码 0；ok=true，M_min=-1000000.0，w_max=0.347222222222 | rc=0 ok=True M_min=-1000000.0 w_max=0.347222222222 | PASS | logs/CT-003.txt |
| CT-004 | `L/b/h/E` 分别置 0 → `solve.py` | L/b/h/E=0 四组均退出码 2、顶层 E_INVALID_VALUE | L=0:rc=2,E_INVALID_VALUE; b=0:rc=2,E_INVALID_VALUE; h=0:rc=2,E_INVALID_VALUE; E=0:rc=2,E_INVALID_VALUE | PASS | logs/CT-004.txt |
| CT-005 | `nu=-0.1/0.5/0.9` 及省略 `nu` → `solve.py` | nu=-0.1/0.5/0.9 均退出码 2、E_INVALID_VALUE；nu 省略退出码 0、ok=true | nu=-0.1:rc=2,E_INVALID_VALUE; nu=0.5:rc=2,E_INVALID_VALUE; nu=0.9:rc=2,E_INVALID_VALUE; nu省略:rc=0,ok=True | PASS | logs/CT-005.txt |
| CT-006 | `q=0`、`P=0`、`x=-1`、`x=25` → `solve.py` | q=0、P=0 退出码 2 工况级 E_INVALID_VALUE；x=-1、x=25 退出码 2 工况级 E_INVALID_LOAD_X | q=0:rc=2,case_code=E_INVALID_VALUE; P=0:rc=2,case_code=E_INVALID_VALUE; x=-1:rc=2,case_code=E_INVALID_LOAD_X; x=25:rc=2,case_code=E_INVALID_LOAD_X | PASS | logs/CT-006.txt |
| CT-007 | `solver.n_points=4/10002` → `solve.py` | n_points=4、10002 均退出码 2、E_INVALID_VALUE | n_points=4:rc=2,E_INVALID_VALUE; n_points=10002:rc=2,E_INVALID_VALUE | PASS | logs/CT-007.txt |

说明：本段为杨喆清单 v8 按“不测本人模块”分工的 CT-001~CT-007（被测 `model_solver`）。v8 证据目录 `tests/evidence/cross_test_2026-12-22_sim/` 中 CT-001~CT-007 由杨喆在同一环境脚本化生成；本目录为组长本人在全新 `v1.0` 克隆上独立复跑的真实留痕（命令、退出码、关键输出与时间戳见 `logs/`），用于补齐执行人归属。