# -*- coding: utf-8 -*-
"""独立理论解 oracle（杨喆 / 测试与质量度量）。

本模块只依据材料力学的闭式公式计算梁桥内力/位移/应力的理论期望值，
**不 import、不调用 model_solver**，因此可作为求解器结果的独立交叉校验基准。

约定（与 docs/data_contract.md v1.0 一致，单位 m / N / Pa）：
- x 从左端 0 起算；w 向下为正；M 下缘受拉为正；V = dM/dx；sigma = M / W。
- 截面惯性矩 I = b*h^3/12，抗弯截面系数 W = b*h^2/6。

理论基准（任务书 V-001~V-003）：
- V-001 简支梁全跨均布 q：M_mid = qL^2/8，w_mid = 5qL^4/(384EI)，反力 qL/2。
- V-002 简支梁跨中集中力 P：M_mid = PL/4，w_mid = PL^3/(48EI)。
- V-003 悬臂梁自由端集中力 P：M_fixed = -PL，w_free = PL^3/(3EI)。

用法：
    from oracle import section_props, simply_uniform_extrema, ...
"""
from __future__ import annotations

import math


def section_props(b: float, h: float) -> tuple[float, float]:
    """返回矩形截面的 (I, W)：I = b*h^3/12，W = b*h^2/6。"""
    return b * h ** 3 / 12.0, b * h ** 2 / 6.0


def flexural_rigidity(E: float, b: float, h: float) -> float:
    """抗弯刚度 EI。"""
    I, _ = section_props(b, h)
    return E * I


def simply_uniform_extrema(L: float, q: float, E: float, b: float, h: float) -> dict:
    """V-001：简支梁全跨均布荷载 q 的精确极值。"""
    I, W = section_props(b, h)
    EI = E * I
    M_max = q * L * L / 8.0
    return {
        "M_max": M_max, "M_max_x": L / 2.0,
        "M_min": 0.0, "M_min_x": 0.0,
        "V_max": q * L / 2.0, "V_min": -q * L / 2.0,
        "w_max": 5.0 * q * L ** 4 / (384.0 * EI), "w_max_x": L / 2.0,
        "sigma_max": M_max / W,
    }


def simply_point_extrema(L: float, P: float, a: float, E: float, b: float, h: float) -> dict:
    """简支梁集中力 P（距左端 a）的精确极值；跨中 a=L/2 即 V-002。"""
    I, W = section_props(b, h)
    EI = E * I
    bb = L - a
    M_max = P * a * bb / L
    x_left = math.sqrt(max(0.0, L * L - bb * bb) / 3.0)
    if x_left <= a:
        xw = x_left
        w_max = P * bb * xw * (L * L - bb * bb - xw * xw) / (6.0 * L * EI)
    else:
        xw = L - math.sqrt(max(0.0, L * L - a * a) / 3.0)
        w_max = P * a * (L - xw) * (2.0 * L * xw - xw * xw - a * a) / (6.0 * L * EI)
    return {
        "M_max": M_max, "M_max_x": a,
        "M_min": 0.0, "M_min_x": 0.0,
        "V_max": P * bb / L, "V_min": -P * a / L,
        "w_max": w_max, "w_max_x": xw,
        "sigma_max": abs(M_max) / W,
    }


def cantilever_point_extrema(L: float, P: float, a: float, E: float, b: float, h: float) -> dict:
    """悬臂梁集中力 P（距固端 a）的精确极值；自由端 a=L 即 V-003。"""
    I, W = section_props(b, h)
    EI = E * I
    M_min = -P * a
    return {
        "M_max": 0.0, "M_max_x": a,
        "M_min": M_min, "M_min_x": 0.0,
        "V_max": P, "V_min": 0.0,
        "w_max": P * a * a * (3.0 * L - a) / (6.0 * EI), "w_max_x": L,
        "sigma_max": abs(M_min) / W,
    }


def cantilever_uniform_extrema(L: float, q: float, E: float, b: float, h: float) -> dict:
    """悬臂梁全跨均布荷载 q 的精确极值。"""
    I, W = section_props(b, h)
    EI = E * I
    M_min = -q * L * L / 2.0
    return {
        "M_max": 0.0, "M_max_x": L,
        "M_min": M_min, "M_min_x": 0.0,
        "V_max": q * L, "V_min": 0.0,
        "w_max": q * L ** 4 / (8.0 * EI), "w_max_x": L,
        "sigma_max": abs(M_min) / W,
    }
