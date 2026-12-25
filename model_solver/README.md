# model_solver/ — 梁桥求解器与命令行入口（黄训涛负责）

本目录是“参数 → 求解 → 后处理”链路的求解模块，**不启动 FastCAE 界面即可独立运行**，
只认 `docs/data_contract.md` v1.0 的 `req.json` / `res.json`，命令行参数、退出码与错误码保持不变。

## 1. 文件说明

| 文件 | 作用 |
|---|---|
| `solve.py` | 命令行入口：校验请求、分派 `analytic` / `beam_fem` 求解、写 `res.json` 与可选 `--vtk`，退出码 0/2/3 |
| `beam_fem.py` | 2 节点 Euler-Bernoulli 梁单元有限元内核（三次 Hermite 插值、带状 LDL^T、内力回代、极值、误差统计） |
| `verify_convergence.py` | V-001~V-003 理论解对比与单元加密收敛性验证脚本，可导出 JSON 报告 |
| `verify_driver_call.py` | D3 外部进程调用验收（与 `AppBeamBridge -nogui` 同构）：fixtures、`beam_fem`、V-003 与异常路径退出码/错误码，可导出 JSON 报告 |
| `verify_regression.py` | D4 交叉评审整改回归（RG-01~RG-05）：README 误差上界与验证报告一致、支座容差口径统一、`id` ASCII 限定、`meta`/`solver` 类型校验 |
| `verify_d5_numeric.py` | D5 数值正确性验证矩阵：`verification_report.json` 可复现、V-001~V-003（analytic/beam_fem 对闭式解与数组一致性）、`n_points` 5~10001 扫描、集中力位置边界 33 处与非法边界，输出 JSON 报告 |
| `test_bug023_cantilever_tip.py` | BUG-023（#86）回归单测：悬臂自由端集中力 `cantilever_tip` 的 `V_min` 取值（DC-03）与位置 `V_min_x`、analytic/beam_fem 一致性、非触发工况 fixtures 不变 |
| `verification_report.json` | `verify_convergence.py` 生成的 V-001~V-003 验证报告样例（供测试报告/汇报引用，可重新生成） |
| `evidence/` | 证据归档：`d5_numeric/`（116/116 数值矩阵报告、收敛/位置边界图 SVG+PNG 与说明）、`d5_sim_external/post_export/`（D5 模拟外组 CT-011~015 记录、脚本、截图） |

## 2. 运行环境与依赖

- **Python 版本 ≥ 3.9**（`solve.py`、`beam_fem.py`、`verify_convergence.py` 均只使用标准库，无第三方依赖；已在 Python 3.9 语法级别做兼容性检查）。
- **Windows 下 `python` 命令需在系统 `PATH` 中**：`AppBeamBridge` 以外部进程方式调用求解器（`python model_solver/solve.py --in ... --out ...`），不依赖 FastCAE 界面，也不要求 Qt / C++ 环境。
- 建议在**仓库根目录**执行命令，`--in` / `--out` 的相对路径按当前工作目录解析（`AppBeamBridge` 会自动定位含 `model_solver/solve.py` 的仓库根目录）。

## 3. 命令行用法（与契约一致）

```bat
python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json
python model_solver/solve.py --in req.json --out out/res.json --vtk out/res.vtu
```

- 退出码：`0` 全部成功；`2` 输入校验失败 / 存在失败工况（失败的工况 `ok=false`，其余工况继续计算）；`3` 运行或写出异常。
- 错误码保持不变：`E_INVALID_JSON`、`E_MISSING_FIELD`、`E_INVALID_VALUE`、`E_INVALID_LOAD_X`、`E_UNSUPPORTED_TYPE`、`E_SOLVER_ERROR`。
  - 请求文件顶层非对象（`[]`、`"x"`、`5` 等）同样归 `E_INVALID_JSON`（消息“请求文件顶层必须是 JSON 对象”，顶层 `ok=false`、`results=[]`、退出码 2；与 `ui_params --check` 同码同消息口径，见 D5 观察项 O-MS-02）。
- 异常提示均为中文可读说明（保留 `errno` 数值信息）：输出目录不存在时退出码 3，stderr 形如 `[solve.py] 运行异常: 无法写出结果文件 <路径>：目标目录不存在或无法访问，请先创建输出目录后重试（errno=2）`（D5 观察项 O-01 整改）；请求文件无法读取时顶层 `E_INVALID_JSON` 的中文说明同样不暴露 Python 英文异常。
- `solver.n_points` 支持 `5 ~ 10001`（在 `[0, L]` 上等距采样，含两端点）。
- 求解方法由 `req.json` 的 `solver.method` 选择：

