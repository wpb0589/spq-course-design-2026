# ui_params 表单字段与校验规则清单

> 依据：`docs/data_contract.md` v1.0（唯一依据）。实现：`ui_params/form_spec.py`（字段定义）、`ui_params/validator.py`（校验与规范化）。
> 单位统一：长度 m、力 N、线荷载 N/m、弹性模量/应力 Pa；`x` 从梁左端起算；`q`、`P` 填正数表示竖直向下。
> 对外唯一输出：合法 `req.json`。校验不通过时不写文件、不返回请求体。

## 1. 表单字段总表

### 1.1 桥梁参数 `bridge`

| 界面控件 | req.json 字段 | 单位 | 必填 | 默认值 | 数据类型 | 约束规则 | 非法错误码 |
|---|---|---|---|---|---|---|---|
| 桥型单选（简支/悬臂/连续梁置灰） | `bridge.type` | — | 是 | `simply_supported` | string | 仅 `simply_supported`（简支）、`cantilever`（悬臂）；`continuous` 置灰提示 v1.1 预留 | `E_MISSING_FIELD` / `E_INVALID_VALUE`；`continuous` 为 `E_UNSUPPORTED_TYPE` |
| 跨径输入框 | `bridge.L` | m | 是 | `20` | number | 有限数值且 `L > 0` | `E_MISSING_FIELD` / `E_INVALID_VALUE` |
| 截面宽输入框 | `bridge.b` | m | 是 | `0.3` | number | 有限数值且 `b > 0` | `E_MISSING_FIELD` / `E_INVALID_VALUE` |
| 截面高输入框 | `bridge.h` | m | 是 | `0.8` | number | 有限数值且 `h > 0` | `E_MISSING_FIELD` / `E_INVALID_VALUE` |
| 弹性模量输入框 | `bridge.E` | Pa | 是 | `30000000000`（30 GPa） | number | 有限数值且 `E > 0`；30 GPa 可填 `30000000000` 或 `3e10` | `E_MISSING_FIELD` / `E_INVALID_VALUE` |
| 泊松比输入框（可留空） | `bridge.nu` | — | 否 | `0.2`；留空则不写入 | number | 出现时须为有限数值且 `0 ≤ nu < 0.5`（`nu = 0` 合法，`nu = 0.5` 非法） | `E_INVALID_VALUE` |

### 1.2 荷载工况 `cases`（列表，至少 1 条，可增 / 删 / 选）

| 界面控件 | req.json 字段 | 单位 | 必填 | 默认值 | 约束规则 | 非法错误码 |
|---|---|---|---|---|---|---|
| 工况编号输入框 | `cases[].id` | — | 是 | 新增时自动生成 `LC{n}` | 1~16 位字母 / 数字 / 下划线 / 短横线（`^[A-Za-z0-9_-]{1,16}$`）；**同一文件内唯一** | 缺失 `E_MISSING_FIELD`；格式错 / 重复 `E_INVALID_VALUE` |
| 工况名称输入框 | `cases[].name` | — | 否 | 空（不写入） | 文本，仅展示用；空白忽略 | `E_INVALID_VALUE`（非文本） |
| 荷载类型下拉 | `cases[].kind` | — | 是 | `uniform` | 仅 `uniform`（全跨均布）或 `point`（集中力） | `E_MISSING_FIELD` / `E_INVALID_VALUE` |
| 均布荷载输入框（`kind=uniform` 时显示） | `cases[].q` | N/m | 是（uniform） | 新增时为空白 | 有限数值且 `q > 0`，全跨满布 | `E_MISSING_FIELD` / `E_INVALID_VALUE` |
| 集中力输入框（`kind=point` 时显示） | `cases[].P` | N | 是（point） | 新增时为空白 | 有限数值且 `P > 0` | `E_MISSING_FIELD` / `E_INVALID_VALUE` |
| 作用位置输入框（`kind=point` 时显示） | `cases[].x` | m | 是（point） | 新增时为空白 | 有限数值且 `0 ≤ x ≤ L`；`x=0`、`x=L` 均合法（荷载作用于支座） | 缺少数值 `E_MISSING_FIELD` / 非数值 `E_INVALID_VALUE`；越界 `E_INVALID_LOAD_X` |

