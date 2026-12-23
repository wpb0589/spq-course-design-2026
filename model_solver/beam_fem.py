#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2 节点 Euler-Bernoulli 梁单元有限元内核（遵循 docs/data_contract.md v1.0）。

符号与单位（与契约一致）：
- 长度 m、力 N、线荷载 N/m、弹性模量/应力 Pa、弯矩 N·m；
- x 从左端 0 到右端 L；荷载 q / P 向下为正；
- 挠度 w 向下为正，转角 θ = dw/dx；
- 弯矩 M 下缘受拉（下凸）为正，M = -EI·w''；
- 剪力 V = dM/dx，集中力/支反力作用点取左极限，极值同时计入突变两侧；
- 应力 σ = M / W，I = b·h³/12，W = b·h²/6。

单元与算法：
- 2 节点 Euler-Bernoulli 梁单元，每节点 2 自由度 (w, θ)，三次 Hermite 插值；
- 单元刚度矩阵 K_e = EI/ℓ³ · [[12, 6ℓ, -12, 6ℓ],
                                  [6ℓ, 4ℓ², -6ℓ, 2ℓ²],
                                  [-12, -6ℓ, 12, -6ℓ],
                                  [6ℓ, 2ℓ², -6ℓ, 4ℓ²]]；
- 均布荷载一致等效节点力 f_eq = q·[ℓ/2, ℓ²/12, ℓ/2, -ℓ²/12]；
- 集中力：优先在作用点插入节点并按节点力 P 施加（节点精确解）；
  若作用点离相邻节点过近（插入会产生病态小单元），则按一致等效节点力
  f_eq = P·[N1, N2, N3, N4](ξ_a) 施加到所在单元，并在该单元内按真实突变回代内力；
- 边界：简支 w(0)=w(L)=0；悬臂 w(0)=θ(0)=0；
- 总体刚度矩阵半带宽为 3，采用纯标准库实现的带状 LDL^T 分解求解。

内力回代：
- 单元端弯矩（下缘受拉为正）由 M_left = P_e[1]、M_right = -P_e[3] 得到，
  其中 P_e = K_e·u_e - f_eq,e 为单元端力（右端广义转角方向与杆端弯矩符号相反）；
- 单元内 M(t) = M_left + V_left·t - q·t²/2（含单元内集中力时在 t>a 处再减 P·(t-a)），
  V(t) = V_left - q·t（t>a 时再减 P），V_left 由右端弯矩平衡反求；
