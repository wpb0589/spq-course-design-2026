# ui_params/ — 参数与工况界面（马法镇负责）

在 FastCAE 的 `GUIDialog` / `FITKActionOperator` 里实现桥梁参数与工况表单，最终产出符合 `docs/data_contract.md` 的 `req.json`。

- 独立可跑通标准（不依赖求解器与主程序）：
  - 表单字段：`bridge.type`（简支/悬臂，连续梁置灰提示 v1.1）、`L`、`b`、`h`、`E`、`nu`；
  - 工况列表：增 / 删 / 选，`uniform` 填 `q`，`point` 填 `P` 与 `x`，每条有唯一 `id`；
  - 合法性校验：`L/b/h/E > 0`、`0 <= nu < 0.5`、集中力 `0 <= x <= L`、`q/P > 0`，错误以中文提示且不生成非法请求；
  - 导出按钮：写出 `req.json`（可先用独立 Python/命令行小工具先验证 JSON 结构与样例一致）。
- 占位显示：结果区未接通前读取 `fixtures/res_simple_uniform.json` 的极值做显示，不等黄训涛。
- 对外输出只有 `req.json`；字段、单位、符号以 `docs/data_contract.md` 为唯一依据。
- 配对代码评审：与 `post_export/`（王嘉程）互审。

---

## 当前交付（D1~D2：独立脚本 + 最小界面；D3：主窗口集成接口支持）

> 说明：本机当前未安装 Qt 5.14.2 / VS Build Tools / FastCAE 源码，因此先用“**命令行脚本 + 本地 Web 表单**”完成独立可跑通验证；D3 接入 FastCAE 时，表单字段与校验规则直接复用本目录的 `form_spec.py` 与 `validator.py`，不重写规则。

### 目录结构

| 文件 | 作用 |
|---|---|
| `FIELD_RULES.md` | **表单字段与校验规则清单**：字段总表、28 条规则（U-01~U-28，含严格/宽松两档口径）及错误码、边界值清单、验证记录 |
| `STRICT_CHECK_DIFF.md` | 严格口径与 `model_solver/solve.py` 的已知差异矩阵（错误码分类、solve 侧偏宽项、以谁为准、回归用例索引） |
| `form_spec.py` | 字段 / 选项 / 默认值 / 约束的单一来源，界面、文档与校验常量都由它派生 |
| `validator.py` | 核心校验与 `req.json` 构建：严格口径 `validate(raw)` 入口主要规则与 `solve.py` 对齐（缺/非字符串 `schema_version`、非 int `n_points`、`L/b/h/E/nu/q/P/x` 传任何字符串含空白串、`method` 为 `null`/空白均报 `E_INVALID_VALUE`；枚举与边界常量由 `form_spec.py` 派生；`id` 用 `fullmatch` 拒绝尾部换行）；表单路径用 `validate_form(raw)` 与 `build_request(raw)` 保持宽松解析并规范化为数值 / int；已知差异见 `STRICT_CHECK_DIFF.md` |
| `presets.py` | 5 个内置示例工况：V-001 简支均布、V-002 简支跨中、V-003 悬臂端部、悬臂均布、4 工况组合 |
| `req_cli.py` | 独立命令行入口：预设 / 外部表单 JSON 导出 `req.json`，或校验已有 `req.json` |
| `param_ui.py` | 最小界面服务（仅监听 `127.0.0.1`）：表单、工况增删、中文校验提示、`req.json` 预览与写出、样例结果占位 |
| `web/index.html` | 表单页面（由 `param_ui.py` 提供，无外部 CDN 依赖） |
| `integration.py` | D3 主窗口集成支持：表单元数据（`--form-spec`）、结构化报告（`--report`）、`id→显示名` 映射（`--case-map`，R-003） |
| `D3_INTEGRATION.md` | D3 集成接口说明：元数据/报告/映射 JSON 契约、主窗口推荐调用时序、与 R-002/R-003 的对应与验证记录；§2 为 **`--spec` v1.0 冻结口径** |
| `FORM_ALIGNMENT.md` | 主窗口 Qt 表单 ↔ `form_spec.py` 逐项对齐记录（字段/默认值/约束/选项），附非约束性显示差异与验证记录 |
| `evidence/d3_r002_r003/` | D3 收尾核验（R-002 / R-003）：主窗口同款路线 A 的 4 正常组合 + 2 异常算例、fixtures/理论值对账、`id→name` 显示口径确认；含 `run_verify.py`/`render_panels.py`、`transcripts/`、`forms/` 与 5 张核验面板 PNG（非 GUI 截图） |
| `examples/` | 合法示例（V-003、边界值、`spec_valid_form.json`）、非法示例（`invalid_multi_errors.json` 6 类、`spec_invalid_common.json` 12 项）、D3 表单原始输入示例 `d3_form_strings.json`，供手工验收 / 演示 |
| `tests/test_validator.py` | 72 个测试：校验规则、边界值、CLI、严格口径与 `solve.py` 对齐/差异矩阵（含数值字符串 issue #26、空白 `nu`/`method` D4-02、`id` 尾部换行 D4-01）、`--report` 写失败退出码 3（D4-03）、`form_spec`↔`validator` 单源一致性（D4-04）、D3 集成接口（元数据/报告/映射）、`--spec` 冻结回归（示例/错误矩阵/解析异常）、Web 接口（含 `/api/presets`）、求解器联调、D6 极端输入健壮性（BUG-024：极大 JSON 整数/超长数字串/超长整数字面量/深层嵌套 JSON 不崩溃、退出码 2 + `E_INVALID_JSON` 或 `E_INVALID_VALUE`、Web 返回 JSON 不断连、全角/阿拉伯-印度数字按非数值拒绝） |