| `solver.method` | 说明 | `meta.solver` |
|---|---|---|
| `analytic`（缺省，契约默认） | 闭式解析解基线，保留作对照；输出与 `fixtures/res_*.json` 完全一致（仅 `elapsed_ms` 不同） | `analytic-stub-v0` |
| `beam_fem` | 2 节点 Euler-Bernoulli 梁单元有限元内核，并在 `meta` 中写入误差与收敛数据 | `beam-fem-eb2-v1` |

> 说明：契约规定 `solver.method` 缺省为 `analytic`，因此缺省行为与 fixtures 基线不变；
> 需要有限元结果时在请求中传 `"solver": {"method": "beam_fem", "n_points": 101}`。

入口校验（与 `ui_params/req_cli.py --check` 严格口径一致）：
- `solver`：省略或 `null` 时取默认 `{"method": "analytic", "n_points": 101}`；其余必须是 JSON 对象，`[]`、`""`、`0`、`false` 等非对象值返回顶层 `E_INVALID_VALUE`（退出码 2，`results=[]`）；
- `meta`：省略、`null` 或对象（任意透传）；字符串、数组、数字、布尔等非对象值返回顶层 `E_INVALID_VALUE`；
- `cases[].id`：`1~16` 位 **ASCII** 字母/数字/下划线/短横线（正则 `^[A-Za-z0-9_-]{1,16}$`），中文等非 ASCII 字符返回工况级 `E_INVALID_VALUE`（`ok=false`，其余工况继续计算，退出码 2）。
> 另外修正了悬臂梁集中力作用于固端 `x=0` 时解析解的边界处理（按荷载直接传入支座处理，梁内零内力），
> 与简支梁荷载作用于支座的约定一致；不影响 fixtures 与原有 11 个测试用例。

## 4. `beam_fem` 有限元内核

### 4.1 单元与自由度
- 2 节点 Euler-Bernoulli 梁单元，每节点 2 自由度 `(w, θ)`，其中 `θ = dw/dx`（`w` 向下为正）；
- 三次 Hermite 插值：`N1 = 1-3ξ²+2ξ³`，`N2 = ℓ(ξ-2ξ²+ξ³)`，`N3 = 3ξ²-2ξ³`，`N4 = ℓ(-ξ²+ξ³)`，`ξ = t/ℓ`；
- 单元刚度矩阵（`EI/ℓ³` 乘以）：

```text
[[ 12,   6ℓ,  -12,   6ℓ],
 [  6ℓ, 4ℓ²,  -6ℓ,  2ℓ²],
 [ -12,  -6ℓ,   12,  -6ℓ],
 [  6ℓ, 2ℓ²,  -6ℓ,  4ℓ²]]
```

### 4.2 等效节点力
- 均布荷载 `q`（全跨满布）：一致等效节点力 `f_eq = q·[ℓ/2, ℓ²/12, ℓ/2, -ℓ²/12]`；
- 集中力 `P`：优先在作用点 `x` 插入节点，按节点力 `P` 施加（节点精确解）；
  若作用点离相邻节点过近（插入会产生小于单元长度 5% 的极小单元、导致刚度矩阵病态），
  则不插入节点，按一致等效节点力 `f_eq = P·[N1, N2, N3, N4](ξ_a)` 施加到所在单元，
  并在该单元内按真实突变回代内力（保证任意 `0 ≤ x ≤ L` 都不出现奇异）。
- 注意：支座判定容差在解析基线与 FEM 共用同一来源 `beam_fem.support_tol(L) = 1e-12 · max(L, 1.0)`（`L=20` 时为 `2e-11 m`）：
  集中力位置距支座/端节点不超过该容差时视为直接作用于支座/端节点（`solve.py` 的 `_snap_support_x` 与 `beam_fem.build_mesh` 口径一致）——
  简支梁 `x` 距两端、悬臂梁 `x` 距固端在此范围内按“荷载直接传入支座、梁内零内力/零变形”处理；
  悬臂梁 `L-tol <= x <= L` 归位到自由端 `x=L` 按端部集中力计算，不产生病态小单元。超出该容差时 `x` 保持原值按偏心荷载/单元内集中力计算。
  （刚超出容差的极小 `x`，如 `2.1e-11 m`，内力绝对值仅 `~1e-6 N·m`，`meta.error` 的相对误差按该极小参考值归一可能到 `~4e-6`，属归一尺度放大；绝对误差约 `1e-11` 量级，极值与解析解物理一致。）

### 4.3 边界条件与求解
- 简支：`w(0)=0`、`w(L)=0`（两端转角自由）；
- 悬臂：`w(0)=0`、`θ(0)=0`（`x=L` 自由）；
- 总体刚度矩阵半带宽为 3，采用纯标准库实现的带状 `LDL^T` 分解（`beam_fem._ldlt_solve`），
  无第三方依赖；默认网格 32 个单元（与 `n_points` 无关）。

