# D5 模拟外组测试报告：`model_solver` CLI（CT-006~CT-010）

> **性质：组内模拟外组测试（非真实第三方）**——本人王嘉程（负责 `post_export` / 05 操作说明）以“模拟外组”身份测试非本人负责的 `model_solver` CLI；不读 `model_solver/` 源码、不询问作者，只用公开文档与 CLI 提示判定期望。

| 项 | 内容 |
|---|---|
| 测试人 / 角色 | 王嘉程（模拟外组；第 08 组组内互测） |
| 被测对象 | `model_solver/solve.py`（CLI：`--in --out [--vtk]`）、`verify_convergence.py`、`model_solver/README.md` 约定的 `beam_fem` / `meta.error` / 收敛输出 |
| CT 编号段 | **CT-006 ~ CT-010**（D5 模拟外组 CT 表，见 `docs/d5_test_record.md` §4 与 Issue #78；与 `tests/cross_test_checklist.md` 的 CT-001~027 分表互不混用） |
| 被测基线 | 被测代码 `main @ 448e079`（`model_solver/` 在 `448e079..0f13f68` 无改动）；本分支 `test/d5-model-solver-sim-ct` 已合并 `main @ 0f13f68`，仅叠加 PR #84 的 `model_solver/evidence/` 证据目录、PR #85 文档/回归证据与本次证据，**无被测代码改动**；对照 `v1.0` @ `3eaffff` |
| 环境 | Windows 11，Python 3.13.14（仅标准库），仓库根目录执行，`out/` 已建 |
| 判定依据 | `model_solver/README.md`、`docs/data_contract.md` v1.0、`docs/05_操作说明.md`、`python model_solver/solve.py --help`、CLI 中文提示与退出码；已知差异对照 `ui_params/STRICT_CHECK_DIFF.md`（D4 文档化差异，避免把已知分类差异当新缺陷） |
| 证据目录 | `post_export/evidence/d5_sim_external_model_solver/`：`run_ct.py`（复跑脚本）、`ct_results.json`（97 项逐条：expect/actual/cmd/transcript）、`inputs/`（85 份构造请求）、`outputs/`（88 份关键输出）、`transcripts/`（95 份文件：88 次脚本调用 + 6 份手工探测/对照 + 运行日志） |
| 结论 | **CT-006~CT-010 共 5 条全部 P（5/5）**；检查项 **97/97 通过（100%）**；本段检查**新发现缺陷 0 条**；观察项 3 条（O-MS-01~03，非阻塞，见 §8）。另：此前 post_export 回归中记为 OBS-01 的现象（悬臂端部集中力 `V_min` 与 V 序列/摘要位置不一致）经组长确认登记为 **BUG-023（#86，低，阶段 D5）**（来源马法镇 CT-002，非本段 CT-006~010 新发现），主责黄训涛、王嘉程协同，期限 2026-12-23；§8 已对齐为 BUG-023 口径 |

复跑：`python post_export/evidence/d5_sim_external_model_solver/run_ct.py`（会重建 `inputs/`、`outputs/`、`transcripts/`、`ct_results.json`，工作目录 `out/d5_sim_ms/`）。

## 1. 结果汇总

