# 主窗口表单 ↔ `ui_params/form_spec.py` 对齐记录（`--spec` 冻结依据 v1.0）

> 对齐时间：2026-12-22；主线基线：`main @ c60fd4c`
> 对照对象：`ui_params/form_spec.py`（及 `req_cli.py --form-spec` 输出） ↔
> `plugin_core/app/BeamBridgeMainWindow.cpp`、`BeamReqBuilder.h/.cpp`、`BeamBridgeMainWindow.h`
> 结论：**字段集合、默认值、单位、约束规则、枚举选项全部一致**；校验与规范化仍只在
> `ui_params/validator.py` 维护，C++ 仅负责把表单序列化为 raw form JSON 并调用
> `python ui_params/req_cli.py --spec <raw.json> --out <req.json>`。
> 本文件同时作为 `--spec` 接口 v1.0 冻结（与王鹏博对齐）的附件。

## 1. 桥型与桥梁参数（`bridge`）

| `form_spec.py` 字段/定义 | 默认值 / 约束 / 单位 | C++ 主窗口表单对应 | 结论 |
|---|---|---|---|
| `BRIDGE_TYPES`：`simply_supported`（简支）、`cantilever`（悬臂）、`continuous`（`enabled=false`，v1.1 预留） | 默认 `simply_supported`；仅前两者可提交；`continuous` → `E_UNSUPPORTED_TYPE` | `_bridgeType` 下拉仅两项 `simply_supported` / `cantilever`；`onBridgeTypeChanged` 提示持续支持与“连续梁为 v1.1 预留”；`BeamFormData::bridgeType` 默认 `simply_supported` | 可用值与默认一致；`continuous` 两侧均不可提交（C++ 未放置灰项，以提示文案体现，见 §5） |
| `bridge.L`（跨径 L，单位 m） | 默认 `20.0`；`L > 0` | `_LEdit` 默认 `"20"`，标签“跨径 L (m)”，占位“如 20” | 一致 |
| `bridge.b`（截面宽 b，单位 m） | 默认 `0.3`；`b > 0` | `_bEdit` 默认 `"0.3"`，标签“截面宽 b (m)”，占位“如 0.3” | 一致 |
| `bridge.h`（截面高 h，单位 m） | 默认 `0.8`；`h > 0` | `_hEdit` 默认 `"0.8"`，标签“截面高 h (m)”，占位“如 0.8” | 一致 |
| `bridge.E`（弹性模量 E，单位 Pa） | 默认 `30000000000.0`；`E > 0` | `_EEdit` 默认 `"30000000000"`，标签“弹性模量 E (Pa)”，占位“如 3e10（30 GPa）” | 一致（占位符少 “=”，仅文案差异） |
| `bridge.nu`（泊松比 nu，可省略） | 默认 `0.2`；`0 <= nu < 0.5`；留空不写入 | `_nuEdit` 默认 `"0.2"`，占位“可留空（0 ≤ nu < 0.5）”；`BeamReqBuilder::toRawJson` 对空白 `nu` 省略键 | 一致（占位符文案略异，校验口径相同） |

`BeamReqBuilder::toRawJson` 输出 `bridge = {type, L, b, h, E, nu?}`（数值均为字符串），与
`ui_params/presets.py` 的 `raw` 及 `examples/spec_valid_form.json` 同构；空缺值原样交给
`validator.py` 统一报 `E_MISSING_FIELD` / `E_INVALID_VALUE`，C++ 不重写规则。

## 2. 荷载工况（`cases`）

| `form_spec.py` 定义 | C++ 主窗口表单对应 | 结论 |
|---|---|---|
| `CASE_KINDS`：`uniform`（全跨均布 q）、`point`（集中力 P + 位置 x） | 工况表第 3 列下拉 `uniform` / `point`（标签“uniform（均布）”“point（集中力）”） | 值/默认一致；标签为缩写，仅文案差异 |
| `cases[].id`：1~16 位字母/数字/下划线/短横线，文件内唯一 | 第 1 列；提示“id 为 1~16 位字母/数字/下划线/短横线且文件内唯一”；`onAddCase` 自动生成不重复的 `LC{n}` | 一致 |
| `cases[].name`：可选展示文本 | 第 2 列“名称 name（可选）”；`toRawJson` 空白时省略键 | 一致 |
| `cases[].kind`：必填，`uniform` / `point` | 第 3 列下拉 | 一致 |
| `cases[].q`：`uniform` 必填，`q > 0`，N/m | 第 4 列“均布 q (N/m)”；`uniform` 时 `toRawJson` 写入 `q` | 一致 |
| `cases[].P`：`point` 必填，`P > 0`，N | 第 5 列“集中力 P (N)”；`point` 时写入 `P` | 一致 |
| `cases[].x`：`point` 必填，`0 <= x <= L`，m | 第 6 列“位置 x (m)”；提示“point 用 P（> 0）与 x（0 ≤ x ≤ L）”；`point` 时写入 `x` | 一致 |

工况表 6 列顺序（`id / name / kind / q / P / x`）与 `form_spec.CASE_FIELDS` 一一对应；
`cases` 至少 1 条由 `validator.py`（`E_MISSING_FIELD`）统一校验。

## 3. 求解选项与顶层字段（`solver` / 顶层）

