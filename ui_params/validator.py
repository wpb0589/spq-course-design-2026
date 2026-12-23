# -*- coding: utf-8 -*-
"""参数 / 工况输入校验与 req.json 构建（严格遵循 docs/data_contract.md v1.0）。

设计要点
--------
- 单一校验入口：界面（param_ui.py）、命令行（req_cli.py）、测试全部调用本模块，
  避免“界面能过、求解器不认”的两套规则。
- 收集全部问题再返回（不 fail-fast），中文提示、带字段路径与契约错误码，
  便于界面逐项高亮，也便于设计评审 / 边界值测试逐条对照。
- 校验不通过时 build_request 抛 ValidationError，调用方不得写出 req.json，
  保证“绝不产出非法请求”。
- 两档口径（见 validate / validate_form / build_request 的 strict 参数）：
  * 严格口径（validate() 默认、req_cli.py --check）：入口主要规则与
    model_solver/solve.py 一致——schema_version 必须存在且为字符串 "1.0"；
    solver.n_points 只接受 int，拒绝 bool、整值 float（如 11.0）与文本；
    L/b/h/E/nu/q/P/x 只接受 JSON 数值（有限 int/float，拒绝 bool 与任何字符串，
    含数字字符串 "10000" 与空白串）；solver.method 出现时必须为 analytic/beam_fem
    （null、空白串同样拒绝）。已知错误码/宽松差异清单见 STRICT_CHECK_DIFF.md。
  * 宽松口径（validate_form()、build_request() 默认）：面向界面/表单原始输入，
    schema_version 可缺省（输出补 "1.0"），n_points 接受 "11" / 11.0 并规范化为 int，
    数值字段接受数字字符串并解析为 float；空白串按 U-25 视为未填写
    （可选 nu 省略，method 取默认 analytic）。

单一来源：桥型/工况类型/求解方法枚举、id 长度、n_points 与 nu 边界均从
form_spec.py 派生（本模块不另写一套常量），避免“界面元数据改了、校验没跟着改”。

字段路径约定
------------
- 全局：``schema_version`` / ``project`` / ``bridge`` / ``cases`` / ``solver`` / ``meta``
- 桥梁参数：``bridge.type`` / ``bridge.L`` / ``bridge.b`` / ``bridge.h`` / ``bridge.E`` / ``bridge.nu``
- 工况：``cases[0].id`` / ``cases[0].kind`` / ``cases[0].q`` / ``cases[0].P`` / ``cases[0].x``
- 求解选项：``solver.method`` / ``solver.n_points``

错误码取自契约：E_INVALID_JSON / E_MISSING_FIELD / E_INVALID_VALUE /
E_INVALID_LOAD_X / E_UNSUPPORTED_TYPE。
"""
from __future__ import annotations

import copy
import math
import re
from dataclasses import dataclass
from typing import Any, Mapping

from . import form_spec

SCHEMA_VERSION = "1.0"
DEFAULT_PROJECT = "SPQ-2026-G08 梁桥受力分析"
DEFAULT_AUTHOR = "马法镇"
DEFAULT_META_NOTE = "ui_params 参数/工况界面生成"

# 契约错误码
E_INVALID_JSON = "E_INVALID_JSON"
E_MISSING_FIELD = "E_MISSING_FIELD"
E_INVALID_VALUE = "E_INVALID_VALUE"
E_INVALID_LOAD_X = "E_INVALID_LOAD_X"
E_UNSUPPORTED_TYPE = "E_UNSUPPORTED_TYPE"

# 枚举与边界常量统一从 form_spec.py（界面/文档/校验的单一来源）派生。
SUPPORTED_TYPES = tuple(item["value"] for item in form_spec.BRIDGE_TYPES if item.get("enabled"))
UNSUPPORTED_TYPES = tuple(item["value"] for item in form_spec.BRIDGE_TYPES if not item.get("enabled"))
CASE_KINDS = tuple(item["value"] for item in form_spec.CASE_KINDS)
SOLVER_METHODS = tuple(item["value"] for item in form_spec.SOLVER_METHODS)

DEFAULT_SOLVER_METHOD = form_spec.SOLVER_LIMITS["method_default"]
N_POINTS_MIN = int(form_spec.SOLVER_LIMITS["n_points_min"])
N_POINTS_MAX = int(form_spec.SOLVER_LIMITS["n_points_max"])
N_POINTS_DEFAULT = int(form_spec.SOLVER_LIMITS["n_points_default"])
NU_MIN = float(form_spec.NUMERIC_LIMITS["nu_min"])
NU_MAX_EXCLUSIVE = float(form_spec.NUMERIC_LIMITS["nu_max_exclusive"])
ID_MIN_LEN = int(form_spec.NUMERIC_LIMITS["id_min_len"])
ID_MAX_LEN = int(form_spec.NUMERIC_LIMITS["id_max_len"])

