#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D4 交叉评审核实项回归（BUG-015/BUG-016/BUG-003/BUG-004/BUG-005）。

对应 Issue：#56（R-016）、#57（R-017）、#27、#28、#43（R-006）。
全部通过 `python model_solver/solve.py --in ... --out ...` 外部进程方式验证，
不依赖 Qt / FastCAE；仅使用标准库。

回归项：
- RG-01（#56/R-016）：`verification_report.json` 重跑逐字段一致；README 第 5 节
  V-001~V-003 误差上界覆盖极值口径与 `meta.error` 点态口径（V_max/`rel_err_V`）。
- RG-02（#57/R-017）：集中力在支座容差区间（x = 1e-12 / 2e-11 / L-1e-12）时，
  analytic 与 beam_fem 对支座判定的口径一致，`meta.error` 不再出现 rel_err=1；
  悬臂 `x=L-1e-12`（自由端）两者仍为同一非零解。
- RG-03（#27/BUG-003）：`cases[].id` 仅接受 ASCII 字母/数字/下划线/短横线（1~16 位），
  中文 id 返回 `E_INVALID_VALUE`。
- RG-04（#28/BUG-004）：`meta` 为对象或省略/null；非对象（字符串、数组、数字、布尔）
  返回顶层 `E_INVALID_VALUE`。
- RG-05（#43/R-006）：`solver` 仅在省略/null 时取默认；非对象假值（[]/""/0/false）
  返回顶层 `E_INVALID_VALUE`。

用法:
    python model_solver/verify_regression.py [--out out/d4_solver_regression.json]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
SOLVE = os.path.join(HERE, "solve.py")
VERIFY_CONV = os.path.join(HERE, "verify_convergence.py")
REPORT = os.path.join(HERE, "verification_report.json")
README = os.path.join(HERE, "README.md")

BRIDGE = {
    "type": "simply_supported",
    "L": 20.0,
    "b": 0.3,
    "h": 0.8,
    "E": 3.0e10,
    "nu": 0.2,
}
# 与 README 第 5 节一致的上界（极值口径与 meta.error 点态 rel_err_V 均适用）
README_BOUNDS = {"V-001": 6.0e-12, "V-002": 8.0e-12, "V-003": 6.0e-11}


def _py() -> str:
    return sys.executable or "python"


def _read_json(path: str):
    with open(path, "r", encoding="utf-8") as fp:
        return json.load(fp)


def _write_json(path: str, payload) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fp:
        json.dump(payload, fp, ensure_ascii=False, indent=2)
        fp.write("\n")


