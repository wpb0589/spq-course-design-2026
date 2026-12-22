#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D5 集中测试：数值正确性验证矩阵（黄训涛，model_solver/）。

本脚本以黑盒方式调用 `model_solver/solve.py --in ... --out ...`，覆盖：

1. `verification_report.json` 可复现性：调用 `verify_convergence.py` 重跑并与仓库报告逐字段/逐字节比较；
2. V-001~V-003（analytic 与 beam_fem）：对独立闭式解核对极值（非零项相对误差 ≤1e-6、
   理论为 0 的项绝对误差 ≤1e-6），核对 FEM 与 analytic 同网格数组（相对误差 ≤1e-4），
   核对极值位置与 V-001 单元加密挠度收敛阶 p = 4 ± 0.15；
3. n_points 扫描：5 / 11 / 33 / 101 / 401 / 1001 / 10001 × V-001~V-003 × analytic/beam_fem；
4. 集中力位置边界：简支/悬臂各 16~17 个位置（支座容差内外 1e-12/2e-11/2.1e-11 m、
   节点/近节点 10.01 m、偏心 4 m、自由端附近、端点等），核对 analytic 与 FEM 对闭式解、
   两者极值及数组一致性、`meta.error` 不出现 100%；
5. 非法边界：`n_points=4/10002` 与 `x=-1e-12 / L+1e-12` 被正确拒绝。

位置边界的判据（与 `docs/质量计划.md` QG-02 同口径，并处理极小响应归一放大）：
- 当 |期望值| ≥ 1e-6 × 同量纲特征量时用相对误差 ≤1e-6；
- 当 |期望值| < 1e-6 × 同量纲特征量时（如荷载距支座仅 2.1e-11 m 时 M ≈ 2e-6 N·m）
  用相对特征量的绝对误差 ≤1e-6。特征量取该工况最大量级：简支集中力 M=PL/4、V=P、
  w=PL³/(48EI)、σ=(PL/4)/W；悬臂集中力 M=PL、V=P、w=PL³/(3EI)、σ=PL/W。
  同时记录 `meta.error` 按极小自身参考值归一的实测值（可能到 1e-6~1e-2 量级，
  属已记录在 README §4.2 的归一尺度放大，但不得出现 rel_err=1）。

用法:
    python model_solver/verify_d5_numeric.py --out out/d5_numeric_report.json
退出码: 0 全部通过；1 存在未通过项。
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
SOLVE = HERE / "solve.py"
VERIFY_CONV = HERE / "verify_convergence.py"
REPORT = HERE / "verification_report.json"

BEAM = {"L": 20.0, "b": 0.3, "h": 0.8, "E": 3.0e10, "nu": 0.2}
L = BEAM["L"]
B = BEAM["b"]
H = BEAM["h"]
E = BEAM["E"]
I = B * H ** 3 / 12.0
W = B * H ** 2 / 6.0
EI = E * I
SUPPORT_TOL = 1e-12 * max(L, 1.0)

EXT_KEYS = ("M_max", "M_min", "w_max", "V_max", "V_min", "sigma_max")
EXT_POS_KEYS = ("M_max_x", "M_min_x", "w_max_x")

N_POINTS_LIST = (5, 11, 33, 101, 401, 1001, 10001)
N_POINTS_MAIN = 101

SIMPLY_POSITIONS = (
    0.0, 1e-12, 2e-11, 2.1e-11, 1e-6, 1e-3, 0.01, 4.0, 10.0, 10.01, 15.0,
    19.99, L - 2.1e-11, L - 2e-11, L - 1e-12, L,
)
CANTILEVER_POSITIONS = (
    0.0, 1e-12, 2e-11, 2.1e-11, 1e-6, 1e-3, 0.01, 4.0, 10.0, 10.01,
    19.0, 19.99, 19.999, L - 2.1e-11, L - 2e-11, L - 1e-12, L,
)

V_CASES = (
    {
        "case_id": "V-001",
        "bridge_type": "simply_supported",
        "case": {"id": "V-001", "kind": "uniform", "q": 10000.0},
        "formula": "M_max=qL²/8, w_max=5qL⁴/(384EI), V=±qL/2, σ_max=M_max/W",
    },
    {
        "case_id": "V-002",
        "bridge_type": "simply_supported",
        "case": {"id": "V-002", "kind": "point", "P": 100000.0, "x": 10.0},
        "formula": "M_max=PL/4, w_max=PL³/(48EI), V=±P/2, σ_max=M_max/W",
    },
    {
        "case_id": "V-003",
        "bridge_type": "cantilever",
        "case": {"id": "V-003", "kind": "point", "P": 50000.0, "x": 20.0},
        "formula": "M_fixed=-PL, w_free=PL³/(3EI), V=P, σ_max=PL/W",
    },
)