# 用 fullmatch 匹配（不依赖 $，避免 Python 中 $ 放行尾部换行）
ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{%d,%d}" % (ID_MIN_LEN, ID_MAX_LEN))
NUMBER_PATTERN = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
INT_PATTERN = re.compile(r"[+-]?[0-9]+")
_ABSENT = object()  # 区分“字段缺省”与“字段值为 null”

# 桥梁数值参数：(键, 中文名, 单位) —— 取自 form_spec.BRIDGE_FIELDS（不含可省略的 nu）
_BRIDGE_POSITIVE_FIELDS = tuple(
    (field["key"], field["label"], field["unit"])
    for field in form_spec.BRIDGE_FIELDS
    if field["key"] != "nu"
)


@dataclass(frozen=True)
class Issue:
    """一条校验问题。field 为字段路径，code 为契约错误码，message 为中文提示。"""

    field: str
    code: str
    message: str

    def as_dict(self) -> dict:
        return {"field": self.field, "code": self.code, "message": self.message}

    def __str__(self) -> str:  # pragma: no cover - 仅用于日志/调试
        where = self.field or "全局"
        return f"[{self.code}] {where}：{self.message}"


class ValidationError(ValueError):
    """输入校验失败；携带全部 Issue，调用方据此提示且不得生成 req.json。"""

    def __init__(self, issues):
        self.issues = list(issues)
        summary = "；".join(i.message for i in self.issues) or "输入不合法"
        super().__init__(summary)


def _fmt(value: Any) -> str:
    """把原始值格式化成适合中文提示的短文本。"""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        text = value.strip()
        if len(text) > 24:
            text = text[:24] + "…"
        return f"“{text}”"
    if isinstance(value, int):
        text = str(value)
        return text if len(text) <= 24 else text[:24] + "…"
    if isinstance(value, float):
        if math.isnan(value):
            return "nan"
        if math.isinf(value):
            return "inf" if value > 0 else "-inf"
        return f"{value:.12g}"
    if value is None:
        return "空"
    return repr(value)


def _num_error(name: str, unit: str, raw: Any, reason: str) -> str:
    unit_part = f"（单位 {unit}）" if unit else ""
    if reason == "not_finite":
        return f"{name} 必须是有限数值，当前为 {_fmt(raw)}{unit_part}"
    return f"{name} 必须是数值，当前为 {_fmt(raw)}{unit_part}"


def parse_number(value: Any) -> tuple[float | None, str | None]:
    """把表单/JSON 原始值解析为有限浮点数。

    返回 ``(数值, None)`` 或 ``(None, 原因)``，原因取值：
    ``"missing"``（未填/空白）、``"not_number"``、``"not_finite"``（nan/inf）。
    接受数值与数字字符串（界面输入框拿到的都是字符串），拒绝布尔值。
    """
    if value is None:
        return None, "missing"
    if isinstance(value, bool):
        return None, "not_number"
    if isinstance(value, (int, float)):
        try:
            number = float(value)
        except (OverflowError, ValueError):
            # 极大 JSON 整数（如 10**400）无法转为 float：按非有限数值拒绝，不向上抛异常
            return None, "not_finite"
        if not math.isfinite(number):
            return None, "not_finite"
        return number, None
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None, "missing"
        if not NUMBER_PATTERN.fullmatch(text):
            return None, "not_number"
        try:
            number = float(text)
        except ValueError:
            return None, "not_number"
        if not math.isfinite(number):
            return None, "not_finite"
        return number, None
    return None, "not_number"


def parse_strict_number(value: Any) -> tuple[float | None, str | None]:
    """严格口径的数值解析：与 model_solver/solve.py 的 ``_num()`` 一致。

    只接受 JSON 数值（int/float，排除 bool）且必须有限；**任何字符串**（数字字符串
    ``"10000"`` 与空白串 ``"   "``）都按“非数值”拒绝（宽松表单口径才由
    :func:`parse_number` 解析文本、按 U-25 把空白串视为未填写）。``None`` 视为
    缺失，返回 ``"missing"`` 由调用方按字段语义处理。返回值约定同 :func:`parse_number`。
    """
    if value is None:
        return None, "missing"
    if isinstance(value, bool):
        return None, "not_number"
    if isinstance(value, (int, float)):
        try:
            number = float(value)
        except (OverflowError, ValueError):
            return None, "not_finite"
        if not math.isfinite(number):
            return None, "not_finite"
        return number, None
    # str（含空白串）与其它类型一律按“非数值”拒绝，与 solve.py::_num 一致
    return None, "not_number"


