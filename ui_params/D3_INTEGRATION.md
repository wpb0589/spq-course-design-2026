# D3 主窗口集成接口（`ui_params/` 侧支持，R-002 / R-003）

> 适用：Issue #6 路线 A（`AppBeamBridge` 自写 Qt 表单 + 外部进程调用 `ui_params/req_cli.py`）。
> 边界：**校验规则只在 `ui_params/validator.py` 维护**，C++ 侧不重写；`ui_params` 只产出 `req.json`，不调用求解器、不写后处理输出。
> 本文档描述 `ui_params` 对主窗口提供的机器可读接口；主窗口 `plugin_core/` 的具体改动由组长在 `feat/app-ui-integration` 分支实施，结果展示仍调用独立 `post_export` 脚本。

## 1. 接口一览

| 接口 | 命令 | 用途 |
|---|---|---|
| 表单元数据 | `python ui_params/req_cli.py --form-spec` | stdout 输出 JSON：桥型/字段/工况类型/求解选项/预设/默认值/退出码，用于生成 Qt 表单控件，不在 C++ 硬编码字段清单 |
| 校验并导出 | `python ui_params/req_cli.py --spec <ui_form.json> --out <req.json> --report <report.json>` | 读取主窗口序列化的**表单原始 JSON**；校验通过才写 `req.json`；无论成功/失败都写机器可读报告 |
| 严格校验已有请求 | `python ui_params/req_cli.py --check <req.json> --report <report.json>` | 入口主要规则与 `model_solver/solve.py` 对齐（issue #7、#26，D4-02）：`schema_version` 必须为 `"1.0"`、`n_points` 仅 `int`、`L/b/h/E/nu/q/P/x` 仅 JSON 数值（任何字符串含空白串报 `E_INVALID_VALUE`、退出码 2）、`solver.method` 出现时仅 `analytic`/`beam_fem`（`null`/空白拒绝）；已知错误码分类与 solve 侧偏宽差异见 `STRICT_CHECK_DIFF.md` |
| 工况显示名映射 | `python ui_params/req_cli.py --case-map <req.json>` | stdout 输出 JSON：`id → 显示名`，供结果区把 `res.json` 的 `case_id` 显示为工况名（R-003） |

退出码（与 `solve.py` 外部进程驱动一致）：`0` 成功；`2` 输入校验失败或 JSON 无法解析（**不写出 / 不覆盖 `req.json`**）；`3` 写出 `req.json` / 报告失败等 I/O 异常（D4-03：校验失败且 `--report` 写出失败时返回 3，stderr 同时保留校验问题与报告写出错误）。
`--report` / `--case-map` 只读或只写辅助结果，不改变 `req.json` 的内容与契约。

## 2. 表单原始 JSON（`--spec` 输入，v1.0 已冻结）

> **接口状态：`--spec` v1.0 已冻结（2026-12-22，马法镇 ↔ 王鹏博）**。冻结范围：raw form JSON 输入结构、
> 合法/非法/解析异常的退出码与 stderr 格式、`--report` 报告字段，以及“失败不写/不覆盖 `req.json`”保证。
> 表单字段/约束与主窗口 Qt 表单逐项对照见 [`FORM_ALIGNMENT.md`](FORM_ALIGNMENT.md)。后续只允许向后兼容新增
> （新增字段/错误码需走 PR 并按 `docs/data_contract.md` 通知全员）。

与 `ui_params/presets.py` 的 `raw` 同构；**数值字段可传数字或数字字符串**，`schema_version` / `project` / `meta` / `solver` 可省略，由 `validate_form()` / `build_request()` 宽松解析并规范化（`n_points: "21"`、`11.0` → `int`）。示例见 `ui_params/examples/d3_form_strings.json`、`spec_valid_form.json`（合法，字符串数值 + 缺省 `schema_version`）与 `spec_invalid_common.json`（12 项混合错误）：

```json
{
  "bridge": {"type": "simply_supported", "L": "20", "b": "0.3", "h": "0.8", "E": "3e10", "nu": "0.2"},
  "cases": [
    {"id": "LC1", "name": "全跨均布", "kind": "uniform", "q": "10000"},
    {"id": "LC2", "name": "跨中集中力", "kind": "point", "P": "100000", "x": "10"}
  ],
  "solver": {"method": "analytic", "n_points": "21"}
}
```