> `kind` 与荷载字段匹配：`uniform` 只输出 `q`，`point` 只输出 `P`、`x`；多余字段不会带入 `req.json`。

### 1.3 求解选项 `solver`、顶层字段

| 界面控件 | req.json 字段 | 必填 | 默认值 | 约束规则 | 非法错误码 |
|---|---|---|---|---|---|
| 求解方法下拉 | `solver.method` | 否 | `analytic` | 仅 `analytic` 或 `beam_fem` | `E_INVALID_VALUE` |
| 采样点数输入框 | `solver.n_points` | 否 | `101` | **整数**且 `5 ≤ n_points ≤ 10001`（表单路径把 `"11"` / `11.0` 规范化为 int；`11.5`、`"abc"`、`true` 非法；`--check` 严格口径只接受 int，`11.0` 也拒绝） | `E_INVALID_VALUE` |
| 无（由程序固定写出） | `schema_version` | 是 | `"1.0"` | 固定 `"1.0"`；表单路径缺省自动补，`--check` 严格口径要求必须存在且为字符串 `"1.0"` | `E_INVALID_VALUE` |
| 无（默认项目名） | `project` | 否 | `SPQ-2026-G08 梁桥受力分析` | 文本 | `E_INVALID_VALUE` |
| 无（默认作者信息） | `meta` | 否 | `{"author":"马法镇","note":"ui_params 参数/工况界面生成"}` | JSON 对象，原样透传，不参与计算 | `E_INVALID_VALUE` |

## 2. 校验规则编号表（可直接对应测试用例 / 评审项）