# ---------------------------------------------------------------------------
# 独立闭式解（只按材料力学公式，不调用求解器）
# ---------------------------------------------------------------------------
def _zeros_extrema() -> dict:
    return {
        "M_max": 0.0, "M_max_x": 0.0, "M_min": 0.0, "M_min_x": 0.0,
        "w_max": 0.0, "w_max_x": 0.0,
        "V_max": 0.0, "V_min": 0.0, "sigma_max": 0.0,
    }


def closed_form_extrema(bridge_type: str, kind: str, case: dict) -> dict:
    """闭式解极值；支座容差口径与契约/README §4.2 一致（荷载直接传入支座为零内力）。"""
    if bridge_type == "simply_supported" and kind == "uniform":
        q = case["q"]
        m_max = q * L * L / 8.0
        return {
            "M_max": m_max, "M_max_x": L / 2.0, "M_min": 0.0, "M_min_x": 0.0,
            "w_max": 5.0 * q * L ** 4 / (384.0 * EI), "w_max_x": L / 2.0,
            "V_max": q * L / 2.0, "V_min": -q * L / 2.0, "sigma_max": abs(m_max) / W,
        }
    if bridge_type == "simply_supported" and kind == "point":
        p, a = case["P"], case["x"]
        if a <= SUPPORT_TOL or a >= L - SUPPORT_TOL:
            return _zeros_extrema()
        bb = L - a
        m_max = p * a * bb / L
        x_left = math.sqrt(max(0.0, L * L - bb * bb) / 3.0)
        if x_left <= a:
            xw = x_left
            w_max = p * bb * xw * (L * L - bb * bb - xw * xw) / (6.0 * L * EI)
        else:
            xw = L - math.sqrt(max(0.0, L * L - a * a) / 3.0)
            w_max = p * a * (L - xw) * (2.0 * L * xw - xw * xw - a * a) / (6.0 * L * EI)
        return {
            "M_max": m_max, "M_max_x": a, "M_min": 0.0, "M_min_x": 0.0,
            "w_max": w_max, "w_max_x": xw,
            "V_max": p * bb / L, "V_min": -p * a / L, "sigma_max": abs(m_max) / W,
        }
    if bridge_type == "cantilever" and kind == "uniform":
        q = case["q"]
        m_min = -q * L * L / 2.0
        return {
            "M_max": 0.0, "M_max_x": L, "M_min": m_min, "M_min_x": 0.0,
            "w_max": q * L ** 4 / (8.0 * EI), "w_max_x": L,
            "V_max": q * L, "V_min": 0.0, "sigma_max": abs(m_min) / W,
        }
    if bridge_type == "cantilever" and kind == "point":
        p, x = case["P"], case["x"]
        if x <= SUPPORT_TOL:
            return _zeros_extrema()
        a = L if L - x <= SUPPORT_TOL else x
        m_min = -p * a
        return {
            "M_max": 0.0, "M_max_x": a, "M_min": m_min, "M_min_x": 0.0,
            "w_max": p * a * a * (3.0 * L - a) / (6.0 * EI), "w_max_x": L,
            "V_max": p, "V_min": 0.0, "sigma_max": abs(m_min) / W,
        }
    raise ValueError(f"不支持的闭式解工况: {bridge_type}/{kind}")


def characteristic_scales(bridge_type: str, kind: str, case: dict) -> dict:
    """同量纲特征量，用于极小期望值处的绝对容差归一。"""
    if kind == "uniform":
        q = case["q"]
        if bridge_type == "simply_supported":
            m_s, v_s = q * L * L / 8.0, q * L / 2.0
            w_s = 5.0 * q * L ** 4 / (384.0 * EI)
        else:
            m_s, v_s = q * L * L / 2.0, q * L
            w_s = q * L ** 4 / (8.0 * EI)
    else:
        p = case["P"]
        if bridge_type == "simply_supported":
            m_s, v_s, w_s = p * L / 4.0, p, p * L ** 3 / (48.0 * EI)
        else:
            m_s, v_s, w_s = p * L, p, p * L ** 3 / (3.0 * EI)
    return {"M": m_s, "V": v_s, "w": w_s, "sigma": m_s / W}


FIELD_OF_EXT = {
    "M_max": "M", "M_min": "M", "V_max": "V", "V_min": "V",
    "w_max": "w", "sigma_max": "sigma",
}