### 4.4 内力与极值回代
- 端弯矩（下缘受拉为正）：`M_left = P_e[1]`、`M_right = -P_e[3]`，`P_e = K_e u_e - f_eq,e`；
- 单元内：`M(t) = M_left + V_left·t - q·t²/2`（单元内集中力在 `t>a` 后减 `P(t-a)`），
  `V(t) = V_left - q·t`（`t>a` 后减 `P`），`V_left` 由右端弯矩平衡反求；
- 挠度 `w` 由单元 Hermite 形函数插值；应力 `σ = M/W`，`W = b·h²/6`；
- 极值在单元多项式上精确求取（不限于采样点）：弯矩取端点/抛物线顶点/集中力点，剪力取端点及集中力两侧突变值，
  挠度取端点及 `θ(ξ)=0` 驻点；多处取值时取最靠左位置；集中力/支反力作用点 `V` 取左极限。

### 4.5 `beam_fem` 结果 `meta` 字段（在契约基础上只增不改）
```json
"meta": {
  "solver": "beam-fem-eb2-v1",
  "elapsed_ms": 12,
  "n_points": 101,
  "warnings": [],
  "fem": {
    "element": "EB2-Hermite", "n_nodes": 33, "n_elements": 32, "n_dofs": 66,
    "h_max": 0.625, "h_min": 0.625,
    "load_node_x": 10.0, "load_inside_element_x": null
  },
  "error": {
    "reference": "analytic", "grid": "n_points",
    "max_abs_err_w": 1.0e-08, "rel_err_w": 1.9e-07,
    "max_abs_err_M": 2.0e-06, "rel_err_M": 3.9e-12,
    "max_abs_err_V": 5.3e-07, "rel_err_V": 5.3e-12,
    "max_abs_err_sigma": 6.2e-05, "rel_err_sigma": 3.9e-12,
    "abs_err_w_max": 1.8e-13, "rel_err_w_max": 3.4e-12,
    "abs_err_M_max": 1.7e-06, "rel_err_M_max": 3.4e-12,
    "abs_err_M_min": 1.7e-09,
    "abs_err_V_extrema": 4.2e-07, "rel_err_V_extrema": 4.2e-12,
    "abs_err_sigma_max": 5.3e-05, "rel_err_sigma_max": 3.4e-12,
    "abs_err_M_max_x": 1.8e-11, "abs_err_w_max_x": 3.2e-12
  },
  "convergence": [
    {"n_elements": 2, "n_nodes": 3, "h_max": 10.0,
     "max_abs_err_w": 6.8e-04, "rel_err_w": 1.25e-02, "...": "..."}
  ]
}
```
- `error`：当前默认网格结果相对解析参考解的误差（采样点数组最大绝对误差、相对误差、极值及位置误差）；
- `convergence`：网格加密收敛数据，固定 401 点探针网格、单元数 2/4/8/16/32/64 相对解析参考解的误差指标。

## 5. 理论验证与单元加密收敛（V-001~V-003）

复现命令：

```bat
python model_solver/verify_convergence.py --out model_solver/verification_report.json
```

默认 32 单元、`n_points=101` 时 FEM 相对理论解的误差（数值见 `verification_report.json`，由 `verify_convergence.py` 生成）：

| 算例 | 理论式 | 上界（极值与点态内力/应力） | 实测最大相对误差（极值口径） | 实测 `meta.error` 点态 `rel_err_V` |
|---|---|---:|---:|---:|
| V-001 简支梁全跨均布 | `M_max=qL²/8`、`w_max=5qL⁴/(384EI)`、`V=±qL/2` | ≤ 6e-12 | 4.184e-12（`V_max`） | 5.282e-12 |
| V-002 简支梁跨中集中力 | `M_max=PL/4`、`w_max=PL³/(48EI)`、`V=±P/2` | ≤ 8e-12 | 6.534e-12（`V_max`） | 7.254e-12 |
| V-003 悬臂梁自由端集中力 | `M_fixed=-PL`、`w_free=PL³/(3EI)`、`V=P` | ≤ 6e-11 | 4.545e-11（`V_max`） | 5.407e-11 |

口径说明（避免按不同归一方式对不上）：
- 上表“实测最大相对误差（极值口径）”为逐项 `|FEM−理论|/|理论|` 的最大值；`verify_convergence.py` 控制台“相对误差（按量）”同口径逐项打印（理论值为 0 的 `V-003 M_max/V_min` 列绝对误差），打印值与 `verification_report.json`、`docs/03` §4.2/§10.3 一致；
- **极值口径**：`verification_report.json` 的 `fem_extrema` 对 `theory`，非零理论项按 `|FEM−理论|/|理论|`；
  理论值为 0 的项（V-003 的 `M_max`、`V_min`）按绝对误差 ≤ 1e-6（浮点舍入量级）；