| CT | 覆盖主题（按 README/契约要点） | 检查项 | 通过 | 结论 | 关键实测 |
|---|---|---:|---:|---|---|
| **CT-006** | `solve.py` 基本契约：fixtures 一致、res 结构、`--vtk`、`--help`/缺参 | 7 | 7 | **P** | 两 fixtures 退出码 0 且与 `fixtures/res_*.json` 逐字段一致（忽略 `elapsed_ms`）；`meta.solver=analytic-stub-v0`、`n_points=11`；`--vtk` 生成 ASCII legacy VTK（32 行，`POINTS 11 float`）；含空格/中文目录正常；`--help` 0；缺参数 2 |
| **CT-007** | `beam_fem` 与 `meta.error` / 收敛（V-001~V-003） | 9 | 9 | **P** | `meta.solver=beam-fem-eb2-v1`、`EB2-Hermite` 32 单元/33 节点/66 自由度；`meta.error` 21 字段齐全、`convergence` 6 行；V-001 `rel_err_w=1.901e-7`、内力/应力/极值 ≤ 5.28e-12（≤6e-12）；V-002 `rel_err_w=3.313e-12`、≤7.25e-12（≤8e-12）；V-003 `rel_err_w=2.351e-11`、`rel_err_sigma_max=2.954e-11`、`rel_err_V_extrema=4.545e-11`（≤6e-11）；收敛阶 p=4.00；`verify_convergence.py` 重跑与 `verification_report.json` 逐字节一致 |
| **CT-008** | `solver.n_points` 边界（5~10001、缺省 101、非法值） | 20 | 20 | **P** | 5/6/11/101/10001 均 0、`len(x)=n`、等距含 0/L、M(x) 与闭式解一致、极值不变（10001 用时 0.19 s）；显式/省略/`null`/仅 method 均缺省 101；4、10002、0、-5、3.5、`"101"`、`true`、`null`、`11.0` 共 9 个非法值全部退出码 2 + 顶层 `E_INVALID_VALUE` + `results=[]` |
| **CT-009** | 集中力位置 `x` 边界、支座容差、越界 | 19 | 19 | **P** | 简支 `x=0`/`x=L`、`x=1e-11`/`2e-11`（≤容差 2e-11）与悬臂 `x=0`/`1e-11` → 零内力零变形；刚超容差 `x=2.1e-11` → `M_max=2.1e-6`、`V_min=-1.05e-7`（解析/FEM 一致，`max_abs_err_M=5.7e-18`）；`x=1e-9` → `M_max=1e-4`；悬臂 `x=L-1e-11` 归位自由端与 `x=L` 的 V-003 一致（FEM `load_node_x=20.0`）；越界 `x=-1/25/20.0000001/-0.5` 与 `x="abc"` → 退出码 2、工况级 `E_INVALID_LOAD_X` |
| **CT-010** | 异常退出与错误处理（缺文件/坏 JSON/缺字段/类型错/部分失败/重复 id/输出目录） | 42 | 42 | **P** | 见 §6；全部按契约/README 的退出码与 `ok/error` 约定工作，中文提示可读 |
| **合计** | | **97** | **97** | **5/5 P** | **本段新缺陷 0**（BUG-023 来源 CT-002，见 §8） |

> 判定规则：检查项 `ok=true` 表示实际退出码、`res.json` 的 `ok/error/results`、数值在文档给出的容差/约定内，与判定依据一致；逐项记录见 `ct_results.json`（`checks[].expect/actual/cmd/transcript/output`）。

## 2. CT-006 `solve.py` 基本契约与 fixtures 一致性

| 编号 | 检查内容（命令） | 期望（依据） | 实测 | 结论 |
|---|---|---|---|---|
| CT-006-01 | `python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/d5_sim_ms/out/ct006_fixture_uniform.json` | 退出码 0；与 `fixtures/res_simple_uniform.json` 逐字段一致，仅 `meta.elapsed_ms` 不同（README §3 方法表、DC-01/02） | rc=0，deep-equal（忽略 `elapsed_ms`） | P |
| CT-006-02 | 同上 `fixtures/req_simple_midpoint.json` | 同上（DC-02） | rc=0，deep-equal | P |
| CT-006-03 | 检查 CT-006-01 输出的 res 结构 | 顶层 5 键 `schema_version/ok/bridge/results/meta`；`bridge` 回显；顶层 `meta={generated_by:"model_solver/solve.py", contract_version:"1.0"}`；`results[0]` 含 `case_id/ok/x/M/V/w/sigma/extrema/meta`；`meta.solver=analytic-stub-v0`、`n_points=11`、`warnings=[]`；5 数组等长 11、x 递增；`extrema` 9 键（契约 §3、README §3 方法表） | 全部满足 | P |
| CT-006-04 | `… --out …/ct006_fixture_vtk.json --vtk …/ct006_fixture_vtk.vtk` | 退出码 0；VTK 为 ASCII legacy：首行 `# vtk DataFile Version 3.0`、含 `ASCII`、`DATASET UNSTRUCTURED_GRID`、`POINTS 11 float`（README §3 用法；05 操作说明 §5.2） | rc=0，32 行，头 4 行符合 | P |
| CT-006-05 | 输入/输出目录与文件名含空格、中文（`inputs/ct006_space_cn_req.json` → `out/d5_sim_ms/out/请 求 目录/ct006_space_cn_res.json`） | 退出码 0，正常写出且与基线一致（README DC-07） | rc=0，与 fixture 一致 | P |
| CT-006-06 | `python model_solver/solve.py --help` | 退出码 0，列出 `--in/--out/--vtk`（契约 §4 命令行） | rc=0，含三个选项 | P |
| CT-006-07 | `python model_solver/solve.py`（缺 `--in/--out`） | 退出码 2，stderr 打印 `usage:`（`--help` 标注必填） | rc=2，usage 第一行含 `--in IN_PATH --out OUT_PATH` | P |

