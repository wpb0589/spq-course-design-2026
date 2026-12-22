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
| `verification_report.json` | `verify_convergence.py` 生成的 V-001~V-003 验证报告样例（供测试报告/汇报引用，可重新生成） |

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
- `solver.n_points` 支持 `5 ~ 10001`（在 `[0, L]` 上等距采样，含两端点）。
- 求解方法由 `req.json` 的 `solver.method` 选择：

| `solver.method` | 说明 | `meta.solver` |
|---|---|---|
| `analytic`（缺省，契约默认） | 闭式解析解基线，保留作对照；输出与 `fixtures/res_*.json` 完全一致（仅 `elapsed_ms` 不同） | `analytic-stub-v0` |
| `beam_fem` | 2 节点 Euler-Bernoulli 梁单元有限元内核，并在 `meta` 中写入误差与收敛数据 | `beam-fem-eb2-v1` |

> 说明：契约规定 `solver.method` 缺省为 `analytic`，因此缺省行为与 fixtures 基线不变；
> 需要有限元结果时在请求中传 `"solver": {"method": "beam_fem", "n_points": 101}`。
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
- 注意：`x=0` 或 `x=L` 作用于简支支座时按“荷载直接传入支座”处理，梁内零内力（与解析基线一致）。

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

默认 32 单元、`n_points=101` 时 FEM 极值与理论解对比（相对误差量级）：
- V-001 简支梁全跨均布：`M_max=qL²/8`、`w_max=5qL⁴/(384EI)`、`V=±qL/2` 相对误差 ≤ 4e-12；
- V-002 简支梁跨中集中力：`M_max=PL/4`、`w_max=PL³/(48EI)` 相对误差 ≤ 3e-12；
- V-003 悬臂梁自由端集中力：`M_fixed=-PL`、`w_free=PL³/(3EI)` 相对误差 ≤ 3e-11。

单元加密收敛（探针网格 401 点，`rel_err_w` 为挠度相对误差）：

| 单元数 | h_max | V-001 rel_err_w | 误差阶 p | V-002 rel_err_w | V-003 rel_err_w |
|---:|---:|---:|---:|---:|---:|
| 2 | 10 | 1.250e-02 | — | 4.80e-16 | 4.80e-16 |
| 4 | 5 | 7.813e-04 | 4.00 | 1.28e-15 | 2.17e-14 |
| 8 | 2.5 | 4.883e-05 | 4.00 | 1.30e-14 | 1.13e-13 |
| 16 | 1.25 | 3.042e-06 | 4.00 | 4.88e-13 | 4.99e-12 |
| 32 | 0.625 | 1.901e-07 | 4.00 | 3.31e-12 | 2.35e-11 |
| 64 | 0.3125 | 1.188e-08 | 4.00 | 1.32e-11 | 3.61e-10 |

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
| DC-03 | 悬臂梁端部集中力 V-003（`analytic`） | 退出码 0；`M_min=-PL=-1.0e6`、`w_max=PL³/(3EI)=0.347222 m`、`sigma_max=PL/W=31.25 MPa`、`V_max=P`、`V_min=0` |
| DC-04/05 | `beam_fem` 简支均布 / 跨中集中力 | 退出码 0；`meta.solver=beam-fem-eb2-v1`；`rel_err_w` 分别 1.90e-7、3.31e-12，`rel_err_M_max`、`rel_err_sigma_max` ≤ 3.4e-12 |
| DC-06 | `beam_fem` 悬臂端部集中力 V-003 | 退出码 0；`rel_err_w=2.35e-11`、`rel_err_sigma_max=2.95e-11`、极值相对偏差 ≤ 3.0e-11 |
| DC-07 | 目录 / 文件名含空格与中文 | 退出码 0，正常写出 `res.json` |
| DC-08 | 坏 JSON | 退出码 2，顶层 `ok=false`、`error.code=E_INVALID_JSON`、`results=[]` |
| DC-09 | `bridge.type=continuous` | 退出码 2，`E_UNSUPPORTED_TYPE` |
| DC-10 | 部分工况失败（LC2 `x=25 > L`） | 退出码 2，LC1 仍成功保留，LC2 为 `E_INVALID_LOAD_X` |
| DC-11 | 请求文件缺失（直接调 `solve.py`） | 退出码 2，顶层 `E_INVALID_JSON`（中文说明“无法读取请求文件”） |
| DC-12 | 输出目录不存在 | 退出码 3，stderr 输出 `[solve.py] 运行异常: ...`，不产生半成品 `res.json` |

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