def _parse_int(value: Any) -> tuple[int | None, str | None]:
    """解析整数（n_points）：接受整数、整值浮点与纯数字字符串，拒绝布尔值。"""
    if value is None:
        return None, "missing"
    if isinstance(value, bool):
        return None, "not_int"
    if isinstance(value, int):
        return value, None
    if isinstance(value, float):
        if not math.isfinite(value) or not value.is_integer():
            return None, "not_int"
        return int(value), None
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None, "missing"
        if not INT_PATTERN.fullmatch(text):
            return None, "not_int"
        try:
            return int(text), None
        except ValueError:
            # 超长数字串（超过 Python int 字符串转换上限）按非整数处理
            return None, "not_int"
    return None, "not_int"


def _normalize_float(value: float) -> float:
    """避免 -0.0 等噪声进入 req.json。"""
    return 0.0 if value == 0 else float(value)


def _check(raw: Any, *, strict: bool = False) -> tuple[dict | None, list[Issue]]:
    """校验并规范化请求。

    strict=False：宽松口径（界面/表单原始输入），缺省 schema_version 可接受、
    n_points 接受整值 float 与数字字符串并规范化为 int，数值字段接受数字字符串。
    strict=True：严格口径（--check / 已有 req.json），入口主要规则与 solve.py 一致：
    schema_version 必须为 "1.0"、n_points 仅 int、数值字段仅 JSON 数值（拒绝任何字符串）、
    solver.method 出现时必须合法（null/空白拒绝）。
    """
    issues: list[Issue] = []

    def add(field: str, code: str, message: str) -> None:
        issues.append(Issue(field, code, message))

    # 数值字段解析：严格口径与 solve.py::_num 一致（拒绝 bool 与任何字符串），表单口径保留宽松解析
    parse_num = parse_strict_number if strict else parse_number

    # ---------------- 顶层 ----------------
    if not isinstance(raw, Mapping):
        add("", E_INVALID_JSON, "请求内容必须是 JSON 对象")
        return None, issues

    schema_raw = raw.get("schema_version", _ABSENT)
    if strict:
        # 与 solve.py 一致：req.get("schema_version") 必须严格等于字符串 "1.0"
        if schema_raw is _ABSENT or schema_raw is None:
            add("schema_version", E_INVALID_VALUE, f'缺少 schema_version，必须为字符串 "{SCHEMA_VERSION}"')
        elif not isinstance(schema_raw, str) or schema_raw != SCHEMA_VERSION:
            add(
                "schema_version",
                E_INVALID_VALUE,
                f'schema_version 必须为字符串 "{SCHEMA_VERSION}"，当前为 {_fmt(schema_raw)}',
            )
    elif schema_raw is not _ABSENT and schema_raw is not None and schema_raw != SCHEMA_VERSION:
        add("schema_version", E_INVALID_VALUE, f'schema_version 必须为 "{SCHEMA_VERSION}"，当前为 {_fmt(schema_raw)}')

    project_raw = raw.get("project")
    if project_raw is None:
        project_out = DEFAULT_PROJECT
    elif isinstance(project_raw, str):
        project_out = project_raw.strip() or DEFAULT_PROJECT
    else:
        add("project", E_INVALID_VALUE, f"project 必须是文本，当前为 {_fmt(project_raw)}")
        project_out = DEFAULT_PROJECT

    meta_raw = raw.get("meta")
    if meta_raw is None:
        meta_out: dict = {"author": DEFAULT_AUTHOR, "note": DEFAULT_META_NOTE}
    elif isinstance(meta_raw, Mapping):
        meta_out = copy.deepcopy(dict(meta_raw))
    else:
        add("meta", E_INVALID_VALUE, f"meta 必须是对象，当前为 {_fmt(meta_raw)}")
        meta_out = {}

    # ---------------- bridge ----------------
    bridge_raw = raw.get("bridge")
    bridge_is_mapping = isinstance(bridge_raw, Mapping)
    if bridge_raw is None:
        add("bridge", E_MISSING_FIELD, "缺少 bridge（桥梁参数）")
    elif not bridge_is_mapping:
        add("bridge", E_INVALID_VALUE, f"bridge 必须是对象，当前为 {_fmt(bridge_raw)}")

    bridge_out: dict | None = None
    L_val: float | None = None
    if bridge_is_mapping:
        # bridge.type
        type_raw = bridge_raw.get("type")
        type_ok = False
        if type_raw is None or (isinstance(type_raw, str) and not type_raw.strip()):
            add("bridge.type", E_MISSING_FIELD, "缺少桥型 bridge.type（simply_supported / cantilever）")
        elif not isinstance(type_raw, str):
            add("bridge.type", E_INVALID_VALUE, f"桥型 bridge.type 必须是文本，当前为 {_fmt(type_raw)}")
        elif type_raw in UNSUPPORTED_TYPES:
            add(
                "bridge.type",
                E_UNSUPPORTED_TYPE,
                "连续梁（continuous）为 v1.1 预留，当前版本不支持，请选择简支梁或悬臂梁",
            )
        elif type_raw not in SUPPORTED_TYPES:
            add(
                "bridge.type",
                E_INVALID_VALUE,
                f"桥型 bridge.type 只能是 simply_supported（简支）或 cantilever（悬臂），当前为 {_fmt(type_raw)}",
            )
        else:
            type_ok = True

        # L / b / h / E
        positive_out: dict[str, float] = {}
        for key, name, unit in _BRIDGE_POSITIVE_FIELDS:
            raw_value = bridge_raw.get(key)
            number, reason = parse_num(raw_value)
            if reason == "missing":
                add(f"bridge.{key}", E_MISSING_FIELD, f"缺少必填参数 {name}（bridge.{key}）")
                continue
            if reason is not None:
                add(f"bridge.{key}", E_INVALID_VALUE, _num_error(name, unit, raw_value, reason))
                continue
            if number <= 0:
                add(f"bridge.{key}", E_INVALID_VALUE, f"{name} 必须大于 0（单位 {unit}），当前为 {_fmt(number)}")
                continue
            positive_out[key] = _normalize_float(number)
        L_val = positive_out.get("L")

        # nu（可省略；出现时 0 <= nu < 0.5）
        nu_raw = bridge_raw.get("nu")
        nu_number, nu_reason = parse_num(nu_raw)
        nu_out: float | None = None
        if nu_reason == "missing":
            pass  # 省略合法，输出中不写 nu
        elif nu_reason is not None:
            add("bridge.nu", E_INVALID_VALUE, _num_error("泊松比 nu", "", nu_raw, nu_reason))
        elif not (NU_MIN <= nu_number < NU_MAX_EXCLUSIVE):
            add(
                "bridge.nu",
                E_INVALID_VALUE,
                f"泊松比 nu 必须满足 0 ≤ nu < 0.5，当前为 {_fmt(nu_number)}",
            )
        else:
            nu_out = _normalize_float(nu_number)

        if type_ok and len(positive_out) == len(_BRIDGE_POSITIVE_FIELDS):
            bridge_out = {"type": type_raw}
            for key, _, _ in _BRIDGE_POSITIVE_FIELDS:
                bridge_out[key] = positive_out[key]
            if nu_out is not None:
                bridge_out["nu"] = nu_out

    # ---------------- cases ----------------
    cases_raw = raw.get("cases")
    cases_out: list[dict] = []
    if cases_raw is None:
        add("cases", E_MISSING_FIELD, "缺少工况列表 cases，至少需要添加 1 个工况")
    elif not isinstance(cases_raw, list):
        add("cases", E_INVALID_VALUE, f"cases 必须是数组，当前为 {_fmt(cases_raw)}")
    elif len(cases_raw) == 0:
        add("cases", E_MISSING_FIELD, "工况列表 cases 为空，至少需要添加 1 个工况")
    else:
        seen_ids: dict[str, int] = {}
        for idx, case_raw in enumerate(cases_raw):
            base = f"cases[{idx}]"
            default_tag = f"第 {idx + 1} 个工况"
            if not isinstance(case_raw, Mapping):
                add(base, E_INVALID_VALUE, f"{default_tag}必须是对象，当前为 {_fmt(case_raw)}")
                continue

            # id：必填、1~16 位字母/数字/下划线/短横线、文件内唯一
            id_raw = case_raw.get("id")
            cid: str | None = None
            if id_raw is None or (isinstance(id_raw, str) and not id_raw.strip()):
                add(f"{base}.id", E_MISSING_FIELD, f"{default_tag}缺少工况编号 id")
            elif not isinstance(id_raw, str):
                add(f"{base}.id", E_INVALID_VALUE, f"{default_tag}的编号 id 必须是文本，当前为 {_fmt(id_raw)}")
            elif not ID_PATTERN.fullmatch(id_raw):
                add(
                    f"{base}.id",
                    E_INVALID_VALUE,
                    f"{default_tag}的编号 id 只能为 1~16 位字母、数字、下划线或短横线，当前为 {_fmt(id_raw)}",
                )
            else:
                cid = id_raw
                if cid in seen_ids:
                    add(
                        f"{base}.id",
                        E_INVALID_VALUE,
                        f"工况编号 id 重复：{cid}（与第 {seen_ids[cid] + 1} 个工况相同）",
                    )
                else:
                    seen_ids[cid] = idx

            tag = default_tag + (f"（{cid}）" if cid else "")

            # name：可选展示文本
            name_out: str | None = None
            name_raw = case_raw.get("name")
            if name_raw is not None:
                if isinstance(name_raw, str):
                    name_out = name_raw.strip() or None
                else:
                    add(f"{base}.name", E_INVALID_VALUE, f"{tag}的名称 name 必须是文本，当前为 {_fmt(name_raw)}")

            # kind：uniform / point
            kind_raw = case_raw.get("kind")
            kind: str | None = None
            if kind_raw is None or (isinstance(kind_raw, str) and not kind_raw.strip()):
                add(f"{base}.kind", E_MISSING_FIELD, f"{tag}缺少荷载类型 kind（uniform / point）")
            elif not isinstance(kind_raw, str) or kind_raw not in CASE_KINDS:
                add(
                    f"{base}.kind",
                    E_INVALID_VALUE,
                    f"{tag}的荷载类型 kind 只能是 uniform 或 point，当前为 {_fmt(kind_raw)}",
                )
            else:
                kind = kind_raw

            case_out: dict | None = None
            if kind == "uniform":
                q_raw = case_raw.get("q")
                q_num, q_reason = parse_num(q_raw)
                q_ok = False
                if q_reason == "missing":
                    add(f"{base}.q", E_MISSING_FIELD, f"{tag}缺少均布荷载 q（N/m）")
                elif q_reason is not None:
                    add(f"{base}.q", E_INVALID_VALUE, _num_error("均布荷载 q", "N/m", q_raw, q_reason))
                elif q_num <= 0:
                    add(f"{base}.q", E_INVALID_VALUE, f"均布荷载 q 必须大于 0（N/m），当前为 {_fmt(q_num)}")
                else:
                    q_ok = True
                if q_ok:
                    case_out = {"id": cid}
                    if name_out:
                        case_out["name"] = name_out
                    case_out.update({"kind": "uniform", "q": _normalize_float(q_num)})

            elif kind == "point":
                p_raw = case_raw.get("P")
                p_num, p_reason = parse_num(p_raw)
                p_ok = False
                if p_reason == "missing":
                    add(f"{base}.P", E_MISSING_FIELD, f"{tag}缺少集中力 P（N）")
                elif p_reason is not None:
                    add(f"{base}.P", E_INVALID_VALUE, _num_error("集中力 P", "N", p_raw, p_reason))
                elif p_num <= 0:
                    add(f"{base}.P", E_INVALID_VALUE, f"集中力 P 必须大于 0（N），当前为 {_fmt(p_num)}")
                else:
                    p_ok = True

                x_raw = case_raw.get("x")
                x_num, x_reason = parse_num(x_raw)
                x_ok = False
                if x_reason == "missing":
                    add(f"{base}.x", E_MISSING_FIELD, f"{tag}缺少集中力作用位置 x（m）")
                elif x_reason is not None:
                    add(f"{base}.x", E_INVALID_VALUE, _num_error("集中力位置 x", "m", x_raw, x_reason))
                else:
                    # L 本身非法时无法判定 x > L，但 x < 0 仍可独立判定
                    out_of_range = x_num < 0 or (L_val is not None and x_num > L_val)
                    if out_of_range:
                        bounds = f"[0, {_fmt(L_val)}]" if L_val is not None else "[0, L]"
                        add(
                            f"{base}.x",
                            E_INVALID_LOAD_X,
                            f"集中力位置 x={_fmt(x_num)} 超出梁长范围 {bounds}（m）",
                        )
                    else:
                        x_ok = True

                if p_ok and x_ok:
                    case_out = {"id": cid}
                    if name_out:
                        case_out["name"] = name_out
                    case_out.update({
                        "kind": "point",
                        "P": _normalize_float(p_num),
                        "x": _normalize_float(x_num),
                    })

            if case_out is not None and cid is not None:
                cases_out.append(case_out)

    # ---------------- solver ----------------
    solver_raw = raw.get("solver")
    method_out = DEFAULT_SOLVER_METHOD
    n_points_out = N_POINTS_DEFAULT
    if solver_raw is None:
        pass  # 缺省：analytic / 101
    elif not isinstance(solver_raw, Mapping):
        add("solver", E_INVALID_VALUE, f"solver 必须是对象，当前为 {_fmt(solver_raw)}")
    else:
        method_raw = solver_raw.get("method", _ABSENT)
        method_desc = " 或 ".join(SOLVER_METHODS)
        if strict:
            # 与 solve.py 一致：键缺省才取默认 analytic；键存在为 null/空白/非字符串/未知值一律拒绝
            if method_raw is _ABSENT:
                method_out = DEFAULT_SOLVER_METHOD
            elif not isinstance(method_raw, str) or method_raw not in SOLVER_METHODS:
                add(
                    "solver.method",
                    E_INVALID_VALUE,
                    f"solver.method 只能是 {method_desc}，当前为 {_fmt(method_raw)}",
                )
            else:
                method_out = method_raw
        else:
            # 表单口径：null/空白视为未填写，取默认 analytic
            if (
                method_raw is _ABSENT
                or method_raw is None
                or (isinstance(method_raw, str) and not method_raw.strip())
            ):
                method_out = DEFAULT_SOLVER_METHOD
            elif not isinstance(method_raw, str) or method_raw not in SOLVER_METHODS:
                add(
                    "solver.method",
                    E_INVALID_VALUE,
                    f"solver.method 只能是 {method_desc}，当前为 {_fmt(method_raw)}",
                )
            else:
                method_out = method_raw

        if strict:
            # 与 solve.py 一致：n_points 必须是 int（bool 是 int 子类需单独排除），
            # 整值 float（11.0）与数字字符串均拒绝；缺省仍取 101。
            if "n_points" not in solver_raw:
                n_points_out = N_POINTS_DEFAULT
            else:
                n_raw = solver_raw.get("n_points")
                if isinstance(n_raw, bool) or not isinstance(n_raw, int):
                    add(
                        "solver.n_points",
                        E_INVALID_VALUE,
                        f"solver.n_points 必须是 {N_POINTS_MIN}~{N_POINTS_MAX} 的整数，"
                        f"当前为 {_fmt(n_raw)}（不接受小数、布尔或文本）",
                    )
                elif not (N_POINTS_MIN <= n_raw <= N_POINTS_MAX):
                    add(
                        "solver.n_points",
                        E_INVALID_VALUE,
                        f"采样点数 n_points 必须在 {N_POINTS_MIN}~{N_POINTS_MAX} 之间，当前为 {n_raw}",
                    )
                else:
                    n_points_out = n_raw
        else:
            n_raw = solver_raw.get("n_points")
            n_value, n_reason = _parse_int(n_raw)
            if n_reason == "missing":
                n_points_out = N_POINTS_DEFAULT
            elif n_reason is not None:
                add(
                    "solver.n_points",
                    E_INVALID_VALUE,
                    f"采样点数 n_points 必须是 {N_POINTS_MIN}~{N_POINTS_MAX} 的整数，当前为 {_fmt(n_raw)}",
                )
            elif not (N_POINTS_MIN <= n_value <= N_POINTS_MAX):
                add(
                    "solver.n_points",
                    E_INVALID_VALUE,
                    f"采样点数 n_points 必须在 {N_POINTS_MIN}~{N_POINTS_MAX} 之间，当前为 {n_value}",
                )
            else:
                n_points_out = n_value

    # ---------------- combinations（可选：多工况线性叠加荷载组合） ----------------
    # 与 model_solver/solve.py 的可选顶层字段 combinations 对应：
    #   req 形态： [{"id": "COMB1", "name": "基本组合", "terms": [{"case": "LC1", "factor": 1.0}, ...]}]
    #   表单形态（仅宽松口径）：可用 "expr": "LC1*1.0 + LC2*1.0" 代替 terms（GUI 表格编辑友好）
    # 缺省/空数组时不写出该键（既有表单/预设/测试输出保持逐字段不变）。
    combinations_out: list[dict] = []
    combos_present = "combinations" in raw and raw.get("combinations") is not None
    if combos_present:
        combos_raw = raw.get("combinations")
        if not isinstance(combos_raw, list):
            add("combinations", E_INVALID_VALUE, f"combinations 必须是数组（每项含 id 与 terms），当前为 {_fmt(combos_raw)}")
        else:
            valid_case_ids = {c["id"] for c in cases_out if isinstance(c, Mapping) and isinstance(c.get("id"), str)}
            seen_combo_ids: set[str] = set()
            for idx, item in enumerate(combos_raw):
                prefix = f"combinations[{idx}]"
                if not isinstance(item, Mapping):
                    add(prefix, E_INVALID_VALUE, f"必须是对象，当前为 {_fmt(item)}")
                    continue
                cid_raw = item.get("id")
                cid: str | None = None
                if cid_raw is None or (isinstance(cid_raw, str) and not cid_raw.strip()):
                    add(f"{prefix}.id", E_MISSING_FIELD, "缺少组合编号 id（1~16 位字母、数字、下划线或短横线）")
                elif not isinstance(cid_raw, str) or not ID_PATTERN.fullmatch(cid_raw.strip()):
                    add(f"{prefix}.id", E_INVALID_VALUE,
                        f"组合编号 id 须为 1~16 位字母、数字、下划线或短横线，当前为 {_fmt(cid_raw)}")
                else:
                    cid = cid_raw.strip()
                    if cid in valid_case_ids:
                        add(f"{prefix}.id", E_INVALID_VALUE, f"组合编号 id 与工况 id 重复：{cid}")
                        cid = None
                    elif cid in seen_combo_ids:
                        add(f"{prefix}.id", E_INVALID_VALUE, f"组合编号 id 重复：{cid}")
                        cid = None
                    else:
                        seen_combo_ids.add(cid)

                name_out = ""
                name_raw = item.get("name")
                if name_raw is not None:
                    if not isinstance(name_raw, str):
                        add(f"{prefix}.name", E_INVALID_VALUE, f"组合名称 name 必须是文本，当前为 {_fmt(name_raw)}")
                    else:
                        name_out = name_raw.strip()

                terms_out: list[dict] = []
                terms_raw = item.get("terms")
                expr_raw = item.get("expr")
                if terms_raw is None and isinstance(expr_raw, str):
                    if strict:
                        add(f"{prefix}.terms", E_MISSING_FIELD, "缺少叠加项 terms（req.json 中应为 [{case, factor}] 数组）")
                    elif not expr_raw.strip():
                        add(f"{prefix}.expr", E_MISSING_FIELD,
                            "叠加表达式不能为空（示例：LC1*1.0 + LC2*1.0）")
                    else:
                        tokens = [tok.strip() for tok in re.split(r"[+＋,，;；]", expr_raw)]
                        for tidx, tok in enumerate(tokens):
                            if not tok:
                                add(f"{prefix}.expr", E_INVALID_VALUE,
                                    "叠加表达式存在空项（示例：LC1*1.0 + LC2*1.0）")
                                continue
                            pieces = [p.strip() for p in re.split(r"[*×]", tok)]
                            if len(pieces) == 1:
                                ref, fac_raw = pieces[0], "1.0"
                            elif len(pieces) == 2:
                                ref, fac_raw = pieces[0], pieces[1]
                            else:
                                add(f"{prefix}.expr", E_INVALID_VALUE,
                                    f"叠加项格式应为 工况编号*系数（如 LC1*1.0），当前为 {_fmt(tok)}")
                                continue
                            if not ref or not ID_PATTERN.fullmatch(ref):
                                add(f"{prefix}.expr", E_INVALID_VALUE,
                                    f"叠加项工况编号不合法（须为 1~16 位字母/数字/下划线/短横线）：{_fmt(ref)}")
                                continue
                            if ref not in valid_case_ids:
                                add(f"{prefix}.expr", E_INVALID_VALUE,
                                    f"叠加项引用了不存在的工况 id：{ref}")
                                continue
                            fac, fac_reason = parse_number(fac_raw)
                            if fac is None:
                                add(f"{prefix}.expr", E_INVALID_VALUE,
                                    f"叠加系数必须为有限数值（如 1.0、0.8），当前为 {_fmt(fac_raw)}")
                                continue
                            terms_out.append({"case": ref, "factor": _normalize_float(fac)})
                elif terms_raw is None:
                    add(f"{prefix}.terms", E_MISSING_FIELD,
                        "缺少叠加项 terms（每项含 case 与可选 factor；表单也可用 expr 表达式）")
                elif not isinstance(terms_raw, list) or not terms_raw:
                    add(f"{prefix}.terms", E_MISSING_FIELD, "terms 必须是非空数组（每项含 case 与可选 factor）")
                else:
                    parse_factor = parse_strict_number if strict else parse_number
                    for tidx, term in enumerate(terms_raw):
                        tprefix = f"{prefix}.terms[{tidx}]"
                        if not isinstance(term, Mapping):
                            add(tprefix, E_INVALID_VALUE, f"必须是对象，当前为 {_fmt(term)}")
                            continue
                        ref = term.get("case")
                        ref_ok = False
                        if ref is None or (isinstance(ref, str) and not ref.strip()):
                            add(f"{tprefix}.case", E_MISSING_FIELD, "缺少工况引用 case（被叠加的工况 id）")
                        elif not isinstance(ref, str) or not ID_PATTERN.fullmatch(ref.strip()):
                            add(f"{tprefix}.case", E_INVALID_VALUE,
                                f"工况引用 case 须为 1~16 位字母/数字/下划线/短横线，当前为 {_fmt(ref)}")
                        elif ref.strip() not in valid_case_ids:
                            add(f"{tprefix}.case", E_INVALID_VALUE, f"引用了不存在的工况 id：{ref.strip()}")
                        else:
                            ref = ref.strip()
                            ref_ok = True
                        factor_raw = term.get("factor", 1.0)
                        fac, fac_reason = parse_factor(factor_raw)
                        if fac is None:
                            add(f"{tprefix}.factor", E_INVALID_VALUE,
                                f"叠加系数 factor 必须为有限数值（不接受布尔或文本），当前为 {_fmt(factor_raw)}")
                            continue
                        if ref_ok:
                            terms_out.append({"case": ref, "factor": _normalize_float(fac)})

                combo_out: dict = {"id": cid if cid is not None else str(cid_raw or "")}
                if name_out:
                    combo_out["name"] = name_out
                combo_out["terms"] = terms_out
                combinations_out.append(combo_out)

    if issues:
        return None, issues

    req = {
        "schema_version": SCHEMA_VERSION,
        "project": project_out,
        "bridge": bridge_out,
        "cases": cases_out,
        "solver": {"method": method_out, "n_points": n_points_out},
        "meta": meta_out,
    }
    if combinations_out:
        req["combinations"] = combinations_out
    return req, []