## 3. CT-007 `beam_fem`、`meta.error` 与收敛（V-001~V-003）

| 编号 | 检查内容 | 期望（依据） | 实测 | 结论 |
|---|---|---|---|---|
| CT-007-01 | V-001 `beam_fem`（`q=10000, n_points=101`，README §7 请求示例） | 退出码 0；`meta.solver=beam-fem-eb2-v1`；`meta.fem`：`EB2-Hermite`、32 单元、33 节点、66 自由度；`n_points=101`（README §3/§4.3/§4.5） | rc=0；`solver=beam-fem-eb2-v1`；`EB2-Hermite/32/33/66`；len(x)=101 | P |
| CT-007-02 | `meta.error` 字段与 `meta.convergence` | 21 个误差字段齐全，`reference=analytic`、`grid=n_points`；`convergence` 6 行且 `n_elements=[2,4,8,16,32,64]`（README §4.5 示例） | 21/21 字段齐全；`convergence` 6 行，单元数齐全 | P |
| CT-007-03 | V-001 误差上界与极值对理论式 | 点态/极值相对误差 ≤ 6e-12（`rel_err_w` 除外，≈1.901e-7）；`M_max=qL²/8=5e5`、`w_max=5qL⁴/(384EI)=0.0542535`、`sigma_max=15.625 MPa`、`V=±qL/2`（README §5 表） | `rel_err_w=1.901e-7`；`rel_err_M=3.94e-12`、`rel_err_V=5.28e-12`、`rel_err_sigma=3.94e-12`、`rel_err_M_max=3.40e-12`、`rel_err_sigma_max=3.40e-12`、`rel_err_V_extrema=4.18e-12`、`rel_err_w_max=3.35e-12`；极值均符合 | P |
| CT-007-04 | V-001 单元加密收敛表 | 6 行 `rel_err_w` = 1.250e-2 / 7.813e-4 / 4.883e-5 / 3.042e-6 / 1.901e-7 / 1.188e-8，`h_max`=10/5/2.5/1.25/0.625/0.3125，误差阶 p≈4.00（README §5 收敛表） | 6 行值与表一致（≤2% 偏差）；p=4.00/4.00/4.00/4.00/4.00 | P |
| CT-007-05 | V-002 `beam_fem`（`fixtures/req_simple_midpoint.json` 改 `solver={beam_fem, n_points:101}`） | 退出码 0；`rel_err_w≈3.313e-12`；内力/应力/极值 ≤ 8e-12；极值对 `PL/4=5e5`、`PL³/(48EI)=0.0434028`、σ=15.625 MPa、V=±50 kN（README §5 表、DC-05） | rc=0；`rel_err_w=3.313e-12`、`rel_err_V=7.254e-12`、`rel_err_V_extrema=6.534e-12`、`rel_err_M_max=2.61e-12`、`rel_err_sigma_max=2.61e-12`；极值符合 | P |
| CT-007-06 | V-003 `beam_fem`（悬臂 `P=50 kN @ x=20`，101 点） | 退出码 0；`rel_err_w≈2.351e-11`、`rel_err_sigma_max≈2.95e-11`（DC-06）；`rel_err_V_extrema` ≤ 6e-11（§5 表上界）；非零理论极值相对误差 ≤ 6e-11，零值项（`M_max`、`V_min`）绝对误差 ≤ 1e-6 | rc=0；`rel_err_w=2.351e-11`、`rel_err_sigma_max=2.954e-11`、`rel_err_V=5.407e-11`、`rel_err_V_extrema=4.545e-11`；`M_max=4.91e-7`、`V_min=-4.05e-7`；极值符合 | P |
| CT-007-07 | V-003 `analytic`（README DC-03） | 退出码 0；`M_min=-PL=-1.0e6 @ x=0`、`w_max=PL³/(3EI)=0.347222 @ x=20`、`sigma_max=PL/W=31.25 MPa`、`V_max=P=50 kN`、`V_min=0`、`M_max=0` | 全部一致（`M_min=-1000000.0@0`、`w_max=0.3472222222@20`、`sigma_max=31249999.999999993`、`V_max=50000.0`、`V_min=0.0`、`M_max=0.0`） | P |
| CT-007-08 | `python model_solver/verify_convergence.py --out out/d5_sim_ms/out/verification_report.json` | 退出码 0；生成报告与 `model_solver/verification_report.json` 一致（README §5“重跑须逐字段一致”） | rc=0；逐字节一致（16359 字节） | P |
| CT-007-09 | `beam_fem` + `n_points=5` | 退出码 0；数组长 5；精确极值与 101 点一致（`M_max`、`w_max` 相对理论 ≤ 6e-12；README §3、§4.4 极值精确求取） | rc=0，len=5，`M_max=5e5`、`w_max=0.0542534722` | P |

