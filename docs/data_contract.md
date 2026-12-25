# 数据契约（data_contract v1.0）

本文件冻结梁桥求解链路各模块之间的输入输出格式。**接口一旦冻结，改字段/改单位/改符号必须走 PR 并在群里通知全员**；否则界面（马法镇）、后处理（王嘉程）、测试（杨喆）的工作都要返工。

适用范围：`ui_params`（产出 `req.json`）→ `model_solver`（读取 `req.json`，产出 `res.json`）→ `post_export`（读取 `res.json`）→ `tests`（读两份文件做校验与理论对比）。

## 1. 单位与坐标、符号约定

| 项目 | 约定 |
|---|---|
| 长度 | m（跨径 `L`、截面宽 `b`、截面高 `h`、坐标 `x`） |
| 力 | N（集中力 `P`）；线荷载 N/m（均布荷载 `q`） |
| 弹性模量 / 应力 | Pa（`E`、`sigma`） |
| 弯矩 | N·m |
| 坐标 | `x` 从梁左端起算，`x = 0` 为左端，`x = L` 为右端 |
| 荷载方向 | `q`、`P` 填正数即表示**竖直向下**；求解器内部按向下加载处理 |
| 挠度 `w(x)` | **向下为正**，单位 m |
| 弯矩 `M(x)` | **使梁下缘受拉（下凸、正弯矩）为正**，单位 N·m |
| 剪力 `V(x)` | `V = dM/dx`（左端向上、右侧向下剪切为正），集中力/支反力作用点处取**左极限**，极值同时计入突变两侧 |
| 应力 `sigma(x)` | 截面下缘弯曲正应力，拉为正：`sigma = M / W`，其中 `W = b*h^2/6`，`I = b*h^3/12`，单位 Pa |

理论校核基准（`tests` 用，`solve.py` 的首版解析实现也应满足）：

- 简支梁全跨均布 `q`：`M_mid = qL²/8`，`w_mid = 5qL⁴/(384EI)`，反力 `qL/2`
- 简支梁跨中集中力 `P`：`M_mid = PL/4`，`w_mid = PL³/(48EI)`
- 悬臂梁自由端集中力 `P`：`M_fixed = -PL`，`w_free = PL³/(3EI)`

## 2. 请求文件 `req.json`

```json
{
  "schema_version": "1.0",
  "project": "SPQ-2026-G08 梁桥受力分析",
  "bridge": {
    "type": "simply_supported",
    "L": 20.0,
    "b": 0.3,
    "h": 0.8,
    "E": 30000000000.0,
    "nu": 0.2
  },
  "cases": [
    { "id": "LC1", "name": "全跨均布", "kind": "uniform", "q": 10000.0 },
    { "id": "LC2", "name": "跨中集中力", "kind": "point", "P": 100000.0, "x": 10.0 }
  ],
  "solver": { "method": "analytic", "n_points": 11 },
  "meta": { "author": "member2", "note": "界面生成的示例" }
}
```

字段说明（`*` 为必填）：

| 字段 | 类型 | 约束 |
|---|---|---|
| `schema_version`* | string | 固定 `"1.0"` |
| `bridge.type`* | string | v1.0 支持 `"simply_supported"`（简支，左端 x=0 铰支、右端 x=L 滚支）、`"cantilever"`（悬臂，x=0 固端、x=L 自由端）；`"continuous"` 为 v1.1 预留，当前应返回 `E_UNSUPPORTED_TYPE` |
| `bridge.L`* | number | `L > 0`，m |
| `bridge.b`* / `bridge.h`* | number | 均 `> 0`，m |
| `bridge.E`* | number | `> 0`，Pa |
| `bridge.nu` | number | `0 <= nu < 0.5`，可省略（弯曲梁单元公式不用 ν，保留字段给后续扩展） |
| `cases`* | array | 至少 1 项；`id` 在文件内唯一，长度 1~16，仅字母/数字/下划线/短横线 |
| `cases[].kind`* | string | `"uniform"`（全跨满布于该跨）或 `"point"` |
| `cases[].q` | number | `kind=uniform` 必填，`q > 0`，N/m，向下为正 |
| `cases[].P` | number | `kind=point` 必填，`P > 0`，N，向下为正 |
| `cases[].x` | number | `kind=point` 必填，`0 <= x <= L`，m |
| `solver.method` | string | 缺省 `"analytic"`；后续 FEM 可传 `"beam_fem"` |
| `solver.n_points` | integer | 缺省 `101`，`5 <= n_points <= 10001`；输出在 `[0, L]` 上等距采样（含两端点） |
| `combinations` | array | **可选（v1.0 向后兼容扩展）**：多工况线性弹性叠加（荷载组合），见 §2.1 |
| `meta` | object | 任意透传，不参与计算 |