`--spec` 路径下 `bridge` 仍必填且校验规则与界面一致（`L/b/h/E > 0`、`0 ≤ nu < 0.5`、`q/P > 0`、`0 ≤ x ≤ L`、`id` 1~16 位且唯一、`continuous` → `E_UNSUPPORTED_TYPE` 等）；问题一次性全部返回。

### 2.1 冻结行为（合法 / 非法 / 解析异常）

| 情形 | 退出码 | stdout | stderr / 文件行为 |
|---|---|---|---|
| 合法 raw form | `0` | `[OK] 已生成 <req.json>` + 摘要行 | stderr 为空；写出规范化 `req.json`（`schema_version="1.0"`、数值为 number、`n_points` 为 int）；`--report` 写 `ok=true`、`issues=[]`、`cases[]`、`case_map` |
| 校验失败（缺字段 / 取值越界 / 重复 id 等） | `2` | 空 | stderr：`[校验失败] <来源> 校验未通过（共 N 项问题）：` + 逐条 `  i. [E_CODE] <field>：<中文原因>`；**不写、不覆盖 `req.json`**；`--report` 写 `ok=false`、`exit_code=2`、`req_path=null`、全量 `issues[{field,code,message}]` |
| JSON 语法错误 / 非 UTF-8 编码 / 文件不可读或不存在 | `2` | 空 | stderr：`[校验失败] <来源> 无法解析（共 1 项问题）：` + `1. [E_INVALID_JSON] 全局：<中文原因>`，**无 Python traceback**；不写 `req.json`；`--report` 写 `issues[0].code="E_INVALID_JSON"` |
| 写出 `req.json` 或报告失败 | `3` | 空或部分 | stderr `[错误] 写出 … 失败：…`；不启动求解 |

冻结的错误分类与字段路径（`issues[].field` 可直接映射主窗口控件，详见 §4）：

| 非法类别 | `field` 示例 | 错误码 | 中文提示要点 |
|---|---|---|---|
| 缺必填字段 | `bridge`、`bridge.type`、`bridge.L/b/h/E`、`cases`、`cases[i].id/kind/q/P/x`、`solver.n_points` | `E_MISSING_FIELD` | “缺少 …” / “第 N 个工况缺少 …” |
| `L/b/h/E ≤ 0`、非数值/非有限 | `bridge.L/b/h/E` | `E_INVALID_VALUE` | “… 必须大于 0（单位 …），当前为 …” / “必须是数值/有限数值” |
| `nu` 越界 | `bridge.nu` | `E_INVALID_VALUE` | “泊松比 nu 必须满足 0 ≤ nu < 0.5” |
| `q ≤ 0` / `P ≤ 0` | `cases[i].q` / `cases[i].P` | `E_INVALID_VALUE` | “均布荷载 q 必须大于 0（N/m）” / “集中力 P 必须大于 0（N）” |
| `x` 越界 | `cases[i].x` | `E_INVALID_LOAD_X` | “集中力位置 x=… 超出梁长范围 [0, L]（m）” |
| `id` 格式错 / 重复 | `cases[i].id` | `E_INVALID_VALUE` | “只能为 1~16 位字母、数字、下划线或短横线” / “工况编号 id 重复：…（与第 N 个工况相同）” |
| 连续梁 / 非法枚举 | `bridge.type` / `cases[i].kind` / `solver.method` | `E_UNSUPPORTED_TYPE` / `E_INVALID_VALUE` | “连续梁 … 为 v1.1 预留，当前版本不支持”等 |
| `n_points` 非法 | `solver.n_points` | `E_INVALID_VALUE` | “采样点数 n_points 必须在 5~10001 之间” |
| 根节点非对象 | 全局（`field=""`） | `E_INVALID_JSON` | “请求内容必须是 JSON 对象” |

## 3. 表单元数据 `--form-spec`

stdout 仅输出一份 UTF-8 JSON（无额外提示文字），主要键：