## 4. CT-008 `solver.n_points` 边界

| 编号 | 检查内容 | 期望（依据） | 实测 | 结论 |
|---|---|---|---|---|
| CT-008-n5 / n6 / n11 / n101 / n10001 | `n_points ∈ {5, 6, 11, 101, 10001}`（analytic，简支均布） | 退出码 0；`len(x)=n`、`x[0]=0`、`x[-1]=20`、等距（步长 `L/(n−1)`）；5 数组等长；抽样点 `M(x)=q·x(L−x)/2`；极值不变（契约 §2、README §3） | 全部 rc=0；len=5/6/11/101/10001；步长 5/4/2/0.2/0.002；`M_max=5e5`、`w_max=0.0542534722`；抽样 M 相对 1e-9 一致 | 5×P |
| CT-008-n10001-grid | `n_points=10001` 网格与耗时 | 步长 0.002、末点 20、用时 ≤ 10 s | len=10001、dx=0.002、用时 0.19 s | P |
| CT-008-n5-values | `n_points=5` 逐点闭式解 | `x=[0,5,10,15,20]`；`M=[0, 3.75e5, 5e5, 3.75e5, 0]`；`V=[1e5, 5e4, 0, -5e4, -1e5]`；w、σ=M/W 与闭式解一致（契约 §1 基准） | 5 点×4 量一致（相对 1e-9） | P |
| CT-008-default-1/2/3/4 | 省略 `solver` / `solver: null` / `{"method":"beam_fem"}`（缺 `n_points`）/ 显式 `n_points=101` | 退出码 0；`n_points` 缺省 101；方法分别为 `analytic-stub-v0`、`analytic`、`beam-fem-eb2-v1`（契约 §2 缺省 101；README §3） | 4 组均 rc=0、len=101、`meta.n_points=101`，方法符合 | 4×P |
| CT-008-bad-1..9 | `n_points` = 4、10002、0、-5、3.5、`"101"`、`true`、`null`、`11.0` | 退出码 2；顶层 `ok=false`、`error.code=E_INVALID_VALUE`、`results=[]`；消息含 `n_points`/点数（契约 §2 integer 5~10001；STRICT_CHECK_DIFF §2.3） | 9/9：rc=2，`E_INVALID_VALUE`，消息 `solver.n_points 必须是 5~10001 的整数，当前为 …`，`results=[]` | 9×P |

## 5. CT-009 集中力位置 `x` 边界与支座容差

容差依据：README §4.2 `support_tol = 1e-12·max(L, 1) = 2e-11 m`（L=20）——简支梁距两端、悬臂梁距固端 ≤ 容差按“荷载直接传入支座/端节点、梁内零内力/零变形”；悬臂 `L−tol ≤ x ≤ L` 归位自由端；超出容差按偏心荷载；`0 ≤ x ≤ L` 越界为 `E_INVALID_LOAD_X`（契约 §2）。