| 规则号 | 校验对象 | 规则 | 中文提示示例 | 错误码 |
|---|---|---|---|---|
| U-01 | `bridge.type` | 必填，枚举 `simply_supported` / `cantilever` | 缺少桥型 bridge.type（simply_supported / cantilever） | `E_MISSING_FIELD` / `E_INVALID_VALUE` |
| U-02 | `bridge.type=continuous` | 置灰并拒绝，提示 v1.1 预留 | 连续梁（continuous）为 v1.1 预留，当前版本不支持，请选择简支梁或悬臂梁 | `E_UNSUPPORTED_TYPE` |
| U-03 | `bridge.L/b/h/E` | 必填，不接受缺失/空白 | 缺少必填参数 跨径 L（bridge.L） | `E_MISSING_FIELD` |
| U-04 | `bridge.L/b/h/E` | 必须是有限数值（拒绝字母、布尔、NaN、inf） | 跨径 L 必须是数值，当前为 “abc”（单位 m） | `E_INVALID_VALUE` |
| U-05 | `bridge.L/b/h/E` | 必须严格大于 0（`=0`、负数均拒绝） | 跨径 L 必须大于 0（单位 m），当前为 0 | `E_INVALID_VALUE` |
| U-06 | `bridge.nu` | 可省略；出现时必须是有限数值 | 泊松比 nu 必须是数值，当前为 “abc” | `E_INVALID_VALUE` |
| U-07 | `bridge.nu` | `0 ≤ nu < 0.5`（上界严格小于） | 泊松比 nu 必须满足 0 ≤ nu < 0.5，当前为 0.5 | `E_INVALID_VALUE` |
| U-08 | `cases` | 必须存在、为数组且至少 1 项 | 工况列表 cases 为空，至少需要添加 1 个工况 | `E_MISSING_FIELD` / `E_INVALID_VALUE` |
| U-09 | `cases[i]` | 每项必须是对象 | 第 1 个工况必须是对象 | `E_INVALID_VALUE` |
| U-10 | `cases[i].id` | 必填文本，1~16 位字母/数字/下划线/短横线 | 第 1 个工况的编号 id 只能为 1~16 位字母、数字、下划线或短横线，当前为 “LC 1” | `E_MISSING_FIELD` / `E_INVALID_VALUE` |
| U-11 | `cases[i].id` | 全文件唯一，重复指向首个同号工况 | 工况编号 id 重复：LC1（与第 1 个工况相同） | `E_INVALID_VALUE` |
| U-12 | `cases[i].kind` | 必填，仅 `uniform` / `point` | 第 1 个工况的荷载类型 kind 只能是 uniform 或 point，当前为 “distributed” | `E_MISSING_FIELD` / `E_INVALID_VALUE` |
| U-13 | `cases[i].q` | `kind=uniform` 必填且有限数值 | 第 1 个工况（LC1）缺少均布荷载 q（N/m） | `E_MISSING_FIELD` / `E_INVALID_VALUE` |
| U-14 | `cases[i].q` | `q > 0` | 均布荷载 q 必须大于 0（N/m），当前为 0 | `E_INVALID_VALUE` |
| U-15 | `cases[i].P` | `kind=point` 必填且有限数值 | 第 1 个工况（LC2）缺少集中力 P（N） | `E_MISSING_FIELD` / `E_INVALID_VALUE` |
| U-16 | `cases[i].P` | `P > 0` | 集中力 P 必须大于 0（N），当前为 -100 | `E_INVALID_VALUE` |
| U-17 | `cases[i].x` | `kind=point` 必填且有限数值 | 第 1 个工况（LC2）缺少集中力作用位置 x（m） | `E_MISSING_FIELD` / `E_INVALID_VALUE` |
| U-18 | `cases[i].x` | `0 ≤ x ≤ L`，`x<0` 或 `x>L` 拒绝 | 集中力位置 x=25 超出梁长范围 [0, 20]（m） | `E_INVALID_LOAD_X` |
| U-19 | `solver.method` | 缺省 `analytic`，仅 `analytic` / `beam_fem`；表单口径 `null`/空白串视为未填写取默认；严格口径键存在为 `null`/空白串/未知值均拒绝（D4-02，与 `solve.py` 一致） | solver.method 只能是 analytic 或 beam_fem，当前为 “fdm” | `E_INVALID_VALUE` |
| U-20 | `solver.n_points` | 缺省 101，整数且 `5 ≤ n ≤ 10001`；表单路径接受 `"11"` / `11.0` 并规范化为 int | 采样点数 n_points 必须在 5~10001 之间，当前为 3 | `E_INVALID_VALUE` |
| U-21 | `schema_version` | 表单路径出现时必须为 `"1.0"`（缺省补 `"1.0"`）；严格口径见 U-26 | schema_version 必须为 "1.0"，当前为 “2.0” | `E_INVALID_VALUE` |
| U-22 | `meta` | 出现时必须为对象，原样透传 | meta 必须是对象 | `E_INVALID_VALUE` |
| U-23 | 全部字段 | 一次性收集并提示**所有**问题，不 fail-fast | 校验未通过：共 N 项问题 | — |
| U-24 | 输出 | 存在任一问题时**不生成 / 不覆盖** `req.json`，CLI 退出码 2、HTTP 返回 `ok=false` | 校验失败，未生成 req.json（共 N 项问题） | — |
| U-25 | 文本输入（表单/宽松口径） | 空白串（`""` / 纯空格）与 `null` 视为“未填写”，必填项报 `E_MISSING_FIELD`；未要求必填的 `nu` 空白则省略该字段、`method` 空白取默认。**严格口径下字符串（含空白串）按“非数值”报 `E_INVALID_VALUE`**（见 U-28、D4-02） | 缺少必填参数 跨径 L（bridge.L） | `E_MISSING_FIELD` |
| U-26 | `schema_version`（严格口径：`validate()` / `req_cli.py --check`） | 必须存在且为字符串 `"1.0"`；缺失、`null`、数值 `1.0`、其它字符串一律拒绝（与 `solve.py` 入口一致） | 缺少 schema_version，必须为字符串 "1.0" | `E_INVALID_VALUE` |
| U-27 | `solver.n_points`（严格口径：`validate()` / `req_cli.py --check`） | 只接受 `int`，拒绝 `bool`、整值 float（`11.0`）与数字字符串；缺省仍取 101（与 `solve.py` 入口一致） | solver.n_points 必须是 5~10001 的整数，当前为 11（不接受小数、布尔或文本） | `E_INVALID_VALUE` |
| U-28 | 数值字段 `bridge.L/b/h/E/nu`、`cases[].q/P/x`（严格口径：`validate()` / `req_cli.py --check`） | 只接受有限 JSON 数值（`int`/`float`、非 `bool`），拒绝**任何字符串**（数字字符串 `"10000"`/`" 10000 "`/`"1e4"` 与空白串 `""`/`"   "` 均报 `E_INVALID_VALUE`）；`null` 按缺失处理（必填项 `E_MISSING_FIELD`、`nu` 省略）（D4-02 与 `solve.py::_num` 一致）；表单口径空白串仍按 U-25 视为未填写 | 均布荷载 q 必须是数值，当前为 “10000”（单位 N/m）；数字字符串仅按 ASCII `0-9` 解析，全角/阿拉伯-印度数字按非数值拒绝 | `E_INVALID_VALUE` |

