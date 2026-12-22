# D3 主窗口集成：三样接口约定（v1.0，冻结）

> 适用：Issue #6 路线 A 已合入 `main`（PR #25，`7ecc6e8`）之后的 v1.0 集成与复验。
> 读者：全体成员及各自 AI 助手。**不需要额外群发说明**，以本文 + 各模块 README + `docs/data_contract.md` 为准。
> 原则：校验规则只在 `ui_params/validator.py` 维护，C++/主窗口不重写；三个模块之间只通过 `req.json` / `res.json` / 文件输出解耦。

## 约定一：表单字段与约束以 `ui_params/form_spec.py` 为准

- **单一来源**：`ui_params/form_spec.py` 定义 `BRIDGE_TYPES`、`BRIDGE_FIELDS`（`L/b/h/E/nu` 默认值与规则）、`CASE_KINDS`（`uniform`/`point`）、`CASE_FIELDS`（`id/name/q/P/x`）、`SOLVER_METHODS`（`analytic`/`beam_fem`）、`SOLVER_LIMITS`（`n_points` 5~10001、默认 101；默认 `analytic`）、`NUMERIC_LIMITS`（`id` 1~16 位、`0 <= nu < 0.5`）。约束与 `docs/data_contract.md` v1.0 一致。
- **机器可读元数据**：`python ui_params/req_cli.py --form-spec` 输出 UTF-8 JSON（桥型/字段/工况类型/求解选项/预设/默认值/命令模板），界面与 AI 都可直接读取，不在 C++ 硬编码字段清单。
- **表单提交格式**：raw form JSON，与 `ui_params/presets.py` 的 `raw` 同构；数值字段可传数字或数字字符串；`schema_version`/`project`/`meta` 可省略。示例见 `ui_params/examples/d3_form_strings.json`：

```json
{
  "bridge": {"type": "simply_supported", "L": "20", "b": "0.3", "h": "0.8", "E": "3e10", "nu": "0.2"},
  "cases": [
    {"id": "LC1", "name": "全跨均布", "kind": "uniform", "q": "10000"},
    {"id": "LC2", "kind": "point", "P": "100000", "x": "10"}
  ],
  "solver": {"method": "analytic", "n_points": "101"}
}
```

- **校验与导出命令**：

```bat
python ui_params/req_cli.py --spec <raw_form.json> --out <req.json> [--report <report.json>]
```

  - 退出码：`0` 成功；`2` 输入校验失败或 JSON 无法解析（**不写出/不覆盖 `req.json`**）；`3` 写出失败等 I/O 异常。
  - `stderr` 中文问题清单格式：`[校验失败] …（共 N 项问题）` + 逐条 `[E_CODE] field：message`；`--report` 给出结构化 `issues[].{field,code,message}`、`summary`、`cases[]`、`case_map`（成功与失败都写）。
  - 错误码沿用契约：`E_INVALID_JSON` / `E_MISSING_FIELD` / `E_INVALID_VALUE` / `E_INVALID_LOAD_X` / `E_UNSUPPORTED_TYPE` / `E_SOLVER_ERROR`。
  - `--check <req.json> --report <report.json>` 为严格校验已有请求（入口主要规则与 `solve.py` 对齐；已知错误码/边界差异见 `ui_params/STRICT_CHECK_DIFF.md`，D4 评审 R-025）；`--case-map <req.json>` 输出 `id → display_name`（`name.strip()` 非空取 `name`，否则回退 `id`）。
- **主窗口现状**：`plugin_core/app/BeamReqBuilder.cpp` 把表单序列化到 `out/ui_form.json` 后调用 `python ui_params/req_cli.py --spec out/ui_form.json --out <req>`；主窗口的工况名由 `req.json` 的 `cases[].name` 映射（未命名的显示为空，后续可对齐 `display_name` 回退规则）。详细接口见 `ui_params/D3_INTEGRATION.md` 与 `ui_params/FIELD_RULES.md`。

## 约定二：`post_export` 输出文件名与 SVG/CSV 约定

- **调用方式**：

```bat
python post_export/post_export.py --res <res.json> --outdir <dir> [--case <case_id>] [--no-plot] [--no-csv]
```

  - 只读 `res.json`，**不读 `req.json`**，不修改输入；退出码：`0` 成功、`2` 输入/参数错误、`3` 写出失败。
- **输出文件**（每个成功工况一组，标识**只用 `case_id`**；`case_id` 取自 `res.json.results[].case_id`）：

| 文件 | 内容 |
|---|---|
| `<case_id>.csv` | 结果表，表头 `x,M,V,w,sigma`，列值与 `res.json` 一致 |
| `<case_id>_M.svg`、`<case_id>_V.svg`、`<case_id>_w.svg`、`<case_id>_sigma.svg` | 对应物理量曲线，含极值点标注 |
| `<case_id>_summary.txt` | 中文摘要：来源、梁型/尺寸、极值及位置、导出文件清单 |

- `--case <case_id>` 只导出指定工况（`--no-plot`/`--no-csv` 可关掉 SVG/CSV）；失败工况不产出文件。
- **工况显示名**：`post_export` 的输出不含 `cases[].name`，工况名由调用方用 `req.json` 的 `id→name`（或 `req_cli.py --case-map` 的 `display_name`）映射后显示（R-003 口径）。
- **主窗口现状**：结果页调用 `python post_export/post_export.py --res <res> --outdir <dir>` 生成上述文件，`QSvgWidget` 显示 `<case_id>_<量>.svg`；“导出当前工况 CSV…”调用同一脚本加 `--case <case_id>` 生成 `<case_id>.csv`。详细说明见 `post_export/README.md`。