def _run_solve_tmp(req: dict, tmp_dir: str, tag: str) -> tuple[int, dict | None, str]:
    """写出 req.json 并调用 solve.py，返回 (exit_code, res_payload_or_None, stderr)。"""
    req_path = os.path.join(tmp_dir, f"{tag}_req.json")
    out_path = os.path.join(tmp_dir, f"{tag}_res.json")
    if os.path.exists(out_path):
        os.remove(out_path)
    _write_json(req_path, req)
    proc = subprocess.run(
        [_py(), SOLVE, "--in", req_path, "--out", out_path],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    res = _read_json(out_path) if os.path.exists(out_path) else None
    return proc.returncode, res, proc.stderr.strip()


def _base_req(cases: list[dict], method: str = "analytic", n_points: int = 11) -> dict:
    return {
        "schema_version": "1.0",
        "bridge": dict(BRIDGE),
        "cases": cases,
        "solver": {"method": method, "n_points": n_points},
    }


def _extrema_rel_max(fem_ext: dict, theory: dict) -> tuple[float, str, float]:
    """theory 非零项 |FEM-理论|/|理论| 最大值；theory=0 的项单独返回最大绝对误差。"""
    best, key, zero_abs = 0.0, "", 0.0
    for k, ref in theory.items():
        if k not in fem_ext:
            continue
        diff = abs(fem_ext[k] - ref)
        if ref != 0.0:
            rel = diff / abs(ref)
            if rel > best:
                best, key = rel, k
        else:
            zero_abs = max(zero_abs, diff)
    return best, key, zero_abs


def _check_rg01(detail: dict) -> bool:
    """#56/R-016：验证报告重跑逐字段一致 + README §5 上界覆盖实测。"""
    with tempfile.TemporaryDirectory() as tmp:
        fresh_path = os.path.join(tmp, "verify_fresh.json")
        proc = subprocess.run(
            [_py(), VERIFY_CONV, "--out", fresh_path],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        fresh = _read_json(fresh_path) if os.path.exists(fresh_path) else None
    committed = _read_json(REPORT)
    rerun_equal = proc.returncode == 0 and fresh == committed

    with open(README, "r", encoding="utf-8") as fp:
        readme = fp.read()
    m = re.search(r"^## 5\..*?(?=^## 6\.)", readme, flags=re.S | re.M)
    sec5 = m.group(0) if m else ""

    bounds_in_readme = {}
    for cid in README_BOUNDS:
        mm = re.search(rf"{re.escape(cid)}[^\n]*?≤\s*([0-9.]+e[+-]?\d+)", sec5)
        bounds_in_readme[cid] = float(mm.group(1)) if mm else None

    per_case = {}
    all_ok = rerun_equal
    for c in committed["cases"]:
        cid = c["case_id"]
        ext_rel, ext_key, zero_abs = _extrema_rel_max(c["fem_extrema"], c["theory"])
        err = c["error"]
        # 点态口径：内力/应力相对误差按参考解数组最大绝对值归一（挠度 rel_err_w 单列，V-001 为插值阶 4 误差）
        point_rel = max(err[k] for k in ("rel_err_M", "rel_err_V", "rel_err_sigma"))
        rel_err_w = err["rel_err_w"]
        bound = README_BOUNDS[cid]
        ok = (ext_rel <= bound and point_rel <= bound and zero_abs <= 1e-6
              and bounds_in_readme.get(cid) is not None
              and abs(bounds_in_readme[cid] - bound) <= 1e-15 * bound)
        all_ok = all_ok and ok
        per_case[cid] = {
            "readme_bound": bound,
            "readme_bound_parsed": bounds_in_readme.get(cid),
            "extrema_max_rel": ext_rel,
            "extrema_max_rel_at": ext_key,
            "zero_theory_max_abs_err": zero_abs,
            "pointwise_rel_max_M_V_sigma": point_rel,
            "pointwise_rel_err_w": rel_err_w,
            "ok": ok,
        }
    detail.update({
        "verify_convergence_rerun_equal_to_report": rerun_equal,
        "verify_convergence_exit": proc.returncode,
        "cases": per_case,
    })
    return all_ok


def _extrema(d: dict) -> dict:
    return d.get("extrema", {})


def _max_meta_rel(meta: dict) -> float:
    err = meta.get("error", {}) if isinstance(meta, dict) else {}
    vals = [v for k, v in err.items() if k.startswith("rel_err_") and isinstance(v, (int, float))]
    return max(vals) if vals else 0.0


def _check_rg02(detail: dict) -> bool:
    """#57/R-017：支座容差区间 analytic 与 beam_fem 口径一致。"""
    tol = 1e-12 * max(BRIDGE["L"], 1.0)
    probes = {
        "simply_supported": [1e-12, tol, BRIDGE["L"] - 1e-12],
        "cantilever": [1e-12, tol, BRIDGE["L"] - 1e-12],
    }
    P = 100000.0
    ok_all = True
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for btype, xs in probes.items():
            for x in xs:
                row = {"bridge": btype, "x": x, "tol": tol, "ok": True}
                exts = {}
                for method in ("analytic", "beam_fem"):
                    req = _base_req([{"id": "LC1", "kind": "point", "P": P, "x": x}],
                                    method=method, n_points=101)
                    req["bridge"] = dict(BRIDGE, type=btype)
                    tag = f"rg02_{btype}_{method}_{str(x).replace('.', '_')}"
                    rc, res, stderr = _run_solve_tmp(req, tmp, tag)
                    if rc != 0 or not res or not res.get("results") or not res["results"][0].get("ok"):
                        row.update({"ok": False, "method": method, "exit": rc, "stderr": stderr[:200]})
                        exts[method] = None
                        continue
                    r = res["results"][0]
                    exts[method] = {k: r["extrema"].get(k) for k in
                                    ("M_max", "M_min", "V_max", "V_min", "w_max", "sigma_max")}
                    row[f"{method}_extrema"] = exts[method]
                    row[f"{method}_max_meta_rel"] = _max_meta_rel(r.get("meta", {}))

                a, f = exts.get("analytic"), exts.get("beam_fem")
                at_support = (btype == "simply_supported") or (x <= tol)
                if a is None or f is None:
                    row["ok"] = False
                else:
                    # 极值逐项对比（相对量取 max(1, |ref|) 归一）
                    max_diff = 0.0
                    for k in a:
                        denom = max(1.0, abs(a[k]))
                        max_diff = max(max_diff, abs(f[k] - a[k]) / denom)
                    row["extrema_rel_diff"] = max_diff
                    row["analytic_zero"] = all(abs(v) <= 1e-12 for v in a.values())
                    row["fem_zero"] = all(abs(v) <= 1e-12 for v in f.values())
                    # 支座区：两者都按零内力/零变形；自由端 L-1e-12：两者同一非零解
                    if at_support:
                        row["ok"] = row["analytic_zero"] and row["fem_zero"] and max_diff <= 1e-9
                    else:
                        row["ok"] = (not row["analytic_zero"]) and (not row["fem_zero"]) and max_diff <= 1e-6
                    # meta.error 不得出现 rel_err=1（100%）；本组支座/自由端探针均应 ≤1e-6
                    if not (row.get("beam_fem_max_meta_rel", 0.0) <= 1e-6):
                        row["ok"] = False
                ok_all = ok_all and row["ok"]
                rows.append(row)
    detail.update({"tolerance": tol, "probes": rows})
    return ok_all


def _check_rg03(detail: dict) -> bool:
    """#27/BUG-003：cases[].id ASCII 限定。"""
    bad_ids = ["梁1", "工况一", "梁_1", "LC１"]
    rows = []
    ok_all = True
    with tempfile.TemporaryDirectory() as tmp:
        for i, cid in enumerate(bad_ids):
            req = _base_req([{"id": cid, "kind": "uniform", "q": 10000.0}])
            rc, res, stderr = _run_solve_tmp(req, tmp, f"rg03_bad_{i}")
            r0 = res["results"][0] if res and res.get("results") else {}
            ok = (rc == 2 and res is not None and res.get("ok") is False
                  and r0.get("ok") is False
                  and r0.get("error", {}).get("code") == "E_INVALID_VALUE")
            ok_all = ok_all and ok
            rows.append({"id": cid, "exit": rc, "ok": ok, "error": r0.get("error")})
        good_ids = ["LC1", "LC_1-a", "A1", "case-01"]
        for i, cid in enumerate(good_ids):
            req = _base_req([{"id": cid, "kind": "uniform", "q": 10000.0}])
            rc, res, stderr = _run_solve_tmp(req, tmp, f"rg03_good_{i}")
            r0 = res["results"][0] if res and res.get("results") else {}
            ok = (rc == 0 and res is not None and res.get("ok") is True
                  and r0.get("ok") is True and r0.get("case_id") == cid)
            ok_all = ok_all and ok
            rows.append({"id": cid, "exit": rc, "ok": ok})
    detail["ids"] = rows
    return ok_all


def _check_rg04(detail: dict) -> bool:
    """#28/BUG-004：meta 必须是对象（缺省/null 按默认）。"""
    rows = []
    ok_all = True
    with tempfile.TemporaryDirectory() as tmp:
        for i, meta in enumerate(["x", [1, 2], 0, False, ""]):
            req = _base_req([{"id": "LC1", "kind": "uniform", "q": 10000.0}])
            req["meta"] = meta
            rc, res, stderr = _run_solve_tmp(req, tmp, f"rg04_bad_{i}")
            top_err = res.get("error", {}) if isinstance(res, dict) else {}
            ok = (rc == 2 and isinstance(res, dict) and res.get("ok") is False
                  and res.get("results") == [] and top_err.get("code") == "E_INVALID_VALUE")
            ok_all = ok_all and ok
            rows.append({"meta": meta, "exit": rc, "ok": ok, "error": top_err})
        for i, meta in enumerate([None, {"author": "t", "note": "n"}]):
            req = _base_req([{"id": "LC1", "kind": "uniform", "q": 10000.0}])
            if meta is not None:
                req["meta"] = meta
            rc, res, stderr = _run_solve_tmp(req, tmp, f"rg04_good_{i}")
            ok = rc == 0 and isinstance(res, dict) and res.get("ok") is True
            ok_all = ok_all and ok
            rows.append({"meta": meta, "exit": rc, "ok": ok})
    detail["metas"] = rows
    return ok_all


def _check_rg05(detail: dict) -> bool:
    """#43/R-006：solver 非对象假值不得被静默接受。"""
    rows = []
    ok_all = True
    with tempfile.TemporaryDirectory() as tmp:
        for i, solver in enumerate([[], "", 0, False]):
            req = _base_req([{"id": "LC1", "kind": "uniform", "q": 10000.0}])
            req["solver"] = solver
            rc, res, stderr = _run_solve_tmp(req, tmp, f"rg05_bad_{i}")
            top_err = res.get("error", {}) if isinstance(res, dict) else {}
            ok = (rc == 2 and isinstance(res, dict) and res.get("ok") is False
                  and res.get("results") == [] and top_err.get("code") == "E_INVALID_VALUE")
            ok_all = ok_all and ok
            rows.append({"solver": solver, "exit": rc, "ok": ok, "error": top_err})
        for i, solver in enumerate([None, {}, {"method": "beam_fem", "n_points": 11}]):
            req = _base_req([{"id": "LC1", "kind": "uniform", "q": 10000.0}])
            if solver is None:
                req.pop("solver")
            else:
                req["solver"] = solver
            rc, res, stderr = _run_solve_tmp(req, tmp, f"rg05_good_{i}")
            ok = rc == 0 and isinstance(res, dict) and res.get("ok") is True
            ok_all = ok_all and ok
            rows.append({"solver": solver, "exit": rc, "ok": ok})
    detail["solvers"] = rows
    return ok_all


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="D4 交叉评审 model_solver 回归（BUG-003/004/005/015/016）")
    ap.add_argument("--out", dest="out_path", default=None, help="可选：写出 JSON 回归报告")
    args = ap.parse_args(argv)

    specs = (
        ("RG-01", "#56/R-016 README §5 误差上界与 verification_report.json 一致且可重跑", _check_rg01),
        ("RG-02", "#57/R-017 支座容差区间 analytic/beam_fem 口径一致，meta.error 无 100%", _check_rg02),
        ("RG-03", "#27/BUG-003 cases[].id 仅接受 ASCII 字母/数字/下划线/短横线", _check_rg03),
        ("RG-04", "#28/BUG-004 meta 非对象返回 E_INVALID_VALUE", _check_rg04),
        ("RG-05", "#43/R-006 solver 非对象假值返回 E_INVALID_VALUE", _check_rg05),
    )
    checks = []
    for cid, name, fn in specs:
        detail: dict = {}
        passed = bool(fn(detail))
        checks.append({"id": cid, "name": name, "passed": passed, "detail": detail})

    all_passed = all(c["passed"] for c in checks)
    for c in checks:
        print(f"[{'PASS' if c['passed'] else 'FAIL'}] {c['id']} {c['name']}")
    print(f"\n共 {len(checks)} 项，通过 {sum(1 for c in checks if c['passed'])} 项")

    if args.out_path:
        out_abs = args.out_path if os.path.isabs(args.out_path) else os.path.join(REPO_ROOT, args.out_path)
        report = {
            "schema_version": "1.0",
            "generated_by": "model_solver/verify_regression.py",
            "contract_version": "1.0",
            "checks": checks,
            "all_passed": all_passed,
        }
        _write_json(out_abs, report)
        print(f"[verify_regression] 已写出报告: {args.out_path}")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
