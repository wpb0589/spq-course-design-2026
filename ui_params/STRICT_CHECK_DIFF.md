# 严格口径差异清单：`ui_params`（`--check` / `validate()`）↔ `model_solver/solve.py`

> 适用：`ui_params/validator.py` 严格口径（`validate()` 默认、`req_cli.py --check`）与
> `model_solver/solve.py` 入口校验（`validate_request` / `_validate_case`）的对照。
> 基线：`main @ 232025c`（2026-12-22，D4 代码评审② 王嘉程 → 马法镇，意见 D4-05）。
> 可由测试 `ui_params/tests/test_validator.py::TestStrictSolverDiffMatrix` 自动复核。

## 1. 结论口径

- **两档口径**：严格口径（`validate()` 默认、`req_cli.py --check`）用于复验已有 `req.json`；
  宽松口径（`validate_form()`、`build_request()` 默认、`param_ui.py`、`--spec`）面向界面/表单
  原始输入（数值可为数字字符串、空白串按 U-25 视为未填写、`nu` 空白省略、`method` 空白取默认）。
- **一致的入口规则**：`schema_version` 必须为字符串 `"1.0"`；`solver.n_points` 仅接受 `int`
  （拒绝 `bool`、整值 float `11.0`、数字字符串）；`L/b/h/E/nu/q/P/x` 仅接受有限 JSON 数值
  （拒绝 `bool` 与任何字符串，含 `"10000"` 与空白串）；`solver.method` 键出现时必须为
  `analytic`/`beam_fem`（`null`/空白/未知值拒绝）；`bridge.type=continuous` → `E_UNSUPPORTED_TYPE`；
  集中力 `x` 越界 → `E_INVALID_LOAD_X`。
- **不再声称“严格完全一致”**：双方对非法输入都以退出码 2 拒绝（不产出结果），但在
  “错误码分类”与“solve 侧偏宽项”上仍有下列已知差异；分别以契约语义 / `ui_params` 严格口径为准。

> 修复记录（D4-01 / D4-02，2026-12-22）：`cases[].id` 改用 `fullmatch` 拒绝尾部换行
> （`"LC1\n"`）；严格口径把 `nu` 空白串与 `solver.method` 的 `null`/空白串判为
> `E_INVALID_VALUE`（与 `solve.py` 同码）。下表已反映修复后行为。

## 2. 差异矩阵（`ui_params` 严格口径 vs `solve.py`）

“solve 退出码”为 `model_solver/solve.py --in <req> --out <res>` 的进程退出码；错误码取顶层
`error.code` 或首个失败工况 `results[].error.code`。

### 2.1 双方拒绝（退出码均为 2），仅错误码/字段分类不同

| # | 输入（基于合法 `req.json` 改一处） | `ui_params` `field` / `code` | `solve.py` `code` | 以谁为准 / 说明 |
|---|---|---|---|---|
| 1 | `bridge: []`（非对象） | `bridge` / `E_INVALID_VALUE` | `E_MISSING_FIELD` | 以 `ui_params` 契约语义为准（类型错误）；双方均拒绝 |
| 2 | 缺 `bridge.type` | `bridge.type` / `E_MISSING_FIELD` | `E_INVALID_VALUE` | 缺字段按契约报 `E_MISSING_FIELD`；双方均拒绝 |
| 3 | 缺 `cases[].kind` | `cases[0].kind` / `E_MISSING_FIELD` | `E_INVALID_VALUE` | 同上 |
| 4 | 缺 `cases[].q`（uniform） | `cases[0].q` / `E_MISSING_FIELD` | `E_INVALID_VALUE` | 同上 |
| 5 | 缺 `cases[].id`（或空串） | `cases[0].id` / `E_MISSING_FIELD` | `E_INVALID_VALUE` | 同上 |
| 6 | `cases` 非数组（如对象） | `cases` / `E_INVALID_VALUE` | `E_MISSING_FIELD` | 以 `ui_params` 为准（类型错误） |
| 7 | 单工况非对象（如 `cases:[1]`） | `cases[0]` / `E_INVALID_VALUE` | `E_INVALID_JSON` | 以 `ui_params` 为准 |
| 8 | point 工况缺 `P` | `cases[0].P` / `E_MISSING_FIELD` | `E_INVALID_VALUE` | 缺字段按契约报 `E_MISSING_FIELD` |
| 9 | point 工况缺 `x` | `cases[0].x` / `E_MISSING_FIELD` | `E_INVALID_LOAD_X` | 缺字段按契约报 `E_MISSING_FIELD` |
| 10 | `x` 非数值（如 `"abc"`） | `cases[0].x` / `E_INVALID_VALUE` | `E_INVALID_LOAD_X` | 以 `ui_params` 契约语义为准（类型错误）；`x` 越界两侧同为 `E_INVALID_LOAD_X` |