| 编号 | 检查内容 | 期望 | 实测 | 结论 |
|---|---|---|---|---|
| CT-009-SP_X0 / SP_XL | 简支 `x=0`（左支座）/ `x=20`（右支座） | rc=0；M/V/w/σ 全 0、`extrema` 全 0 | rc=0；max\|M\|=max\|V\|=max\|w\|=0 | 2×P |
| CT-009-SP_TOL_IN / SP_TOL_EQ | 简支 `x=1e-11` / `x=2e-11`（≤ 容差） | 同零响应 | rc=0；全 0 | 2×P |
| CT-009-CV_X0 / CV_TOL_IN | 悬臂 `x=0`（固端）/ `x=1e-11` | 同零响应 | rc=0；全 0 | 2×P |
| CT-009-sp-just-out | 简支 `x=2.1e-11`（刚超容差，README §4.2 示例） | rc=0；偏心荷载：`M_max≈P·x(L−x)/L=2.1e-6`、`V_max≈P(L−x)/L`、`V_min≈−P·x/L=−1.05e-7`、`w_max∈[0,1e-9]` | rc=0；`M_max=2.1e-6`、`V_max=99999.9999999`、`V_min=-1.05e-7`、`w_max=0` | P |
| CT-009-sp-just-out-fem | 同上 + `beam_fem` | rc=0；FEM 与解析 `M_max` 绝对差 ≤ 1e-9；`max_abs_err_M ≤ 1e-9`、`rel_err_M ≤ 1e-3` | rc=0；`M_max_fem=2.1e-6`、`rel_err_M=3.02e-12`、`max_abs_err_M=5.71e-18` | P |
| CT-009-sp-x1e-9 | 简支 `x=1e-9` | rc=0；`M_max≈1e-4`（相对 1e-6）、`V_max≈99999.999995`、`V_min≈−5e-6`、`w_max∈(0,1e-9)` | rc=0；`M_max=1e-4`、`V_max=99999.999995`、`V_min=-5e-6`、`w_max=7e-12` | P |
| CT-009-sp-x1e9-fem | 同上 + `beam_fem` | rc=0；`|ΔM_max| ≤ 1e-9`、`rel_err_M ≤ 1e-3` | rc=0；`M_max_fem=1e-4`、`rel_err_M=3.01e-12` | P |
| CT-009-cv-near-tip | 悬臂 `x=L−1e-11`（落在 `[L−tol, L]`） | rc=0；归位自由端，与 `x=L` 的 V-003 一致（`M_min=-1e6`、`w_max=0.347222`、`σ_max=31.25 MPa`、`V_max=50 kN`、`V_min=0`） | rc=0；`M_min=-1e6`、`w_max=0.347222222`、`V_max=50000`、`V_min=0`；与 `x=L` 逐点一致 | P |
| CT-009-cv-near-tip-fem | 同上 + `beam_fem` | rc=0；`meta.fem.load_node_x=20.0`、`rel_err_w≈2.351e-11`（无病态小单元） | rc=0；`load_node_x=20.0`、`rel_err_w=2.351e-11` | P |
| CT-009-cv-just-out | 悬臂 `x=2.1e-11`（刚超固端容差） | rc=0；偏心荷载：`M_min=−P·x=−1.05e-6`、`V_max=P`、`V_min=0` | rc=0；`M_min=-1.05e-6`、`V_max=50000`、`V_min=0` | P |
| CT-009-bad-x-1..5 | 越界：简支 `x=-1`、`25`、`20.0000001`；悬臂 `x=-0.5`、`25` | 退出码 2；工况级 `ok=false`、`error.code=E_INVALID_LOAD_X`、保留 `case_id`、中文提示含位置/范围 | 5/5：rc=2；`E_INVALID_LOAD_X`；消息 `集中力位置 x=… 超出梁长范围 [0, 20.0]` | 5×P |
| CT-009-bad-x-str | 简支 `x="abc"` | 退出码 2；工况级 `E_INVALID_LOAD_X`（与 STRICT_CHECK_DIFF §2.1 #10 记录的 solve 口径一致） | rc=2；`E_INVALID_LOAD_X` | P |

## 6. CT-010 异常退出与错误处理