## 约定三：`solve.py` 调用方式与 `-nogui` / `-uismoke` 约定

- **求解器独立调用**（仅依赖标准库，Python ≥ 3.9，`python` 在 PATH）：

```bat
python model_solver/solve.py --in <req.json> --out <res.json> [--vtk]
```

  - 退出码：`0` 成功；`2` 请求校验失败/单工况失败/`E_UNSUPPORTED_TYPE`（如 `continuous`）；`3` 读写异常。`res.json` 中每个工况带 `results[].ok / error / meta`（`analytic-stub-v0` 或 `beam-fem-eb2-v1`）。
- **主窗口主流程**：`BeamRunController` 用 `BeamSolverDriver`（`FITKExecProgramDriver`）以子进程调用上述命令，工作目录为仓库根；`-workdir` 未指定时按 `-workdir` 参数 → 环境变量 `BEAMBRIDGE_WORKDIR` → 当前目录向上 → 程序目录向上查找含 `model_solver/solve.py` 的仓库根。
- **`-nogui` 无界面回归**：

```bat
AppBeamBridge.exe -nogui -in fixtures/req_simple_uniform.json -out out/res.json [-workdir <仓库根目录>]
```

  - 退出码 `0` 成功、`2` 请求无法解析或求解器返回校验失败（含单工况失败）、`3` 工作目录/请求/结果文件读写异常或进程启动失败/超时。
  - 回归判据：输出与 `fixtures/res_simple_uniform.json`、`fixtures/res_simple_midpoint.json` **逐字段一致**（仅 `meta.elapsed_ms` 忽略）。
- **`-uismoke <dir>` 界面自动化冒烟**（D3 新增，`QT += svg`）：

```bat
AppBeamBridge.exe -uismoke out/ui_smoke [-workdir <仓库根目录>]
```

  - 静默模式依次执行：`simply_uniform`（V-001 简支均布，预设取自 `req_cli.py --form-spec`）、`cantilever_tip`（V-003 悬臂端部集中力）、`post_fail`（求解成功但后处理输出目录不可写，`post_export` 退出码非 0 必须反映到状态栏与返回值，`post_rc` 记录在报告）、`invalid_input`（`L=-5`、`nu=0.6` 应被拒且不写 `req.json`）；写出 `<dir>/ui_smoke_report.json`（`ok`、`runs[]`，每条含 `post_rc`，正常用例含 `preset_source`/`preset_match_spec`）、`gui_*.png`、`smoke_req/res_*.json`、`post_*` 目录；全部符合预期退出码 `0`，否则 `1`。D4 整改 R-010/R-011 后为 4 个用例。
- 主窗口/后处理调用细节与截图路径见 `plugin_core/README.md` 第 3、5 节。

## 一分钟复验清单（任何人拉取最新 `main` 后可跑）

```bat
python -m unittest discover -s tests                       :: 53 项
python -m unittest discover -s ui_params/tests             :: 60 项
python -m unittest discover -s post_export/tests -t .      :: 31 项
D:\FastCAE\build_AppBeamBridge\output\bin\AppBeamBridge.exe -nogui -in fixtures/req_simple_uniform.json -out out/res.json
D:\FastCAE\build_AppBeamBridge\output\bin\AppBeamBridge.exe -uismoke out/ui_smoke
```

## 文档索引

| 主题 | 权威文件 |
|---|---|
| 数据契约 v1.0（字段/单位/符号/错误码/退出码） | `docs/data_contract.md`、`fixtures/` |
| 表单字段/约束与 `req_cli` 接口 | `ui_params/form_spec.py`、`ui_params/D3_INTEGRATION.md`、`ui_params/FIELD_RULES.md`、`ui_params/README.md` |
| 求解器调用与 `beam_fem` | `model_solver/README.md`、`model_solver/solve.py --help` |
| 后处理输出与异常用例 | `post_export/README.md`、`post_export/post_export.py --help` |
| FastCAE 主窗口、`-nogui`、`-uismoke`、R-001 路线 A | `plugin_core/README.md` |
| 需求/设计现状与降级说明 | `docs/01_需求与设计说明书.md` 第 5、7、9 节 |
| 评审问题台账 R-001~R-005 | `docs/02_软件评审报告.md` |

## 变更记录

| 版本 | 日期 | 修改人 | 说明 |
|---|---|---|---|
| v1.0 | 2026-12-22 | 王鹏博 | 首次汇总三样 D3 接口约定（表单字段/约束、`post_export` 输出、`solve.py` 调用与 `-nogui`/`-uismoke`），供全员及 AI 助手直接查阅 |
| v1.1 | 2026-12-22 | 王鹏博 | `v1.0` 收尾同步：复验清单 `ui_params` 测试计数 53→60（含 PR #37 `--spec` v1.0 冻结：解析/读取异常统一 `E_INVALID_JSON` 退出码 2、`ui_params/examples/spec_*.json` 示例）；接口约定内容不变 |
| v1.2 | 2026-12-22 | 王鹏博 | D4 代码评审②口径收敛（R-025）：`--check` 与 `solve.py` 由“入口口径一致”改为“入口主要规则对齐，已知错误码/边界差异见 `ui_params/STRICT_CHECK_DIFF.md`”（该文件随 PR #62 合入） |