- **`meta.error` 点态口径**：`rel_err_V` / `rel_err_M` / `rel_err_sigma` 按参考解数组最大绝对值归一，上界列对两者均成立；
- 挠度点态 `rel_err_w` 不受上表上界约束（V-001 为四次曲线，三次 Hermite 插值误差为 `1.901e-7`，对应下表的 `O(h⁴)` 收敛；
  V-002、V-003 的 `rel_err_w` 分别为 `3.313e-12`、`2.351e-11`）。

单元加密收敛（探针网格 401 点，`rel_err_w` 为挠度相对误差）：

| 单元数 | h_max | V-001 rel_err_w | 误差阶 p | V-002 rel_err_w | V-003 rel_err_w |
|---:|---:|---:|---:|---:|---:|
| 2 | 10 | 1.250e-02 | — | 4.80e-16 | 4.80e-16 |
| 4 | 5 | 7.813e-04 | 4.00 | 1.28e-15 | 2.17e-14 |
| 8 | 2.5 | 4.883e-05 | 4.00 | 1.30e-14 | 1.13e-13 |
| 16 | 1.25 | 3.042e-06 | 4.00 | 4.88e-13 | 4.99e-12 |
| 32 | 0.625 | 1.901e-07 | 4.00 | 3.31e-12 | 2.35e-11 |
| 64 | 0.3125 | 1.188e-08 | 4.00 | 1.32e-11 | 3.61e-10 |

注：上表 V-001~V-003 的误差为单元加密收敛研究（`n_elements = 2~64`，401 点探针网格）结果；
默认 32 单元时对应行（`n_elements=32`）即第 5 节上表的实测值，`verification_report.json` 重跑须逐字段一致。

结论：
- V-001 四次挠度曲线由三次 Hermite 单元插值，误差 `O(h⁴)`，实测收敛阶 `p=4.00`；
  M/V/σ 与极值在节点上精确（误差为浮点舍入量级）；
- V-002、V-003 解析解为分段三次多项式，集中力作用点布置节点后节点解精确，
  误差为机器精度量级（1e-16~1e-10，随网格加密的舍入累积略有上升，不计算误差阶）。

## 6. D3 外部进程调用（AppBeamBridge `-nogui`）验证

`plugin_core` 的 `BeamSolverDriver` 以外部进程调用求解器，约定为：

```text
工作目录 = 仓库根目录（含 model_solver/solve.py）
命令     = python model_solver/solve.py --in <req.json> --out <res.json>
```

- `--in` / `--out` 为相对路径时按工作目录解析；`solver.method` 完全由 `req.json` 决定（缺省 `analytic`，FEM 传 `beam_fem`），求解器不读取界面状态。
- 与驱动同构的本地验收脚本（不依赖 Qt / FastCAE，cwd=仓库根目录、相对路径调用 `solve.py`）：

```bat
python model_solver/verify_driver_call.py --out out/d3_driver_check.json
```

验收项与实测结果（2026-12-22，12/12 通过，报告见 `out/d3_driver_check.json`）：

| 编号 | 场景 | 期望与实测 |
|---|---|---|
| DC-01/02 | `fixtures` 简支均布、跨中集中力（`analytic` 缺省） | 退出码 0；与 `fixtures/res_*.json` 逐字段一致（忽略 `elapsed_ms`） |
| DC-03 | 悬臂梁端部集中力 V-003（`analytic`） | 退出码 0；`M_min=-PL=-1.0e6`、`w_max=PL³/(3EI)=0.347222 m`、`sigma_max=PL/W=31.25 MPa`、`V_max=P`、`V_min=0`；`V` 序列恒 `P`（集中力作用点取左极限），`V_min=0` 位于自由端外侧突变另一侧，`extrema` 附 `V_max_x=0`、`V_min_x=L`（BUG-023 整改，取值按本节不变） |
| DC-04/05 | `beam_fem` 简支均布 / 跨中集中力 | 退出码 0；`meta.solver=beam-fem-eb2-v1`；`rel_err_w` 分别 1.90e-7、3.31e-12，`rel_err_M_max`、`rel_err_sigma_max` ≤ 3.4e-12 |
| DC-06 | `beam_fem` 悬臂端部集中力 V-003 | 退出码 0；`rel_err_w=2.35e-11`、`rel_err_sigma_max=2.95e-11`、M/w/σ 极值相对偏差 ≤ 3.0e-11、`rel_err_V_extrema=4.545e-11`（V 极值上界 ≤ 6e-11，与 §5 表 V-003 行一致；O-MS-03 对齐） |
| DC-07 | 目录 / 文件名含空格与中文 | 退出码 0，正常写出 `res.json` |
| DC-08 | 坏 JSON | 退出码 2，顶层 `ok=false`、`error.code=E_INVALID_JSON`、`results=[]` |
| DC-09 | `bridge.type=continuous` | 退出码 2，`E_UNSUPPORTED_TYPE` |
| DC-10 | 部分工况失败（LC2 `x=25 > L`） | 退出码 2，LC1 仍成功保留，LC2 为 `E_INVALID_LOAD_X`；顶层 `ok=false`（无顶层 `error`）、`results` 非空含成功工况，后处理按部分失败仅跳过 LC2 并导出 LC1（退出码 2） |
| DC-11 | 请求文件缺失（直接调 `solve.py`） | 退出码 2，顶层 `E_INVALID_JSON`（中文说明“无法读取请求文件”） |
| DC-12 | 输出目录不存在 | 退出码 3，stderr 输出中文可读提示 `[solve.py] 运行异常: 无法写出结果文件 <路径>：目标目录不存在或无法访问，请先创建输出目录后重试（errno=2）`，不产生半成品 `res.json` |