| 键 | 内容 |
|---|---|
| `bridge_types[]` | `{value, label, hint, enabled}`；`continuous` 的 `enabled=false`，主窗口应将其置灰并显示 `hint` 中 v1.1 预留说明 |
| `bridge_fields[]` | `{key, label, unit, default, rule, placeholder, step, hint?}`，`key` 依次为 `L/b/h/E/nu`；默认值与 `form_spec.py` 同源 |
| `case_kinds[]` | `{value, label}`：`uniform` / `point` |
| `case_fields{}` | 表头与提示：`id/name/q/P/x` 的 `label`、`unit`、`rule` |
| `solver_methods[]` | `analytic` / `beam_fem` 选项与标签 |
| `solver_limits{}` | `n_points_min=5`、`n_points_max=10001`、`n_points_default=101`、`method_default="analytic"` |
| `numeric_limits{}` | `id_max_len=16`、`nu_max_exclusive=0.5` 等 |
| `presets{}` / `default_preset` | 5 个内置示例工况的 `title/description/raw` 与默认预设名，可用于“载入示例”与默认表单 |
| `raw_form.example` | 一份可直接序列化提交的 `raw` 示例 |
| `cli{}` / `report{}` | 命令模板、退出码、stderr 问题格式、报告字段清单 |

字段的基本必填/类型约束由元数据提供；**跨字段与枚举校验仍以 `--spec` 调用 `req_cli.py` 的结果为准**（例如 `x ≤ L` 随当前 `L` 变化、`q/P` 按 `kind` 分支、问题收集与中文提示），避免 C++ 与 Python 两套规则分叉。

## 4. 结构化报告 `--report`

`--spec` / `--preset` / `--check` 均可附加 `--report <path>`。成功与失败都会写出（I/O 写报告失败时退出码 3）；`req.json` 仍遵循“失败不写/不覆盖”。

成功示例（`--spec`）：

```json
{
  "schema_version": "1.0",
  "module": "ui_params",
  "mode": "export",
  "source": "ui_params/examples/d3_form_strings.json",
  "ok": true,
  "exit_code": 0,
  "req_path": "C:/.../out/req.json",
  "summary": "桥型：简支梁，L=20 m，截面 0.3×0.8 m，E=30000000000 Pa；工况 2 个；n_points=21；method=beam_fem",
  "issues": [],
  "cases": [
    {"id": "LC1", "name": "全跨均布", "display_name": "全跨均布", "kind": "uniform"},
    {"id": "LC2", "name": "", "display_name": "LC2", "kind": "point"}
  ],
  "case_map": {"LC1": "全跨均布", "LC2": "LC2"}
}
```

校验失败示例（`ok=false`、`exit_code=2`、`req_path=null`、`summary=null`、`cases=[]`、`case_map={}`）：

```json
{
  "schema_version": "1.0",
  "module": "ui_params",
  "mode": "export",
  "source": "out/ui_form.json",
  "ok": false,
  "exit_code": 2,
  "req_path": null,
  "summary": null,
  "issues": [
    {"field": "bridge.L", "code": "E_INVALID_VALUE", "message": "跨径 L 必须大于 0（单位 m），当前为 -5"},
    {"field": "cases[0].q", "code": "E_INVALID_VALUE", "message": "均布荷载 q 必须大于 0（N/m），当前为 0"}
  ],
  "cases": [],
  "case_map": {}
}
```

字段路径 `issues[].field` 与 `FIELD_RULES.md` / 界面控件一一对应，可直接驱动逐项高亮：

| `field` | 主窗口控件 |
|---|---|
| `bridge.type` / `bridge.L/b/h/E/nu` | 桥型下拉 / 对应输入框 |
| `cases[i].id/name/kind/q/P/x` | 工况表第 `i` 行的对应列 |
| `solver.method` / `solver.n_points` | 求解选项下拉 / 输入框 |
| `schema_version` 等顶层字段 | 表单全局错误区（`--spec` 表单路径通常不触发） |
| `""`（空路径，如坏 JSON `E_INVALID_JSON`） | 全局错误 / 状态栏 |

`stderr` 同时保留原有中文问题清单（`[校验失败] …（共 N 项问题）` + 逐条 `[E_CODE] field：message`），主窗口可直接显示，也可只解析 `--report`。`mode=check` 时 `req_path` 为被校验的 `req.json` 路径，语义与导出区分。

