#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D3 外部进程调用验收（与 AppBeamBridge `-nogui` 同构）。

`plugin_core` 的 BeamSolverDriver 以外部进程方式调用求解器：

    python model_solver/solve.py --in <req.json> --out <res.json>

进程工作目录为仓库根目录（含 `model_solver/solve.py`），`--in` / `--out`
均按工作目录解析。本脚本不依赖 Qt / FastCAE，按同一条命令、同一工作目录
逐项核对求解器侧契约：

1. fixtures 简支均布 / 跨中集中力（`analytic` 缺省）与 `fixtures/res_*.json` 逐字段一致；
2. 悬臂梁端部集中力 V-003 与理论解（`M_min=-PL`、`w_free=PL^3/(3EI)`）一致；
3. `solver.method=beam_fem` 下 uniform / midpoint / V-003 与解析参考解的相对误差在容差内；
4. 异常路径的退出码与错误码：坏 JSON、`continuous` 桥型、部分工况失败、
   请求文件缺失、输出目录不存在；
5. 含空格与中文的输入/输出路径。

说明：工作目录无效、`python` 不在 PATH 属于 AppBeamBridge 驱动层的前置检查，
不经过 `solve.py`，需在带 `AppBeamBridge.exe` 的环境复验，本脚本不模拟。

用法:
    python model_solver/verify_driver_call.py [--out out/d3_driver_check.json]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOLVE_REL = os.path.join("model_solver", "solve.py")

BRIDGE = {
    "type": "simply_supported",
    "L": 20.0,
    "b": 0.3,
    "h": 0.8,
    "E": 3.0e10,
    "nu": 0.2,
}
TOL_EXTREMA = 1.0e-6
TOL_REL_ERR = 1.0e-6


def _python_exe() -> tuple[str, bool]:
    """与驱动一致优先使用 PATH 中的 python；没有时退回当前解释器并标记。"""
    found = shutil.which("python")
    if found:
        return found, True
    return sys.executable, False


def _strip_elapsed(payload: dict) -> dict:
    data = json.loads(json.dumps(payload))
    for item in data.get("results", []):
        if isinstance(item.get("meta"), dict):
            item["meta"].pop("elapsed_ms", None)
    return data