### 快速开始

在仓库根目录执行：

```bat
:: 1) 命令行：用预设生成合法 req.json，并交给求解器验证
python ui_params/req_cli.py --preset combo --out out/req_ui_combo.json
python model_solver/solve.py --in out/req_ui_combo.json --out out/res.json

:: 2) 命令行：校验 / 导出外部表单 JSON（失败时退出码 2，且不写/不覆盖文件）
python ui_params/req_cli.py --spec ui_params/examples/valid_cantilever_tip.json --out out/req_v003.json
python ui_params/req_cli.py --spec ui_params/examples/spec_valid_form.json --out out/spec_demo/req.json
python ui_params/req_cli.py --spec ui_params/examples/spec_invalid_common.json --out out/spec_demo/should_not_exist.json
python ui_params/req_cli.py --spec ui_params/examples/invalid_multi_errors.json --out out/should_not_exist.json
python ui_params/req_cli.py --check fixtures/req_simple_uniform.json
python ui_params/req_cli.py --list-presets

:: 3) D3 主窗口集成接口：表单元数据 / 校验导出报告 / 工况 id→显示名映射
python ui_params/req_cli.py --form-spec
python ui_params/req_cli.py --spec ui_params/examples/d3_form_strings.json --out out/d3_flow/req.json --report out/d3_flow/report.json
python ui_params/req_cli.py --case-map out/d3_flow/req.json

:: 4) 最小界面：浏览器打开 http://127.0.0.1:8765/
python ui_params/param_ui.py --port 8765

:: 5) 模块测试
python -m unittest discover -s ui_params/tests -v
```

`req_cli.py` 退出码：`0` 成功；`2` 输入校验失败或 JSON 无法解析/编码异常（不写/不覆盖文件，错误清单见 `D3_INTEGRATION.md` §2）；`3` 写出 `req.json` 或 `--report` 报告失败（D4-03：校验失败且报告也写失败时返回 3，stderr 同时保留校验问题与报告错误）。

### 界面功能（`param_ui.py`）

- **桥梁参数**：桥型单选（简支 / 悬臂 / 连续梁置灰并提示 v1.1）、`L`、`b`、`h`、`E`、`nu`；每个输入框下方标注契约规则。
- **荷载工况**：增 / 删 / 选，`uniform` 填 `q`，`point` 填 `P` 与 `x`；每条有唯一 `id`（格式即时提示）。
- **求解选项**：`solver.method`（`analytic` / `beam_fem`）、`solver.n_points`（5~10001 整数，缺省 101）。
- **校验与导出**：`校验并生成 req.json` / `仅校验` / `重置为默认` / 一键载入 5 个示例；校验失败时在对应输入框下方逐项显示中文原因 + 错误码，并列出问题清单，不写文件；成功后显示规范化后的 `req.json` 预览与写出路径（默认 `out/req.json`）。
- **结果区占位**：读取只读样例 `fixtures/res_simple_uniform.json` 的 `extrema`，显示 `M_max`、`M_min`、`w_max`、`sigma_max`、`V_max`、`V_min`（换算为 kN·m / mm / MPa / kN），明确标注“占位数据，不随表单变化”，待 D3 接通求解器后替换。

本地接口（仅 `127.0.0.1`）：`GET /api/bootstrap`、`GET /api/fixture-result`、`POST /api/validate`、`POST /api/export`。校验与写出均由服务端调用 `validator.py` 完成，页面不重复实现规则。

### 对外契约要点