> 两档口径的边界（issue #7、#26；D4-02）：**严格口径**用于校验已有 `req.json`（`validate()` 默认、
> `req_cli.py --check`、`--check` 内部 `build_request(strict=True)`），入口主要规则与
> `model_solver/solve.py` 对齐——`schema_version` 必须为字符串 `"1.0"`、`solver.n_points` 仅 `int`、
> `L/b/h/E/nu/q/P/x` 仅有限 JSON 数值（任何字符串含空白串均 `E_INVALID_VALUE`、退出码 2）、
> `solver.method` 出现时仅 `analytic`/`beam_fem`（`null`/空白串拒绝）、`cases[].id` 用 `fullmatch`
> 拒绝尾部换行（D4-01）；**宽松口径**用于界面/表单原始输入（`validate_form()`、`build_request()`
> 默认、`param_ui.py`、`--spec`），保留字符串数值、整值浮点解析并规范化，空白串视为未填写。
>
> 已知差异（错误码分类、solve 侧偏宽项）不在本表重复罗列，统一见 **`STRICT_CHECK_DIFF.md`**；
> 模块内枚举/边界常量（桥型、工况类型、求解方法、`id` 长度、`n_points`、`nu` 边界、默认方法）
> 均由 `form_spec.py` 派生（D4-04），由 `TestFormSpecValidatorSingleSource` 锁定一致性。
>
> `--spec` 接口 v1.0 已冻结（2026-12-22，与王鹏博对齐，详见 `D3_INTEGRATION.md` §2 与 `FORM_ALIGNMENT.md`）：失败时 stderr 统一为 `[校验失败] <来源> 校验未通过（共 N 项问题）：` + 逐条 `[E_CODE] field：中文原因`；JSON 语法错/非 UTF-8/文件不可读/目录按 `[E_INVALID_JSON] 全局` 报出，退出码 2 且无 Python traceback；任何失败都不写/不覆盖 `req.json`，`--report` 同步写出 `ok=false` 与全量 `issues`；`--report` 写入失败按退出码 3（`req_cli.py` D4-03）。

## 3. 边界值清单（与 `ui_params/tests/test_validator.py` 对应）