| 编号 | 场景（输入） | 期望（依据） | 实测 | 结论 |
|---|---|---|---|---|
| CT-010-01 | 请求文件缺失（`inputs/not_exists_req.json`） | rc=2；**仍写出** `res.json`：顶层 `ok=false`、`E_INVALID_JSON`、消息含“无法读取请求文件”、`results=[]`（README DC-11） | rc=2；`E_INVALID_JSON`；`无法读取请求文件: [Errno 2] No such file or directory: '…'`；`results=[]` | P |
| CT-010-02 | JSON 语法损坏（截断） | rc=2；顶层 `ok=false`、`E_INVALID_JSON`、`results=[]`（DC-08） | rc=2；`E_INVALID_JSON`；`results=[]` | P |
| CT-010-03 | 空请求文件 | 同 E_INVALID_JSON | rc=2；`E_INVALID_JSON`；`results=[]` | P |
| CT-010-04-1..3 | 请求顶层为 `[]` / `"x"` / `5`（非对象） | rc=2；顶层 `ok=false`、`E_INVALID_JSON`、消息含“顶层/对象”、`results=[]`（与 `ui_params --check` 同码，见 §8 注） | 3/3：rc=2；`E_INVALID_JSON`；消息 `请求文件顶层必须是 JSON 对象` | 3×P |
| CT-010-05 | 缺 `bridge` | rc=2；顶层 `E_MISSING_FIELD`、消息含 bridge（契约 §3 全局错误） | rc=2；`E_MISSING_FIELD`；`缺少 bridge 对象` | P |
| CT-010-06 | 缺 `cases` | rc=2；顶层 `E_MISSING_FIELD` | rc=2；`E_MISSING_FIELD` | P |
| CT-010-07-1..2 | `cases=[]` / `cases={}` | rc=2；顶层 `E_MISSING_FIELD`、消息含“非空数组”（契约 §2；STRICT_CHECK_DIFF §2.1 #6） | 2/2：rc=2；`E_MISSING_FIELD`；`cases 必须是非空数组` | 2×P |
| CT-010-08 | `bridge.type=continuous` | rc=2；顶层 `E_UNSUPPORTED_TYPE`、消息注明 v1.1 预留与可用桥型（DC-09） | rc=2；`E_UNSUPPORTED_TYPE`；`continuous（连续梁）将在 v1.1 支持，当前版本请使用 simply_supported 或 cantilever` | P |
| CT-010-09-1..7 | 顶层字段非法：`L=0`、`E=0`、`nu=0.5`、`nu=-0.1`、`E="3e10"`、缺 `bridge.type`、`type="abc"` | rc=2；顶层 `E_INVALID_VALUE`、`results=[]`、消息指向字段（契约 §2；STRICT_CHECK_DIFF §2.1 #2/§2.3） | 7/7：rc=2；`E_INVALID_VALUE`；消息如 `bridge.L 必须是大于 0 的有限数值，当前为 0` | 7×P |
| CT-010-10-1..4 | `solver` = `[]` / `""` / `0` / `false` | rc=2；顶层 `E_INVALID_VALUE`、`results=[]`（README §3 明确；旧 R-006） | 4/4：rc=2；`E_INVALID_VALUE`；`solver 必须是对象` | 4×P |
| CT-010-11-1..4 | `meta` = `"x"` / `[]` / `5` / `true` | rc=2；顶层 `E_INVALID_VALUE`、`results=[]`（README §3 明确；旧 BUG-004） | 4/4：rc=2；`E_INVALID_VALUE`；`meta` 相关消息 | 4×P |
| CT-010-12 | `solver.method="fem"`（未知） | rc=2；顶层 `E_INVALID_VALUE`、消息含 method（STRICT_CHECK_DIFF §2.3） | rc=2；`E_INVALID_VALUE` | P |
| CT-010-13-1..8 | 工况级非法：`q=0`、`q=-1`、uniform 缺 `q`、`P=0`、`P=-100`、point 缺 `P`、point 缺 `x`、`kind="weird"` | rc=2；工况级 `ok=false`、`case_id` 保留；码：`E_INVALID_VALUE`（q/P/kind 各项、缺 `q`/`P` 与 STRICT §2.1 #4/#8 一致）；缺 `x` → `E_INVALID_LOAD_X`（#9 一致） | 8/8：rc=2；工况级失败；码与期望一致；消息如 `均布荷载 q 必须是大于 0 的数值（N/m），当前为 0` | 8×P |
| CT-010-13-9 | `cases=[1]`（单工况非对象） | rc=2；工况级 `E_INVALID_JSON`（STRICT §2.1 #7） | rc=2；`CASE_1` 失败、`E_INVALID_JSON`、`第 1 个工况不是对象` | P |
| CT-010-14 | 多工况部分失败：LC1 合法均布 + LC2 `x=25>L` | rc=2；`res.ok=false`、`results` 2 条：LC1 `ok=true` 且与单工况结果一致、LC2 `ok=false`+`E_INVALID_LOAD_X`（仅 `case_id/ok/error` 三键）（契约 §3；DC-10） | rc=2；LC1 成功且与 `fixtures/res_simple_uniform.json` 的 `results[0]` 一致；LC2 `E_INVALID_LOAD_X` | P |
| CT-010-15 | 重复 id：两个合法 `LC1`（一个 uniform 一个 point） | rc=2；首条成功、第二条 `ok=false`+`E_INVALID_VALUE`（消息含 id/重复）（契约 §2 唯一） | rc=2；首条 ok=true；第二条 `E_INVALID_VALUE`；`工况 id 重复: LC1` | P |
| CT-010-16 | 非 ASCII id：`LC1` + `"工况1"` | rc=2；`LC1` 成功、`"工况1"` `ok=false`+`E_INVALID_VALUE` 含 ASCII（README §3；旧 BUG-003） | rc=2；`工况1` 失败 `E_INVALID_VALUE`：`cases[].id 必须是 1~16 位 ASCII 字母/数字/下划线/短横线` | P |
| CT-010-17 | 输出目录不存在：`--out out/d5_sim_ms/no_such_dir/res.json` | rc=3；不产生半成品 `res.json`；stderr 含 `[solve.py] 运行异常`（DC-12；英文异常后缀为杨喆 D5 观察 O-01，不重复登记） | rc=3；无文件；stderr `[solve.py] 运行异常: [Errno 2] No such file or directory: 'out/d5_sim_ms/no_such_dir/res.json'` | P |
| CT-010-18 | `--in` 指向目录（无法读取） | rc=2；顶层 `E_INVALID_JSON`、消息含“无法读取”、`results=[]`（DC-11 同路径：OSError → E_INVALID_JSON） | rc=2；`E_INVALID_JSON`；`无法读取请求文件: [Errno 13] Permission denied: 'out/d5_sim_ms'` | P |
| CT-010-19 | 合法请求加未知顶层字段 `extra_field` | rc=0；忽略未定义字段、结果正常（契约只约束已知字段，未要求拒绝未知字段） | rc=0；`ok=true` | P |