### 6.1 真实 `AppBeamBridge.exe -nogui` 实跑结果（2026-12-22，18/18 通过）

在本机用 FastCAE 源码 + VS（MSVC 14.51 / v145）+ Qt 5.14.2 msvc2017_64 构建出 `AppBeamBridge.exe`、`FITKCore.dll`、`FITKAppFramework.dll` 后，按 `plugin_core` 约定的调用方式实跑以下矩阵，全部通过（JSON 报告留存于课程设计交付材料：`D3_AppBeamBridge_exe_验证报告_黄训涛.json`）：

| 编号 | 场景（工作目录 = 仓库根目录，相对路径） | 实测结果 |
|---|---|---|
| A1/A2 | `fixtures` 简支均布、跨中集中力（`analytic` 缺省） | 退出码 0；`out/*.json` 与 `fixtures/res_*.json` 逐字段一致（忽略 `elapsed_ms`） |
| A3 | 悬臂端部集中力 V-003（`analytic`） | 退出码 0；`M_min=-1.0e6 N·m`、`w_max=0.347222222 m`、`sigma_max=31.25 MPa` |
| A4 | V-003（`beam_fem`，32 单元） | 退出码 0；`meta.solver=beam-fem-eb2-v1`、`rel_err_w=2.35e-11`、`rel_err_sigma_max=2.95e-11` |
| A5/A6 | fixtures 均布 / 跨中（`beam_fem`，32 单元） | 退出码 0；`rel_err_w` 分别 1.90e-7、3.31e-12，`rel_err_M_max` ≤ 3.40e-12 |
| B1 | `req.json` 语法错（控制器预检，不启动求解器、不产出 `res.json`） | 退出码 2，stderr 含 `req.json 解析失败` |
| B2 | `bridge.type=continuous` | 退出码 2，`res.json` 顶层 `E_UNSUPPORTED_TYPE` |
| B3 | 部分工况失败（LC2 `x=25>L`） | 退出码 2；LC1 仍成功，LC2 为 `E_INVALID_LOAD_X` |
| B4 | 请求文件不存在 | 退出码 3，stderr 含 `请求文件不存在` |
| B5/B6 | `-workdir` 无效 / 错误 cwd 且未指定 `-workdir` | 退出码 3，stderr 含 `找不到求解脚本 model_solver/solve.py` |
| B7/B8 | 错误 cwd + `-workdir <repo>` 或环境变量 `BEAMBRIDGE_WORKDIR=<repo>` | 退出码 0，结果正确 |
| B9/B10 | 结果目录不存在 / 无法创建（`Z:`） | B9 自动 `mkpath` 后退出码 0；B10 退出码 3，stderr 含 `无法创建结果目录` |
| B11 | `python` 不在 `PATH` | 退出码 3，stderr 含 `求解进程启动失败或超时（python 不可用）。` 与 `求解进程未能正常执行（状态码 -3）` |
| B12 | 重复工况 id（`[{LC1,q:-5},{LC1,q:10000}]`，含首个工况失败） | 退出码 2；两条 LC1 均失败（依次为 q 非法、id 重复），错误码 `E_INVALID_VALUE` |
| 附加 | `python` 指向立即以 9009 退出的占位符（模拟 WindowsApps 商店别名） | 退出码 3，stderr 含 `求解器未生成结果文件 res.json（求解器退出码 9009）`（与源码复核预期一致） |
| GUI | 不带 `-nogui`、`-workdir <repo>` 启动 | 进程 3 s 后仍存活（未做界面交互，窗口由主程序自测覆盖） |

调用细节备注：`-in` / `-out` / `-workdir` 的相对路径均按**工作目录（`-workdir` 或自动找到的仓库根目录）**解析，而不是按启动 exe 时的 shell 当前目录；从仓库外调用时请传相对仓库根的路径或绝对路径。

## 7. 自测清单