- 挠度由 Hermite 形函数在单元内插值；极值在单元多项式上精确求取。
"""
from __future__ import annotations

import bisect
import math

# 默认网格与收敛性研究参数
DEFAULT_N_ELEMENTS = 32
CONVERGENCE_LEVELS = (2, 4, 8, 16, 32, 64)
ERROR_PROBE_POINTS = 401
BANDWIDTH = 3
# 集中力插入节点时，与相邻节点的最小相对距离（避免产生病态小单元）
MIN_INSERT_FRAC = 0.05
# 支座判定容差：距支座/端部 ≤ 1e-12 * max(L, 1.0) 的集中力视为作用于支座/端节点。
# `solve.py` 解析基线与 FEM `build_mesh` 共用本函数，保证两侧口径一致（R-017/BUG-016）。
SUPPORT_TOL_FRAC = 1e-12


def support_tol(L: float) -> float:
    """集中力支座/端节点判定容差（m），与解析基线共享。"""
    return SUPPORT_TOL_FRAC * max(float(L), 1.0)


class FemSolverError(Exception):
    """有限元求解失败（由调用方转换为 E_SOLVER_ERROR）。"""


def _section_props(b: float, h: float) -> tuple[float, float]:
    I = b * h ** 3 / 12.0
    W = b * h ** 2 / 6.0
    return I, W


def _shape_funcs(xi: float, le: float) -> tuple[float, float, float, float]:
    """三次 Hermite 形函数 (N1, N2, N3, N4)，对应自由度 (w1, θ1, w2, θ2)。"""
    xi2 = xi * xi
    xi3 = xi2 * xi
    N1 = 1.0 - 3.0 * xi2 + 2.0 * xi3
    N2 = le * (xi - 2.0 * xi2 + xi3)
    N3 = 3.0 * xi2 - 2.0 * xi3
    N4 = le * (-xi2 + xi3)
    return N1, N2, N3, N4


def build_mesh(L: float, n_elem: int, point_x: float | None = None
               ) -> tuple[list[float], int, dict | None]:
    """生成均匀节点坐标，返回 (nodes, load_node_index, internal_load)。

    - 集中力作用点离某节点足够远时，在作用点插入节点，使其正好作用在节点上：
      返回 load_node_index >= 0，internal_load = None；
    - 作用点与节点重合（或相距小于数值容差）时直接取该节点；
    - 作用点离相邻节点过近（插入会产生极小单元、导致刚度矩阵病态）时不再插入，
      返回 load_node_index = -1，internal_load = {"elem": 单元号, "xi": 局部坐标}，
      由一致等效节点力施加并在单元内回代集中力突变。
    """
    n_elem = max(1, int(n_elem))
    nodes = [L * i / n_elem for i in range(n_elem + 1)]
    if point_x is None:
        return nodes, -1, None

    x = float(point_x)
    tol = support_tol(L)
    if abs(x) <= tol:
        return nodes, 0, None
    if abs(x - L) <= tol:
        return nodes, len(nodes) - 1, None

    idx = bisect.bisect_left(nodes, x)
    if idx < len(nodes) and abs(nodes[idx] - x) <= tol:
        return nodes, idx, None

    # x 严格位于单元 e = idx-1 内
    e = idx - 1
    x0 = nodes[e]
    le = nodes[e + 1] - x0
    d_left = x - x0
    d_right = nodes[e + 1] - x
    if min(d_left, d_right) >= MIN_INSERT_FRAC * le:
        nodes.insert(idx, x)
        return nodes, idx, None
    return nodes, -1, {"elem": e, "xi": d_left / le}


def _ldlt_solve(n: int, low: list[list[float]], rhs: list[float], bw: int = BANDWIDTH) -> list[float]:
    """对称正定带状矩阵求解 A x = rhs（半带宽 bw，纯标准库 LDL^T，无需选主元）。

    low[i][k] 存储 A[i][i-k]（k = 0..bw）；分解后就地存放 L[i][i-k]（k >= 1），
    对角元 D[i] 单独存放。
    """
    diag = [0.0] * n
    for i in range(n):
        j0 = max(0, i - bw)
        # L[i][j] = (A[i][j] - sum_{k<j} L[i][k] D[k] L[j][k]) / D[j]
        for j in range(j0, i):
            s = low[i][i - j]
            for k in range(j0, j):
                s -= low[i][i - k] * diag[k] * low[j][j - k]
            if diag[j] == 0.0:
                raise FemSolverError("刚度矩阵奇异（出现零主元）")
            low[i][i - j] = s / diag[j]
        s = low[i][0]
        for k in range(j0, i):
            lval = low[i][i - k]
            s -= lval * lval * diag[k]
        if s <= 0.0 or not math.isfinite(s):
            raise FemSolverError(f"刚度矩阵非正定（第 {i} 个主元为 {s!r}）")
        diag[i] = s

    # 前代 L y = rhs
    y = [0.0] * n
    for i in range(n):
        s = rhs[i]
        for k in range(max(0, i - bw), i):
            s -= low[i][i - k] * y[k]
        y[i] = s
    # 对角缩放 D z = y
    z = [y[i] / diag[i] for i in range(n)]
    # 回代 L^T x = z
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        s = z[i]
        for k in range(i + 1, min(n, i + bw + 1)):
            s -= low[k][k - i] * x[k]
        x[i] = s
    return x


def _assemble_and_solve(bridge: dict, case: dict, nodes: list[float],
                        load_idx: int, internal: dict | None) -> tuple[list[float], float]:
    """组装总体刚度矩阵与等效节点荷载，施加边界条件并求解节点位移。"""
    I, _ = _section_props(bridge["b"], bridge["h"])
    EI = bridge["E"] * I
    nnode = len(nodes)
    ndof = 2 * nnode
    bw = BANDWIDTH
    low = [[0.0] * (bw + 1) for _ in range(ndof)]
    rhs = [0.0] * ndof

    kind = case["kind"]
    q = float(case.get("q", 0.0)) if kind == "uniform" else 0.0
    P = float(case.get("P", 0.0)) if kind == "point" else 0.0
    int_elem = internal["elem"] if internal is not None else -1
    int_xi = internal["xi"] if internal is not None else 0.0

    for e in range(nnode - 1):
        le = nodes[e + 1] - nodes[e]
        if le <= 0.0:
            raise FemSolverError(f"第 {e} 个单元长度非正: {le!r}")
        c = EI / le ** 3
        le2 = le * le
        k_local = (
            (12.0, 6.0 * le, -12.0, 6.0 * le),
            (6.0 * le, 4.0 * le2, -6.0 * le, 2.0 * le2),
            (-12.0, -6.0 * le, 12.0, -6.0 * le),
            (6.0 * le, 2.0 * le2, -6.0 * le, 4.0 * le2),
        )
        dofs = (2 * e, 2 * e + 1, 2 * e + 2, 2 * e + 3)
        for i in range(4):
            gi = dofs[i]
            for j in range(4):
                gj = dofs[j]
                if gi >= gj:
                    low[gi][gi - gj] += c * k_local[i][j]
        if kind == "uniform":
            # 一致等效节点力（w 向下为正、θ = dw/dx）
            rhs[dofs[0]] += q * le / 2.0
            rhs[dofs[1]] += q * le2 / 12.0
            rhs[dofs[2]] += q * le / 2.0
            rhs[dofs[3]] -= q * le2 / 12.0
        elif kind == "point" and e == int_elem:
            # 单元内集中力的等效节点力：f_i = P · N_i(ξ_a)
            N1, N2, N3, N4 = _shape_funcs(int_xi, le)
            rhs[dofs[0]] += P * N1
            rhs[dofs[1]] += P * N2
            rhs[dofs[2]] += P * N3
            rhs[dofs[3]] += P * N4

    if kind == "point" and load_idx >= 0:
        rhs[2 * load_idx] += P

    def fix(d: int) -> None:
        # 清零第 d 行与第 d 列（在带宽范围内），对角线置 1，右端置 0
        for j in range(max(0, d - bw), d):
            low[d][d - j] = 0.0
        for i in range(d + 1, min(ndof, d + bw + 1)):
            low[i][i - d] = 0.0
        low[d][0] = 1.0
        rhs[d] = 0.0

    btype = bridge["type"]
    if btype == "simply_supported":
        fix(0)               # w(0) = 0
        fix(ndof - 2)        # w(L) = 0
    elif btype == "cantilever":
        fix(0)               # w(0) = 0
        fix(1)               # θ(0) = 0
    else:
        raise FemSolverError(f"不支持的桥型: {btype}")

    u = _ldlt_solve(ndof, low, rhs, bw)
    return u, EI


def _element_forces(nodes: list[float], u: list[float], EI: float, kind: str,
                    q: float, P: float, internal: dict | None
                    ) -> list[tuple[float, float, float, float, float, float, float | None, float]]:
    """回代单元端力。

    返回每个单元的 (x0, le, M_left, M_right, V_left, q_e, p_a, p_P)：
    q_e 为单元均布荷载（无则 0），p_a / p_P 为单元内集中力的局部位置与大小（无则 None / 0）。
    """
    elems = []
    count = len(nodes) - 1
    int_elem = internal["elem"] if internal is not None else -1
    int_xi = internal["xi"] if internal is not None else 0.0
    for e in range(count):
        x0 = nodes[e]
        x1 = nodes[e + 1]
        le = x1 - x0
        le2 = le * le
        w1 = u[2 * e]
        th1 = u[2 * e + 1]
        w2 = u[2 * e + 2]
        th2 = u[2 * e + 3]
        c = EI / le ** 3
        # K_e u 的转角自由度分量
        ku_th1 = c * (6.0 * le * w1 + 4.0 * le2 * th1 - 6.0 * le * w2 + 2.0 * le2 * th2)
        ku_th2 = c * (6.0 * le * w1 + 2.0 * le2 * th1 - 6.0 * le * w2 + 4.0 * le2 * th2)

        qe = 0.0
        p_a: float | None = None
        p_P = 0.0
        feq_th1 = 0.0
        feq_th2 = 0.0
        if kind == "uniform":
            qe = q
            feq_th1 = q * le2 / 12.0
            feq_th2 = -q * le2 / 12.0
        elif kind == "point" and e == int_elem:
            p_a = int_xi * le
            p_P = P
            N1, N2, N3, N4 = _shape_funcs(int_xi, le)
            feq_th1 = P * N2
            feq_th2 = P * N4

        # 端弯矩（下缘受拉为正）：
        # 左端 P_e[1] = (K_e u_e - f_eq,e)[1]；右端广义转角方向与杆端弯矩符号相反，
        # 故 M_right = -(K_e u_e - f_eq,e)[3]
        M_left = ku_th1 - feq_th1
        M_right = feq_th2 - ku_th2
        # 由单元端弯矩与单元荷载平衡反求左端剪力
        V_left = (M_right - M_left + 0.5 * qe * le2 + p_P * (le - p_a if p_a is not None else 0.0)) / le
        elems.append((x0, le, M_left, M_right, V_left, qe, p_a, p_P))
    return elems


def _eval_point(elems: list[tuple], nodes: list[float], u: list[float],
                W: float, x: float) -> tuple[float, float, float, float]:
    """在单个坐标 x 处求 (M, V, w, sigma)。节点处剪力取左极限（x=0 取右极限）。"""
    idx = bisect.bisect_left(nodes, x) - 1
    if idx < 0:
        idx = 0
    if idx >= len(elems):
        idx = len(elems) - 1
    x0, le, M_left, _M_right, V_left, qe, p_a, p_P = elems[idx]
    t = x - x0
    if t < 0.0:
        t = 0.0
    elif t > le:
        t = le
    M = M_left + V_left * t - 0.5 * qe * t * t
    V = V_left - qe * t
    if p_a is not None and t > p_a:
        M -= p_P * (t - p_a)
        V -= p_P
    N1, N2, N3, N4 = _shape_funcs(t / le, le)
    w = N1 * u[2 * idx] + N2 * u[2 * idx + 1] + N3 * u[2 * idx + 2] + N4 * u[2 * idx + 3]
    sigma = M / W
    return M, V, w, sigma


def _pick_extreme(candidates: list[tuple[float, float]], want_max: bool) -> tuple[float, float]:
    """从 (x, value) 候选中取极值，按契约多处取值时取最靠左位置（含数值容差）。"""
    if not candidates:
        return 0.0, 0.0
    vals = [v for _, v in candidates]
    best = max(vals) if want_max else min(vals)
    scale = max(abs(v) for v in vals)
    eps = 1e-9 * scale
    if want_max:
        tied = [(x, v) for x, v in candidates if v >= best - eps]
    else:
        tied = [(x, v) for x, v in candidates if v <= best + eps]
    x_best, v_best = min(tied, key=lambda p: p[0])
    return v_best, x_best


def compute_extrema(nodes: list[float], u: list[float], elems: list[tuple], W: float,
                    bridge: dict, case: dict, load_idx: int) -> dict:
    """在单元多项式上精确求取全梁极值（不限于采样点）。"""
    M_cands: list[tuple[float, float]] = []
    V_cands: list[tuple[float, float]] = []
    w_cands: list[tuple[float, float]] = []

    for e, (x0, le, M_left, _M_right, V_left, qe, p_a, p_P) in enumerate(elems):
        w1 = u[2 * e]
        th1 = u[2 * e + 1]
        w2 = u[2 * e + 2]
        th2 = u[2 * e + 3]

        # 弯矩分段极值候选：端点 + 二次抛物线顶点（q>0）+ 单元内集中力作用点
        ts = [0.0, le]
        if qe > 0.0:
            t_vertex = V_left / qe
            if 0.0 < t_vertex < le:
                ts.append(t_vertex)
        if p_a is not None and 0.0 < p_a < le:
            ts.append(p_a)
        for t in ts:
            mv = M_left + V_left * t - 0.5 * qe * t * t
            if p_a is not None and t > p_a:
                mv -= p_P * (t - p_a)
            M_cands.append((x0 + t, mv))

        # 剪力候选：线性分布端点 + 单元内集中力两侧突变值
        V_cands.append((x0, V_left))
        V_end = V_left - qe * le - (p_P if p_a is not None else 0.0)
        V_cands.append((x0 + le, V_end))
        if p_a is not None and 0.0 < p_a < le:
            V_cands.append((x0 + p_a, V_left - qe * p_a))
            V_cands.append((x0 + p_a, V_left - qe * p_a - p_P))

        # 挠度候选：端点 + 转角 θ(ξ)=0 的驻点（θ 为 ξ 的二次式）
        for xi in (0.0, 1.0):
            N1, N2, N3, N4 = _shape_funcs(xi, le)
            wv = N1 * w1 + N2 * th1 + N3 * w2 + N4 * th2
            w_cands.append((x0 + xi * le, wv))
        a = (6.0 * w1 + 3.0 * le * th1 - 6.0 * w2 + 3.0 * le * th2) / le
        b = (-6.0 * w1 - 4.0 * le * th1 + 6.0 * w2 - 2.0 * le * th2) / le
        c = th1
        roots: list[float] = []
        if abs(a) > 1e-14 * max(1.0, abs(b), abs(c)):
            disc = b * b - 4.0 * a * c
            if disc >= 0.0:
                sq = math.sqrt(disc)
                roots = [(-b - sq) / (2.0 * a), (-b + sq) / (2.0 * a)]
        elif abs(b) > 1e-14 * max(1.0, abs(c)):
            roots = [-c / b]
        for xi in roots:
            if 0.0 < xi < 1.0:
                N1, N2, N3, N4 = _shape_funcs(xi, le)
                wv = N1 * w1 + N2 * th1 + N3 * w2 + N4 * th2
                w_cands.append((x0 + xi * le, wv))

    # 节点集中力作用点剪力突变：极值同时计入突变两侧（取左极限与右极限）
    kind = case["kind"]
    if kind == "point" and load_idx > 0:
        x_load = nodes[load_idx]
        btype = bridge["type"]
        is_support = (btype == "simply_supported" and (load_idx == 0 or load_idx == len(nodes) - 1))
        if not is_support:
            left_elem = elems[load_idx - 1]
            V_left_limit = left_elem[4] - left_elem[5] * left_elem[1]
            V_cands.append((x_load, V_left_limit - float(case["P"])))

    M_max, M_max_x = _pick_extreme(M_cands, True)
    M_min, M_min_x = _pick_extreme(M_cands, False)
    V_max, V_max_x = _pick_extreme(V_cands, True)
    V_min, V_min_x = _pick_extreme(V_cands, False)
    w_max, w_max_x = _pick_extreme(w_cands, True)
    sigma_max = max(abs(M_max), abs(M_min)) / W

    return {
        "M_max": M_max, "M_max_x": M_max_x,
        "M_min": M_min, "M_min_x": M_min_x,
        "V_max": V_max, "V_max_x": V_max_x,
        "V_min": V_min, "V_min_x": V_min_x,
        "w_max": w_max, "w_max_x": w_max_x,
        "sigma_max": sigma_max,
    }


def solve_fem(bridge: dict, case: dict, n_points: int, n_elements: int = DEFAULT_N_ELEMENTS) -> dict:
    """用 2 节点 Euler-Bernoulli 梁单元求解单个工况。

    返回 dict: x, M, V, w, sigma, extrema, mesh（未做 12 位小数取整，由调用方统一处理）。
    """
    L = bridge["L"]
    I, W = _section_props(bridge["b"], bridge["h"])
    kind = case["kind"]
    point_x = float(case["x"]) if kind == "point" else None
    P = float(case["P"]) if kind == "point" else 0.0
    q = float(case.get("q", 0.0)) if kind == "uniform" else 0.0

    nodes, load_idx, internal = build_mesh(L, n_elements, point_x)
    u, EI = _assemble_and_solve(bridge, case, nodes, load_idx, internal)
    elems = _element_forces(nodes, u, EI, kind, q, P, internal)

    n = int(n_points)
    xs = [L * i / (n - 1) for i in range(n)]
    M, V, w, sigma = [], [], [], []
    for xi in xs:
        m_val, v_val, w_val, s_val = _eval_point(elems, nodes, u, W, xi)
        M.append(m_val)
        V.append(v_val)
        w.append(w_val)
        sigma.append(s_val)

    ext = compute_extrema(nodes, u, elems, W, bridge, case, load_idx)
    elems_len = [nodes[i + 1] - nodes[i] for i in range(len(nodes) - 1)]
    if load_idx >= 0:
        load_node_x = nodes[load_idx]
        load_inside_x = None
    elif internal is not None:
        e = internal["elem"]
        load_node_x = None
        load_inside_x = nodes[e] + internal["xi"] * (nodes[e + 1] - nodes[e])
    else:
        load_node_x = None
        load_inside_x = None
    mesh = {
        "element": "EB2-Hermite",
        "n_nodes": len(nodes),
        "n_elements": len(elems),
        "n_dofs": 2 * len(nodes),
        "h_max": max(elems_len) if elems_len else 0.0,
        "h_min": min(elems_len) if elems_len else 0.0,
        "load_node_x": load_node_x,
        "load_inside_element_x": load_inside_x,
    }
    return {"x": xs, "M": M, "V": V, "w": w, "sigma": sigma, "extrema": ext, "mesh": mesh}


def build_mesh_multi(L: float, n_elem: int, point_pairs: list[tuple[float, float]]
                     ) -> tuple[list[float], list[tuple[int, float]], list[tuple[int, float, float]]]:
    """多集中力网格：返回 (nodes, node_loads, internal_loads)。

    point_pairs: [(x, P), ...]；
    - node_loads: [(节点号, 集中力)]，荷载正好落在节点（或支座/端部）上；
    - internal_loads: [(单元号, 局部坐标 ξ, 集中力)]，距节点过近（< MIN_INSERT_FRAC·le）
      无法插点，按单元内一致等效节点力施加并在单元内回代突变。
    与 build_mesh 共用同一套插入/容差规则，单荷载时等价于 build_mesh。
    """
    n_elem = max(1, int(n_elem))
    nodes = [L * i / n_elem for i in range(n_elem + 1)]
    tol = support_tol(L)
    pairs = sorted((float(x), float(P)) for x, P in point_pairs)

    # 先按升序尝试插入所有点（离两端过近的点留给节点/边界处理）
    for x, _P in pairs:
        if abs(x) <= tol or abs(x - L) <= tol:
            continue
        idx = bisect.bisect_left(nodes, x)
        if idx < len(nodes) and abs(nodes[idx] - x) <= tol:
            continue
        e = idx - 1
        x0 = nodes[e]
        le = nodes[e + 1] - x0
        d_left = x - x0
        d_right = nodes[e + 1] - x
        if d_left >= MIN_INSERT_FRAC * le and d_right >= MIN_INSERT_FRAC * le:
            nodes.insert(idx, x)

    node_loads: list[tuple[int, float]] = []
    internal_loads: list[tuple[int, float, float]] = []
    for x, P in pairs:
        if P == 0.0:
            continue
        if abs(x) <= tol:
            node_loads.append((0, P))
            continue
        if abs(x - L) <= tol:
            node_loads.append((len(nodes) - 1, P))
            continue
        idx = bisect.bisect_left(nodes, x)
        if idx < len(nodes) and abs(nodes[idx] - x) <= tol:
            node_loads.append((idx, P))
            continue
        e = idx - 1
        x0 = nodes[e]
        le = nodes[e + 1] - x0
        internal_loads.append((e, (x - x0) / le, P))
    return nodes, node_loads, internal_loads


def _assemble_terms(bridge: dict, q_total: float, nodes: list[float],
                    node_loads: list[tuple[int, float]],
                    internal_loads: list[tuple[int, float, float]]) -> tuple[list[float], float]:
    """多荷载（均布 q_total + 若干节点/单元内集中力）的总体刚度与等效节点荷载求解。"""
    I, _ = _section_props(bridge["b"], bridge["h"])
    EI = bridge["E"] * I
    nnode = len(nodes)
    ndof = 2 * nnode
    bw = BANDWIDTH
    low = [[0.0] * (bw + 1) for _ in range(ndof)]
    rhs = [0.0] * ndof

    internal_by_elem: dict[int, list[tuple[float, float]]] = {}
    for e, xi, P in internal_loads:
        internal_by_elem.setdefault(e, []).append((xi, P))

    for e in range(nnode - 1):
        le = nodes[e + 1] - nodes[e]
        if le <= 0.0:
            raise FemSolverError(f"第 {e} 个单元长度非正: {le!r}")
        c = EI / le ** 3
        le2 = le * le
        k_local = (
            (12.0, 6.0 * le, -12.0, 6.0 * le),
            (6.0 * le, 4.0 * le2, -6.0 * le, 2.0 * le2),
            (-12.0, -6.0 * le, 12.0, -6.0 * le),
            (6.0 * le, 2.0 * le2, -6.0 * le, 4.0 * le2),
        )
        dofs = (2 * e, 2 * e + 1, 2 * e + 2, 2 * e + 3)
        for i in range(4):
            gi = dofs[i]
            for j in range(4):
                gj = dofs[j]
                if gi >= gj:
                    low[gi][gi - gj] += c * k_local[i][j]
        if q_total != 0.0:
            rhs[dofs[0]] += q_total * le / 2.0
            rhs[dofs[1]] += q_total * le2 / 12.0
            rhs[dofs[2]] += q_total * le / 2.0
            rhs[dofs[3]] -= q_total * le2 / 12.0
        for xi, P in internal_by_elem.get(e, ()):
            N1, N2, N3, N4 = _shape_funcs(xi, le)
            rhs[dofs[0]] += P * N1
            rhs[dofs[1]] += P * N2
            rhs[dofs[2]] += P * N3
            rhs[dofs[3]] += P * N4

    for node_idx, P in node_loads:
        rhs[2 * node_idx] += P

    def fix(d: int) -> None:
        for j in range(max(0, d - bw), d):
            low[d][d - j] = 0.0
        for i in range(d + 1, min(ndof, d + bw + 1)):
            low[i][i - d] = 0.0
        low[d][0] = 1.0
        rhs[d] = 0.0

    btype = bridge["type"]
    if btype == "simply_supported":
        fix(0)
        fix(ndof - 2)
    elif btype == "cantilever":
        fix(0)
        fix(1)
    else:
        raise FemSolverError(f"不支持的桥型: {btype}")

    u = _ldlt_solve(ndof, low, rhs, bw)
    return u, EI


def _element_forces_multi(nodes: list[float], u: list[float], EI: float, q_total: float,
                          internal_loads: list[tuple[int, float, float]]
                          ) -> list[tuple[float, float, float, float, float, float, list[tuple[float, float]]]]:
    """多荷载单元端力回代，返回每单元 (x0, le, M_left, M_right, V_left, qe, [(p_a, P), ...])。"""
    internal_by_elem: dict[int, list[tuple[float, float]]] = {}
    for e, xi, P in internal_loads:
        internal_by_elem.setdefault(e, []).append((xi, P))

    elems: list[tuple] = []
    count = len(nodes) - 1
    for e in range(count):
        x0 = nodes[e]
        x1 = nodes[e + 1]
        le = x1 - x0
        le2 = le * le
        w1 = u[2 * e]
        th1 = u[2 * e + 1]
        w2 = u[2 * e + 2]
        th2 = u[2 * e + 3]
        c = EI / le ** 3
        ku_th1 = c * (6.0 * le * w1 + 4.0 * le2 * th1 - 6.0 * le * w2 + 2.0 * le2 * th2)
        ku_th2 = c * (6.0 * le * w1 + 2.0 * le2 * th1 - 6.0 * le * w2 + 4.0 * le2 * th2)

        qe = q_total if q_total != 0.0 else 0.0
        feq_th1 = qe * le2 / 12.0
        feq_th2 = -qe * le2 / 12.0
        pts: list[tuple[float, float]] = []
        for xi, P in internal_by_elem.get(e, ()):
            N1, N2, N3, N4 = _shape_funcs(xi, le)
            feq_th1 += P * N2
            feq_th2 += P * N4
            pts.append((xi * le, P))

        M_left = ku_th1 - feq_th1
        M_right = feq_th2 - ku_th2
        V_left = (M_right - M_left + 0.5 * qe * le2 + sum(P * (le - pa) for pa, P in pts)) / le
        elems.append((x0, le, M_left, M_right, V_left, qe, pts))
    return elems


def _eval_point_multi(elems: list[tuple], nodes: list[float], u: list[float],
                      W: float, x: float) -> tuple[float, float, float, float]:
    """多荷载下在坐标 x 处求 (M, V, w, sigma)；节点处剪力取左极限。"""
    idx = bisect.bisect_left(nodes, x) - 1
    if idx < 0:
        idx = 0
    if idx >= len(elems):
        idx = len(elems) - 1
    x0, le, M_left, _M_right, V_left, qe, pts = elems[idx]
    t = x - x0
    if t < 0.0:
        t = 0.0
    elif t > le:
        t = le
    M = M_left + V_left * t - 0.5 * qe * t * t
    V = V_left - qe * t
    for p_a, p_P in pts:
        if t > p_a:
            M -= p_P * (t - p_a)
            V -= p_P
    N1, N2, N3, N4 = _shape_funcs(t / le, le)
    w = N1 * u[2 * idx] + N2 * u[2 * idx + 1] + N3 * u[2 * idx + 2] + N4 * u[2 * idx + 3]
    return M, V, w, M / W


def compute_extrema_multi(nodes: list[float], u: list[float], elems: list[tuple], W: float,
                          bridge: dict, node_loads: list[tuple[int, float]]) -> dict:
    """多荷载（均布 + 若干集中力）在单元多项式上精确求取全梁极值。"""
    M_cands: list[tuple[float, float]] = []
    V_cands: list[tuple[float, float]] = []
    w_cands: list[tuple[float, float]] = []

    def M_at(ele: tuple, t: float) -> float:
        x0, le, M_left, _M_right, V_left, qe, pts = ele
        m = M_left + V_left * t - 0.5 * qe * t * t
        for pa, P in pts:
            if t > pa:
                m -= P * (t - pa)
        return m

    for e, (x0, le, M_left, _M_right, V_left, qe, pts) in enumerate(elems):
        w1 = u[2 * e]
        th1 = u[2 * e + 1]
        w2 = u[2 * e + 2]
        th2 = u[2 * e + 3]

        # 弯矩候选：端点 + 单元内抛物线顶点（qe≠0）+ 单元内集中力作用点
        ts = [0.0, le]
        if qe != 0.0:
            t_vertex = V_left / qe
            if 0.0 < t_vertex < le:
                ts.append(t_vertex)
        for pa, _P in pts:
            if 0.0 < pa < le:
                ts.append(pa)
        for t in ts:
            M_cands.append((x0 + t, M_at(elems[e], t)))

        # 剪力候选：单元两端 + 单元内集中力作用点两侧突变
        V_cands.append((x0, V_left))
        acc = 0.0
        for pa, P in sorted(pts):
            v_before = V_left - qe * pa - acc
            V_cands.append((x0 + pa, v_before))
            V_cands.append((x0 + pa, v_before - P))
            acc += P
        V_cands.append((x0 + le, V_left - qe * le - acc))

        # 挠度候选：端点 + 转角 θ(ξ)=0 的驻点（θ 为 ξ 的二次式）
        for xi in (0.0, 1.0):
            N1, N2, N3, N4 = _shape_funcs(xi, le)
            wv = N1 * w1 + N2 * th1 + N3 * w2 + N4 * th2
            w_cands.append((x0 + xi * le, wv))
        a = (6.0 * w1 + 3.0 * le * th1 - 6.0 * w2 + 3.0 * le * th2) / le
        b = (-6.0 * w1 - 4.0 * le * th1 + 6.0 * w2 - 2.0 * le * th2) / le
        c = th1
        roots: list[float] = []
        if abs(a) > 1e-14 * max(1.0, abs(b), abs(c)):
            disc = b * b - 4.0 * a * c
            if disc >= 0.0:
                sq = math.sqrt(disc)
                roots = [(-b - sq) / (2.0 * a), (-b + sq) / (2.0 * a)]
        elif abs(b) > 1e-14 * max(1.0, abs(c)):
            roots = [-c / b]
        for xi in roots:
            if 0.0 < xi < 1.0:
                N1, N2, N3, N4 = _shape_funcs(xi, le)
                wv = N1 * w1 + N2 * th1 + N3 * w2 + N4 * th2
                w_cands.append((x0 + xi * le, wv))

    # 悬臂梁自由端节点集中力：右侧剪力突变为 V(L-)-P（与单工况 compute_extrema 的 DC-03 口径一致）；
    # 简支梁端节点为支座，荷载由支座直接承担，不计入右侧突变
    if bridge["type"] == "cantilever" and elems:
        last_idx = len(nodes) - 1
        p_end = sum(P for node_idx, P in node_loads if node_idx == last_idx)
        if p_end != 0.0:
            x0_e, le_e, _ml, _mr, v_l, qe_e, pts_e = elems[-1]
            v_left_end = v_l - qe_e * le_e - sum(P for _pa, P in pts_e)
            V_cands.append((nodes[-1], v_left_end - p_end))

    M_max, M_max_x = _pick_extreme(M_cands, True)
    M_min, M_min_x = _pick_extreme(M_cands, False)
    V_max, V_max_x = _pick_extreme(V_cands, True)
    V_min, V_min_x = _pick_extreme(V_cands, False)
    w_max, w_max_x = _pick_extreme(w_cands, True)
    sigma_max = max(abs(M_max), abs(M_min)) / W

    return {
        "M_max": M_max, "M_max_x": M_max_x,
        "M_min": M_min, "M_min_x": M_min_x,
        "V_max": V_max, "V_max_x": V_max_x,
        "V_min": V_min, "V_min_x": V_min_x,
        "w_max": w_max, "w_max_x": w_max_x,
        "sigma_max": sigma_max,
    }


def solve_fem_terms(bridge: dict, terms: list[dict], n_points: int,
                    n_elements: int = DEFAULT_N_ELEMENTS) -> dict:
    """多工况线性叠加的梁单元有限元求解（terms: [{"factor": f, "case": validated_case}, ...]）。

    弹性问题满足线性叠加：荷载 = Σ f·(q 或 P)，组装一次总体方程求解；
    用于 `combinations`（荷载组合）与叠加结果展示。
    """
    L = bridge["L"]
    I, W = _section_props(bridge["b"], bridge["h"])
    q_total = 0.0
    point_pairs: list[tuple[float, float]] = []
    for term in terms:
        f = float(term.get("factor", 1.0))
        case = term["case"]
        if f == 0.0:
            continue
        if case["kind"] == "uniform":
            q_total += f * float(case["q"])
        else:
            point_pairs.append((float(case["x"]), f * float(case["P"])))

    nodes, node_loads, internal_loads = build_mesh_multi(L, n_elements, point_pairs)
    u, EI = _assemble_terms(bridge, q_total, nodes, node_loads, internal_loads)
    elems = _element_forces_multi(nodes, u, EI, q_total, internal_loads)

    n = int(n_points)
    xs = [L * i / (n - 1) for i in range(n)]
    M, V, w, sigma = [], [], [], []
    for xi in xs:
        m_val, v_val, w_val, s_val = _eval_point_multi(elems, nodes, u, W, xi)
        M.append(m_val)
        V.append(v_val)
        w.append(w_val)
        sigma.append(s_val)

    ext = compute_extrema_multi(nodes, u, elems, W, bridge, node_loads)
    elems_len = [nodes[i + 1] - nodes[i] for i in range(len(nodes) - 1)]
    mesh = {
        "element": "EB2-Hermite",
        "n_nodes": len(nodes),
        "n_elements": len(elems),
        "n_dofs": 2 * len(nodes),
        "h_max": max(elems_len) if elems_len else 0.0,
        "h_min": min(elems_len) if elems_len else 0.0,
        "load_points": len(point_pairs),
        "nodal_loads": len(node_loads),
        "internal_loads": len(internal_loads),
    }
    return {"x": xs, "M": M, "V": V, "w": w, "sigma": sigma, "extrema": ext, "mesh": mesh}


def _rel_error(err: float, scale: float) -> float:
    if scale > 0.0:
        return err / scale
    return 0.0 if err == 0.0 else float(err)


def error_metrics(xs: list[float], M: list[float], V: list[float], w: list[float],
                  sigma: list[float], ext: dict, ref: dict) -> dict:
    """计算 FEM 结果相对解析参考解（ref）的误差指标，写入 res.json 的 meta。"""
    def max_abs_diff(a: list[float], b: list[float]) -> float:
        return max((abs(p - q) for p, q in zip(a, b)), default=0.0)

    def max_abs(arr: list[float]) -> float:
        return max((abs(v) for v in arr), default=0.0)

    ref_ext = ref["extrema"]
    e_w = max_abs_diff(w, ref["w"])
    e_M = max_abs_diff(M, ref["M"])
    e_V = max_abs_diff(V, ref["V"])
    e_sigma = max_abs_diff(sigma, ref["sigma"])

    scale_w = max_abs(ref["w"])
    scale_M = max_abs(ref["M"])
    scale_V = max_abs(ref["V"])
    scale_sigma = max_abs(ref["sigma"])

    ae_wmax = abs(ext["w_max"] - ref_ext["w_max"])
    ae_Mmax = abs(ext["M_max"] - ref_ext["M_max"])
    ae_Mmin = abs(ext["M_min"] - ref_ext["M_min"])
    ae_Vext = max(abs(ext["V_max"] - ref_ext["V_max"]),
                  abs(ext["V_min"] - ref_ext["V_min"]))
    ae_sigma = abs(ext["sigma_max"] - ref_ext["sigma_max"])

    scale_wmax = max_abs(ref["w"])
    scale_Mext = max(abs(ref_ext["M_max"]), abs(ref_ext["M_min"]))
    scale_Vext = max(abs(ref_ext["V_max"]), abs(ref_ext["V_min"]))
    scale_sigma = abs(ref_ext["sigma_max"]) if abs(ref_ext["sigma_max"]) > 0.0 else scale_sigma

    return {
        "max_abs_err_w": e_w,
        "rel_err_w": _rel_error(e_w, scale_w),
        "max_abs_err_M": e_M,
        "rel_err_M": _rel_error(e_M, scale_M),
        "max_abs_err_V": e_V,
        "rel_err_V": _rel_error(e_V, scale_V),
        "max_abs_err_sigma": e_sigma,
        "rel_err_sigma": _rel_error(e_sigma, scale_sigma),
        "abs_err_w_max": ae_wmax,
        "rel_err_w_max": _rel_error(ae_wmax, scale_wmax),
        "abs_err_M_max": ae_Mmax,
        "rel_err_M_max": _rel_error(ae_Mmax, scale_Mext),
        "abs_err_M_min": ae_Mmin,
        "abs_err_V_extrema": ae_Vext,
        "rel_err_V_extrema": _rel_error(ae_Vext, scale_Vext),
        "abs_err_sigma_max": ae_sigma,
        "rel_err_sigma_max": _rel_error(ae_sigma, scale_sigma),
        "abs_err_M_max_x": abs(ext["M_max_x"] - ref_ext["M_max_x"]),
        "abs_err_w_max_x": abs(ext["w_max_x"] - ref_ext["w_max_x"]),
    }


def convergence_subset(metrics: dict) -> dict:
    """收敛表中每个网格层级保留的关键误差指标。"""
    keys = (
        "max_abs_err_w", "rel_err_w",
        "max_abs_err_M", "rel_err_M",
        "max_abs_err_V", "rel_err_V",
        "rel_err_w_max", "rel_err_M_max", "rel_err_V_extrema", "rel_err_sigma_max",
    )
    return {k: metrics[k] for k in keys}