## 7. 与既有记录的关系

- 杨喆 D5 组内模拟外组测试（CT-001~CT-027，清单 v8，PR #81）：`model_solver` 侧主路径与异常路径 **P 27/27，新缺陷 0**；本次 CT-006~CT-010 的结论与其一致、无冲突；本次额外覆盖了 `beam_fem` 误差/收敛上界、`n_points` 全量边界（含 10001 与 9 个非法值）、支座容差的容差内/外两侧（1e-11、2e-11、2.1e-11、1e-9）、悬臂自由端容差归位、`meta.error` 21 字段与 `verify_convergence.py` 可复现性。
- 观察项 **O-01**（CT-019，王嘉程；输出目录不存在时 stderr 英文异常后缀）：本次 CT-010-17 复现一致，仍按“已知观察、不重复登记”处理。
- 观察项 **O-02**（`batch_runner.py --out`）：不在本次 CT 范围。
- D5 汇总口径：本段回填 **王嘉程 CT-006~CT-010：执行 5 / P 5 / F 0 / 阻塞 0 / 新 BUG 0**；证据路径 `post_export/evidence/d5_sim_external_model_solver/`。

## 8. 观察项与已登记缺陷对齐（观察项 O-MS-01~03、O-01 复现不单独开 BUG；BUG-023 由组长确认登记，见下表）