```bat
python -m unittest discover -s tests
python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json
python model_solver/solve.py --in fixtures/req_simple_midpoint.json --out out/res.json
python model_solver/verify_convergence.py
python model_solver/verify_driver_call.py --out out/d3_driver_check.json
python model_solver/verify_regression.py --out out/d4_solver_regression.json
python model_solver/verify_d5_numeric.py --out out/d5_numeric_report.json
python model_solver/test_bug023_cantilever_tip.py -v
```

`beam_fem` 请求示例：

```json
{
  "schema_version": "1.0",
  "bridge": {"type": "simply_supported", "L": 20.0, "b": 0.3, "h": 0.8, "E": 3.0e10, "nu": 0.2},
  "cases": [{"id": "LC1", "kind": "uniform", "q": 10000.0}],
  "solver": {"method": "beam_fem", "n_points": 101}
}
```

## 8. 已知边界与后续计划

- v1.0 仅支持 `simply_supported` / `cantilever` 与 `uniform` / `point`；`continuous` 预留，仍返回 `E_UNSUPPORTED_TYPE`（退出码 2）。
- 采用 Euler-Bernoulli 梁（忽略剪切变形）、线弹性小变形；`nu` 不参与弯曲梁计算（契约预留）。
- 默认网格 32 单元；集中力靠近节点（< 5% 单元长度）时走一致等效节点力分支，精度随网格加密提高。
- 后续可扩展：`continuous` 连续梁（多跨支座约束）、变截面/多工况组合、VTK 输出单元级内力场、与 `tests/` 的 `beam_fem` 专项用例联动（建议杨喆在 `tests/` 中新增 `method=beam_fem` 的 V-001~V-003、误差字段与收敛字段校验）。

## 9. D5 数值正确性验证矩阵（2026-12-22）

复现命令（仅标准库，约 1 分钟；建议 `-X utf8` 或先 `set PYTHONUTF8=1` 以保证中文输出）：

```bat
python model_solver/verify_d5_numeric.py --out out/d5_numeric_report.json
```

覆盖与实测结果（`main` @ `448e079`，本机 2026-12-22；总计 **116/116 通过**）：

| 类别 | 检查内容 | 判据 | 实测 |
|---|---|---|---|
| 报告可复现 | `verify_convergence.py` 重跑对比 `model_solver/verification_report.json` | JSON 与字节均一致 | 1/1（当次 16868 字节逐字节一致；BUG-023 后报告为 16919 字节，2026-12-23 在 `main @ 86f557a` 复跑仍逐字节一致） |
| V-001~V-003 标准算例 | analytic / beam_fem 对闭式解极值、极值位置；FEM 与 analytic 同网格数组；`meta.error` 与 `meta.convergence` 字段；V-001 收敛阶 | 非零极值相对误差 ≤1e-6、零值绝对误差 ≤1e-6；数组 ≤1e-4；p=4±0.15 | 13/13；analytic 极值 ≤5.12e-12，FEM 极值 ≤4.55e-11，数组 ≤1.90e-7，V-001 p=4.000~4.005 |
| `n_points` 扫描 | 5/11/33/101/401/1001/10001 × V-001~V-003 × analytic/beam_fem | 退出码 0、数组长度=n_points、端点 0/L、极值与数组判据同上 | 63/63；极值最差 analytic 5.12e-12 / FEM 4.55e-11，数组最差 1.91e-7 |
| 集中力位置边界 | 简支 16 处、悬臂 17 处：`x=0/1e-12/2e-11/2.1e-11/1e-6/1e-3/0.01/4/10/10.01/19.99/…/L` | 对闭式解与 FEM-analytic 用特征量归一混合容差 ≤1e-6；数组 ≤1e-4；支座容差内零内力严格为 0；`meta.error` <1e-2 且无 `rel_err=1` | 33/33；`meta.error` 按自身极小参考归一最大 **4.624e-3**（悬臂 `x=2.1e-11` 的 w，属极小响应归一放大，README §4.2 已说明），无 `rel_err=1`；容差内全为 0 |
| 非法边界 | `n_points=4/10002`；简支/悬臂 `x=-1e-12/L+1e-12` | `n_points` 越界 rc=2 顶层 `E_INVALID_VALUE`；`x` 越界 rc=2 工况级 `E_INVALID_LOAD_X` | 6/6 |

说明：
- 标准算例与 `n_points` 扫描沿用规格书 QG-02 口径（极值相对误差 ≤1e-6、数组 ≤1e-4、p=4±0.15）；
- 位置边界在极小 `x`（如 `2.1e-11 m`）时响应仅 `1e-6 N·m` 量级且输出按 12 位小数舍入，
  按“自身极小参考值”归一的相对误差会被放大（如悬臂 `w` 的 `4.6e-3`），故边界判据改用同量纲
  特征量归一的混合容差，并同时记录 `meta.error` 不得出现 100%；