### 2.1 可选荷载组合 `combinations`（线性叠加）

弹性小变形问题满足叠加原理：组合结果 = `Σ factor × (被叠加工况结果)`。`combinations` 缺省或为空数组时行为与原契约完全一致（`res.results` 只含 `cases` 的工况）。

```json
"combinations": [
  { "id": "COMB1", "name": "基本组合",
    "terms": [ { "case": "LC1", "factor": 1.0 }, { "case": "LC2", "factor": 1.0 } ] }
]
```

| 字段 | 类型 | 约束 |
|---|---|---|
| `combinations[].id`* | string | 1~16 位字母/数字/下划线/短横线；不可与 `cases[].id` 重复，也不可在组合间重复 |
| `combinations[].name` | string | 可选显示名 |
| `combinations[].terms`* | array | 非空；每项 `{"case": 已存在工况 id, "factor": 有限数值}`；`factor` 缺省 `1.0`，可为 0/负值 |

- `ui_params/req_cli.py --spec` 表单输入额外支持在 `combinations[]` 中用 `"expr": "LC1*1.0 + LC2*0.5"` 代替 `terms`（系数缺省 1.0；`+ , ， ; ；` 分隔）；生成的 `req.json` 始终规范化为 `terms` 形式。
- 每个组合在 `results` 末尾按定义顺序追加一条结果：`case_id = 组合 id`，`meta.solver = "superposition-v1"`、`meta.combined = true`、`meta.base_solver = "analytic-stub-v0" | "beam-fem-eb2-v1"`、`meta.terms = [{"case", "factor"}, ...]`；`beam_fem` 下还带 `meta.error`（相对解析叠加参考解）。数组 `x/M/V/w/sigma` 仍为 `n_points` 等距采样，`extrema` 为叠加后的精确极值。
- 组合依赖的工况未成功求解时：该组合结果 `ok=false`，`error.code = "E_COMBINATION_BASE_FAILED"`，其余结果继续；进程退出码仍为 2。
- 非法定义（引用不存在工况、id 重复、`terms` 为空、factor 非有限数值等）：请求级错误（顶层 `ok=false`，`E_INVALID_VALUE` / `E_MISSING_FIELD`，退出码 2）。

## 3. 结果文件 `res.json`

```json
{
  "schema_version": "1.0",
  "ok": true,
  "bridge": { "type": "simply_supported", "L": 20.0, "b": 0.3, "h": 0.8, "E": 30000000000.0, "nu": 0.2 },
  "results": [
    {
      "case_id": "LC1",
      "ok": true,
      "x": [0.0, 2.0, "..."],
      "M": [0.0, 180000.0, "..."],
      "V": [100000.0, 80000.0, "..."],
      "w": [0.0, 0.00486, "..."],
      "sigma": [0.0, 5625000.0, "..."],
      "extrema": {
        "M_max": 500000.0, "M_max_x": 10.0,
        "M_min": 0.0, "M_min_x": 0.0,
        "V_max": 100000.0, "V_min": -100000.0,
        "w_max": 0.0542535, "w_max_x": 10.0,
        "sigma_max": 15625000.0
      },
      "meta": { "solver": "analytic-stub-v0", "elapsed_ms": 3, "n_points": 11, "warnings": [] }
    }
  ],
  "meta": { "generated_by": "model_solver/solve.py", "contract_version": "1.0" }
}
```

约定：

- `x`、`M`、`V`、`w`、`sigma` 均为长度相同的数值数组，长度等于实际 `n_points`；数组元素顺序与 `x` 递增一致。
- `extrema` 按梁全长 `[0, L]` 上的**精确极值**给出（不限于采样点）：
  - `M_max` / `M_max_x`：最大弯矩及位置；`M_min` / `M_min_x`：最小弯矩（可为负）及位置；多处取值时取**最靠左**的位置。
  - `V_max` / `V_min`：剪力最大值、最小值（含集中力/支反力两侧突变值）。
  - `V_max_x` / `V_min_x`（可选位置字段，v1.0 向后兼容扩展）：仅当 V 极值只存在于集中力/支反力突变另一侧、采样序列无法体现时由 `solve.py` 附加输出；如悬臂自由端集中力 `cantilever_tip`：`V_max=50000, V_max_x=0.0, V_min=0, V_min_x=20.0`（`V` 序列取左极限恒 50000，`V_min=0` 为突变另一侧约定值，按 `model_solver/README.md` DC-03）；未输出该字段时位置按采样点说明。不改变既有 9 个字段与取值口径。
  - `w_max` / `w_max_x`：最大竖向位移（按向下为正取最大）及位置。
  - `sigma_max`：全梁 `max(|sigma(x)|)`，Pa。
  - `sigma_max_x`（可选位置字段，v1.0 向后兼容扩展）：当 `|M|` 极值位置不在采样网格上（结果带 `meta.plot_points`）时由 `solve.py` 附加输出，等于 `|M|max` 所在位置（`M_max_x` 或 `M_min_x`）；未输出时后处理按采样点 `|sigma|` 最大处确定。