| 编号 | 现象（实测） | 判定 | 建议 | 责任 |
|---|---|---|---|---|
| O-MS-01 | 错误码分类与 `ui_params` 严格口径的已知差异：`bridge` 非对象、缺 `cases`/`cases` 非数组 → `E_MISSING_FIELD`；缺 `q`/`P`/`kind` 或缺 `P` → 工况级 `E_INVALID_VALUE`；缺 `x` 或 `x="abc"` → 工况级 `E_INVALID_LOAD_X`；单工况非对象 → 工况级 `E_INVALID_JSON`；缺 `bridge.type`/未知类型 → `E_INVALID_VALUE` | 双方均退出码 2 拒绝；差异已在 `ui_params/STRICT_CHECK_DIFF.md` §2.1/§2.3 文档化（D4 R-025），本次复核逐条一致，**非新问题** | 维持现状；D6 如需统一再评估 | — |
| O-MS-02 | 契约把 `E_INVALID_JSON` 描述为“JSON 语法错”，而请求顶层非对象（`[]`/`"x"`/`5`）也返回 `E_INVALID_JSON`（消息“请求文件顶层必须是 JSON 对象”）；`ui_params --check` 同码同消息口径 | 两模块口径一致、行为合理（拒绝 + 退出码 2），属文档措辞略宽 | 契约/README 可补一句“顶层非对象同归 E_INVALID_JSON”（文档小项） | 组长/黄训涛 |
| O-MS-03 | README DC-06 写 V-003 FEM“极值相对偏差 ≤ 3.0e-11”，实测 `rel_err_w_max=2.351e-11`、`rel_err_sigma_max=2.954e-11` 满足，但 `rel_err_V_extrema=4.545e-11`（在 §5 表上界 ≤ 6e-11 内，高于 3.0e-11） | DC-06 的“极值”应指 M/w/σ 极值（或未含 V 极值项），与 §5 表不完全同款表述；数值本身符合 §5 上界，**非代码缺陷** | README DC-06 措辞对齐 §5 表（如“M/w/σ 极值 ≤ 3.0e-11，V 极值 ≤ 6e-11”） | 黄训涛 |
| O-01（复现） | CT-010-17：stderr `[solve.py] 运行异常: [Errno 2] No such file or directory: '…'`（英文后缀）；CT-010-01/18 的 `无法读取请求文件: [Errno …]` 同类 | 与杨喆 D5 问题清单初稿 O-01 一致；退出码与中文前缀正常 | 维持 O-01 跟踪，不重复登记 | 黄训涛 |
| **BUG-023**（原 OBS-01） | 悬臂自由端集中力（V-003）`extrema.V_min=0.0` 而 `V` 数组全段（含 x=L）为左极限 `+P`（50000）；`LC3_summary.txt`/`LC3_V.svg` 把 `V_min=0` 标在 `x=0.00 m（采样点）`，与 `V[0]=50000` 矛盾 | 取值口径可解释（README §6 DC-03 期望 `V_min=0`；§4.2/§4.4 左极限与突变两侧），但**摘要/SVG 极值位置与取值口径不一致属缺陷**，组长已确认登记 **BUG-023（#86，低，阶段 D5）**：@thanatoswebkit 主责、@688688wang 协同，期限 2026-12-23 | 主责统一悬臂自由端剪力突变口径并补单测；协同修正 `post_export` 摘要/SVG 极值位置标注（不得混用 `extrema` 值与采样点 `x[argmin(V)]`）；整改后本报告、05 手册与 `d5_regression/` 同步复核。**D6 进展：已整改（待组长复验关闭）**——`model_solver` PR #90 在 `extrema` 只增可选 `V_max_x=0.0`/`V_min_x=20.0`（取值 `V_min=0` 不变）；`post_export` 摘要/SVG 改用该位置并注明“突变另一侧约定值，README DC-03”，CSV 不变（证据 `post_export/evidence/d6_bug023/`）；本报告 CT-006~CT-010 复跑仍 **97/97** | 黄训涛主责 / 王嘉程协同 |

## 9. 证据文件与证据目录

| 路径 | 内容 |
|---|---|
| `run_ct.py` | 可复跑脚本（任意工作目录；重建 `inputs/ outputs/ transcripts/ ct_results.json`，工作目录 `out/d5_sim_ms/`） |
| `ct_results.json` | `summary`（5/5 P、97/97、0 新缺陷、按 CT 分组）+ `checks[]`（逐项：`ct/id/name/ok/expect/actual/cmd/rc/transcript/output`） |
| `inputs/` | 85 份构造请求（含 fixtures 的改造、非法值、边界值、未命名/重复/非 ASCII id 等；fixtures 直接只读引用） |
| `outputs/` | 88 份关键输出 `res.json`（>100KB 的仅存 `*.summary.json` 摘要，如 n_points=10001） |
| `transcripts/` | 95 份命令/退出码/stdout/stderr 原文（`ct006_*`~`ct010_*` 等 94 份 + `_run_log.txt` 汇总日志） |

## 10. 复现步骤（约 25 s）

```bat
cd <仓库根目录>
python post_export/evidence/d5_sim_external_model_solver/run_ct.py
:: 末行输出：==== CT-006~CT-010 checks: 97/97 passed ====
::            CT-006 7/7  CT-007 9/9  CT-008 20/20  CT-009 19/19  CT-010 42/42
```

单条复现示例：

```bat
:: 正常路径（beam_fem V-001）：退出码 0
python model_solver/solve.py --in post_export/evidence/d5_sim_external_model_solver/inputs/ct007_fem_v001.json --out out/x/res.json
:: 边界路径（简支 x=2.1e-11，刚超容差）：退出码 0，M_max=2.1e-6
python model_solver/solve.py --in post_export/evidence/d5_sim_external_model_solver/inputs/ct009_sp_just_out.json --out out/x/res2.json
:: 越界路径（简支 x=25 > L）：退出码 2，res.json 顶层 ok=false、results[0].error.code=E_INVALID_LOAD_X
python model_solver/solve.py --in post_export/evidence/d5_sim_external_model_solver/inputs/ct009_bad_x_2.json --out out/x/res3.json
```