> 两档退出码均为 2 且不产生结果文件，差异只在“错误码/字段路径”文本；`ui_params` 的字段路径
> 可直接映射主窗口控件高亮，因此保留现有分类，不在本轮修改 `solve.py`。

### 2.2 solve 侧偏宽（`ui_params` 严格拒绝；11~13 已随 PR #61 对齐，14~15 仍偏宽）

| # | 输入 | `ui_params` `field` / `code` | `solve.py`（`main @ 232025c`） | 以谁为准 / 跟踪 |
|---|---|---|---|---|
| 11 | `cases[].id = "工况1"`（Unicode 字母数字） | `cases[0].id` / `E_INVALID_VALUE` | 退出码 2 + `E_INVALID_VALUE`（PR #61 已改为 ASCII `fullmatch`） | 已对齐；以 `ui_params` 为准；**#27 BUG-003 已关闭** |
| 12 | `meta: "x"` / `meta: []` | `meta` / `E_INVALID_VALUE` | 退出码 2 + `E_INVALID_VALUE`（PR #61 已校验） | 已对齐；以 `ui_params` 为准；**#28 BUG-004 已关闭** |
| 13 | `solver: []` / `solver: 0` / `solver: false` | `solver` / `E_INVALID_VALUE` | 退出码 2 + `E_INVALID_VALUE`（PR #61 已校验） | 已对齐；以 `ui_params` 为准；**#43 R-006 已关闭** |
| 14 | `project: 123` | `project` / `E_INVALID_VALUE` | 退出码 0（忽略 `project`） | 契约 `project` 为展示用文本；以 `ui_params` 严格口径为准，建议契约明确类型或 solve 同步校验 |
| 15 | `cases[].name: 123` | `cases[0].name` / `E_INVALID_VALUE` | 退出码 0（忽略 `name`） | `name` 为可选展示文本；以 `ui_params` 严格口径为准，建议契约明确或 solve 同步校验 |

> 上表 11~13 已由黄训涛 PR #61（`fix/d4-solver-review`，合入 `1cc3390`）修复，D6 复核
> 已收敛为与 §2.1 同款的精确断言（`rc=2` + `E_INVALID_VALUE`）；14~15（`project`/`name`
> 非文本）仍为 `solve.py` 侧偏宽，待契约或 solve 侧明确，`TestStrictSolverDiffMatrix`
> 对这两项保留“solve 退出码 0”的现状断言并在变化时提示同步本表。

### 2.3 已对齐项（回归用例）

| 输入 | 两侧结果 | 用例 |
|---|---|---|
| 缺 `schema_version` / `schema_version` 非 `"1.0"` | 双方退出码 2 + `E_INVALID_VALUE` | `test_missing_or_non_string_schema_version_rejected` |
| `solver.n_points = 11.0` / `true` / `"11"` | 双方退出码 2 + `E_INVALID_VALUE` | `test_n_points_strict_int_only_and_form_normalizes` |
| `q = "10000"` 等数字字符串（8 个数值字段） | 双方退出码 2 + `E_INVALID_VALUE`（`x` 非数值 solve 为 `E_INVALID_LOAD_X`，见 §2.1 #10） | `test_numeric_strings_rejected_strict_and_match_solver` |
| `bridge.nu = "   "` / `""`（D4-02 修复） | 双方退出码 2 + `E_INVALID_VALUE` | `test_blank_nu_and_null_or_blank_method_rejected_strict_like_solver` |
| `solver.method = null` / `""` / `"   "`（D4-02 修复） | 双方退出码 2 + `E_INVALID_VALUE` | 同上 |
| `bridge.nu = null` | 双方通过（省略 `nu`） | 同上 |
| `cases[].id = "LC1\n"` / `"A"*16 + "\n"`（D4-01 修复） | `ui_params` 拒绝 `E_INVALID_VALUE`（产出 `req.json` 前拦截） | `test_id_trailing_newline_and_whitespace_rejected` |

## 3. 复验方式

```bat
python -m unittest discover -s ui_params/tests
python -m unittest discover -s ui_params/tests -p test_validator.py -k StrictSolverDiffMatrix -v
```

差分矩阵只在 `ui_params/tests/` 内维护，不修改 `model_solver/solve.py`；若 solve 侧修复了
§2.2 的任一项，请同时更新本文件与 `TestStrictSolverDiffMatrix` 对应行。

> D6 复核（2026-12-22，`main @ d754b63`）：PR #61 已合入，11~13 断言收敛为精确匹配；
> 同日 BUG-024（#94）补充极端数值/超长数字串/深层 JSON 回归见 `ui_params/tests/test_validator.py::TestExtremeInputRobustness`（不影响本表口径）。
