#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V-001~V-003 理论解对比与单元加密收敛性验证（黄训涛，model_solver/）。

对三个理论验证算例调用 `model_solver/solve.py`（solver.method = beam_fem），
读取 res.json 中 meta.error（当前网格相对解析解的误差）与 meta.convergence
（网格加密收敛数据，n_elements = 2/4/8/16/32/64），打印 Markdown 表格并可选写出 JSON 报告。

用法:
    python model_solver/verify_convergence.py
    python model_solver/verify_convergence.py --out model_solver/verification_report.json
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

SOLVE = Path(__file__).resolve().parent / "solve.py"

BEAM = {"L": 20.0, "b": 0.3, "h": 0.8, "E": 3.0e10, "nu": 0.2}
I = BEAM["b"] * BEAM["h"] ** 3 / 12.0
W = BEAM["b"] * BEAM["h"] ** 2 / 6.0
EI = BEAM["E"] * I
L = BEAM["L"]

# 理论验证算例：与课程任务书 / docs/data_contract.md 的 V-001~V-003 一致
VERIFICATION_CASES = (
    {
        "case_id": "V-001",
        "title": "简支梁全跨均布 q=10 kN/m",
        "bridge_type": "simply_supported",
        "case": {"id": "V-001", "name": "全跨均布", "kind": "uniform", "q": 10000.0},
        "theory": {
            "M_max": 10000.0 * L ** 2 / 8.0,
            "w_max": 5.0 * 10000.0 * L ** 4 / (384.0 * EI),
            "V_max": 10000.0 * L / 2.0,
            "V_min": -10000.0 * L / 2.0,
            "sigma_max": (10000.0 * L ** 2 / 8.0) / W,
        },
        "formula": "M_max=qL²/8, w_max=5qL⁴/(384EI), V=±qL/2, σ_max=M_max/W",
    },
    {
        "case_id": "V-002",
        "title": "简支梁跨中集中力 P=100 kN (x=10 m)",
        "bridge_type": "simply_supported",
        "case": {"id": "V-002", "name": "跨中集中力", "kind": "point", "P": 100000.0, "x": 10.0},
        "theory": {
            "M_max": 100000.0 * L / 4.0,
            "w_max": 100000.0 * L ** 3 / (48.0 * EI),
            "V_max": 100000.0 / 2.0,
            "V_min": -100000.0 / 2.0,
            "sigma_max": (100000.0 * L / 4.0) / W,
        },
        "formula": "M_max=PL/4, w_max=PL³/(48EI), V=±P/2, σ_max=M_max/W",
    },
    {
        "case_id": "V-003",
        "title": "悬臂梁自由端集中力 P=50 kN (x=20 m)",
        "bridge_type": "cantilever",
        "case": {"id": "V-003", "name": "自由端集中力", "kind": "point", "P": 50000.0, "x": 20.0},
        "theory": {
            "M_max": 0.0,
            "M_min": -50000.0 * L,
            "w_max": 50000.0 * L ** 3 / (3.0 * EI),
            "V_max": 50000.0,
            "V_min": 0.0,
            "sigma_max": 50000.0 * L / W,
        },
        "formula": "M_fixed=-PL, w_free=PL³/(3EI), V=P, σ_max=PL/W",
    },
)


