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

## 当前交付（D1~D2：独立脚本 + 最小界面，纯 Python 标准库，零第三方依赖）

> 说明：本机当前未安装 Qt 5.14.2 / VS Build Tools / FastCAE 源码，因此先用“**命令行脚本 + 本地 Web 表单**”完成独立可跑通验证；D3 接入 FastCAE 时，表单字段与校验规则直接复用本目录的 `form_spec.py` 与 `validator.py`，不重写规则。

### 目录结构

| 文件 | 作用 |
|---|---|
| `FIELD_RULES.md` | **表单字段与校验规则清单**：字段总表、27 条规则（U-01~U-27，含严格/宽松两档口径）及错误码、边界值清单、验证记录 |
| `form_spec.py` | 字段 / 选项 / 默认值 / 约束的单一来源，界面与文档都由它渲染 |
| `validator.py` | 核心校验与 `req.json` 构建：严格口径 `validate(raw)` 与 `solve.py` 入口校验一致（缺/非字符串 `schema_version`、非 int `n_points` 均报 `E_INVALID_VALUE`）；表单路径用 `validate_form(raw)` 与 `build_request(raw)` 保持宽松解析并规范化为 int |
| `presets.py` | 5 个内置示例工况：V-001 简支均布、V-002 简支跨中、V-003 悬臂端部、悬臂均布、4 工况组合 |
| `req_cli.py` | 独立命令行入口：预设 / 外部表单 JSON 导出 `req.json`，或校验已有 `req.json` |
| `param_ui.py` | 最小界面服务（仅监听 `127.0.0.1`）：表单、工况增删、中文校验提示、`req.json` 预览与写出、样例结果占位 |
| `web/index.html` | 表单页面（由 `param_ui.py` 提供，无外部 CDN 依赖） |
| `examples/` | 合法示例（V-003、边界值）与 6 类错误并发示例，供手工验收 / 演示 |
| `tests/test_validator.py` | 49 个测试：校验规则、边界值、CLI、严格口径与 `solve.py` 一致性、Web 接口、求解器联调 |

### 快速开始

在仓库根目录执行：

```bat
:: 1) 命令行：用预设生成合法 req.json，并交给求解器验证
python ui_params/req_cli.py --preset combo --out out/req_ui_combo.json
python model_solver/solve.py --in out/req_ui_combo.json --out out/res.json

:: 2) 命令行：校验 / 导出外部表单 JSON（失败时退出码 2，且不写文件）
python ui_params/req_cli.py --spec ui_params/examples/valid_cantilever_tip.json --out out/req_v003.json
python ui_params/req_cli.py --spec ui_params/examples/invalid_multi_errors.json --out out/should_not_exist.json
python ui_params/req_cli.py --check fixtures/req_simple_uniform.json
python ui_params/req_cli.py --list-presets

:: 3) 最小界面：浏览器打开 http://127.0.0.1:8765/
python ui_params/param_ui.py --port 8765

:: 4) 模块测试
python -m unittest discover -s ui_params/tests -v
```

`req_cli.py` 退出码：`0` 成功；`2` 输入校验失败或 JSON 无法解析（不写文件）；`3` 写出失败。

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
- 与求解器约定一致：批量校验失败的输入 `solve.py` 同样会以退出码 2 拒绝；本模块保证在界面 / 脚本出口就拦截。`req_cli.py --check` 采用严格口径，与 `solve.py` 入口校验对齐：缺 `schema_version` 或 `schema_version` 非字符串 `"1.0"`、`n_points` 为 `11.0`/`true`/文本均报 `E_INVALID_VALUE` 并返回退出码 2；界面/表单路径（`validate_form()` / `build_request()`）仍接受 `"11"` / `11.0` 并规范化为 int，不影响现有交互与测试。

### 界面截图（运行留证）

- `evidence/ui_default.png`：默认布局（简支梁 + LC1 全跨均布 + 结果区占位）。
- `evidence/ui_invalid.png`：非法输入状态（L=-5、nu=0.5、P=0、id 含空格），输入框红色高亮、字段下方中文原因、问题清单逐项列出，且不写 `req.json`。

以上截图由 Edge 无头模式实际加载 `param_ui.py` 服务页面获得，并已通过浏览器脚本完成“导出成功 → 切换工况类型 → 添加工况 → 非法校验 → 载入预设恢复 → 再次导出”的交互验证。

### D3 接入 FastCAE 的预留

- 字段元数据（标签、单位、默认值、约束、选项）全部在 `form_spec.py`，Qt `GUIDialog` 的控件生成与 `FIELD_RULES.md` 可逐项对应。
- `validator.py` 不依赖标准库以外的任何包，C++ 侧可通过外部 Python 进程调用 `req_cli.py --spec ... --out ...`（与 `solve.py` 同样的外部进程驱动方式），或按 `FIELD_RULES.md` 在 `FITKActionOperator` 中做同等校验后再调用 `req_cli.py` 导出。
- 模块边界不变：`ui_params` 只产出 `req.json`，不直接调用求解器；结果区占位在集成后改为读取主流程传入的 `res.json`。