- 输出 `req.json` 字段：`schema_version="1.0"`、`project`、`bridge`、`cases`、`solver`、`meta`；键顺序与 `fixtures/req_simple_uniform.json` 一致。
- 用只读样例回放校验：`build_request(req_simple_uniform.json)` 与文件内容完全相等（`req_simple_midpoint.json` 同理），见测试 `test_fixture_requests_round_trip_exactly`。
- 错误码沿用契约：`E_MISSING_FIELD`、`E_INVALID_VALUE`、`E_INVALID_LOAD_X`、`E_UNSUPPORTED_TYPE`；连续梁返回 `E_UNSUPPORTED_TYPE`。
- 与求解器约定：非法输入双方均以退出码 2 拒绝（不产出结果），本模块保证在界面 / 脚本出口就拦截。`req_cli.py --check` 采用严格口径，入口主要规则与 `solve.py` 对齐：缺 `schema_version` 或 `schema_version` 非字符串 `"1.0"`、`n_points` 为 `11.0`/`true`/文本、`L/b/h/E/nu/q/P/x` 传任何字符串（含数字字符串 `"10000"` 与空白串）、`solver.method` 为 `null`/空白均报 `E_INVALID_VALUE` 并返回退出码 2；界面/表单路径（`validate_form()` / `build_request()` / `--spec`）仍接受 `"11"` / `11.0` 与数字字符串并规范化，不影响现有交互与测试。**错误码分类差异与 solve 侧偏宽项（#27/#28 等）见 `STRICT_CHECK_DIFF.md`**，不再表述为“严格完全一致”。

### 界面截图（运行留证）

- `evidence/ui_default.png`：默认布局（简支梁 + LC1 全跨均布 + 结果区占位）。
- `evidence/ui_invalid.png`：非法输入状态（L=-5、nu=0.5、P=0、id 含空格），输入框红色高亮、字段下方中文原因、问题清单逐项列出，且不写 `req.json`。

以上截图由 Edge 无头模式实际加载 `param_ui.py` 服务页面获得，并已通过浏览器脚本完成“导出成功 → 切换工况类型 → 添加工况 → 非法校验 → 载入预设恢复 → 再次导出”的交互验证。

### D3 主窗口集成接口（Issue #6 路线 A · R-002 / R-003）

完整说明见 **`D3_INTEGRATION.md`**；接口均由 `req_cli.py` 提供，供 `AppBeamBridge` Qt 主窗口外部进程调用，**不在 C++ 重写校验规则**：

- `req_cli.py --form-spec`：stdout 输出表单元数据 JSON（`bridge_types/bridge_fields/case_kinds/case_fields/solver_methods/solver_limits/presets/raw_form.example` 等），Qt 表单据此生成控件、置灰连续梁（`enabled=false`，提示 v1.1 预留）与默认值。
- `req_cli.py --spec <ui_form.json> --out <req.json> --report <report.json>`：表单原始输入可为字符串数值、可缺省 `schema_version`（宽松解析并规范化）；成功退出码 0 才写 `req.json`；失败退出码 2 不写/不覆盖 `req.json`；无论成功失败都写出机器可读报告（`ok/exit_code/issues[{field,code,message}]/cases[]/case_map/summary`），`issues[].field` 可直接映射控件高亮；I/O 失败退出码 3。**`--spec` v1.0 已冻结（2026-12-22，与王鹏博对齐）**：缺失字段、`L/b/h/E≤0`、`q/P≤0`、`x` 越界、重复 `id` 等全部一次列出为 `[校验失败] …（共 N 项问题）` + `[E_CODE] field：中文原因`；坏 JSON/非 UTF-8/文件不可读统一 `[E_INVALID_JSON] 全局：…`、退出码 2、无 Python traceback。冻结细节见 `D3_INTEGRATION.md` §2，表单对齐见 `FORM_ALIGNMENT.md`。
- `req_cli.py --case-map <req.json>`：stdout 输出 `{case_map: {case_id: display_name}, cases: [...]}`，`display_name` 取 `name`（去空白）否则回退 `id`；供主窗口结果区把 `res.json` 的 `case_id` 显示为工况名（R-003：`post_export` 仍只读 `res.json`、输出只用 `case_id`）。
- `req_cli.py --check <req.json> --report <report.json>`：严格口径复验已有请求并可选输出报告（入口主要规则与 `solve.py` 对齐，已知差异见 `STRICT_CHECK_DIFF.md`）。
- 模块边界不变：`ui_params` 只产出 `req.json` 与校验/映射信息，不直接调用求解器；结果区由主窗口调用 `BeamRunController` 与独立 `post_export` 脚本。
- `validator.py` 不依赖标准库以外的任何包，C++ 侧只通过 `req_cli.py` 外部进程调用；字段约束与提示文案仍只在 `form_spec.py` / `validator.py` 维护。
- R-002 / R-003 收尾核验（2026-12-22，`evidence/d3_r002_r003/`）：主窗口同款路线 A 实跑 4 正常组合（简支/悬臂 × uniform/point，n=101）+ 2 异常（`q=-5000`、`x=25>L=20`），9 项极值与理论值最大相对误差 ≤ 5.12e-12，`n=11` 与 fixtures 逐字段一致（仅忽略 `meta.elapsed_ms`）；异常退出码 2、不生成/不覆盖 `req.json`；`--case-map` 与主窗口 `caseName` 显示一致（详见 `evidence/d3_r002_r003/README.md`）。