# ---------------------------------------------------------------------------
# 调用求解器
# ---------------------------------------------------------------------------
def run_solve(req: dict, tmp: Path, tag: str) -> tuple[int, dict | None, str]:
    req_path = tmp / f"{tag}_req.json"
    out_path = tmp / f"{tag}_res.json"
    req_path.write_text(json.dumps(req, ensure_ascii=False), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable or "python", str(SOLVE), "--in", str(req_path), "--out", str(out_path)],
        cwd=str(REPO_ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    res = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else None
    return proc.returncode, res, proc.stderr.strip()


def make_req(bridge_type: str, cases: list[dict], method: str, n_points: int) -> dict:
    return {
        "schema_version": "1.0",
        "bridge": dict(BEAM, type=bridge_type),
        "cases": cases,
        "solver": {"method": method, "n_points": n_points},
    }


def res_case(res: dict | None) -> dict | None:
    if not res or not res.get("results"):
        return None
    return res["results"][0]


# ---------------------------------------------------------------------------
# 判据辅助
# ---------------------------------------------------------------------------
def extrema_check(got: dict, ref: dict, scales: dict | None = None,
                  rel: float = 1e-6) -> dict:
    """核对 6 个极值。

    scales 为 None 时用标准口径：非零理论项相对误差 ≤rel，零值项绝对误差 ≤rel；
    给定 scales（位置边界）时用混合容差：|ref| ≥ rel·scale 用相对误差，
    否则 |diff| ≤ rel·scale（避免 2e-6 N·m 量级响应的归一放大造成假失败）。
    """
    max_rel, rel_key, max_abs_zero = 0.0, "", 0.0
    max_norm, norm_key = 0.0, ""
    ok = True
    for k in EXT_KEYS:
        r = float(ref.get(k, 0.0))
        g = float(got.get(k, 0.0))
        diff = abs(g - r)
        if scales is None:
            if r != 0.0:
                val = diff / abs(r)
                if val > max_rel:
                    max_rel, rel_key = val, k
                if val > rel:
                    ok = False
            else:
                max_abs_zero = max(max_abs_zero, diff)
                if diff > rel:
                    ok = False
        else:
            sc = scales[FIELD_OF_EXT[k]]
            if abs(r) >= rel * sc:
                norm = diff / abs(r)
            else:
                norm = diff / sc
            if norm > max_norm:
                max_norm, norm_key = norm, k
            if norm > rel:
                ok = False
            if r != 0.0:
                v = diff / abs(r)
                if v > max_rel:
                    max_rel, rel_key = v, k
    out = {"ok": ok, "max_rel_nonzero": max_rel, "max_rel_key": rel_key,
           "max_abs_zero": max_abs_zero}
    if scales is not None:
        out.update({"max_normalized": max_norm, "max_normalized_key": norm_key})
    return out


def array_diff(ana: dict, fem: dict, scales: dict, rel: float = 1e-4) -> dict:
    """FEM 与 analytic 同网格数组差异：max|diff|/max(|analytic|)（标准口径）与 /特征量。"""
    out = {}
    ok = True
    for key in ("M", "V", "w", "sigma"):
        a, f = ana[key], fem[key]
        if len(a) != len(f):
            out[key] = {"ok": False, "len_a": len(a), "len_f": len(f)}
            ok = False
            continue
        max_diff = max((abs(x - y) for x, y in zip(a, f)), default=0.0)
        amax = max((abs(x) for x in a), default=0.0)
        ratio_ref = max_diff / amax if amax > 0 else (0.0 if max_diff == 0 else float("inf"))
        ratio_scale = max_diff / scales[key] if scales[key] > 0 else 0.0
        field_ok = ratio_ref <= rel or (amax < 1e-6 * scales[key] and ratio_scale <= rel)
        out[key] = {
            "ok": field_ok, "max_abs_diff": max_diff, "max_analytic": amax,
            "rel_to_max": ratio_ref, "rel_to_characteristic": ratio_scale,
        }
        if not field_ok:
            ok = False
    return {"ok": ok, "fields": out}


def convergence_orders(conv: list[dict]) -> list[float | None]:
    orders: list[float | None] = []
    for prev, curr in zip(conv, conv[1:]):
        e1, e2 = prev.get("rel_err_w", 0.0), curr.get("rel_err_w", 0.0)
        h1, h2 = prev.get("h_max", 0.0), curr.get("h_max", 0.0)
        if e1 > 1e-10 and e2 > 1e-10 and h1 > h2 > 0:
            orders.append(math.log(e1 / e2) / math.log(h1 / h2))
        else:
            orders.append(None)
    return orders


# ---------------------------------------------------------------------------
# 1. 报告可复现
# ---------------------------------------------------------------------------
def check_report_reproducible(tmp: Path) -> dict:
    fresh = tmp / "verify_rerun.json"
    proc = subprocess.run(
        [sys.executable or "python", str(VERIFY_CONV), "--out", str(fresh)],
        cwd=str(REPO_ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    committed_obj = json.loads(REPORT.read_text(encoding="utf-8"))
    fresh_obj = json.loads(fresh.read_text(encoding="utf-8")) if fresh.exists() else None
    committed_bytes = REPORT.read_bytes()
    fresh_bytes = fresh.read_bytes() if fresh.exists() else b""
    json_equal = fresh_obj == committed_obj
    bytes_equal = committed_bytes == fresh_bytes
    return {
        "ok": proc.returncode == 0 and json_equal and bytes_equal,
        "returncode": proc.returncode,
        "json_equal": json_equal,
        "bytes_equal": bytes_equal,
        "report_bytes": len(committed_bytes),
        "cases": [c["case_id"] for c in committed_obj.get("cases", [])],
    }


# ---------------------------------------------------------------------------
# 2. V-001~V-003 标准算例
# ---------------------------------------------------------------------------
def check_standard_cases(tmp: Path) -> tuple[list[dict], int, int]:
    entries = []
    passed = total = 0
    for spec in V_CASES:
        cid, bt, case = spec["case_id"], spec["bridge_type"], spec["case"]
        ref = closed_form_extrema(bt, "uniform" if case["kind"] == "uniform" else "point", case)
        scales = characteristic_scales(bt, case["kind"], case)
        rc_a, res_a, err_a = run_solve(make_req(bt, [case], "analytic", N_POINTS_MAIN), tmp, f"{cid}_ana")
        rc_f, res_f, err_f = run_solve(make_req(bt, [case], "beam_fem", N_POINTS_MAIN), tmp, f"{cid}_fem")
        ca, cf = res_case(res_a), res_case(res_f)
        entry = {"case_id": cid, "formula": spec["formula"], "theory": ref, "n_points": N_POINTS_MAIN}

        # (a) analytic 极值 + 位置
        a_ok = rc_a == 0 and bool(ca and ca.get("ok"))
        a_ext = extrema_check(ca["extrema"], ref, None, 1e-6) if a_ok else {"ok": False}
        pos_err_a = max((abs(ca["extrema"].get(k, 0.0) - ref[k]) for k in EXT_POS_KEYS), default=0.0) if a_ok else None
        a_pos_ok = (pos_err_a is not None) and pos_err_a <= 1e-6 * L
        entry["analytic"] = {"ok": a_ok and a_ext["ok"] and a_pos_ok, "returncode": rc_a,
                             "extrema": a_ext, "max_pos_abs_err": pos_err_a,
                             "extrema_got": ca["extrema"] if a_ok else None}
        total += 1
        passed += int(entry["analytic"]["ok"])

        # (b) FEM 极值 + 位置
        f_ok = rc_f == 0 and bool(cf and cf.get("ok"))
        f_ext = extrema_check(cf["extrema"], ref, None, 1e-6) if f_ok else {"ok": False}
        pos_err_f = max((abs(cf["extrema"].get(k, 0.0) - ref[k]) for k in EXT_POS_KEYS), default=0.0) if f_ok else None
        f_pos_ok = (pos_err_f is not None) and pos_err_f <= 1e-6 * L
        entry["beam_fem"] = {"ok": f_ok and f_ext["ok"] and f_pos_ok, "returncode": rc_f,
                             "extrema": f_ext, "max_pos_abs_err": pos_err_f,
                             "extrema_got": cf["extrema"] if f_ok else None}
        total += 1
        passed += int(entry["beam_fem"]["ok"])

        # (c) FEM 与 analytic 同网格数组
        if a_ok and f_ok:
            ad = array_diff(ca, cf, scales, 1e-4)
        else:
            ad = {"ok": False, "fields": {}}
        entry["array_fem_vs_analytic"] = ad
        total += 1
        passed += int(ad["ok"])

        # (d) FEM meta.error 字段与收敛字段完整性
        fem = cf.get("meta", {}).get("fem", {}) if f_ok else {}
        err = cf.get("meta", {}).get("error", {}) if f_ok else {}
        conv = cf.get("meta", {}).get("convergence", []) if f_ok else []
        meta_ok = (
            f_ok
            and cf["meta"].get("solver") == "beam-fem-eb2-v1"
            and fem.get("n_elements") == 32
            and all(k in err for k in ("rel_err_w", "rel_err_M", "rel_err_V", "rel_err_sigma",
                                       "rel_err_w_max", "rel_err_M_max", "rel_err_V_extrema",
                                       "rel_err_sigma_max"))
            and [row.get("n_elements") for row in conv] == [2, 4, 8, 16, 32, 64]
            and all(math.isfinite(row.get("rel_err_w", float("nan"))) for row in conv)
        )
        orders = convergence_orders(conv) if conv else []
        entry["fem_meta"] = {
            "ok": bool(meta_ok),
            "solver": cf.get("meta", {}).get("solver") if f_ok else None,
            "n_elements": fem.get("n_elements"),
            "rel_err_w": err.get("rel_err_w"),
            "rel_err_M": err.get("rel_err_M"),
            "rel_err_V": err.get("rel_err_V"),
            "rel_err_sigma": err.get("rel_err_sigma"),
            "error_fields_present": sorted(k for k in err if k != "reference" and k != "grid") if err else [],
            "convergence_n_elements": [row.get("n_elements") for row in conv],
            "observed_order_w": orders,
        }
        total += 1
        passed += int(entry["fem_meta"]["ok"])

        # (e) V-001 收敛阶 p=4±0.15；V-002/V-003 记录舍入量级
        if cid == "V-001":
            valid_orders = [p for p in orders if p is not None]
            conv_ok = (len(valid_orders) == 5 and all(abs(p - 4.0) <= 0.15 for p in valid_orders)
                       and all(b < a for a, b in zip([r["rel_err_w"] for r in conv],
                                                     [r["rel_err_w"] for r in conv][1:])))
            entry["convergence_order_check"] = {
                "ok": bool(conv_ok), "criterion": "相邻加密 p = 4 ± 0.15 且 rel_err_w 单调下降",
                "orders": orders,
            }
            total += 1
            passed += int(conv_ok)
        else:
            entry["convergence_order_check"] = {
                "ok": True, "criterion": "分段三次精确解，节点精确；不要求阶数（仅记录舍入量级）",
                "orders": orders, "note": "集中力节点精确，随网格加密的 1e-16~1e-10 为浮点舍入累积",
            }
        entries.append(entry)
    return entries, passed, total


# ---------------------------------------------------------------------------
# 3. n_points 扫描
# ---------------------------------------------------------------------------
def check_n_points_sweep(tmp: Path) -> tuple[list[dict], int, int]:
    entries, passed, total = [], 0, 0
    for spec in V_CASES:
        cid, bt, case = spec["case_id"], spec["bridge_type"], spec["case"]
        ref = closed_form_extrema(bt, case["kind"], case)
        scales = characteristic_scales(bt, case["kind"], case)
        for n in N_POINTS_LIST:
            rc_a, res_a, _ = run_solve(make_req(bt, [case], "analytic", n), tmp, f"np_{cid}_{n}_a")
            rc_f, res_f, _ = run_solve(make_req(bt, [case], "beam_fem", n), tmp, f"np_{cid}_{n}_f")
            ca, cf = res_case(res_a), res_case(res_f)

            def shape_ok(c: dict | None) -> tuple[bool, dict]:
                if not c:
                    return False, {}
                lens = {k: len(c.get(k, [])) for k in ("x", "M", "V", "w", "sigma")}
                finite = all(math.isfinite(v) for k in ("M", "V", "w", "sigma") for v in c.get(k, []))
                xs = c.get("x", [])
                ok = (bool(c.get("ok")) and not c.get("error")
                      and all(v == n for v in lens.values()) and finite
                      and abs(xs[0]) <= 1e-12 and abs(xs[-1] - L) <= 1e-12 * L)
                return ok, {"lengths": lens, "x_first": xs[0] if xs else None,
                            "x_last": xs[-1] if xs else None, "finite": finite}

            a_shape, a_info = shape_ok(ca) if rc_a == 0 else (False, {})
            f_shape, f_info = shape_ok(cf) if rc_f == 0 else (False, {})
            a_ext = extrema_check(ca["extrema"], ref, None, 1e-6) if a_shape else {"ok": False}
            f_ext = extrema_check(cf["extrema"], ref, None, 1e-6) if f_shape else {"ok": False}
            a_ok = rc_a == 0 and a_shape and a_ext["ok"]
            f_ok = rc_f == 0 and f_shape and f_ext["ok"]
            total += 1
            passed += int(a_ok)
            total += 1
            passed += int(f_ok)
            if a_shape and f_shape:
                ad = array_diff(ca, cf, scales, 1e-4)
            else:
                ad = {"ok": False, "fields": {}}
            total += 1
            passed += int(ad["ok"])
            entries.append({
                "case_id": cid, "n_points": n,
                "analytic_ok": bool(a_ok), "beam_fem_ok": bool(f_ok),
                "array_ok": bool(ad["ok"]),
                "analytic_extrema": a_ext, "beam_fem_extrema": f_ext,
                "array_max_rel_to_max": {k: v.get("rel_to_max") for k, v in ad.get("fields", {}).items()},
                "array_max_rel_to_characteristic": {k: v.get("rel_to_characteristic") for k, v in ad.get("fields", {}).items()},
            })
    return entries, passed, total


# ---------------------------------------------------------------------------
# 4. 集中力位置边界
# ---------------------------------------------------------------------------
def _zero_or_tip_flags(bt: str, x: float) -> tuple[bool, str]:
    """返回 (是否为支座零内力区, 说明)。"""
    if bt == "simply_supported":
        if x <= SUPPORT_TOL:
            return True, "左支座容差内→零内力"
        if L - x <= SUPPORT_TOL:
            return True, "右支座容差内→零内力"
        return False, "非支座"
    if x <= SUPPORT_TOL:
        return True, "固端容差内→零内力"
    if L - x <= SUPPORT_TOL:
        return False, "自由端容差内→归位 x=L 端部集中力"
    return False, "非支座"


def check_point_positions(tmp: Path) -> tuple[list[dict], int, int]:
    entries, passed, total = [], 0, 0
    P = 100000.0
    for bt, positions in (("simply_supported", SIMPLY_POSITIONS),
                          ("cantilever", CANTILEVER_POSITIONS)):
        for idx, x in enumerate(positions):
            case = {"id": "LC1", "kind": "point", "P": P, "x": x}
            ref = closed_form_extrema(bt, "point", case)
            scales = characteristic_scales(bt, "point", case)
            is_zero, note = _zero_or_tip_flags(bt, x)
            rc_a, res_a, _ = run_solve(make_req(bt, [case], "analytic", N_POINTS_MAIN), tmp, f"pos_{bt}_{idx}_a")
            rc_f, res_f, _ = run_solve(make_req(bt, [case], "beam_fem", N_POINTS_MAIN), tmp, f"pos_{bt}_{idx}_f")
            ca, cf = res_case(res_a), res_case(res_f)
            a_run = rc_a == 0 and bool(ca and ca.get("ok"))
            f_run = rc_f == 0 and bool(cf and cf.get("ok"))
            a_ext = extrema_check(ca["extrema"], ref, scales) if a_run else {"ok": False}
            f_ext = extrema_check(cf["extrema"], ref, scales) if f_run else {"ok": False}

            # FEM 与 analytic 极值一致（同量纲特征量混合容差）
            if a_run and f_run:
                da = {k: abs(cf["extrema"][k] - ca["extrema"][k]) for k in EXT_KEYS}
                pair_norm = max(da[k] / max(abs(ref[k]), scales[FIELD_OF_EXT[k]]) for k in EXT_KEYS)
                pair_ok = pair_norm <= 1e-6
                ad = array_diff(ca, cf, scales, 1e-4)
            else:
                da, pair_norm, pair_ok = {}, None, False
                ad = {"ok": False, "fields": {}}

            # 零内力约定（吸附到支座的工况，极值严格为 0）
            zero_ok = True
            zero_max_abs = None
            if is_zero:
                zero_max_abs = max(
                    max(abs(v) for v in ca["extrema"].values()) if a_run else float("inf"),
                    max(abs(v) for v in cf["extrema"].values()) if f_run else float("inf"),
                )
                zero_ok = zero_max_abs <= 1e-9

            # meta.error：有限、非负、不出现 rel_err=1（极小响应按自身参考归一可到 1e-2 内）
            meta_ok, meta_max = True, None
            if f_run:
                err = cf.get("meta", {}).get("error", {})
                vals = [err.get(k) for k in ("rel_err_w", "rel_err_M", "rel_err_V", "rel_err_sigma")]
                if any(v is None or not math.isfinite(v) or v < 0 for v in vals):
                    meta_ok = False
                    meta_max = float("inf")
                else:
                    meta_max = max(vals)
                    meta_ok = meta_max < 0.01 and all(abs(v - 1.0) > 1e-6 for v in vals)
                    if is_zero:
                        meta_ok = meta_ok and meta_max <= 1e-12
            else:
                meta_ok = False

            ok = a_run and f_run and a_ext["ok"] and f_ext["ok"] and pair_ok and ad["ok"] and zero_ok and meta_ok
            total += 1
            passed += int(ok)
            entries.append({
                "bridge_type": bt, "x": x, "x_repr": repr(x), "position_note": note,
                "ok": bool(ok),
                "analytic_ok": bool(a_run and a_ext["ok"]),
                "beam_fem_ok": bool(f_run and f_ext["ok"]),
                "fem_vs_analytic_extrema_max_norm": pair_norm,
                "fem_vs_analytic_extrema_ok": bool(pair_ok),
                "array_fem_vs_analytic_ok": bool(ad["ok"]),
                "array_max_rel_to_characteristic": {k: v.get("rel_to_characteristic") for k, v in ad.get("fields", {}).items()},
                "zero_support_convention_ok": bool(zero_ok),
                "zero_max_abs": zero_max_abs,
                "fem_meta_error_max_rel": meta_max,
                "fem_meta_error_ok": bool(meta_ok),
                "theory": ref,
                "analytic_extrema": ca["extrema"] if a_run else None,
                "beam_fem_extrema": cf["extrema"] if f_run else None,
                "analytic_extrema_check": a_ext,
                "beam_fem_extrema_check": f_ext,
            })
    return entries, passed, total


# ---------------------------------------------------------------------------
# 5. 非法边界
# ---------------------------------------------------------------------------
def check_invalid_boundaries(tmp: Path) -> tuple[list[dict], int, int]:
    entries, passed, total = [], 0, 0
    v1 = V_CASES[0]
    for n in (4, 10002):
        rc, res, _ = run_solve(make_req("simply_supported", [v1["case"]], "analytic", n), tmp, f"inv_n_{n}")
        ok = (rc == 2 and res is not None and res.get("ok") is False and res.get("results") == []
              and res.get("error", {}).get("code") == "E_INVALID_VALUE")
        entries.append({"probe": f"n_points={n}", "expected": "rc=2 / E_INVALID_VALUE / results=[]",
                        "ok": bool(ok), "returncode": rc,
                        "error": res.get("error") if res else None, "results_len": len(res.get("results", [])) if res else None})
        total += 1
        passed += int(ok)
    for bt in ("simply_supported", "cantilever"):
        for x in (-1e-12, L + 1e-12):
            case = {"id": "LC1", "kind": "point", "P": 100000.0, "x": x}
            rc, res, _ = run_solve(make_req(bt, [case], "analytic", N_POINTS_MAIN), tmp, f"inv_x_{bt}_{x}")
            r0 = res_case(res)
            ok = (rc == 2 and res is not None and res.get("ok") is False
                  and r0 is not None and r0.get("ok") is False
                  and r0.get("error", {}).get("code") == "E_INVALID_LOAD_X")
            entries.append({"probe": f"{bt} x={x!r}", "expected": "rc=2 / 工况级 E_INVALID_LOAD_X",
                            "ok": bool(ok), "returncode": rc,
                            "error": r0.get("error") if r0 else None})
            total += 1
            passed += int(ok)
    return entries, passed, total


# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="D5 数值正确性验证矩阵（V-001~V-003 / 收敛 / n_points / 集中力位置边界）")
    parser.add_argument("--out", default=None, help="可选：写出 JSON 报告")
    args = parser.parse_args(argv)

    with tempfile.TemporaryDirectory() as tmpname:
        tmp = Path(tmpname)
        repro = check_report_reproducible(tmp)
        std_entries, std_p, std_t = check_standard_cases(tmp)
        np_entries, np_p, np_t = check_n_points_sweep(tmp)
        pos_entries, pos_p, pos_t = check_point_positions(tmp)
        inv_entries, inv_p, inv_t = check_invalid_boundaries(tmp)

    sections = {
        "report_reproducible": {"passed": int(repro["ok"]), "total": 1},
        "standard_cases": {"passed": std_p, "total": std_t},
        "n_points_sweep": {"passed": np_p, "total": np_t},
        "point_position_boundary": {"passed": pos_p, "total": pos_t},
        "invalid_boundaries": {"passed": inv_p, "total": inv_t},
    }
    total_checks = 1 + std_t + np_t + pos_t + inv_t
    total_passed = int(repro["ok"]) + std_p + np_p + pos_p + inv_p
    payload = {
        "generated_by": "model_solver/verify_d5_numeric.py",
        "contract_version": "1.0",
        "solver": {"analytic": "analytic-stub-v0", "beam_fem": "beam-fem-eb2-v1"},
        "beam": BEAM,
        "support_tol": SUPPORT_TOL,
        "n_points_list": list(N_POINTS_LIST),
        "criteria": {
            "standard_extrema": "非零理论项相对误差 ≤1e-6；理论为 0 的项绝对误差 ≤1e-6",
            "fem_vs_analytic_array": "max|FEM-analytic| / max|analytic| ≤1e-4（标准算例与 n_points 扫描）；极小响应时按特征量归一 ≤1e-4",
            "v001_convergence_order": "p = 4 ± 0.15 且 rel_err_w 随加密单调下降",
            "position_boundary": "|期望| ≥1e-6×特征量用相对误差 ≤1e-6，否则绝对误差 ≤1e-6×特征量；meta.error rel_err <1e-2 且 ≠1（支座零内力区 =0）",
            "invalid_boundaries": "n_points 越界 rc=2 顶层 E_INVALID_VALUE；x 越界 rc=2 工况级 E_INVALID_LOAD_X",
        },
        "report_reproducible": repro,
        "standard_cases": std_entries,
        "n_points_sweep": np_entries,
        "point_position_boundary": pos_entries,
        "invalid_boundaries": inv_entries,
        "summary": {
            "status": "PASS" if total_passed == total_checks else "FAIL",
            "total_checks": total_checks, "passed": total_passed,
            "failed": total_checks - total_passed, "sections": sections,
        },
    }

    print("## D5 数值正确性验证矩阵\n")
    print(f"- `verification_report.json` 可复现：{'PASS' if repro['ok'] else 'FAIL'}"
          f"（verify_convergence 重跑：JSON 相等={repro['json_equal']}，字节相等={repro['bytes_equal']}）")
    print("\n### V-001~V-003 标准算例（n_points=101）\n")
    print("| 算例 | analytic 极值最大相对误差 | beam_fem 极值最大相对误差 | FEM-analytic 数组最大相对差 | V-001 收敛阶 p |")
    print("|---|---:|---:|---:|---|")
    for e in std_entries:
        a = e["analytic"]["extrema"].get("max_rel_nonzero")
        f = e["beam_fem"]["extrema"].get("max_rel_nonzero")
        arr = max((v.get("rel_to_max") or 0.0) for v in e["array_fem_vs_analytic"].get("fields", {}).values()) if e["array_fem_vs_analytic"].get("fields") else None
        orders = [p for p in e["fem_meta"]["observed_order_w"] if p is not None] if e["case_id"] == "V-001" else []
        otxt = ", ".join(f"{p:.2f}" for p in orders) if orders else "—（节点精确，仅舍入）"
        print(f"| {e['case_id']} | {a:.3e} | {f:.3e} | {arr:.3e} | {otxt} |")

    print("\n### n_points 扫描（5~10001）\n")
    print(f"- {sections['n_points_sweep']['passed']}/{sections['n_points_sweep']['total']} 项通过（3 算例 × 7 组 n_points × analytic/beam_fem/数组一致性）")
    worst_ana = max(e["analytic_extrema"].get("max_rel_nonzero", 0.0) for e in np_entries)
    worst_fem = max(e["beam_fem_extrema"].get("max_rel_nonzero", 0.0) for e in np_entries)
    worst_arr = max(
        (v or 0.0) for e in np_entries for v in e["array_max_rel_to_max"].values()
    )
    print(f"- 全部 n_points 下极值最大相对误差：analytic {worst_ana:.3e}，beam_fem {worst_fem:.3e}；"
          f"FEM-analytic 数组最大相对差 {worst_arr:.3e}（均 ≤ 判据）")
    print("\n### 集中力位置边界（简支/悬臂 33 个位置）\n")
    print(f"- {sections['point_position_boundary']['passed']}/{sections['point_position_boundary']['total']} 项通过")
    max_meta = max((e["fem_meta_error_max_rel"] or 0.0) for e in pos_entries)
    print(f"- 边界探针 `meta.error` 按自身参考值归一的实测最大值：{max_meta:.3e}（均 <1e-2 且无 rel_err=1；支座容差内为 0）")
    print("\n### 非法边界\n")
    print(f"- {sections['invalid_boundaries']['passed']}/{sections['invalid_boundaries']['total']} 项通过")
    print(f"\n**总计：{total_passed}/{total_checks} 通过（{payload['summary']['status']}）**")

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\n[verify_d5_numeric] 已写出报告: {out_path}")
    return 0 if total_passed == total_checks else 1


if __name__ == "__main__":
    sys.exit(main())