def run_case(spec: dict, n_points: int = 101) -> dict:
    req = {
        "schema_version": "1.0",
        "project": "SPQ-2026-G08 梁桥受力分析",
        "bridge": dict(BEAM, type=spec["bridge_type"]),
        "cases": [spec["case"]],
        "solver": {"method": "beam_fem", "n_points": n_points},
        "meta": {"note": "verify_convergence.py 自动生成"},
    }
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        req_path = tmp / "req.json"
        out_path = tmp / "res.json"
        req_path.write_text(json.dumps(req, ensure_ascii=False), encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(SOLVE), "--in", str(req_path), "--out", str(out_path)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if proc.returncode != 0:
            raise RuntimeError(f"{spec['case_id']} 求解失败（exit={proc.returncode}）: {proc.stderr}")
        res = json.loads(out_path.read_text(encoding="utf-8"))
    result = res["results"][0]
    if not result.get("ok"):
        raise RuntimeError(f"{spec['case_id']} 工况失败: {result.get('error')}")

    convergence = result["meta"]["convergence"]
    orders = []
    for prev, curr in zip(convergence, convergence[1:]):
        e1, e2 = prev["rel_err_w"], curr["rel_err_w"]
        h1, h2 = prev["h_max"], curr["h_max"]
        if e1 > 1e-10 and e2 > 1e-10 and h1 > h2 > 0.0:
            orders.append(math.log(e1 / e2) / math.log(h1 / h2))
        else:
            orders.append(None)

    return {
        "case_id": spec["case_id"],
        "title": spec["title"],
        "formula": spec["formula"],
        "theory": spec["theory"],
        "fem_extrema": result["extrema"],
        "error": result["meta"]["error"],
        "convergence": convergence,
        "observed_order_w": orders,
    }


def fmt(value: float) -> str:
    return f"{value:.3e}"


def print_report(cases: list[dict]) -> None:
    print("## V-001~V-003 理论解对比（beam_fem，默认 32 单元）\n")
    print("| 算例 | 指标 | 理论解 | FEM | 相对误差（按量） |")
    print("|---|---|---:|---:|---:|")
    for c in cases:
        ext = c["fem_extrema"]
        th = c["theory"]
        for key in ("M_max", "M_min", "w_max", "V_max", "V_min", "sigma_max"):
            if key not in th:
                continue
            ref = th[key]
            got = ext[key]
            if ref == 0.0:
                print(f"| {c['case_id']} | {key} | 0 | {got:.6g} | —（绝对误差 {abs(got - ref):.3e}） |")
            else:
                rel = abs(got - ref) / abs(ref)
                print(f"| {c['case_id']} | {key} | {ref:.6g} | {got:.6g} | {rel:.3e} |")
    print("\n注：相对误差 = |FEM−理论| / |理论|（按量分别归一，与 `meta.error` 极值口径一致）；")
    print("    理论值为 0 的项（V-003 的 `M_max`、`V_min`）以绝对误差列示。")
    print("\n## 单元加密收敛数据（探针网格 401 点，相对解析参考解）\n")
    print("| 算例 | 单元数 | h_max | rel_err_w | 相对误差阶 p(w) | rel_err_w_max | rel_err_M_max | rel_err_V_extrema | rel_err_sigma_max |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for c in cases:
        order_map = {i + 1: p for i, p in enumerate(c["observed_order_w"])}
        for i, row in enumerate(c["convergence"]):
            p = order_map.get(i)
            p_txt = "—" if p is None else f"{p:.2f}"
            print(f"| {c['case_id']} | {row['n_elements']} | {row['h_max']:.4g} | "
                  f"{fmt(row['rel_err_w'])} | {p_txt} | {fmt(row['rel_err_w_max'])} | "
                  f"{fmt(row['rel_err_M_max'])} | {fmt(row['rel_err_V_extrema'])} | "
                  f"{fmt(row['rel_err_sigma_max'])} |")
    print("\n注：V-001 的解析挠度为四次曲线，单元内三次 Hermite 插值误差 O(h⁴)，实测误差阶 p≈4.00；")
    print("    M/V/sigma 与极值在节点上精确（误差为浮点舍入）。V-002、V-003 的解析解为分段三次多项式，")
    print("    集中力作用点已布置节点，有限元解节点精确，表中 1e-16~1e-10 量级为浮点舍入误差（不计算误差阶）。")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="V-001~V-003 理论解对比与单元加密收敛性验证")
    parser.add_argument("--out", default=None, help="可选：把验证结果写入 JSON 报告")
    parser.add_argument("--n-points", type=int, default=101, help="主结果采样点数（默认 101）")
    args = parser.parse_args(argv)

    cases = [run_case(spec, args.n_points) for spec in VERIFICATION_CASES]
    print_report(cases)

    if args.out:
        payload = {
            "generated_by": "model_solver/verify_convergence.py",
            "contract_version": "1.0",
            "solver": "beam-fem-eb2-v1",
            "beam": BEAM,
            "probe_points": 401,
            "cases": cases,
        }
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\n[verify_convergence] 已写出报告: {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