### D6 缺陷整改（BUG-024，Issue #94）与最终复验

- **问题**：极端非法输入——极大 JSON 整数（如 `L=10**400`）、超长数字串（`n_points="9"*5000`）、5000 位整数字面量、10000 层嵌套 JSON——会让 `req_cli.py --spec/--check` 打印 Python Traceback、退出码 1、`--report` 未写出；同输入发 Web `/api/validate` 会断开连接；全角/阿拉伯-印度数字串被 `\d` 误接收为数值。
- **修复**：`validator.py` 数字正则改 ASCII `[0-9]`、`parse_number`/`parse_strict_number`/`_parse_int` 加 `OverflowError`/`ValueError` 保护、`_fmt` 截断超长整数；`req_cli.py::read_json` 与 `param_ui.py::_read_json_body` 捕获 `RecursionError`/`ValueError` 统一为 `[E_INVALID_JSON] 全局`（退出码 2、不写/不覆盖 `req.json`、`--report` 照常写出）；Web `/api/validate` 返回 400 JSON 不再断连。`STRICT_CHECK_DIFF.md` §2.2 行 11~13 收敛为精确断言、行 14~15 保留偏宽；新增 6 项回归（`TestExtremeInputRobustness` 5 项 + `TestWebUI.test_extreme_inputs_do_not_crash_server` 1 项）。
- **流程**：先补 6 项红灯回归（`3796219`）再修复（`4fb141b`），PR #98 经组长（非作者）Approve 合入 `main @ c891b38`，组长复验并在 #94 回帖关闭（2026-12-22）；累计缺陷 24/24 已关闭（100%）。

### 最终测试数与验证命令（D6 收尾，`main` @ `8311882`）

在仓库根目录依次执行：

```bat
python -m unittest discover -s tests
python -m unittest discover -s ui_params/tests
python -m unittest discover -s post_export/tests -t .
```

| 套件 | 用例数 | 结果 |
|---|---|---|
| `tests` | 61 | **61/61 OK** |
| `ui_params/tests` | 72（≥ 49 基线；49 → 60 → 66 → 72） | **72/72 OK** |
| `post_export/tests` | 42 | **42/42 OK** |
| 合计 | **175** | **175/175 OK（100%）** |

### 多工况荷载组合 `combinations` 校验（2026-12-23，向后兼容只增）

- 表单（`--spec`/`build_request(strict=False)`）：可选顶层 `combinations` 数组，每项 `{id, name?, terms?|expr?}`。`expr` 为界面表达式，如 `"LC1*1.0 + LC2*0.5"`（`+ , ， ; ；` 分隔，`*` 或 `×`，系数缺省 `1.0`，缺省时 `LC1 + LC2` 合法）；校验后规范化为 `terms:[{case, factor}]`（factor 为 JSON 数值），仅当组合非空时写入 `req.json`（既有表单输出逐字段不变）。
- 严格口径（`--check`/`validate(strict=True)`/`build_request(strict=True)`）：只接受规范 `terms` 形态，`factor` 必须是有限 JSON 数值（拒绝数字字符串/bool），拒绝仅带 `expr` 的请求；与 `solve.py` 一致。
- 校验规则与错误码：`combinations` 非数组 / 项非对象 / `id` 非法或与工况 id 重复或组合间重复 / `terms` 项 `case` 不存在 / `factor` 非数值 → `E_INVALID_VALUE`；缺 `id`、`terms` 为空或同时缺 `terms`/`expr`、`expr` 为空 → `E_MISSING_FIELD`；`name` 非文本 → `E_INVALID_VALUE`。失败一次列出全部问题且不写出/不覆盖 `req.json`。
- `integration.case_entries/case_map` 追加组合条目（`id→name`，无 name 时 `组合 COMB1（LC1×1 + LC2×1.0）`，`kind="combination"`），供 `--case-map` 与界面显示组合工况名。
- 回归：`ui_params/tests` **78/78**（新增 `TestCombinationValidation` 6 条：expr 解析与严格往返、factor 口径、空组合省略、16 类非法输入、分隔符/默认系数、`--spec/--check/--case-map` CLI）。