| 类别 | 输入 | 期望结果 | 用例位置 |
|---|---|---|---|
| `L/b/h/E` 下界 | `0`、`-0.001`、`-1`、`-3e10` | 拒绝：`E_INVALID_VALUE` | `TestBridgeValidation.test_positive_fields_reject_zero_and_negative` |
| `L/b/h/E` 合法最小侧 | 任意正有限值（如 `E=1e-6`、`L=1e-9`） | 通过 | `TestValidRequests.test_boundary_values_are_accepted` |
| `nu` 下界 | `0`、`0.0` | 通过并写入 `0.0` | 同上 |
| `nu` 上界 | `0.499999` 通过；`0.5`、`0.500001`、`1` 拒绝 | 通过 / `E_INVALID_VALUE` | 同上、`test_nu_out_of_range_or_invalid` |
| 均布 `q` | `q=0`、`q<0` 拒绝；`q=1e-9` 通过 | 拒绝 `E_INVALID_VALUE` / 通过 | `test_uniform_missing_q_and_non_positive_q` |
| 集中力 `P` | `P=0`、`P<0` 拒绝；`P>0` 通过 | 拒绝 `E_INVALID_VALUE` | `test_point_non_positive_P` |
| 集中力位置 `x` | `x=0`、`x=L=20` 通过；`x=-0.001`、`x=20.0001`、`x=25` 拒绝 | 通过 / `E_INVALID_LOAD_X` | `test_boundary_values_are_accepted`、`test_point_x_out_of_range` |
| 集中力位置缺字段 | point 只给 `P` 或只给 `x` | 拒绝：对应字段 `E_MISSING_FIELD` | `test_point_missing_P_or_x` |
| 工况列表 | `cases=[]`、缺 `cases` | 拒绝：`cases` `E_MISSING_FIELD` | `test_cases_empty_or_missing` |
| 工况 id 长度 | 1 位、16 位通过；17 位拒绝 | 通过 / `E_INVALID_VALUE` | `test_id_rules` |
| 工况 id 字符 | 字母数字 `_` `-` 通过；空格、中文、`.`、`/`、`@` 拒绝 | 通过 / `E_INVALID_VALUE` | `test_id_rules` |
| 工况 id 重复 | `LC1, LC2, LC1` | 第 3 条报重复 `E_INVALID_VALUE` | `test_duplicate_case_ids` |
| `n_points` | 表单路径：`5`、`10001`、`"101"`、`101.0` 通过并转 int；`4`、`10002`、`11.5`、`"abc"`、`true` 拒绝。严格口径：`11.0`、`"11"`、`true` 拒绝 | 通过 / `E_INVALID_VALUE` | `TestSolverValidation`、`TestStrictCheckMatchesSolver` |
| `schema_version` 严格口径 | 缺失、`null`、`1.0`、`1`、`"2.0"` 拒绝；`"1.0"` 通过 | 拒绝 `E_INVALID_VALUE`；`--check` 退出码 2 且与 `solve.py` 一致 | `TestStrictCheckMatchesSolver.test_missing_or_non_string_schema_version_rejected` |
| 数值字段严格口径（issue #26，D4-02 补充空白串） | `L/b/h/E/nu/q/P/x` 传 `"20"`、`"0.3"`、`"0.8"`、`"3e10"`、`"0.2"`、`"10000"`/`" 10000 "`/`"1e4"`、`"100000"`、`"10"`、空白串 `""`/`"   "`：严格口径与 `--check` 报 `E_INVALID_VALUE` 退出码 2，`solve.py` 同样退出码 2（`x` 非数值时 solve 归 `E_INVALID_LOAD_X`，两侧均拒绝）；表单路径解析为数值、空白串按 U-25 报 `E_MISSING_FIELD` | 严格拒绝 / 表单通过（空白按未填） | `TestStrictCheckMatchesSolver.test_numeric_strings_rejected_strict_and_match_solver`、`test_form_spec_path_accepts_numeric_strings_while_check_rejects`、`TestBridgeValidation`/`TestCaseValidation` |
| 桥型 | `simply_supported`、`cantilever` 通过；`continuous` → `E_UNSUPPORTED_TYPE`；`truss` → `E_INVALID_VALUE` | 见左 | `test_continuous_is_unsupported_with_contract_code` |
| 多问题并发 | 同时含桥型、nu、q、重复 id、x 越界、n_points 越界 | 一次返回 6 项问题且不写文件 | `TestExamples.test_invalid_example_reports_all_expected_rules` |

## 4. 结果区占位说明

- 数据源固定为只读样例 `fixtures/res_simple_uniform.json`（简支梁 `L=20 m`、`q=10000 N/m`、`n_points=11`、工况 `LC1`）。
- 界面展示其 `extrema`：`M_max`、`M_min`、`w_max`、`sigma_max`、`V_max`、`V_min`（界面换算为 kN·m / mm / MPa / kN），并明确标注“占位数据，不随表单变化”。
- 该区域不等求解器模块，D3 集成后替换为 `req.json → solve.py → res.json` 的实时结果；预览字段与契约 `res.json` 的 `extrema` 键名一一对应。

