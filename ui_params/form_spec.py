# -*- coding: utf-8 -*-
"""参数 / 工况表单的字段清单与选项定义（界面、文档、测试、校验共用的单一来源）。

单位与取值约束全部来自 docs/data_contract.md v1.0：
长度 m、力 N、线荷载 N/m、弹性模量 Pa；x 从梁左端起算。

`validator.py` 的枚举/边界常量（桥型、工况类型、求解方法、id 长度、n_points 与
nu 范围、默认求解方法）均由本模块派生，不另行硬编码；修改本文件即同时作用于
`--form-spec` 元数据与校验规则（由 `TestFormSpecValidatorSingleSource` 锁定）。
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# 桥型
# ---------------------------------------------------------------------------
BRIDGE_TYPES = [
    {
        "value": "simply_supported",
        "label": "简支梁",
        "hint": "左端 x=0 铰支，右端 x=L 滚支",
        "enabled": True,
    },
    {
        "value": "cantilever",
        "label": "悬臂梁",
        "hint": "x=0 固端，x=L 自由端",
        "enabled": True,
    },
    {
        "value": "continuous",
        "label": "连续梁（v1.1 预留）",
        "hint": "当前 v1.0 不支持，仅置灰提示；契约预留错误码 E_UNSUPPORTED_TYPE",
        "enabled": False,
    },
]

# ---------------------------------------------------------------------------
# 桥梁参数：L / b / h / E / nu
# ---------------------------------------------------------------------------
BRIDGE_FIELDS = [
    {
        "key": "L",
        "label": "跨径 L",
        "unit": "m",
        "default": 20.0,
        "rule": "L > 0",
        "placeholder": "如 20",
        "step": "any",
    },
    {
        "key": "b",
        "label": "截面宽 b",
        "unit": "m",
        "default": 0.3,
        "rule": "b > 0",
        "placeholder": "如 0.3",
        "step": "any",
    },
    {
        "key": "h",
        "label": "截面高 h",
        "unit": "m",
        "default": 0.8,
        "rule": "h > 0",
        "placeholder": "如 0.8",
        "step": "any",
    },
    {
        "key": "E",
        "label": "弹性模量 E",
        "unit": "Pa",
        "default": 30000000000.0,
        "rule": "E > 0",
        "placeholder": "如 3e10（= 30 GPa）",
        "step": "any",
        "hint": "单位 Pa，30 GPa 填 30000000000 或 3e10",
    },
    {
        "key": "nu",
        "label": "泊松比 nu",
        "unit": "",
        "default": 0.2,
        "rule": "0 <= nu < 0.5",
        "placeholder": "可留空（默认不写入）",
        "step": "any",
        "hint": "可省略；保留字段给后续扩展，弯曲梁公式不使用",
    },
]

# ---------------------------------------------------------------------------
# 工况荷载类型
# ---------------------------------------------------------------------------
CASE_KINDS = [
    {"value": "uniform", "label": "均布荷载 q（全跨满布）"},
    {"value": "point", "label": "集中力 P（位置 x）"},
]

CASE_FIELDS = {
    "id": {"label": "工况编号 id", "rule": "1~16 位字母/数字/下划线/短横线，文件内唯一"},
    "name": {"label": "工况名称 name", "rule": "可选文本，仅用于展示"},
    "q": {"label": "均布荷载 q", "unit": "N/m", "rule": "q > 0，向下为正"},
    "P": {"label": "集中力 P", "unit": "N", "rule": "P > 0，向下为正"},
    "x": {"label": "作用位置 x", "unit": "m", "rule": "0 <= x <= L"},
}

# ---------------------------------------------------------------------------
# 求解选项
# ---------------------------------------------------------------------------
SOLVER_METHODS = [
    {"value": "analytic", "label": "解析解 analytic（默认）"},
    {"value": "beam_fem", "label": "梁单元有限元 beam_fem"},
]

SOLVER_LIMITS = {
    "n_points_min": 5,
    "n_points_max": 10001,
    "n_points_default": 101,
    "method_default": "analytic",
}

NUMERIC_LIMITS = {
    "id_min_len": 1,
    "id_max_len": 16,
    "nu_min": 0.0,
    "nu_max_exclusive": 0.5,
}


def field_by_key(key: str) -> dict:
    """按字段名取桥梁参数定义（测试、界面渲染用）。"""
    for item in BRIDGE_FIELDS:
        if item["key"] == key:
            return item
    raise KeyError(key)


def bridge_type_label(value: str) -> str:
    for item in BRIDGE_TYPES:
        if item["value"] == value:
            return item["label"]
    return str(value)
