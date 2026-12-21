# -*- coding: utf-8 -*-
"""批量工况运行与耗时统计脚本（杨喆 / 测试与质量度量）。

只依赖标准库，不启动 FastCAE 界面：把一批工况逐个写入临时 req.json，
调用 model_solver/solve.py 子进程求解，记录墙钟耗时与退出码，汇总统计，
并可选把明细与统计写出为 JSON（供 V1.0→V2.0 指标对比取数）。

用法：
    python tests/batch_runner.py                           # 用内置示例批次，打印汇总
    python tests/batch_runner.py --cases cases.json        # 从 JSON 文件读工况批次
    python tests/batch_runner.py --out out/batch_stats.json # 同时写出统计报告
    python tests/batch_runner.py --repeat 3                # 每工况重复 3 次取平均

cases.json 格式（任一即可）：
    {"bridge": {...}, "cases": [...], "solver": {...}}    # 一份完整 req，展开每个工况
    [ {"bridge":..., "cases":[...], "solver":...}, ... ]   # 多份 req 直接批量
"""
from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOLVE = ROOT / "model_solver" / "solve.py"

# 内置示例批次：覆盖简支/悬臂、均布/集中力与多种网格密度。
DEFAULT_BRIDGE = {"type": "simply_supported", "L": 20.0, "b": 0.3, "h": 0.8, "E": 3.0e10, "nu": 0.2}
DEFAULT_CASES = [
    {"id": "U01", "kind": "uniform", "q": 10000.0},
    {"id": "P05", "kind": "point", "P": 60000.0, "x": 5.0},
    {"id": "P10", "kind": "point", "P": 100000.0, "x": 10.0},
    {"id": "P15", "kind": "point", "P": 90000.0, "x": 15.0},
]


def make_reqs(cases_file=None):
    """返回 (label, req) 列表；label 用于报告标识。"""
    if not cases_file:
        reqs = []
        for n in (11, 101, 501):
            req = {
                "schema_version": "1.0",
                "bridge": dict(DEFAULT_BRIDGE),
                "cases": DEFAULT_CASES,
                "solver": {"method": "analytic", "n_points": n},
            }
            reqs.append((f"builtin/n_points={n}", req))
        cantilever = {
            "schema_version": "1.0",
            "bridge": {"type": "cantilever", "L": 20.0, "b": 0.3, "h": 0.8, "E": 3.0e10, "nu": 0.2},
            "cases": [
                {"id": "CT-U", "kind": "uniform", "q": 8000.0},
                {"id": "CT-P", "kind": "point", "P": 50000.0, "x": 20.0},
            ],
            "solver": {"method": "analytic", "n_points": 101},
        }
        reqs.append(("builtin/cantilever", cantilever))
        return reqs

    data = json.loads(Path(cases_file).read_text(encoding="utf-8"))
    if isinstance(data, list):
        return [(f"file#{i}", item) for i, item in enumerate(data, 1)]
    if isinstance(data, dict) and "cases" in data:
        return [("file", data)]
    raise ValueError("cases 文件须为完整 req 对象或 req 数组")


def run_one(req, tmp: Path):
    """求解一份 req，返回 (wall_ms, returncode, ok, n_results, err_code)。"""
    req_path = tmp / "req.json"
    out_path = tmp / "res.json"
    req_path.write_text(json.dumps(req, ensure_ascii=False), encoding="utf-8")
    if out_path.exists():
        out_path.unlink()
    t0 = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, str(SOLVE), "--in", str(req_path), "--out", str(out_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    wall_ms = (time.perf_counter() - t0) * 1000.0
    res = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else None
    ok = bool(res and res.get("ok"))
    n_results = len(res.get("results", [])) if res else 0
    err_code = None
    if res and not ok:
        err_code = (res.get("error") or {}).get("code")
        if not err_code and res.get("results"):
            err_code = next(
                (r.get("error", {}).get("code") for r in res["results"] if not r.get("ok")),
                None,
            )
    return wall_ms, proc.returncode, ok, n_results, err_code


def main(argv=None):
    ap = argparse.ArgumentParser(description="梁桥求解批量工况运行与耗时统计")
    ap.add_argument("--cases", help="工况批次 JSON 文件（可选）")
    ap.add_argument("--out", help="统计报告写出路径（JSON，可选）")
    ap.add_argument("--repeat", type=int, default=1, help="每工况重复次数，取平均耗时")
    args = ap.parse_args(argv)

    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for label, req in make_reqs(args.cases):
            samples = [run_one(req, tmp) for _ in range(max(1, args.repeat))]
            wall_ms, rc, ok, n_results, err_code = samples[-1]
            avg_ms = statistics.mean(s[0] for s in samples)
            rows.append({
                "batch": label,
                "n_cases": len(req.get("cases", [])),
                "n_points": req.get("solver", {}).get("n_points", 101),
                "avg_ms": round(avg_ms, 3),
                "returncode": rc,
                "ok": ok,
                "n_results": n_results,
                "error_code": err_code,
            })

    ok_rows = [r for r in rows if r["ok"]]
    times = [r["avg_ms"] for r in rows]
    summary = {
        "total_batches": len(rows),
        "passed_batches": len(ok_rows),
        "failed_batches": len(rows) - len(ok_rows),
        "pass_rate": round(len(ok_rows) / len(rows), 4) if rows else 0.0,
        "total_cases": sum(r["n_cases"] for r in rows),
        "avg_ms": round(statistics.mean(times), 3) if times else 0.0,
        "min_ms": round(min(times), 3) if times else 0.0,
        "max_ms": round(max(times), 3) if times else 0.0,
        "repeat": max(1, args.repeat),
    }

    print("=== 批量工况耗时统计 ===")
    hdr = f"{'批次':<26}{'工况':>4}{'点数':>7}{'平均ms':>10}{'退出':>5}{'结果':>8}"
    print(hdr)
    print("-" * len(hdr))
    for r in rows:
        status = "OK" if r["ok"] else f"FAIL({r['error_code'] or r['returncode']})"
        print(f"{r['batch']:<26}{r['n_cases']:>4}{r['n_points']:>7}{r['avg_ms']:>10.3f}{r['returncode']:>5}{status:>8}")
    print("-" * len(hdr))
    print(f"批次 {summary['passed_batches']}/{summary['total_batches']} 通过 | "
          f"通过率 {summary['pass_rate'] * 100:.1f}% | "
          f"平均 {summary['avg_ms']:.3f} ms | 范围 {summary['min_ms']:.3f}~{summary['max_ms']:.3f} ms")

    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"summary": summary, "details": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"统计报告已写出: {out}")

    return 0 if summary["passed_batches"] == summary["total_batches"] else 2


if __name__ == "__main__":
    sys.exit(main())