## 5. 验证记录（2026-12-21，D1）

| 验证项 | 命令 | 结果 |
|---|---|---|
| 模块单元测试（校验规则、CLI、Web 接口、求解器联调） | `python -m unittest discover -s ui_params/tests` | `Ran 47 tests … OK`（D1 基线）；修复 issue #7 后 `Ran 49 tests … OK`；D3 集成接口（`--form-spec`/`--report`/`--case-map`）新增 4 项后 `Ran 53 tests … OK`；修复 issue #26（BUG-002）新增 2 项后 `Ran 55 tests … OK`；`--spec` 冻结回归（`TestSpecInterfaceFreeze`）新增 5 项后 `Ran 60 tests … OK`；D4 整改（D4-01~D4-06）新增 6 项后 `Ran 66 tests … OK` |
| `--spec` 冻结回归（2026-12-22） | `python ui_params/req_cli.py --spec ui_params/examples/spec_valid_form.json --out out/spec_demo/req.json`；`--spec ui_params/examples/spec_invalid_common.json --out ... --report ...`；坏 JSON/非 UTF-8/缺文件/目录 | 合法示例导出退出码 0、规范化 `n_points=21`（int）且 `solve.py` 退出码 0；非法示例一次列出 12 项（缺字段、`L/b/h/E≤0`、`q/P≤0`、`x` 越界、重复 `id` 等）、退出码 2、不覆盖已有 `req.json`；解析/读取异常统一 `[E_INVALID_JSON] 全局` 退出码 2 且无 traceback |
| D4 代码评审② 整改（D4-01~D4-06，2026-12-22） | `python -m unittest discover -s ui_params/tests -v`；`--spec`（`id="LC1\n"`）、`--check`（`nu="   "` / `method=null`）、`--report` 指向不可写路径、对比 `solve.py` | **66/66 OK**：D4-01 `id` 尾部换行/空白拒绝（`--spec` 退出码 2 不写文件）；D4-02 严格口径 `nu` 空白、`method` null/空白报 `E_INVALID_VALUE`，与 `solve.py` 均退出码 2，表单口径仍宽松；D4-03 `--report` 写失败（合法/非法/读失败）统一退出码 3 且校验问题保留；D4-04 常量由 `form_spec.py` 派生并有一致性断言；D4-05 差分矩阵 `TestStrictSolverDiffMatrix` 18 行实跑并文档化；D4-06 补 `/api/presets`、报告 I/O、id 换行、严格口径、单源一致性用例 |
| D5 集中测试主窗口表单同链路回归（2026-12-22） | `python ui_params/evidence/d5_form_regression/run_form_regression.py` | **59/59 PASS**（功能 13/13、边界 21/21、异常 19/19、接口健壮性 6/6）：按主窗口 `BeamReqBuilder::toRawJson` 同构生成表单 raw JSON → `req_cli.py --spec`，覆盖默认/预设、多工况、`n_points`/`nu`/`x`/`id` 边界、填错值、负数、越界、重复 `id`、多问题一次收集与失败不覆盖 `req.json`；证据 `ui_params/evidence/d5_form_regression/`（`REPORT.md`、`results.json`、`transcripts/`） |
| D5 模拟外组测试·主窗口/plugin_core CT-001~005（2026-12-22） | `python ui_params/evidence/d5_ct_mainwindow/run_ct.py --clean-dir <干净克隆>` | 干净克隆 `main @ 448e079` 实跑：CT-001 简支全跨均布 **P 34/34**；CT-002 悬臂自由端集中力 **F 31/32**（主链路通过，极值表 `V_min=0` 与 `V` 序列/曲线恒 +50000 不一致 → BUG-023 #86，低，主责 `model_solver`）；CT-003 `-uismoke` / CT-004 `-nogui` 本机无 Qt/MSVC **阻塞**（PR #79 构建机产物复核 11/11、5/5 通过）；CT-005 异常输入提示 **P 10/10**（6 类表单 + 2 类后处理异常，中文提示/退出码/不覆盖 `req.json` 均符合）；证据 `ui_params/evidence/d5_ct_mainwindow/`（`CT_REPORT.md`、`results.json`、`transcripts/`、`panels/`） |
| D6 缺陷整改（BUG-024，#94，2026-12-22） | `python -m unittest discover -s ui_params/tests`；`req_cli.py --spec/--check` 极大整数/超长数字串/深层嵌套 JSON 复现 | **72/72 OK**（新增 6 项：极大整数 `10**400` / `n_points` 5000 位数字串 / 超长 JSON 整数字面量 / 10000 层嵌套 / 全角数字 5 项 + Web 极端输入 1 项）；失败统一中文 `[E_INVALID_VALUE]` / `[E_INVALID_JSON]`、退出码 2、无 Traceback、失败不写/不覆盖 `req.json`、`--report` 正常写出 |
| 严格数值口径一致性（issue #26 / BUG-002） | `python ui_params/req_cli.py --check out/verify_bug002/bug002_req.json`（`q: "10000"`）对比 `python model_solver/solve.py --in out/verify_bug002/bug002_req.json --out out/verify_bug002/bug002_res.json` | `--check` 退出码 2，`[E_INVALID_VALUE] cases[0].q：均布荷载 q 必须是数值，当前为 “10000”（单位 N/m）`；`solve.py` 退出码 2、`results[0].error.code=E_INVALID_VALUE`；同文件走 `--spec` 表单路径退出码 0 规范化为 `q=10000.0`，导出后 `--check` 退出码 0 |
| 仓库基线测试（未改动 `tests/`） | `python -m unittest discover -s tests` | `Ran 11 tests … OK`（D1 基线）；修复 issue #7 后随 `main` 同步为 `Ran 53 tests … OK` |
| 严格口径一致性（issue #7） | `req_cli.py --check` 分别校验缺 `schema_version` 与 `n_points: 11.0` 的请求 → 对比 `solve.py` | `--check` 退出码 2 报 `E_INVALID_VALUE`；`solve.py` 同样退出码 2 / `E_INVALID_VALUE` |
| D3 主窗口集成支持（R-002/R-003，详见 `D3_INTEGRATION.md`） | `req_cli.py --form-spec`；`--spec ui_params/examples/d3_form_strings.json --out ... --report ...`；`--case-map ...`；接 `solve.py` 与 `post_export.py` | 元数据与 `form_spec.py` 一致；字符串数值/缺省 `schema_version` 的表单正常规范化导出，报告 `case_map={"LC1":"全跨均布","LC2":"LC2"}`；非法表单退出码 2、不写 `req.json` 且报告逐项给出 `field/code/message`；`case_map` 与 `res.json` 的 `case_id` 对齐 |
| 预设工况导出并求解（5 个预设） | `python ui_params/req_cli.py --preset <name> --out out/req_x.json` → `python model_solver/solve.py --in out/req_x.json --out out/res_x.json` | 全部退出码 0，`res.ok=true`，各工况 `ok=true` |
| 非法输入不生成文件 | `python ui_params/req_cli.py --spec ui_params/examples/invalid_multi_errors.json --out out/should_not_exist.json` | 退出码 2，列出 6 项中文问题，文件未生成 |
| 与只读样例一致 | `python ui_params/req_cli.py --check fixtures/req_simple_uniform.json` | 退出码 0，校验通过 |
| 示例文件 | `ui_params/examples/valid_cantilever_tip.json`（V-003）、`valid_boundary.json`（x=0/L、nu=0、n_points=5）、`invalid_multi_errors.json`（6 类错误）、`spec_valid_form.json`/`spec_invalid_common.json`（`--spec` 冻结示例） | 合法示例求解通过；非法示例全部拦截且不写文件 |
| 最小界面交互（Edge 无头浏览器实测） | `python ui_params/param_ui.py --port 8792` → 加载页面 → 导出 → 切换 `point` → 添加工况 → 非法输入 → 载入预设 → 再次导出 | 默认渲染 3 个桥型（连续梁置灰）、占位 `M_max=500.0 kN·m`；合法导出写出 `out/req.json`；非法输入逐项高亮且不写文件；截图见 `ui_params/evidence/` |
