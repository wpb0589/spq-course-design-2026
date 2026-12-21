#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""梁桥求解 CLI（D1 桩实现：解析解基线，按 docs/data_contract.md v1.0 读写 JSON）。

用法:
    python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json [--vtk out/res.vtu]

说明:
- 这是成员 3 在 D1 提供的“可独立运行的桩入口”，先覆盖 simply_supported 与 cantilever
  的 right 解析解（uniform / point），用来冻结接口、跑通链路、给后处理与测试提供样例。
- 后续 D2 由成员 3 替换/扩展为 2 节点 Euler-Bernoulli 梁单元有限元内核（support continuous 等），
  命令行参数与 JSON 字段保持不变。
- 单位、符号约定见 docs/data_contract.md：m / N / Pa；x 从左端 0 到 L；
  w 向下为正；M 下缘受拉为正；V = dM/dx；sigma = M/W，W = b*h^2/6。
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time

CONTRACT_VERSION = "1.0"
SOLVER_NAME = "analytic-stub-v0"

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


def _num(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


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

    solver_opts = req.get("solver") or {}
    if not isinstance(solver_opts, dict):
        raise RequestError("E_INVALID_VALUE", "solver 必须是对象")
    method = solver_opts.get("method", "analytic")
    if method not in ("analytic", "beam_fem"):
        raise RequestError("E_INVALID_VALUE", "solver.method 只能是 analytic 或 beam_fem")
    n_points = solver_opts.get("n_points", 101)
    if isinstance(n_points, bool) or not isinstance(n_points, int) or not (5 <= n_points <= 10001):
        raise RequestError("E_INVALID_VALUE", f"solver.n_points 必须是 5~10001 的整数，当前为 {n_points!r}")
    return out_bridge, cases, {"method": method, "n_points": n_points}


def _validate_case(case, idx: int, L: float) -> dict:
    if not isinstance(case, dict):
        raise CaseError("E_INVALID_JSON", f"第 {idx + 1} 个工况不是对象")
    cid = case.get("id")
    if not isinstance(cid, str) or not cid or len(cid) > 16 or any(not (ch.isalnum() or ch in "_-") for ch in cid):
        raise CaseError("E_INVALID_VALUE", "cases[].id 必须是 1~16 位字母/数字/下划线/短横线")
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
    return {"id": cid, "kind": kind, "P": float(P), "x": float(x)}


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
        "V_max": q * L / 2.0, "V_min": -q * L / 2.0,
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
            "V_max": 0.0, "V_min": 0.0, "w_max": 0.0, "w_max_x": 0.0, "sigma_max": 0.0,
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
        "V_max": R1, "V_min": -R2,
        "w_max": w_max, "w_max_x": xw,
        "sigma_max": abs(M_max) / W,
    }
    return M, V, w, sigma, ext


def _solve_cantilever_point(L, P, a, EI, W, x):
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
        "V_max": P, "V_min": 0.0,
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
        "V_max": q * L, "V_min": 0.0,
        "w_max": q * L ** 4 / (8.0 * EI), "w_max_x": L,
        "sigma_max": abs(M_min) / W,
    }
    return M, V, w, sigma, ext


def solve_case(bridge: dict, case, idx: int, opts: dict, t0: float) -> dict:
    L = bridge["L"]
    c = _validate_case(case, idx, L)
    I, W = _section_props(bridge["b"], bridge["h"])
    EI = bridge["E"] * I
    x = _grid(L, opts["n_points"])

    if bridge["type"] == "simply_supported":
        if c["kind"] == "uniform":
            M, V, w, sigma, ext = _solve_simply_uniform(L, c["q"], EI, W, x)
        else:
            M, V, w, sigma, ext = _solve_simply_point(L, c["P"], c["x"], EI, W, x)
    elif bridge["type"] == "cantilever":
        if c["kind"] == "uniform":
            M, V, w, sigma, ext = _solve_cantilever_uniform(L, c["q"], EI, W, x)
        else:
            M, V, w, sigma, ext = _solve_cantilever_point(L, c["P"], c["x"], EI, W, x)
    else:  # 已在校验阶段拦截
        raise CaseError("E_UNSUPPORTED_TYPE", f"不支持的桥型: {bridge['type']}")

    warnings = []
    if opts["method"] == "beam_fem":
        warnings.append("当前为解析解桩实现，solver.method=beam_fem 暂按 analytic 处理")

    return {
        "case_id": c["id"],
        "ok": True,
        "x": [round(v, 12) for v in x],
        "M": [round(v, 12) for v in M],
        "V": [round(v, 12) for v in V],
        "w": [round(v, 12) for v in w],
        "sigma": [round(v, 12) for v in sigma],
        "extrema": {k: round(v, 12) for k, v in ext.items()},
        "meta": {
            "solver": SOLVER_NAME,
            "elapsed_ms": int((time.perf_counter() - t0) * 1000),
            "n_points": opts["n_points"],
            "warnings": warnings,
        },
    }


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


def run(in_path: str, out_path: str, vtk_path: str | None) -> int:
    t0 = time.perf_counter()
    try:
        try:
            with open(in_path, "r", encoding="utf-8") as fp:
                raw = json.load(fp)
        except json.JSONDecodeError as exc:
            raise RequestError("E_INVALID_JSON", f"无法解析 JSON: {exc}") from exc
        except OSError as exc:
            raise RequestError("E_INVALID_JSON", f"无法读取请求文件: {exc}") from exc

        try:
            bridge, cases, opts = validate_request(raw)
        except RequestError as exc:
            payload = {
                "schema_version": CONTRACT_VERSION,
                "ok": False,
                "error": {"code": exc.code, "message": exc.message},
                "results": [],
                "meta": {"generated_by": "model_solver/solve.py", "contract_version": CONTRACT_VERSION},
            }
            _write_json(out_path, payload)
            return EXIT_INPUT_ERROR

        seen_ids = set()
        results = []
        for idx, case in enumerate(cases):
            try:
                res = solve_case(bridge, case, idx, opts, t0)
                cid = res["case_id"]
                if cid in seen_ids:
                    raise CaseError("E_INVALID_VALUE", f"工况 id 重复: {cid}")
                seen_ids.add(cid)
                results.append(res)
            except CaseError as exc:
                cid = case.get("id") if isinstance(case, dict) and isinstance(case.get("id"), str) else f"CASE_{idx + 1}"
                results.append({
                    "case_id": cid,
                    "ok": False,
                    "error": {"code": exc.code, "message": exc.message},
                })

        all_ok = all(r["ok"] for r in results) and len(results) == len(cases)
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
    except Exception as exc:  # noqa: BLE001 - 顶层兜底，保证异常可见
        print(f"[solve.py] 运行异常: {exc}", file=sys.stderr)
        return EXIT_RUNTIME_ERROR


def _write_json(path: str, payload: dict) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as fp:
        json.dump(payload, fp, ensure_ascii=False, indent=2)
        fp.write("\n")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="梁桥求解 CLI（解析解桩实现，遵循 data_contract v1.0）")
    parser.add_argument("--in", dest="in_path", required=True, help="输入 req.json")
    parser.add_argument("--out", dest="out_path", required=True, help="输出 res.json")
    parser.add_argument("--vtk", dest="vtk_path", default=None, help="可选：输出极简 VTK 文件")
    args = parser.parse_args(argv)
    return run(args.in_path, args.out_path, args.vtk_path)


if __name__ == "__main__":
    sys.exit(main())
