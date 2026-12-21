# -*- coding: utf-8 -*-
"""界面 / 命令行内置示例工况（与 fixtures 及理论验证算例对应）。

raw 字段与界面表单原始输入同构，交给 validator.build_request 校验并规范化后
即为合法的 req.json。所有预设都已用 model_solver/solve.py 实跑验证（退出码 0）。
"""
from __future__ import annotations

import copy

SAMPLE_BRIDGE = {
    "type": "simply_supported",
    "L": 20.0,
    "b": 0.3,
    "h": 0.8,
    "E": 30000000000.0,
    "nu": 0.2,
}

PRESETS: dict[str, dict] = {
    "simple_uniform": {
        "title": "简支梁 · 全跨均布（V-001）",
        "description": "与 fixtures/req_simple_uniform.json 同参数：L=20 m，q=10 kN/m，n_points=11",
        "raw": {
            "schema_version": "1.0",
            "bridge": dict(SAMPLE_BRIDGE),
            "cases": [
                {"id": "LC1", "name": "全跨均布", "kind": "uniform", "q": 10000.0},
            ],
            "solver": {"method": "analytic", "n_points": 11},
        },
    },
    "simple_midpoint": {
        "title": "简支梁 · 跨中集中力（V-002）",
        "description": "与 fixtures/req_simple_midpoint.json 同参数：P=100 kN，x=10 m，n_points=11",
        "raw": {
            "schema_version": "1.0",
            "bridge": dict(SAMPLE_BRIDGE),
            "cases": [
                {"id": "LC2", "name": "跨中集中力", "kind": "point", "P": 100000.0, "x": 10.0},
            ],
            "solver": {"method": "analytic", "n_points": 11},
        },
    },
    "cantilever_tip": {
        "title": "悬臂梁 · 自由端集中力（V-003）",
        "description": "悬臂梁 x=0 固端、x=L 自由端，P=50 kN 作用于 x=20 m，n_points=11",
        "raw": {
            "schema_version": "1.0",
            "bridge": {**SAMPLE_BRIDGE, "type": "cantilever"},
            "cases": [
                {"id": "LC3", "name": "自由端集中力", "kind": "point", "P": 50000.0, "x": 20.0},
            ],
            "solver": {"method": "analytic", "n_points": 11},
        },
    },
    "cantilever_uniform": {
        "title": "悬臂梁 · 全跨均布",
        "description": "悬臂梁 q=8 kN/m，L=20 m，n_points=21",
        "raw": {
            "schema_version": "1.0",
            "bridge": {**SAMPLE_BRIDGE, "type": "cantilever"},
            "cases": [
                {"id": "LC4", "name": "全跨均布", "kind": "uniform", "q": 8000.0},
            ],
            "solver": {"method": "analytic", "n_points": 21},
        },
    },
    "combo": {
        "title": "简支梁 · 多工况组合（4 个工况）",
        "description": "均布 + 跨中集中力 + 非跨中集中力 + 小均布，演示工况增删与唯一 id",
        "raw": {
            "schema_version": "1.0",
            "bridge": dict(SAMPLE_BRIDGE),
            "cases": [
                {"id": "LC1", "name": "全跨均布", "kind": "uniform", "q": 10000.0},
                {"id": "LC2", "name": "跨中集中力", "kind": "point", "P": 100000.0, "x": 10.0},
                {"id": "LC3", "name": "非跨中集中力", "kind": "point", "P": 60000.0, "x": 4.0},
                {"id": "LC4", "name": "附加均布", "kind": "uniform", "q": 5000.0},
            ],
            "solver": {"method": "analytic", "n_points": 101},
        },
    },
}

DEFAULT_PRESET = "simple_uniform"


def get_preset(name: str) -> dict:
    """返回预设的深拷贝，避免调用方修改模块级数据。"""
    if name not in PRESETS:
        raise KeyError(name)
    return copy.deepcopy(PRESETS[name])


def preset_raw(name: str) -> dict:
    return get_preset(name)["raw"]