## 5. `id → 显示名` 映射（R-003）

`res.json` 不回传 `cases[].name`；`post_export` 的 CSV/SVG/摘要只用 `case_id`（其 README 已按实际实现修正，不宣称读取 `req.json` 显示工况名）。**主窗口在调用求解器前已持有 `req.json`（或导出报告）**，用下面任一方式拿显示名：

- `--spec ... --report ...` 成功报告里的 `cases[]` 与 `case_map`（一次调用即得，推荐）；
- 已导出 `req.json` 时运行 `python ui_params/req_cli.py --case-map out/req.json`，stdout 为：

```json
{
  "schema_version": "1.0",
  "module": "ui_params",
  "ok": true,
  "source": "out/req.json",
  "cases": [
    {"id": "LC1", "name": "全跨均布", "display_name": "全跨均布", "kind": "uniform"},
    {"id": "LC2", "name": "", "display_name": "LC2", "kind": "point"}
  ],
  "case_map": {"LC1": "全跨均布", "LC2": "LC2"}
}
```

规则：`display_name = name.strip()`（非空时）否则回退 `id`，保证下拉框/结果表不出现空白项；`case_map` 的键与 `res.json` 的 `results[].case_id` 一一对应。`--case-map` 对 `req.json` 采用与 `--check` 相同的严格口径（缺 `schema_version` 等 → 退出码 2、stderr 报错、stdout 无输出）。

## 6. 推荐调用时序（主窗口）

1. 启动/打开界面：`req_cli.py --form-spec` 取元数据生成 Qt 表单与“载入示例”列表；默认值取 `bridge_fields[].default`、`solver_limits` 与 `presets[default_preset].raw`。
2. 点击“校验并生成 req.json”：把表单序列化为 `out/ui_form.json`（数值可传字符串）→ 执行 `python ui_params/req_cli.py --spec out/ui_form.json --out out/req.json --report out/req_report.json`。
   - 退出码 2：读 `report.issues` 逐字段高亮并显示中文清单；**不启动求解**，旧 `req.json` 不被覆盖（`--out` 失败时完全不写）。
   - 退出码 3：提示写出/报告失败；不启动求解。
   - 退出码 0：可选显示 `report.summary` 与 `report.req_path`。
3. 求解：复用现有 `BeamRunController::run(req, res, workDir)`（`python model_solver/solve.py --in ... --out ...`），主流程不改。
4. 结果展示与导出：读 `res.json` 的 `results[].extrema` 填极值表；调用 `python post_export/post_export.py --res out/res.json --outdir out/post_export` 生成 CSV/SVG 并用 `QSvgWidget` 预览；工况下拉/表格第一列用 `report.case_map[case_id]`（或 `--case-map`）显示名称，`post_export` 文件名与 CSV 仍用 `case_id`。
5. 保留 `-nogui` 回归入口不变；`ui_params` 的 `validator.py` 规则、`form_spec.py` 字段定义继续作为唯一来源。

## 7. 验证记录（D3，2026-12-22，本机）