def _run_solve(python_exe: str, in_arg: str, out_arg: str) -> subprocess.CompletedProcess:
    """按 BeamSolverDriver 的命令形式调用：cwd=仓库根目录，相对路径。"""
    return subprocess.run(
        [python_exe, "model_solver/solve.py", "--in", in_arg, "--out", out_arg],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def _read_json(path: str):
    with open(path, "r", encoding="utf-8") as fp:
        return json.load(fp)


def _write_json(path: str, payload: dict) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as fp:
        json.dump(payload, fp, ensure_ascii=False, indent=2)
        fp.write("\n")


def _rel(path: str) -> str:
    return os.path.relpath(path, REPO_ROOT).replace("\\", "/")


def _rel_diff(a: float, b: float) -> float:
    denom = max(1.0, abs(b))
    return abs(a - b) / denom


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="D3 外部进程调用验收（AppBeamBridge -nogui 同构）")
    ap.add_argument("--out", dest="out_path", default=None, help="可选：写出 JSON 验收报告")
    args = ap.parse_args(argv)

    python_exe, python_on_path = _python_exe()
    checks = []

    def add(cid: str, name: str, passed: bool, detail: dict):
        checks.append({"id": cid, "name": name, "passed": bool(passed), "detail": detail})

    out_dir = os.path.join(REPO_ROOT, "out")
    os.makedirs(out_dir, exist_ok=True)
    tmp_root = tempfile.mkdtemp(prefix="d3_driver_", dir=out_dir)
    try:
        tmp_rel = _rel(tmp_root)

        # 1) fixtures（analytic 缺省）与基线逐字段一致
        fixtures = [
            ("DC-01", "fixtures/req_simple_uniform.json", "fixtures/res_simple_uniform.json", "简支梁全跨均布"),
            ("DC-02", "fixtures/req_simple_midpoint.json", "fixtures/res_simple_midpoint.json", "简支梁跨中集中力"),
        ]
        for cid, req_rel, res_rel, label in fixtures:
            out_rel = f"{tmp_rel}/{cid}.json"
            proc = _run_solve(python_exe, req_rel, out_rel)
            out_abs = os.path.join(REPO_ROOT, out_rel)
            match = False
            if os.path.exists(out_abs):
                match = _strip_elapsed(_read_json(out_abs)) == _strip_elapsed(_read_json(os.path.join(REPO_ROOT, res_rel)))
            add(cid, f"fixtures {label}：退出码 0 且与 {res_rel} 一致", proc.returncode == 0 and match,
                {"exit_code": proc.returncode, "fixture_match": match, "in": req_rel})

        # 2) 悬臂梁端部集中力 V-003（analytic）
        L, b, h, E = BRIDGE["L"], BRIDGE["b"], BRIDGE["h"], BRIDGE["E"]
        P = 50000.0
        I = b * h ** 3 / 12.0
        W = b * h ** 2 / 6.0
        EI = E * I
        v3_req = {
            "schema_version": "1.0",
            "bridge": dict(BRIDGE, type="cantilever"),
            "cases": [{"id": "V-003", "kind": "point", "P": P, "x": L}],
            "solver": {"method": "analytic", "n_points": 101},
        }
        v3_in_rel = f"{tmp_rel}/v003_analytic_req.json"
        v3_out_rel = f"{tmp_rel}/v003_analytic_res.json"
        _write_json(os.path.join(REPO_ROOT, v3_in_rel), v3_req)
        proc = _run_solve(python_exe, v3_in_rel, v3_out_rel)
        theory = {
            "M_min": -P * L,
            "w_max": P * L ** 3 / (3.0 * EI),
            "sigma_max": P * L / W,
            "V_max": P,
            "V_min": 0.0,
        }
        v3_detail = {"exit_code": proc.returncode, "theory": theory}
        v3_ok = proc.returncode == 0
        if v3_ok:
            res = _read_json(os.path.join(REPO_ROOT, v3_out_rel))["results"][0]
            ext = res.get("extrema", {})
            rel = {k: _rel_diff(ext.get(k, float("nan")), v) for k, v in theory.items()}
            v3_detail["fem_or_analytic"] = {k: ext.get(k) for k in theory}
            v3_detail["rel_diff"] = rel
            v3_ok = bool(res.get("ok")) and all(v <= TOL_EXTREMA for v in rel.values())
        add("DC-03", "悬臂梁端部集中力 V-003（analytic）：退出码 0 且极值符合理论解", v3_ok, v3_detail)

        # 3) solver.method=beam_fem：同一批算例
        fem_cases = [
            ("DC-04", "beam_fem 简支梁全跨均布", "fixtures/req_simple_uniform.json", "uniform"),
            ("DC-05", "beam_fem 简支梁跨中集中力", "fixtures/req_simple_midpoint.json", "midpoint"),
        ]
        for cid, label, req_rel, tag in fem_cases:
            req = _read_json(os.path.join(REPO_ROOT, req_rel))
            req["solver"] = {"method": "beam_fem", "n_points": 101}
            in_rel = f"{tmp_rel}/{tag}_fem_req.json"
            out_rel = f"{tmp_rel}/{tag}_fem_res.json"
            _write_json(os.path.join(REPO_ROOT, in_rel), req)
            proc = _run_solve(python_exe, in_rel, out_rel)
            ok = proc.returncode == 0
            detail = {"exit_code": proc.returncode, "in": in_rel}
            if ok and os.path.exists(os.path.join(REPO_ROOT, out_rel)):
                res = _read_json(os.path.join(REPO_ROOT, out_rel))["results"][0]
                meta = res.get("meta", {})
                err = meta.get("error", {})
                detail.update({
                    "solver": meta.get("solver"),
                    "n_elements": meta.get("fem", {}).get("n_elements"),
                    "rel_err_w": err.get("rel_err_w"),
                    "rel_err_M_max": err.get("rel_err_M_max"),
                    "rel_err_sigma_max": err.get("rel_err_sigma_max"),
                })
                ok = (
                    bool(res.get("ok"))
                    and meta.get("solver") == "beam-fem-eb2-v1"
                    and err.get("rel_err_w", 1.0) <= TOL_REL_ERR
                    and err.get("rel_err_M_max", 1.0) <= TOL_REL_ERR
                    and err.get("rel_err_sigma_max", 1.0) <= TOL_REL_ERR
                )
            else:
                ok = False
            add(cid, f"{label}：退出码 0，meta.solver=beam-fem-eb2-v1，相对误差 ≤ {TOL_REL_ERR:g}", ok, detail)

        # DC-06 beam_fem 悬臂端部集中力
        v3_req["solver"] = {"method": "beam_fem", "n_points": 101}
        in_rel = f"{tmp_rel}/v003_fem_req.json"
        out_rel = f"{tmp_rel}/v003_fem_res.json"
        _write_json(os.path.join(REPO_ROOT, in_rel), v3_req)
        proc = _run_solve(python_exe, in_rel, out_rel)
        ok = proc.returncode == 0
        detail = {"exit_code": proc.returncode}
        if ok and os.path.exists(os.path.join(REPO_ROOT, out_rel)):
            res = _read_json(os.path.join(REPO_ROOT, out_rel))["results"][0]
            err = res.get("meta", {}).get("error", {})
            ext = res.get("extrema", {})
            rel_m = _rel_diff(ext.get("M_min", float("nan")), theory["M_min"])
            rel_w = _rel_diff(ext.get("w_max", float("nan")), theory["w_max"])
            detail.update({"rel_err_w": err.get("rel_err_w"), "rel_err_sigma_max": err.get("rel_err_sigma_max"),
                           "rel_M_min": rel_m, "rel_w_max": rel_w})
            ok = (
                bool(res.get("ok"))
                and err.get("rel_err_w", 1.0) <= TOL_REL_ERR
                and err.get("rel_err_sigma_max", 1.0) <= TOL_REL_ERR
                and rel_m <= TOL_EXTREMA and rel_w <= TOL_EXTREMA
            )
        else:
            ok = False
        add("DC-06", "beam_fem 悬臂梁端部集中力 V-003：退出码 0 且误差在容差内", ok, detail)

        # 4) 含空格与中文的路径（Request/输出）
        weird_dir = os.path.join(tmp_root, "D3 中文 路径")
        os.makedirs(weird_dir, exist_ok=True)
        weird_in_rel = _rel(os.path.join(weird_dir, "请求 文件.json"))
        weird_out_rel = _rel(os.path.join(weird_dir, "结果 输出.json"))
        _write_json(os.path.join(REPO_ROOT, weird_in_rel), v3_req)
        proc = _run_solve(python_exe, weird_in_rel, weird_out_rel)
        ok = proc.returncode == 0 and os.path.exists(os.path.join(REPO_ROOT, weird_out_rel))
        add("DC-07", "输出目录与文件名含空格/中文：退出码 0 且生成 res.json", ok,
            {"exit_code": proc.returncode, "stderr": proc.stderr.strip()[:200]})

        # 5) 异常路径
        # DC-08 坏 JSON
        bad_in = f"{tmp_rel}/bad_req.json"
        bad_out = f"{tmp_rel}/bad_res.json"
        with open(os.path.join(REPO_ROOT, bad_in), "w", encoding="utf-8", newline="\n") as fp:
            fp.write("{bad json")
        proc = _run_solve(python_exe, bad_in, bad_out)
        top = _read_json(os.path.join(REPO_ROOT, bad_out)) if os.path.exists(os.path.join(REPO_ROOT, bad_out)) else {}
        ok = (proc.returncode == 2 and top.get("ok") is False and top.get("results") == []
              and top.get("error", {}).get("code") == "E_INVALID_JSON")
        add("DC-08", "坏 JSON：退出码 2，顶层 ok=false、error.code=E_INVALID_JSON、results=[]", ok,
            {"exit_code": proc.returncode, "error_code": top.get("error", {}).get("code")})

        # DC-09 continuous 桥型
        cont = {
            "schema_version": "1.0",
            "bridge": dict(BRIDGE, type="continuous"),
            "cases": [{"id": "LC1", "kind": "uniform", "q": 10000.0}],
            "solver": {"method": "analytic", "n_points": 11},
        }
        cont_in, cont_out = f"{tmp_rel}/continuous_req.json", f"{tmp_rel}/continuous_res.json"
        _write_json(os.path.join(REPO_ROOT, cont_in), cont)
        proc = _run_solve(python_exe, cont_in, cont_out)
        top = _read_json(os.path.join(REPO_ROOT, cont_out)) if os.path.exists(os.path.join(REPO_ROOT, cont_out)) else {}
        ok = proc.returncode == 2 and top.get("ok") is False and top.get("error", {}).get("code") == "E_UNSUPPORTED_TYPE"
        add("DC-09", "continuous 桥型：退出码 2，error.code=E_UNSUPPORTED_TYPE", ok,
            {"exit_code": proc.returncode, "error_code": top.get("error", {}).get("code")})

        # DC-10 部分工况失败，保留成功工况
        part = {
            "schema_version": "1.0",
            "bridge": BRIDGE,
            "cases": [
                {"id": "LC1", "kind": "uniform", "q": 10000.0},
                {"id": "LC2", "kind": "point", "P": 1000.0, "x": 25.0},
            ],
            "solver": {"method": "beam_fem", "n_points": 11},
        }
        part_in, part_out = f"{tmp_rel}/partial_req.json", f"{tmp_rel}/partial_res.json"
        _write_json(os.path.join(REPO_ROOT, part_in), part)
        proc = _run_solve(python_exe, part_in, part_out)
        top = _read_json(os.path.join(REPO_ROOT, part_out)) if os.path.exists(os.path.join(REPO_ROOT, part_out)) else {}
        rs = top.get("results", [])
        ok = (proc.returncode == 2 and top.get("ok") is False and len(rs) == 2
              and rs[0].get("ok") is True and rs[1].get("ok") is False
              and rs[1].get("error", {}).get("code") == "E_INVALID_LOAD_X")
        add("DC-10", "部分工况失败：退出码 2，成功工况保留，失败工况 E_INVALID_LOAD_X", ok,
            {"exit_code": proc.returncode, "results": [(r.get("case_id"), r.get("ok"), r.get("error", {}).get("code")) for r in rs]})

        # DC-11 请求文件缺失
        miss_out = f"{tmp_rel}/missing_res.json"
        proc = _run_solve(python_exe, "fixtures/does_not_exist.json", miss_out)
        top = _read_json(os.path.join(REPO_ROOT, miss_out)) if os.path.exists(os.path.join(REPO_ROOT, miss_out)) else {}
        ok = (proc.returncode == 2 and top.get("ok") is False
              and top.get("error", {}).get("code") == "E_INVALID_JSON")
        add("DC-11", "请求文件缺失（直接调 solve.py）：退出码 2，顶层 E_INVALID_JSON", ok,
            {"exit_code": proc.returncode, "error": top.get("error", {}).get("message")})

        # DC-12 输出目录不存在
        deep_out = f"{tmp_rel}/no_such_dir/res.json"
        proc = _run_solve(python_exe, "fixtures/req_simple_uniform.json", deep_out)
        ok = proc.returncode == 3 and "[solve.py] 运行异常" in proc.stderr and not os.path.exists(os.path.join(REPO_ROOT, deep_out))
        add("DC-12", "输出目录不存在：退出码 3，stderr 给出中文异常说明，不产生半成品 res.json", ok,
            {"exit_code": proc.returncode, "stderr": proc.stderr.strip()[:200]})
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)

    all_passed = all(c["passed"] for c in checks)
    report = {
        "schema_version": "1.0",
        "generated_by": "model_solver/verify_driver_call.py",
        "mode": "external-process-invocation (AppBeamBridge -nogui equivalent)",
        "workdir": "repo root (<repo>/model_solver/solve.py)",
        "command": "python model_solver/solve.py --in <req.json> --out <res.json>",
        "python_executable": python_exe,
        "python_on_path": python_on_path,
        "contract_version": "1.0",
        "solver_methods": ["analytic (缺省)", "beam_fem"],
        "checks": checks,
        "all_passed": all_passed,
        "not_covered_here": [
            "工作目录无效（AppBeamBridge 在启动前检查 model_solver/solve.py，退出码 3）",
            "python 不在 PATH（BeamSolverDriver 启动失败，退出码 3）",
            "AppBeamBridge 主窗口/结果展示（王鹏博主窗口集成）",
        ],
    }

    for c in checks:
        print(f"[{'PASS' if c['passed'] else 'FAIL'}] {c['id']} {c['name']}")
    print(f"\n共 {len(checks)} 项，通过 {sum(1 for c in checks if c['passed'])} 项；"
          f"python={python_exe}（PATH 中：{'是' if python_on_path else '否'}）")

    if args.out_path:
        out_abs = args.out_path if os.path.isabs(args.out_path) else os.path.join(REPO_ROOT, args.out_path)
        os.makedirs(os.path.dirname(out_abs) or ".", exist_ok=True)
        _write_json(out_abs, report)
        print(f"[verify_driver_call] 已写出报告: {args.out_path}")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
