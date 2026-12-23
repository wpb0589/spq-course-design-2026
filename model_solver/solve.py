#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""梁桥求解 CLI（解析解基线 + 2 节点 Euler-Bernoulli 梁单元有限元内核，
按 docs/data_contract.md v1.0 读写 JSON）。

用法:
    python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json [--vtk out/res.vtu]

求解方法（由 req.json 的 solver.method 选择）:
- analytic（缺省）: 闭式解析解基线，保留作对照，输出与 fixtures/res_*.json 完全一致；
- beam_fem: 2 节点 Euler-Bernoulli 梁单元有限元内核（每节点 w、θ；组装 K；
  均布/集中力等效节点力；简支/悬臂边界；回代得 M/V/w/sigma），
  并在结果 meta 中写入相对解析解的误差与单元加密收敛数据。

命令行参数、退出码 0/2/3、错误码与 JSON 字段均遵循契约，保持不变。
单位、符号约定见 docs/data_contract.md：m / N / Pa；x 从左端 0 到 L；
w 向下为正；M 下缘受拉为正；V = dM/dx；sigma = M/W，W = b*h^2/6。
"""
from __future__ import annotations

import argparse
import errno
import json
import math
import os
import re
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import beam_fem  # noqa: E402  （同目录模块，脚本运行与包导入两种方式均可用）

CONTRACT_VERSION = "1.0"
SOLVER_NAME = "analytic-stub-v0"
SOLVER_FEM_NAME = "beam-fem-eb2-v1"
SOLVER_COMB_NAME = "superposition-v1"

EXIT_OK = 0
EXIT_INPUT_ERROR = 2
EXIT_RUNTIME_ERROR = 3


class RequestError(Exception):
    """整份请求级别的错误（写顶层 error）。"""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class CaseError(Exception):
    """单个工况的错误（写该条 result 的 error）。"""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _errno_reason_cn(exc: OSError) -> str:
    """把 OSError 的 errno 映射为中文可读原因（保留 errno 数值信息）。"""
    hints = {
        errno.ENOENT: "文件或目录不存在",
        errno.EACCES: "没有访问权限",
        errno.EPERM: "操作不被允许",
        errno.ENOSPC: "磁盘空间不足",
        errno.EROFS: "目标位于只读文件系统",
        errno.EISDIR: "路径指向的是目录而不是文件",
        errno.ENOTDIR: "路径中的某一部分不是目录",
        errno.EEXIST: "目标已存在",
        errno.EMFILE: "进程打开的文件过多",
    }
    reason = hints.get(exc.errno, "系统读写失败")
    if exc.errno is None:
        return reason
    return f"{reason}，errno={exc.errno}"


def _read_error_message(path: str, exc: OSError) -> str:
    """请求文件读取失败（OSError）的中文可读说明，保留 errno 信息。"""
    code = exc.errno if exc.errno is not None else "未知"
    if os.path.isdir(path) or isinstance(exc, IsADirectoryError) or exc.errno == errno.EISDIR:
        reason = f"路径指向的是文件夹而不是文件，errno={code}"
    else:
        reason = _errno_reason_cn(exc)
    return f"无法读取请求文件：{path}（{reason}）。请确认文件存在、为有效 JSON 且具备读取权限"


def _write_error_message(path: str, exc: OSError) -> str:
    """结果/附属文件写出失败（OSError）的中文可读说明，保留 errno 信息。"""
    if isinstance(exc, FileNotFoundError) or exc.errno == errno.ENOENT:
        reason = f"目标目录不存在或无法访问，请先创建输出目录后重试（errno={exc.errno or errno.ENOENT}）"
    elif isinstance(exc, IsADirectoryError) or exc.errno == errno.EISDIR:
        reason = f"目标路径是一个文件夹，请指定具体文件名（errno={exc.errno or errno.EISDIR}）"
    elif isinstance(exc, PermissionError) or exc.errno in (errno.EACCES, errno.EPERM):
        reason = f"没有写入权限或文件被占用，请检查目录权限后重试（errno={exc.errno}）"
    else:
        reason = f"{_errno_reason_cn(exc)}，请检查输出路径与磁盘状态"
    return f"无法写出结果文件 {path}：{reason}"


def _num(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


_CASE_ID_RE = re.compile(r"[A-Za-z0-9_-]{1,16}")


def _snap_support_x(x: float, L: float) -> float:
    """集中力位置距支座/端节点 ≤ SUPPORT_TOL 时归位到 0 或 L。

    与 `beam_fem.build_mesh` 共用 `beam_fem.support_tol(L)`，保证 analytic 与
    beam_fem 对“荷载作用于支座/端节点”的判定完全一致（R-017/BUG-016）：
    简支梁两端、悬臂梁固端归零内力；悬臂梁自由端 `L-tol <= x <= L` 归位到 L。
    """
    tol = beam_fem.support_tol(L)
    if x <= tol:
        return 0.0
    if L - x <= tol:
        return L
    return x


def validate_request(req) -> tuple[dict, list, dict]:
    """校验整份请求，返回 (bridge, cases, solver_opts)；不合法抛 RequestError。"""
    if not isinstance(req, dict):
        raise RequestError("E_INVALID_JSON", "请求文件顶层必须是 JSON 对象")
    if req.get("schema_version") != "1.0":
        raise RequestError("E_INVALID_VALUE", "schema_version 必须为 \"1.0\"")
    bridge = req.get("bridge")
    if not isinstance(bridge, dict):
        raise RequestError("E_MISSING_FIELD", "缺少 bridge 对象")

    btype = bridge.get("type")
    if btype not in ("simply_supported", "cantilever", "continuous"):
        raise RequestError("E_INVALID_VALUE", "bridge.type 只能是 simply_supported / cantilever / continuous")
    if btype == "continuous":
        raise RequestError("E_UNSUPPORTED_TYPE", "continuous（连续梁）将在 v1.1 支持，当前版本请使用 simply_supported 或 cantilever")

    for key in ("L", "b", "h", "E"):
        val = bridge.get(key)
        if key not in bridge:
            raise RequestError("E_MISSING_FIELD", f"bridge 缺少必填字段 {key}")
        if not _num(val) or val <= 0:
            raise RequestError("E_INVALID_VALUE", f"bridge.{key} 必须是大于 0 的有限数值，当前为 {val!r}")
    if "nu" in bridge and bridge["nu"] is not None:
        nu = bridge["nu"]
        if not _num(nu) or not (0 <= nu < 0.5):
            raise RequestError("E_INVALID_VALUE", f"bridge.nu 必须满足 0 <= nu < 0.5，当前为 {nu!r}")

    out_bridge = {
        "type": btype,
        "L": float(bridge["L"]),
        "b": float(bridge["b"]),
        "h": float(bridge["h"]),
        "E": float(bridge["E"]),
    }
    if "nu" in bridge and bridge["nu"] is not None:
        out_bridge["nu"] = float(bridge["nu"])

    cases = req.get("cases")
    if not isinstance(cases, list) or not cases:
        raise RequestError("E_MISSING_FIELD", "cases 必须是非空数组")
    if "meta" in req and req["meta"] is not None and not isinstance(req["meta"], dict):
        raise RequestError("E_INVALID_VALUE", "meta 必须是对象")

    solver_raw = req.get("solver")
    if solver_raw is None:
        solver_opts = {}
    elif isinstance(solver_raw, dict):
        solver_opts = solver_raw
    else:
        raise RequestError("E_INVALID_VALUE", "solver 必须是对象")
    method = solver_opts.get("method", "analytic")
    if method not in ("analytic", "beam_fem"):
        raise RequestError("E_INVALID_VALUE", "solver.method 只能是 analytic 或 beam_fem")
    n_points = solver_opts.get("n_points", 101)
    if isinstance(n_points, bool) or not isinstance(n_points, int) or not (5 <= n_points <= 10001):
        raise RequestError("E_INVALID_VALUE", f"solver.n_points 必须是 5~10001 的整数，当前为 {n_points!r}")

    # ---- 可选：工况叠加组合 combinations（线性弹性叠加，向后兼容扩展） ----
    combinations = []
    combos_raw = req.get("combinations")
    if combos_raw is not None:
        if not isinstance(combos_raw, list):
            raise RequestError("E_INVALID_VALUE", "combinations 必须是数组（每项含 id / terms）")
        raw_case_ids = set()
        for c_raw in cases:
            if isinstance(c_raw, dict) and isinstance(c_raw.get("id"), str):
                raw_case_ids.add(c_raw.get("id"))
        seen_combo_ids = set()
        for idx, c_raw in enumerate(combos_raw):
            if not isinstance(c_raw, dict):
                raise RequestError("E_INVALID_VALUE", f"combinations[{idx}] 必须是对象")
            cid = c_raw.get("id")
            if not isinstance(cid, str) or not _CASE_ID_RE.fullmatch(cid):
                raise RequestError("E_INVALID_VALUE",
                                   f"combinations[{idx}].id 必须是 1~16 位 ASCII 字母/数字/下划线/短横线")
            if cid in raw_case_ids:
                raise RequestError("E_INVALID_VALUE", f"combinations[{idx}].id 与工况 id 重复: {cid}")
            if cid in seen_combo_ids:
                raise RequestError("E_INVALID_VALUE", f"combinations[{idx}].id 重复: {cid}")
            seen_combo_ids.add(cid)
            name = c_raw.get("name")
            if name is not None and not isinstance(name, str):
                raise RequestError("E_INVALID_VALUE", f"combinations[{idx}].name 必须是文本")
            terms_raw = c_raw.get("terms")
            if not isinstance(terms_raw, list) or not terms_raw:
                raise RequestError("E_MISSING_FIELD", f"combinations[{idx}].terms 必须是非空数组")
            terms = []
            for tidx, term_raw in enumerate(terms_raw):
                if not isinstance(term_raw, dict):
                    raise RequestError("E_INVALID_VALUE",
                                       f"combinations[{idx}].terms[{tidx}] 必须是对象")
                ref = term_raw.get("case")
                if not isinstance(ref, str) or not ref:
                    raise RequestError("E_MISSING_FIELD",
                                       f"combinations[{idx}].terms[{tidx}].case 必须是工况 id 文本")
                if ref not in raw_case_ids:
                    raise RequestError("E_INVALID_VALUE",
                                       f"combinations[{idx}].terms[{tidx}].case 引用了不存在的工况 id: {ref}")
                factor = term_raw.get("factor", 1.0)
                if isinstance(factor, bool) or not _num(factor):
                    raise RequestError("E_INVALID_VALUE",
                                       f"combinations[{idx}].terms[{tidx}].factor 必须是有限数值，当前为 {factor!r}")
                terms.append({"case": ref, "factor": float(factor)})
            combo = {"id": cid, "terms": terms}
            if isinstance(name, str) and name.strip():
                combo["name"] = name.strip()
            combinations.append(combo)

    return out_bridge, cases, {"method": method, "n_points": n_points, "combinations": combinations}


def _case_id(case, idx: int) -> str:
    if not isinstance(case, dict):
        raise CaseError("E_INVALID_JSON", f"第 {idx + 1} 个工况不是对象")
    cid = case.get("id")
    if not isinstance(cid, str) or not _CASE_ID_RE.fullmatch(cid):
        raise CaseError("E_INVALID_VALUE", "cases[].id 必须是 1~16 位 ASCII 字母/数字/下划线/短横线")
    return cid


def _validate_case(case, idx: int, L: float) -> dict:
    cid = _case_id(case, idx)
    kind = case.get("kind")
    if kind not in ("uniform", "point"):
        raise CaseError("E_INVALID_VALUE", "cases[].kind 只能是 uniform 或 point")
    if kind == "uniform":
        q = case.get("q")
        if not _num(q) or q <= 0:
            raise CaseError("E_INVALID_VALUE", f"均布荷载 q 必须是大于 0 的数值（N/m），当前为 {q!r}")
        return {"id": cid, "kind": kind, "q": float(q)}
    P = case.get("P")
    if not _num(P) or P <= 0:
        raise CaseError("E_INVALID_VALUE", f"集中力 P 必须是大于 0 的数值（N），当前为 {P!r}")
    x = case.get("x")
    if not _num(x) or x < 0 or x > L:
        raise CaseError("E_INVALID_LOAD_X", f"集中力位置 x={x!r} 超出梁长范围 [0, {L}]")
    return {"id": cid, "kind": kind, "P": float(P), "x": _snap_support_x(float(x), L)}


def _grid(L: float, n: int) -> list[float]:
    return [L * i / (n - 1) for i in range(n)]


def _section_props(b: float, h: float) -> tuple[float, float]:
    I = b * h ** 3 / 12.0
    W = b * h ** 2 / 6.0
    return I, W


def _extrema_simply_uniform(L, q, EI, W):
    M_max = q * L * L / 8.0
    w_max = 5.0 * q * L ** 4 / (384.0 * EI)
    return {
        "M_max": M_max, "M_max_x": L / 2.0,
        "M_min": 0.0, "M_min_x": 0.0,
        "V_max": q * L / 2.0, "V_max_x": 0.0,
        "V_min": -q * L / 2.0, "V_min_x": L,
        "w_max": w_max, "w_max_x": L / 2.0,
        "sigma_max": abs(M_max) / W,
    }


def _solve_simply_uniform(L, q, EI, W, x):
    R = q * L / 2.0
    M = [q * xi * (L - xi) / 2.0 for xi in x]
    V = [q * (L / 2.0 - xi) for xi in x]
    w = [q * xi * (L ** 3 - 2 * L * xi ** 2 + xi ** 3) / (24.0 * EI) for xi in x]
    sigma = [mi / W for mi in M]
    return M, V, w, sigma, _extrema_simply_uniform(L, q, EI, W)


def _solve_simply_point(L, P, a, EI, W, x):
    b = L - a
    if a <= 0.0 or a >= L:
        # 荷载正好作用在支座上：直接传入支座，梁内无内力无变形
        zeros = [0.0 for _ in x]
        ext = {
            "M_max": 0.0, "M_max_x": 0.0, "M_min": 0.0, "M_min_x": 0.0,
            "V_max": 0.0, "V_max_x": 0.0, "V_min": 0.0, "V_min_x": 0.0,
            "w_max": 0.0, "w_max_x": 0.0, "sigma_max": 0.0,
        }
        return zeros[:], zeros[:], zeros[:], zeros[:], ext

    R1 = P * b / L
    R2 = P * a / L
    M, V, w, sigma = [], [], [], []
    for xi in x:
        if xi < a:
            mi = R1 * xi
            vi = R1
        elif xi > a:
            mi = R2 * (L - xi)
            vi = R1 - P
        else:  # 突变点取左极限
            mi = R1 * a
            vi = R1
        if xi <= a:
            wi = P * b * xi * (L * L - b * b - xi * xi) / (6.0 * L * EI)
        else:
            wi = P * a * (L - xi) * (2.0 * L * xi - xi * xi - a * a) / (6.0 * L * EI)
        M.append(mi)
        V.append(vi)
        w.append(wi)
        sigma.append(mi / W)

    M_max = P * a * b / L
    # 最大挠度位置：a >= L/2 时在左段，否则在右段（允许 a=L/2 退化为跨中）
    x_left = math.sqrt(max(0.0, L * L - b * b) / 3.0)
    if x_left <= a:
        xw = x_left
        w_max = P * b * xw * (L * L - b * b - xw * xw) / (6.0 * L * EI)
    else:
        xw = L - math.sqrt(max(0.0, L * L - a * a) / 3.0)
        w_max = P * a * (L - xw) * (2.0 * L * xw - xw * xw - a * a) / (6.0 * L * EI)
    ext = {
        "M_max": M_max, "M_max_x": a,
        "M_min": 0.0, "M_min_x": 0.0 if a > 0 else a,
        "V_max": R1, "V_max_x": 0.0,
        "V_min": -R2, "V_min_x": a,
        "w_max": w_max, "w_max_x": xw,
        "sigma_max": abs(M_max) / W,
    }
    return M, V, w, sigma, ext


def _solve_cantilever_point(L, P, a, EI, W, x):
    if a <= 0.0:
        # 荷载正好作用在固端支座上：直接传入支座，梁内无内力无变形
        # （与简支梁荷载作用于支座的零内力约定一致）
        zeros = [0.0 for _ in x]
        ext = {
            "M_max": 0.0, "M_max_x": 0.0, "M_min": 0.0, "M_min_x": 0.0,
            "V_max": 0.0, "V_max_x": 0.0, "V_min": 0.0, "V_min_x": 0.0,
            "w_max": 0.0, "w_max_x": 0.0, "sigma_max": 0.0,
        }
        return zeros[:], zeros[:], zeros[:], zeros[:], ext
    M, V, w, sigma = [], [], [], []
    for xi in x:
        if xi <= a:
            mi = -P * (a - xi)
            vi = P
            wi = P * xi * xi * (3.0 * a - xi) / (6.0 * EI)
        else:
            mi = 0.0
            vi = 0.0
            wi = P * a * a * (3.0 * xi - a) / (6.0 * EI)
        M.append(mi)
        V.append(vi)
        w.append(wi)
        sigma.append(mi / W)
    ext = {
        "M_max": 0.0, "M_max_x": a if a >= 0 else 0.0,
        "M_min": -P * a, "M_min_x": 0.0,
        "V_max": P, "V_max_x": 0.0,
        "V_min": 0.0, "V_min_x": a,
        "w_max": P * a * a * (3.0 * L - a) / (6.0 * EI), "w_max_x": L,
        "sigma_max": P * a / W,
    }
    return M, V, w, sigma, ext


def _solve_cantilever_uniform(L, q, EI, W, x):
    M = [-q * (L - xi) ** 2 / 2.0 for xi in x]
    V = [q * (L - xi) for xi in x]
    w = [q * xi * xi * (6.0 * L * L - 4.0 * L * xi + xi * xi) / (24.0 * EI) for xi in x]
    sigma = [mi / W for mi in M]
    M_min = -q * L * L / 2.0
    ext = {
        "M_max": 0.0, "M_max_x": L,
        "M_min": M_min, "M_min_x": 0.0,
        "V_max": q * L, "V_max_x": 0.0,
        "V_min": 0.0, "V_min_x": L,
        "w_max": q * L ** 4 / (8.0 * EI), "w_max_x": L,
        "sigma_max": abs(M_min) / W,
    }
    return M, V, w, sigma, ext


def _solve_analytic(bridge: dict, c: dict, x: list[float]):
    """闭式解析解：method=analytic 基线与梁单元 FEM 的误差参考解。"""
    L = bridge["L"]
    I, W = _section_props(bridge["b"], bridge["h"])
    EI = bridge["E"] * I
    btype = bridge["type"]
    if btype == "simply_supported":
        if c["kind"] == "uniform":
            return _solve_simply_uniform(L, c["q"], EI, W, x)
        return _solve_simply_point(L, c["P"], c["x"], EI, W, x)
    if btype == "cantilever":
        if c["kind"] == "uniform":
            return _solve_cantilever_uniform(L, c["q"], EI, W, x)
        return _solve_cantilever_point(L, c["P"], c["x"], EI, W, x)
    raise CaseError("E_UNSUPPORTED_TYPE", f"不支持的桥型: {btype}")


def _reference_payload(x, M, V, w, sigma, ext) -> dict:
    return {"x": x, "M": M, "V": V, "w": w, "sigma": sigma, "extrema": ext}


def _convergence_study(bridge: dict, c: dict) -> list[dict]:
    """单元加密收敛数据：固定探针网格（与 n_points 无关）上对比解析参考解。"""
    L = bridge["L"]
    n_probe = beam_fem.ERROR_PROBE_POINTS
    x_probe = [L * i / (n_probe - 1) for i in range(n_probe)]
    M_ref, V_ref, w_ref, s_ref, ext_ref = _solve_analytic(bridge, c, x_probe)
    ref = _reference_payload(x_probe, M_ref, V_ref, w_ref, s_ref, ext_ref)
    rows = []
    for lvl in beam_fem.CONVERGENCE_LEVELS:
        fem = beam_fem.solve_fem(bridge, c, n_probe, n_elements=lvl)
        metrics = beam_fem.error_metrics(fem["x"], fem["M"], fem["V"], fem["w"], fem["sigma"],
                                         fem["extrema"], ref)
        row = {
            "n_elements": fem["mesh"]["n_elements"],
            "n_nodes": fem["mesh"]["n_nodes"],
            "h_max": fem["mesh"]["h_max"],
        }
        row.update(beam_fem.convergence_subset(metrics))
        rows.append(row)
    return rows


def _solve_fem_case(bridge: dict, c: dict, x: list[float], opts: dict, t0: float) -> tuple[dict, dict]:
    """调用 2 节点 Euler-Bernoulli 梁单元 FEM 内核，并组装误差/收敛 meta。"""
    try:
        fem = beam_fem.solve_fem(bridge, c, opts["n_points"], n_elements=beam_fem.DEFAULT_N_ELEMENTS)
        M_ref, V_ref, w_ref, s_ref, ext_ref = _solve_analytic(bridge, c, x)
        ref = _reference_payload(x, M_ref, V_ref, w_ref, s_ref, ext_ref)
        err = beam_fem.error_metrics(fem["x"], fem["M"], fem["V"], fem["w"], fem["sigma"],
                                     fem["extrema"], ref)
        convergence = _convergence_study(bridge, c)
    except beam_fem.FemSolverError as exc:
        raise CaseError("E_SOLVER_ERROR", f"有限元求解失败: {exc}") from exc
    error_meta = {"reference": "analytic", "grid": "n_points"}
    error_meta.update(err)
    meta = {
        "solver": SOLVER_FEM_NAME,
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        "n_points": opts["n_points"],
        "warnings": [],
        "fem": fem["mesh"],
        "error": error_meta,
        "convergence": convergence,
    }
    return fem, meta


def _extrema_for_output(ext: dict, V: list[float]) -> dict:
    """组装输出的 extrema 字典（数值统一保留 12 位小数）。

    - 契约定义的 9 个字段始终输出；
    - 当 V 极值只出现在集中力/端部突变的另一侧、采样序列（按左极限取值）无法体现该极值时，
      额外输出可选扩展字段 `V_max_x` / `V_min_x`（精确位置，向后兼容，只增不改）；
      典型即悬臂梁自由端集中力：V 序列恒为 P（左极限），而 V_min=0 位于自由端外侧 x=L，
      此时给出 V_max_x=0、V_min_x=L，供后处理摘要/标注定位，不再把 0 错标到 x=0 采样点。
    - 其余工况（含 `fixtures/res_*.json` 对应的简支均布、跨中集中力）不额外输出字段，
      既有 fixtures 与测试基线逐字段保持不变。
    """
    out = {k: round(v, 12) for k, v in ext.items() if k not in ("V_max_x", "V_min_x")}
    v_max, v_min = ext["V_max"], ext["V_min"]
    seq_max = max(V) if V else 0.0
    seq_min = min(V) if V else 0.0
    tol = 1e-9 * max(1.0, abs(v_max), abs(v_min))
    if abs(seq_max - v_max) > tol or abs(seq_min - v_min) > tol:
        out["V_max_x"] = round(ext.get("V_max_x", 0.0), 12)
        out["V_min_x"] = round(ext.get("V_min_x", 0.0), 12)
    return out


def _result_payload(case_id: str, x, M, V, w, sigma, ext: dict, meta: dict) -> dict:
    return {
        "case_id": case_id,
        "ok": True,
        "x": [round(v, 12) for v in x],
        "M": [round(v, 12) for v in M],
        "V": [round(v, 12) for v in V],
        "w": [round(v, 12) for v in w],
        "sigma": [round(v, 12) for v in sigma],
        "extrema": _extrema_for_output(ext, V),
        "meta": meta,
    }


def _eval_terms_fields(bridge: dict, terms: list[dict], x_list: list[float]):
    """线性叠加：按系数对各工况解析解求和（M/V/w 线性叠加，sigma = M/W）。"""
    I, W = _section_props(bridge["b"], bridge["h"])
    n = len(x_list)
    M = [0.0] * n
    V = [0.0] * n
    w = [0.0] * n
    for term in terms:
        f = float(term["factor"])
        if f == 0.0:
            continue
        c = term["case"]
        scaled = dict(c)
        if c["kind"] == "uniform":
            scaled["q"] = float(c["q"]) * f
        else:
            scaled["P"] = float(c["P"]) * f
        m_i, v_i, w_i, _s_i, _ext_i = _solve_analytic(bridge, scaled, x_list)
        for i in range(n):
            M[i] += m_i[i]
            V[i] += v_i[i]
            w[i] += w_i[i]
    sigma = [m / W for m in M]
    return M, V, w, sigma


def _pick_leftmost(candidates: list[tuple[float, float]], want_max: bool) -> tuple[float, float]:
    """从 (x, value) 候选中取极值（多处相等取最靠左）；返回 (value, x)。"""
    if not candidates:
        return 0.0, 0.0
    vals = [v for _, v in candidates]
    best = max(vals) if want_max else min(vals)
    scale = max(1.0, abs(best), max(abs(v) for v in vals))
    eps = 1e-9 * scale
    tied = [(x, v) for x, v in candidates
            if (v >= best - eps if want_max else v <= best + eps)]
    x_best, v_best = min(tied, key=lambda p: p[0])
    return v_best, x_best


def _golden_max_w(bridge: dict, terms: list[dict], a: float, b: float) -> tuple[float, float]:
    """在光滑区段 [a,b] 内用黄金分割求 w 的局部极大值（返回 (x, w)）。"""
    gr = (math.sqrt(5.0) - 1.0) / 2.0
    c = b - gr * (b - a)
    d = a + gr * (b - a)
    fc = _eval_terms_fields(bridge, terms, [c])[2][0]
    fd = _eval_terms_fields(bridge, terms, [d])[2][0]
    for _ in range(72):
        if fc >= fd:
            b, d, fd = d, c, fc
            c = b - gr * (b - a)
            fc = _eval_terms_fields(bridge, terms, [c])[2][0]
        else:
            a, c, fc = c, d, fd
            d = a + gr * (b - a)
            fd = _eval_terms_fields(bridge, terms, [d])[2][0]
    xm = 0.5 * (a + b)
    wm = _eval_terms_fields(bridge, terms, [xm])[2][0]
    return xm, wm


def _combined_extrema_analytic(bridge: dict, terms: list[dict], L: float) -> dict:
    """叠加工况的精确极值：按集中力作用位置分段，每段内 M 为二次、V 为线性、w 光滑。"""
    _I, W = _section_props(bridge["b"], bridge["h"])
    bps = {0.0, L}
    for term in terms:
        if float(term["factor"]) == 0.0:
            continue
        c = term["case"]
        if c["kind"] == "point":
            a = float(c["x"])
            if 0.0 < a < L:
                bps.add(a)
    bps = sorted(bps)
    M_bp, _V_bp, w_bp, _S_bp = _eval_terms_fields(bridge, terms, bps)
    M_cands = [(x, m) for x, m in zip(bps, M_bp)]
    V_cands: list[tuple[float, float]] = []
    w_cands = [(x, w) for x, w in zip(bps, w_bp)]

    for k in range(len(bps) - 1):
        x0, x1 = bps[k], bps[k + 1]
        seg = x1 - x0
        if seg <= 1e-12 * max(1.0, L):
            continue
        xm = 0.5 * (x0 + x1)
        Mmid = _eval_terms_fields(bridge, terms, [xm])[0][0]
        M0, M1 = M_bp[k], M_bp[k + 1]
        A = 2.0 * (M0 - 2.0 * Mmid + M1) / (seg * seg)
        B = (M1 - M0) / seg - A * seg
        scaleM = max(1.0, abs(M0), abs(M1), abs(Mmid))
        if abs(A) * seg * seg > 1e-14 * scaleM:
            s = -B / (2.0 * A)
            if 0.0 < s < seg:
                xv = x0 + s
                M_cands.append((xv, _eval_terms_fields(bridge, terms, [xv])[0][0]))

        # V 在段内线性：取两个内点拟合，外推得段端左右极限（覆盖集中力两侧突变）
        xq1 = x0 + 0.25 * seg
        xq2 = x0 + 0.75 * seg
        _Mq, Vq, _wq, _Sq = _eval_terms_fields(bridge, terms, [xq1, xq2])
        slope = (Vq[1] - Vq[0]) / (xq2 - xq1)
        V_cands.append((x0, Vq[0] + slope * (x0 - xq1)))
        V_cands.append((x1, Vq[1] + slope * (x1 - xq2)))

        # w 在段内光滑：密采样找局部极大，再用黄金分割精确化
        nx = 17
        xs_seg = [x0 + seg * i / (nx - 1) for i in range(nx)]
        _Mseg, _Vseg, wseg, _Sseg = _eval_terms_fields(bridge, terms, xs_seg)
        for xv, wv in zip(xs_seg, wseg):
            w_cands.append((xv, wv))
        for i in range(1, nx - 1):
            if wseg[i] >= wseg[i - 1] and wseg[i] >= wseg[i + 1]:
                xbest, wbest = _golden_max_w(bridge, terms, xs_seg[i - 1], xs_seg[i + 1])
                w_cands.append((xbest, wbest))

    # 端部（x=L）集中力：补右侧约定极限（如悬臂自由端集中力 V(L+)=0，与单工况口径一致）
    L_tol = 1e-9 * max(1.0, L)
    P_at_end = 0.0
    for term in terms:
        f = float(term["factor"])
        if f == 0.0:
            continue
        c = term["case"]
        if c["kind"] == "point" and abs(float(c["x"]) - L) <= L_tol:
            P_at_end += f * float(c["P"])
    if P_at_end != 0.0:
        V_L = _eval_terms_fields(bridge, terms, [L])[1][0]
        V_cands.append((L, V_L - P_at_end))

    M_max, M_max_x = _pick_leftmost(M_cands, True)
    M_min, M_min_x = _pick_leftmost(M_cands, False)
    V_max, V_max_x = _pick_leftmost(V_cands, True)
    V_min, V_min_x = _pick_leftmost(V_cands, False)
    w_max, w_max_x = _pick_leftmost(w_cands, True)
    return {
        "M_max": M_max, "M_max_x": M_max_x,
        "M_min": M_min, "M_min_x": M_min_x,
        "V_max": V_max, "V_max_x": V_max_x,
        "V_min": V_min, "V_min_x": V_min_x,
        "w_max": w_max, "w_max_x": w_max_x,
        "sigma_max": max(abs(M_max), abs(M_min)) / W,
    }


def _build_plot_points(bridge: dict, terms: list[dict], ext: dict, grid_x: list[float]) -> list[dict]:
    """为绘图补充精确关键点（集中力突变两侧 + 采样网格外的极值点）。

    不影响 res.json 契约数组（x/M/V/w/sigma 仍为 n_points 等距采样），
    仅作为 `meta.plot_points` 可选提示供曲线控件 / SVG 绘图使用，使折线图在集中力处
    呈现真实尖角（弯矩图三角形顶点）且极值标记落在曲线上。
    若所有关键点都已落在采样网格上（例如既有 fixtures），返回空（不写该字段，保持基线不变）。
    """
    L = bridge["L"]
    _I, W = _section_props(bridge["b"], bridge["h"])
    tol = 1e-9 * max(1.0, L)
    grid = sorted(float(g) for g in grid_x)

    def on_grid(x: float) -> bool:
        return any(abs(x - g) <= tol for g in grid)

    point_xs = []
    for term in terms:
        if float(term["factor"]) == 0.0:
            continue
        c = term["case"]
        if c["kind"] == "point":
            a = float(c["x"])
            if tol < a < L - tol:
                point_xs.append(a)
    # 同位置合并（保留唯一）
    point_xs = sorted(set(round(a, 12) for a in point_xs))

    ext_points: list[tuple[float, str]] = []
    scale_M = max(1.0, abs(float(ext.get("M_max", 0.0))), abs(float(ext.get("M_min", 0.0))))
    ext_points.append((float(ext.get("M_max_x", 0.0)), "M_max"))
    if float(ext.get("M_min", 0.0)) < -1e-12 * scale_M:
        ext_points.append((float(ext.get("M_min_x", 0.0)), "M_min"))
    if abs(float(ext.get("w_max", 0.0))) > 1e-15 * max(1.0, L):
        ext_points.append((float(ext.get("w_max_x", 0.0)), "w_max"))

    need_extra = any(not on_grid(a) for a in point_xs)
    if not need_extra:
        need_extra = any(not on_grid(x) for x, _kind in ext_points)
    if not need_extra:
        return []

    entries: list[dict] = []

    def add_entry(x: float, kind: str, V_override: float | None = None) -> None:
        x_eval = x
        M, V, w, sigma = _eval_terms_fields(bridge, terms, [x_eval])
        m_val, v_val, w_val, s_val = M[0], V[0], w[0], sigma[0]
        if kind == "M_max":
            m_val = float(ext["M_max"])
            s_val = m_val / W
        elif kind == "M_min":
            m_val = float(ext["M_min"])
            s_val = m_val / W
        elif kind == "w_max":
            w_val = float(ext["w_max"])
        if V_override is not None:
            v_val = V_override
        entries.append({
            "x": round(x, 12),
            "M": round(m_val, 12),
            "V": round(v_val, 12),
            "w": round(w_val, 12),
            "sigma": round(s_val, 12),
        })

    # 1) 集中力作用点：左侧极限 + 右侧极限（V 突变；M/w/sigma 连续）
    for a in point_xs:
        Psum = 0.0
        for term in terms:
            f = float(term["factor"])
            if f == 0.0:
                continue
            c = term["case"]
            if c["kind"] == "point" and abs(float(c["x"]) - a) <= tol:
                Psum += f * float(c["P"])
        M_a, V_a, w_a, s_a = _eval_terms_fields(bridge, terms, [a])
        entries.append({
            "x": round(a, 12),
            "M": round(M_a[0], 12),
            "V": round(V_a[0], 12),
            "w": round(w_a[0], 12),
            "sigma": round(s_a[0], 12),
        })
        entries.append({
            "x": round(a, 12),
            "M": round(M_a[0], 12),
            "V": round(V_a[0] - Psum, 12),
            "w": round(w_a[0], 12),
            "sigma": round(s_a[0], 12),
        })

    # 2) 不在采样网格 / 不在集中力点上的极值点（使极值标记落在折线上）
    for x, kind in ext_points:
        if on_grid(x):
            continue
        if any(abs(x - a) <= tol for a in point_xs):
            # 集中力点处的 M 极值已由突变点给出；w 极值若恰在集中力点也已被覆盖
            if kind != "w_max" or any(abs(x - a) <= tol for a in point_xs):
                continue
        add_entry(x, kind)

    entries.sort(key=lambda e: e["x"])
    return entries


def _attach_plot_points(bridge: dict, terms: list[dict], ext: dict, x: list[float],
                        meta: dict) -> None:
    """若有采样网格外的关键点，写入 meta.plot_points，并补充 sigma_max_x（与 |M|max 位置一致）。"""
    plot_points = _build_plot_points(bridge, terms, ext, x)
    if not plot_points:
        return
    meta["plot_points"] = plot_points
    if abs(float(ext["M_max"])) >= abs(float(ext["M_min"])):
        ext["sigma_max_x"] = float(ext["M_max_x"])
    else:
        ext["sigma_max_x"] = float(ext["M_min_x"])


def _solve_combination(bridge: dict, combo: dict, validated_cases: dict,
                       opts: dict, t0: float) -> dict:
    """求解一个荷载组合（线性叠加）：组合数组 = Σ factor·基准工况数组。"""
    terms = []
    for term in combo["terms"]:
        cid = term["case"]
        if cid not in validated_cases:
            raise CaseError("E_COMBINATION_BASE_FAILED",
                            f"荷载组合 {combo['id']} 依赖的工况 {cid} 未成功求解，无法叠加")
        terms.append({"factor": float(term["factor"]), "case": validated_cases[cid], "case_id": cid})

    x = _grid(bridge["L"], opts["n_points"])
    term_meta = [{"case": t["case_id"], "factor": t["factor"]} for t in terms]

    if opts["method"] == "beam_fem":
        try:
            fem = beam_fem.solve_fem_terms(bridge, terms, opts["n_points"],
                                           n_elements=beam_fem.DEFAULT_N_ELEMENTS)
        except beam_fem.FemSolverError as exc:
            raise CaseError("E_SOLVER_ERROR", f"有限元叠加求解失败: {exc}") from exc
        x = fem["x"]
        M, V, w, sigma = fem["M"], fem["V"], fem["w"], fem["sigma"]
        ext = fem["extrema"]
        ref_M, ref_V, ref_w, ref_sigma = _eval_terms_fields(bridge, terms, x)
        ref_ext = _combined_extrema_analytic(bridge, terms, bridge["L"])
        ref = {"x": x, "M": ref_M, "V": ref_V, "w": ref_w, "sigma": ref_sigma, "extrema": ref_ext}
        err = beam_fem.error_metrics(x, M, V, w, sigma, ext, ref)
        error_meta = {"reference": "analytic", "grid": "n_points"}
        error_meta.update(err)
        meta = {
            "solver": SOLVER_COMB_NAME,
            "base_solver": SOLVER_FEM_NAME,
            "combined": True,
            "terms": term_meta,
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            "n_points": opts["n_points"],
            "warnings": [],
            "fem": fem["mesh"],
            "error": error_meta,
        }
    else:
        M, V, w, sigma = _eval_terms_fields(bridge, terms, x)
        ext = _combined_extrema_analytic(bridge, terms, bridge["L"])
        meta = {
            "solver": SOLVER_COMB_NAME,
            "base_solver": SOLVER_NAME,
            "combined": True,
            "terms": term_meta,
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            "n_points": opts["n_points"],
            "warnings": [],
        }

    _attach_plot_points(bridge, terms, ext, x, meta)
    return _result_payload(combo["id"], x, M, V, w, sigma, ext, meta)


def solve_case(bridge: dict, case, idx: int, opts: dict, t0: float) -> dict:
    L = bridge["L"]
    c = _validate_case(case, idx, L)
    x = _grid(L, opts["n_points"])

    if opts["method"] == "beam_fem":
        fem, meta = _solve_fem_case(bridge, c, x, opts, t0)
        _attach_plot_points(bridge, [{"factor": 1.0, "case": c}], fem["extrema"], fem["x"], meta)
        return _result_payload(c["id"], fem["x"], fem["M"], fem["V"], fem["w"], fem["sigma"],
                               fem["extrema"], meta)

    M, V, w, sigma, ext = _solve_analytic(bridge, c, x)
    meta = {
        "solver": SOLVER_NAME,
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        "n_points": opts["n_points"],
        "warnings": [],
    }
    _attach_plot_points(bridge, [{"factor": 1.0, "case": c}], ext, x, meta)
    return _result_payload(c["id"], x, M, V, w, sigma, ext, meta)


def write_legacy_vtk(path: str, res: dict) -> None:
    """可选的极简 VTK 输出：一条线网格，节点标量 w（给后处理先看数据流用）。"""
    x = res["x"]
    w = res["w"]
    n = len(x)
    lines = [
        "# vtk DataFile Version 3.0",
        "BeamBridge " + str(res["case_id"]),
        "ASCII",
        "DATASET UNSTRUCTURED_GRID",
        f"POINTS {n} float",
    ]
    lines += [f"{xi:.6f} 0 0" for xi in x]
    lines.append(f"LINES 1 {n + 1}")
    lines.append(str(n) + " " + " ".join(str(i) for i in range(n)))
    lines.append(f"POINT_DATA {n}")
    lines.append("SCALARS w float 1")
    lines.append("LOOKUP_TABLE default")
    lines += [f"{wi:.12g}" for wi in w]
    with open(path, "w", encoding="ascii", newline="\n") as fp:
        fp.write("\n".join(lines) + "\n")


def _write_input_error(out_path: str, code: str, message: str) -> int:
    """写出顶层输入错误 payload，返回退出码 2。"""
    payload = {
        "schema_version": CONTRACT_VERSION,
        "ok": False,
        "error": {"code": code, "message": message},
        "results": [],
        "meta": {"generated_by": "model_solver/solve.py", "contract_version": CONTRACT_VERSION},
    }
    _write_json(out_path, payload)
    return EXIT_INPUT_ERROR


def run(in_path: str, out_path: str, vtk_path: str | None) -> int:
    t0 = time.perf_counter()
    try:
        try:
            with open(in_path, "r", encoding="utf-8") as fp:
                raw = json.load(fp)
        except json.JSONDecodeError as exc:
            return _write_input_error(out_path, "E_INVALID_JSON", f"无法解析 JSON: {exc}")
        except OSError as exc:
            return _write_input_error(out_path, "E_INVALID_JSON", _read_error_message(in_path, exc))
        try:
            bridge, cases, opts = validate_request(raw)
        except RequestError as exc:
            return _write_input_error(out_path, exc.code, exc.message)

        seen_ids = set()
        results = []
        validated_cases: dict[str, dict] = {}
        for idx, case in enumerate(cases):
            try:
                # 工况 id 先校验、先判重、先占用：即使本工况后续校验或求解失败，id 也已计入已用。
                cid = _case_id(case, idx)
                if cid in seen_ids:
                    raise CaseError("E_INVALID_VALUE", f"工况 id 重复: {cid}")
                seen_ids.add(cid)
                res = solve_case(bridge, case, idx, opts, t0)
                results.append(res)
                if res.get("ok"):
                    validated_cases[cid] = _validate_case(case, idx, bridge["L"])
            except CaseError as exc:
                cid = case.get("id") if isinstance(case, dict) and isinstance(case.get("id"), str) else f"CASE_{idx + 1}"
                results.append({
                    "case_id": cid,
                    "ok": False,
                    "error": {"code": exc.code, "message": exc.message},
                })

        # 可选：荷载组合（线性叠加）——按 definitions 顺序追加到 results
        combinations = opts.get("combinations", [])
        for combo in combinations:
            try:
                results.append(_solve_combination(bridge, combo, validated_cases, opts, t0))
            except CaseError as exc:
                results.append({
                    "case_id": combo["id"],
                    "ok": False,
                    "error": {"code": exc.code, "message": exc.message},
                })

        all_ok = all(r["ok"] for r in results) and len(results) == len(cases) + len(combinations)
        payload = {
            "schema_version": CONTRACT_VERSION,
            "ok": all_ok,
            "bridge": bridge,
            "results": results,
            "meta": {"generated_by": "model_solver/solve.py", "contract_version": CONTRACT_VERSION},
        }
        _write_json(out_path, payload)

        if vtk_path:
            first_ok = next((r for r in results if r.get("ok")), None)
            if first_ok is not None:
                write_legacy_vtk(vtk_path, first_ok)

        return EXIT_OK if all_ok else EXIT_INPUT_ERROR
    except OSError as exc:  # noqa: BLE001 - 写出/读写失败（如输出目录不存在），中文可读提示 + 退出码 3
        fail_path = exc.filename if isinstance(exc.filename, str) and exc.filename else out_path
        print(f"[solve.py] 运行异常: {_write_error_message(fail_path, exc)}", file=sys.stderr)
        return EXIT_RUNTIME_ERROR
    except Exception as exc:  # noqa: BLE001 - 顶层兜底，保证异常可见
        print(f"[solve.py] 运行异常: {exc}", file=sys.stderr)
        return EXIT_RUNTIME_ERROR


def _write_json(path: str, payload: dict) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as fp:
        json.dump(payload, fp, ensure_ascii=False, indent=2)
        fp.write("\n")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="梁桥求解 CLI（解析解基线 + 2 节点 Euler-Bernoulli 梁单元 FEM，遵循 data_contract v1.0）")
    parser.add_argument("--in", dest="in_path", required=True, help="输入 req.json")
    parser.add_argument("--out", dest="out_path", required=True, help="输出 res.json")
    parser.add_argument("--vtk", dest="vtk_path", default=None, help="可选：输出极简 VTK 文件")
    args = parser.parse_args(argv)
    return run(args.in_path, args.out_path, args.vtk_path)


if __name__ == "__main__":
    sys.exit(main())