| 验证项 | 命令 | 结果 |
|---|---|---|
| 模块测试（含 4 个 D3 集成用例） | `python -m unittest discover -s ui_params/tests` | `Ran 53 tests … OK` |
| 仓库基线测试 | `python -m unittest discover -s tests` | 全过（与 `main` 基线一致） |
| 元数据导出 | `python ui_params/req_cli.py --form-spec` | 退出码 0，stdout 为 JSON，字段与 `form_spec.py` 一致 |
| 表单（字符串数值、缺 `schema_version`、含未命名工况）导出 → 求解 → 后处理 | `req_cli.py --spec ui_params/examples/d3_form_strings.json --out out/d3_smoke/req.json --report out/d3_smoke/req_report.json` → `solve.py` → `post_export.py --res out/d3_smoke/res.json --outdir out/d3_smoke/post_export` | 三步退出码均 0；`report.ok=true`、`case_map={"LC1":"全跨均布","LC2":"LC2"}`；`res.json` 两条工况 `ok=true`（`beam-fem-eb2-v1`，`n_points=21`）；`post_export` 输出 `LC1/LC2` 的 CSV + 4 张 SVG + summary |
| 非法表单报告 | 含 `L=-5`、`q=0` 的 `--spec ... --report` | 退出码 2，`req.json` 未生成，报告 `issues` 含 `bridge.L`、`cases[0].q`（`E_INVALID_VALUE`） |
| 严格 `--check --report` | 缺 `schema_version` 且 `n_points: 11.0` 的请求 | 退出码 2，报告 `issues` 为 `schema_version`、`solver.n_points` 两条 `E_INVALID_VALUE` |
| 工况映射 | `python ui_params/req_cli.py --case-map out/d3_smoke/req.json` | 退出码 0，`case_map` 与导出报告一致；非法 `req.json` 退出码 2 且 stdout 为空 |
| `--spec` 冻结回归（新增 5 用例，55→60） | `python -m unittest discover -s ui_params/tests`；`TestSpecInterfaceFreeze` 覆盖合法/非法/解析异常、示例与元数据冻结 | `Ran 60 tests … OK`；`spec_valid_form.json` 导出 → `solve.py` 退出码 0；`spec_invalid_common.json` 一次列出 12 项问题、退出码 2、不覆盖已有 `req.json`；坏 JSON/非 UTF-8/缺文件/目录均 `[E_INVALID_JSON]` 退出码 2 且无 traceback |
| 主窗口表单对齐 | 核对 `BeamBridgeMainWindow.cpp` / `BeamReqBuilder.{h,cpp}` 与 `form_spec.py`，见 `FORM_ALIGNMENT.md` | 字段/默认值/单位/约束/选项一致；非约束差异：`continuous` 置灰方式、预设 `n_points`（101 vs 11）、标签文案 |
| R-002 / R-003 收尾核验（`evidence/d3_r002_r003/`） | `python ui_params/evidence/d3_r002_r003/run_verify.py`；`render_panels.py` | 主窗口同款路线 A：4 正常组合（简支/悬臂 × uniform/point，n=101）全通过，9 项极值与理论值最大相对误差 ≤ 5.12e-12，`n=11` 对 `fixtures/res_simple_{uniform,midpoint}.json` 逐字段一致（仅忽略 `meta.elapsed_ms`）；2 异常（`q=-5000` → `E_INVALID_VALUE`、`x=25>L=20` → `E_INVALID_LOAD_X`）退出码 2、不生成/不覆盖 `req.json`；`--case-map` 与主窗口 `caseName` 显示口径一致（4 正常 + 空白/缺省/带空格 name 边界）；面板见 `panels/*.png`、记录见 `transcripts/`（非 GUI 截图） |

## 8. 与 R-002 / R-003 的对应

| 评审项 | `ui_params/` 侧交付（本分支） | 仍需主窗口/组长完成 |
|---|---|---|
| R-002（D3 主窗口表单与结果展示） | `--form-spec` 元数据、`--spec/--out/--report` 结构化校验导出、`--check --report`、示例 `examples/d3_form_strings.json`、4 个单测与本集成说明；收尾核验 `evidence/d3_r002_r003/`：主窗口同款路线 A 的 4 正常组合 + 2 异常证据、fixtures/理论值对账、`panels/*.png` 与 `transcripts/` | 主窗口 GUI 目视由王鹏博在构建机 `-uismoke`/实机确认并回帖截图（本机无 Qt/FastCAE 构建树）；组长按证据更新 `02` 中 R-002 复验记录 |
| R-003（`post_export` 能力边界与工况名显示） | `--case-map` 与报告 `case_map/cases`：`req.json` 的 `id→display_name` 映射（未命名回退 id），有测试覆盖；`evidence/d3_r002_r003/` 已按 `BeamBridgeMainWindow::caseName` / `populateResultArea` 源码口径核对：`--spec` 产出的 `req.json` 下主窗口表头/下拉/名称行与 `--case-map` 完全一致，`post_export` 文件名/摘要仅用 `case_id`（见 `r003_mapping_check.png`） | 王鹏博在 `-uismoke`/实机截图确认工况名显示（`LC1 · 全跨均布` / `LC3 · 自由端集中力`），与 `post_export/evidence/d3_r003/` 的同一剩余目视项；可选加固：C++ `caseName` 对 `name` 做 `trimmed()`（仅影响手工改写 `req.json` 场景，不阻塞） |