| `form_spec.py` 定义 | 默认值 / 约束 | C++ 主窗口表单对应 | 结论 |
|---|---|---|---|
| `SOLVER_METHODS`：`analytic`、`beam_fem` | 默认 `analytic` | `_methodCombo` 同两项，`BeamFormData::method` 默认 `analytic` | 值/默认一致（标签措辞略异） |
| `SOLVER_LIMITS`：`n_points` 5~10001、默认 101 | 整数；表单路径把 `"21"` / `21.0` 规范化为 int | `_nPointsEdit` 默认 `"101"`，占位“5 ~ 10001 的整数”；`toRawJson` 写入字符串，由表单宽松口径规范化 | 一致 |
| 顶层 `schema_version` / `project` / `meta` | 可省略；输出补 `"1.0"`、`SPQ-2026-G08 梁桥受力分析`、默认 `meta` | C++ raw form 不写这三个键，`req_cli.py --spec` 按表单口径补齐 | 一致 |
| `NUMERIC_LIMITS`：`id` 1~16、`0 <= nu < 0.5` | 见 §1/§2 | 表单提示与校验均由 `ui_params` 执行 | 一致 |

## 4. 序列化与调用边界

- C++ `BeamReqBuilder::toRawJson`：`bridge{type,L,b,h,E,nu?}` + `cases[{id,name?,kind,q|P,x}]` +
  `solver{method,n_points}`，数值全部以字符串提交（与 `--spec` 表单宽松口径匹配）。
- C++ `BeamReqBuilder::build`：写 `out/ui_form.json` → `python ui_params/req_cli.py --spec out/ui_form.json --out <req.json>`；
  退出码 `0` 成功、`2` 校验/解析失败（不会生成/覆盖 `req.json`）、`3` I/O 或进程异常；失败文本显示 stderr 中文清单。
- `--spec` 校验规则与字段路径全部来自 `ui_params/validator.py`，与 `form_spec.py` / `FIELD_RULES.md` /
  `D3_INTEGRATION.md` 同源；问题一次性全部返回，`--report` 的 `issues[].field` 与主窗口控件对应表见 `D3_INTEGRATION.md`。

## 5. 核对发现的非约束性差异（不影响 `--spec` 冻结）

1. **连续梁置灰项**：`form_spec.BRIDGE_TYPES` 含 `continuous` 且 `enabled=false`（v1.1 预留提示）；
   C++ 桥型下拉只放两项可用值，连续梁仅以提示文案说明。两者都不允许提交 `continuous`
   （直接提交仍由 `validator.py` 返回 `E_UNSUPPORTED_TYPE`），校验/接口无差异。若界面希望严格按
   `--form-spec` 渲染置灰项，可在后续 UI 小改中补一个 disabled 项，不影响 `--spec` 接口。
2. **预设 `n_points` 提示**：`--form-spec.presets.simple_uniform/cantilever_tip.raw.solver.n_points=11`
   （与 V-001/V-003 `fixtures` 对齐）；C++ `applyPreset(0/1)` 未显式设置 `nPoints`，沿用默认 `"101"`。
   `--spec` 对 11/101 均合法，仅演示采样点数不同；如需与 V-001/V-003 完全一致，可在 `applyPreset`
   设置 `nPoints = "11"`（或双方约定统一取 101），属展示/预设层面，不改变校验规则与 `--spec` 契约。
3. **标签/占位符文案**：C++ 将单位写在标签括号内（如“跨径 L (m)”），`form_spec` 单独提供 `unit` 字段；
   E 占位符少一个“=”、nu 占位符文案不同，均为显示层措辞，不影响字段值、约束和错误提示。
4. C++ 当前在窗体代码中固定控件与文案（与 `form_spec.py` 对齐），未在运行时解析 `--form-spec`；
   元数据仍可用于后续动态生成或自动核对，`--spec` 冻结后继续以 `form_spec.py` 为单一来源。

## 6. 核对与验证记录（2026-12-22，`main @ c60fd4c` + 本分支）

| 核对/验证项 | 命令 | 结果 |
|---|---|---|
| 元数据字段/默认值/约束/选项 | `python ui_params/req_cli.py --form-spec`；`TestSpecInterfaceFreeze.test_form_spec_frozen_metadata` | 字段 `L/b/h/E/nu`、默认值、规则、`uniform/point`、`analytic/beam_fem`、`n_points 5~10001/101`、`id 1~16`、`0<=nu<0.5` 与上述对照一致 |
| C++ 源码对照 | 阅读 `BeamBridgeMainWindow.cpp`（`collectForm` / `setForm` / `applyPreset` / 控件与提示）、`BeamReqBuilder.{h,cpp}` | 字段、默认值、选项、约束提示、`toRawJson` 键名与 `form_spec.py` 一致 |
| 合法表单 `--spec` 示例 | `python ui_params/req_cli.py --spec ui_params/examples/spec_valid_form.json --out out/spec_demo/req.json` → `python model_solver/solve.py --in ... --out ...` | 退出码 0；规范化写出 `L=20.0`、`n_points=21`（int）、`schema_version="1.0"`；求解退出码 0，2 工况均 `ok=true` |
| 非法表单 `--spec` 示例 | `python ui_params/req_cli.py --spec ui_params/examples/spec_invalid_common.json --out out/spec_demo/not_exist.json --report out/spec_demo/report.json` | 退出码 2；stderr 以 `[校验失败] …（共 12 项问题）` 开头逐条列出字段/错误码/中文原因；不生成 `req.json`，已有文件不被覆盖；`report.ok=false`、`exit_code=2` |
| 语法/编码/读取异常 | 坏 JSON、非 UTF-8 字节、文件不存在、路径为目录四类输入 | 退出码 2；`[E_INVALID_JSON] 全局：…` 可读提示，无 Python traceback，不写 `req.json`，`--report` 同步记 `E_INVALID_JSON` |
| 模块回归 | `python -m unittest discover -s ui_params/tests` | `Ran 60 tests … OK`（原 55 + 本次 5 个 `TestSpecInterfaceFreeze`） |