- 上述为 2026-12-22 D5 集中测试数值专项的求解器侧证据，`out/d5_numeric_report.json` 为本机输出（不入库，可按命令重生成）。
- D7 定稿复跑（2026-12-23，最终 `main @ 86f557a`）：`verify_d5_numeric.py` 仍 **116/116 PASS**，`verification_report.json` 16919 B 逐字节一致（sha256 `2a74acf5…`）。

## 10. BUG-023（#86）整改：悬臂自由端集中力 V_min 与位置一致（2026-12-23）

**口径确认**（遵循 `docs/data_contract.md` v1.0 与本文 DC-03，不改动既有取值）：

- 集中力作用点处 `V` 取**左极限** ⇒ 悬臂自由端集中力（`cantilever_tip`，`P` 作用于 `x=L`）的 `V` 序列 11 点恒为 `P=50000 N`（`V(L)=P` 为左极限，正确）；
- `extrema` 同时计入集中力/支反力**两侧突变** ⇒ `V_max = P`、`V_min = 0`（README DC-03 取值不变；`V_min=0` 位于自由端外侧 `x=L` 的突变另一侧，不是 `x=0` 采样点）；
- 问题根因：采样序列按左极限取值，`V_min=0` 不出现在序列中，`post_export` 摘要/SVG 用采样点 `x[argmin(V)]` 定位，把 `0` 错标到 `x=0.00 m`，与 `V[0]=50000` 矛盾。

**整改（仅 `model_solver/`，向后兼容只增字段）**：

- `solve.py`（解析基线）与 `beam_fem.py`（FEM）在内部极值中统一定义 `V_max_x`、`V_min_x`（精确位置，`V` 多处取值取最靠左位置）；
- 输出时仅当「采样序列无法体现该 V 极值」（序列极值与 `extrema.V_max/V_min` 相差超过 `1e-9` 相对容差）才在 `extrema` 中附加可选字段 `V_max_x` / `V_min_x`：
  | 工况 | 触发 | `V_max_x` | `V_min_x` | 说明 |
  |---|---|---:|---:|---|
  | 悬臂自由端集中力 `cantilever_tip`（`analytic`/`beam_fem`） | 是 | `0.0` | `L`（20.0） | `V_min=0` 只在自由端外侧突变另一侧，位置标到 `x=L` |
  | 其余工况（简支均布/跨中、悬臂均布、悬臂偏心集中力、支座零内力等） | 否 | 不输出 | 不输出 | 序列可体现 V 极值，输出与既有 fixtures 逐字段一致 |
- `post_export` 已读取可选 `V_max_x`/`V_min_x`（`post_export/results.py`）：修复后 `LC3_summary.txt` 为 `V_min = 0 N @ x = 20.00 m（突变另一侧约定值，README DC-03）`，`LC3_V.svg` 标注 `V_min = 0 N @ x = 20.00 m（突变另一侧约定值，README DC-03）`，不再出现 `x = 0.00 m` 的自相矛盾（`post_export` 侧已由协同人王嘉程 PR #91 同步：摘要/SVG 优先采用 `extrema` 位置字段，不再加“（采样点）”；旧 `res.json` 无该字段时按采样点兜底并注明“位置未提供（突变另一侧约定值，README DC-03）”）；
- 回归单测：`python model_solver/test_bug023_cantilever_tip.py -v`（覆盖 `analytic`/`beam_fem` 的 `V_min`、`V_min_x`、`V` 序列左极限、非触发工况 fixtures 不变）；
- 影响范围：`res.json` 仅 `cantilever_tip` 类工况的 `extrema` 新增 2 个可选字段；`V` 数组、`M/w/sigma`、`meta.error/convergence`、既有 fixtures 与 `verification_report.json` 的误差数值均不变（报告因 V-003 的 `fem_extrema` 含新增位置字段已同步重生成，仍可逐字节复现）。

**同批观察项闭环**：

- O-01：输出目录不存在/无法写出时退出码 3，stderr 改为中文可读提示（保留 `errno` 数值，不再暴露 `[Errno 2] No such file...` 英文异常）；请求文件读取失败的中文提示同步整改；
- O-MS-02：本文 §3 已补「请求文件顶层非对象（`[]`/`"x"`/`5`）同样归 `E_INVALID_JSON`」；
- O-MS-03：本文 §6 DC-06 已与 §5 表对齐（M/w/σ 极值 ≤ 3.0e-11，`rel_err_V_extrema` 实测 4.545e-11 ≤ 6e-11）。

## 11. D7 定稿核对（2026-12-23，最终 `main @ 86f557a`）