def validate(raw: Any, *, strict: bool = True) -> list[Issue]:
    """校验请求原始内容，返回全部问题；空列表表示合法。

    默认 strict=True，入口主要规则与 model_solver/solve.py 一致（已知错误码/宽松
    差异见 STRICT_CHECK_DIFF.md）：
    - schema_version 缺失 / 为 null / 非字符串 / 不等于 "1.0" → E_INVALID_VALUE；
    - solver.n_points 只接受 int（拒绝 bool、整值 float 11.0、数字字符串）；
    - L/b/h/E/nu/q/P/x 只接受有限 JSON 数值，拒绝 bool 与任何字符串（含 "10000" 与空白串）；
    - solver.method 键出现时必须为 analytic / beam_fem（null、空白串同样拒绝），缺省才取 analytic。
    界面/表单原始输入请调用 validate_form(raw)（等价于 strict=False）。
    """
    _, issues = _check(raw, strict=strict)
    return issues


def validate_form(raw: Any) -> list[Issue]:
    """界面/表单路径的宽松校验：schema_version 可缺省，n_points 接受 "11" / 11.0。"""
    return validate(raw, strict=False)


def build_request(raw: Any, *, strict: bool = False) -> dict:
    """校验通过则返回规范化的 req.json 字典；不通过抛 ValidationError（不生成非法请求）。

    默认 strict=False，面向界面/表单原始输入（n_points 接受 "11"/11.0 并规范化为 int）。
    校验已有 req.json（如 req_cli.py --check）应传 strict=True，与 solve.py 一致。
    """
    req, issues = _check(raw, strict=strict)
    if issues:
        raise ValidationError(issues)
    assert req is not None
    return req


def summarize_request(req: Mapping) -> str:
    """生成一行中文摘要，供 CLI / 界面提示使用。"""
    from .form_spec import bridge_type_label  # 局部导入避免循环依赖

    bridge = req.get("bridge", {})
    cases = req.get("cases", [])
    solver = req.get("solver", {})
    combos = req.get("combinations") or []
    type_label = bridge_type_label(str(bridge.get("type", "")))
    combo_text = f"；荷载组合 {len(combos)} 个（线性叠加）" if combos else ""
    return (
        f"桥型：{type_label}，L={_fmt(bridge.get('L'))} m，"
        f"截面 {_fmt(bridge.get('b'))}×{_fmt(bridge.get('h'))} m，E={_fmt(bridge.get('E'))} Pa；"
        f"工况 {len(cases)} 个；n_points={solver.get('n_points')}；method={solver.get('method')}{combo_text}"
    )