- `meta.plot_points`（可选绘图关键点数组，v1.0 向后兼容扩展）：不改变 `x/M/V/w/sigma` 等距采样数组与 CSV；每项 `{"x","M","V","w","sigma"}`，用于补入曲线绘制：
  - 偏置集中力作用点给出**左/右极限两条**（`x` 相同、`M/w/sigma` 连续、`V` 相差 `P`），使弯矩图在集中力处呈真实尖角、剪力图呈突变陡线；
  - 给出不在采样网格上的极值点（如 `w_max_x`、`M_max_x`），使极值标记落在折线上；
  - 所有关键点均已落在采样网格上时**不输出该字段**（既有 fixtures 逐字段不变）。
- `meta.combined` / `meta.terms` / `meta.base_solver`：组合结果标记（见 §2.1）。
- 单个工况出错时：该条结果 `"ok": false`，给 `"error": {"code": "...", "message": "中文可读说明"}`，仍保留 `case_id`，其余工况继续计算；**只要有一个工况失败，进程退出码为 2**。
- 部分工况失败（单工况 `ok=false`、其余成功）：`res.json` 顶层 `"ok": false`（**不带顶层 `error`**），`results` 非空且同时含成功与失败工况。后处理（`post_export` 与 FastCAE 原生结果加载）**不得整批拒绝**，应跳过失败工况、继续导出/展示成功工况（后处理退出码 2）。
- 整份请求无法解析或 `bridge` 缺失等全局错误：`res.json` 顶层 `"ok": false`，带 `"error"`，`results` 为 `[]`，退出码 2；无法写出结果文件时退出码 3。后处理仅在顶层 `ok=false` 且 `results` 为空、带顶层 `error` 或无任何成功工况时整批拒绝（`E_TOP_LEVEL_NOT_OK`）。
- 错误码：`E_INVALID_JSON`（JSON 语法错，或请求文件顶层不是 JSON 对象）、`E_MISSING_FIELD`、`E_INVALID_VALUE`、`E_INVALID_LOAD_X`（集中力位置越界）、`E_UNSUPPORTED_TYPE`、`E_SOLVER_ERROR`、`E_COMBINATION_BASE_FAILED`（组合依赖工况失败，仅出现在该组合结果的 `error.code`）。
- 退出码：`0` 全部成功（文字说明以可读输出为准，脚本按退出码与 `ok` 字段判断）；`2` 输入校验失败；`3` 运行/写出异常。
- 新增字段必须向后兼容（只增不改不删）；`schema_version` 在破坏性变更时升级为 `1.1`。

## 4. 命令行入口（所有模块对外的唯一调用方式）

```text
python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json [--vtk out/res.vtu]
```

- 不启动 FastCAE 界面也能独立运行，这是并行开发与自动化测试的基础。
- FastCAE 侧 `BeamSolverDriver` 通过外部进程驱动调用同一条命令，只认 `req.json` / `res.json`，不直接依赖求解器内部函数。
- 王嘉程的 `post_export` 只读 `res.json` 与 `req.json`，不依赖求解器内部数据结构；杨喆的测试直接 import 或子进程调用本入口。

## 5. 样例文件（只读，全员以它们为准）

| 文件 | 说明 |
|---|---|
| `fixtures/req_simple_uniform.json` | 简支梁 `L=20 m`、`b=0.3 m`、`h=0.8 m`、`E=30 GPa`，工况 `LC1` 全跨均布 `q=10000 N/m`，`n_points=11` |
| `fixtures/res_simple_uniform.json` | 与上面对应的应有输出（由 `solve.py` 生成并以闭式解核对），供界面/后处理先开发占位、测试做对比 |
| `fixtures/req_simple_midpoint.json` | 同梁，工况 `LC2` 跨中集中力 `P=100000 N`，`x=10 m` |
| `fixtures/res_simple_midpoint.json` | 上面对应结果 |

> 修改 `fixtures/` 下任何文件都要走 PR 并通知全员；后处理与测试若发现样例数据与 `docs/data_contract.md` 不一致，以契约为准并立刻在群里说明。