- 数据文件：`model_solver/verification_report.json`（`verify_convergence.py` 生成，16919 B，sha256 `2a74acf5…`）在最终 `main @ 86f557a` 上重跑逐字节一致；`verify_d5_numeric.py` **116/116 PASS**（报告可复现 1/1、标准算例 13/13、`n_points` 63/63、位置边界 33/33、非法边界 6/6）。
- 打印口径修正：`verify_convergence.py` 控制台“相对误差（按量）”改为逐项 `|FEM−理论|/|理论|`（理论为 0 的 `V-003 M_max/V_min` 列绝对误差），与 `docs/03` §4.2/§10.3 及本文 §5 表口径一致；JSON 字段与字节均未变（16919 B 逐字节一致）。
- 03 章节映射（交 03 定稿）：见 `output/D7_03报告_工程计算正确性验证_最终稿_黄训涛.md`——图 1 = `model_solver/evidence/d5_numeric/figures/fig1_v001_convergence.png`（V-001 收敛双对数），图 2 = `model_solver/evidence/d5_numeric/figures/fig2_position_boundary.png`（集中力位置边界归一误差）；03 §4.2 主表对应最终稿表 1，§10.3 对应表 2。
- 复现命令：

```bat
python model_solver/verify_convergence.py --out out/verification_report.json
python model_solver/verify_d5_numeric.py --out out/d5_numeric_report.json
python model_solver/verify_driver_call.py --out out/d3_driver_check.json
python model_solver/verify_regression.py --out out/d4_solver_regression.json
```

- 现场演示快速命令（约 3 s，无参数）：`python model_solver/verify_convergence.py`，输出 V-001~V-003 按量相对误差表与 2~64 单元收敛表（关键值：V-001 `rel_err_w=1.901e-07`、收敛阶 `p=4.00`；V-003 `V_max` 相对误差 `4.545e-11`、`M_max` 绝对误差 `4.911e-07`）。


## 12. 多工况线性叠加 `combinations` 与 `meta.plot_points`（2026-12-23，向后兼容只增）

- 请求可选顶层 `combinations: [{"id","name"?,"terms":[{"case","factor"}]}]`（详见 `docs/data_contract.md` §2.1）。校验：`id` 合法且不与工况/其他组合重复、`terms` 非空、`case` 引用已存在工况、`factor` 有限数值（拒绝 bool/字符串）；非法返回顶层 `E_INVALID_VALUE`/`E_MISSING_FIELD`、退出码 2、`results=[]`。
- 求解：弹性小变形线性叠加。`analytic` 按 `factor` 缩放各工况闭式解后求和（`_eval_terms_fields`）；`beam_fem` 将叠加荷载合并为一次多荷载有限元求解（`beam_fem.solve_fem_terms`：`build_mesh_multi` 插点/节点荷载/单元内荷载、`_assemble_terms` 总体刚度与等效节点力、`_element_forces_multi` 内力回代、`_eval_point_multi` 采样、`compute_extrema_multi` 精确极值，含悬臂自由端节点集中力右侧 `V` 极限）。组合结果按定义顺序追加到 `results` 末尾：`meta.solver="superposition-v1"`、`meta.combined=true`、`meta.base_solver`、`meta.terms`，FEM 另带 `meta.error`（相对解析叠加参考解）。
- 精确极值 `_combined_extrema_analytic`：按集中力位置分段（每段 M 二次、V 线性、w 光滑），端点/二次顶点/集中力两侧 V 极限/端部右侧约定 + 黄金分割求 w 极大；组合依赖工况失败时该组合 `ok=false, error.code="E_COMBINATION_BASE_FAILED"`，任一失败退出码 2。
- 偏置集中力与网格外极值：`solve_case`/`_solve_combination` 经 `_attach_plot_points` 写 `meta.plot_points`——集中力处左/右极限两条（x 相同、M/w/σ 连续、V 差 P）与不在等距网格上的极值点（M_max/M_min/w_max）；此时 `extrema` 附加 `sigma_max_x`（=|M|max 位置）。`x/M/V/w/sigma` 采样数组不插点，CSV 不变；关键点全在网格上时不输出 `plot_points`（既有 fixtures 逐字段一致）。
- 回归：`tests` 新增 `TestCombinationAndPlotPoints` 7 条（偏置集中力 x=7 尖角/突变/极值点、网格对齐不输出、analytic/FEM 叠加与理论闭式逐点一致、系数 0.5/2.0、悬臂 q+端部 P、非法组合校验、依赖工况失败隔离）；全量 `tests` 68/68。

## 13. 部分失败语义说明（RV04 交叉测试反馈，2026-12-25）

- 单工况失败时 `solve.py` 仍写 `res.json`：顶层 `ok=false`（无顶层 `error`）、`results` 含成功与失败工况、进程退出码 2；这是既有契约语义，**求解器输出不变**。
- 后处理（`post_export` / 原生结果加载）已改为识别该形态：跳过失败工况、继续导出成功工况（退出码 2），不再整批拒绝。端到端回归见 `tests/test_contract.py::test_partial_failure_post_export_exports_good_case`。
