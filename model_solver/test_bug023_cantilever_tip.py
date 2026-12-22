#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BUG-023（#86）回归单测：悬臂自由端集中力 V_min 取值与位置一致性。

口径（docs/data_contract.md v1.0 + model_solver/README.md DC-03/§10）：
- V(x) 在集中力作用点取左极限 ⇒ V-003（cantilever_tip，P 作用于 x=L）的 V 序列恒为 P；
- extrema 同时计入集中力/支反力两侧突变 ⇒ V_max=P、V_min=0（README DC-03 取值不变）；
- 自由端外侧的 V_min=0 不在采样序列中，extrema 额外给出可选精确位置字段
  V_max_x=0、V_min_x=L，使「V 序列 / extrema.V_min / 后处理极值位置标点」自洽
  （修复前 post_export 用采样点 argmin(V) 把 0 错标到 x=0.00 m）。
- 非触发工况（如 fixtures 简支均布/跨中集中力）不输出 V_max_x/V_min_x，fixtures 逐字段不变。

运行：
    python model_solver/test_bug023_cantilever_tip.py -v
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOLVE = ROOT / "model_solver" / "solve.py"
FIXTURES = ROOT / "fixtures"

BRIDGE = {
    "type": "cantilever",
    "L": 20.0,
    "b": 0.3,
    "h": 0.8,
    "E": 3.0e10,
    "nu": 0.2,
}
P_TIP = 50000.0
L = BRIDGE["L"]
CONTRACT_EXTREMA_KEYS = {
    "M_max", "M_max_x", "M_min", "M_min_x", "V_max", "V_min",
    "w_max", "w_max_x", "sigma_max",
}


def run_req(req: dict, tmp: Path, tag: str) -> tuple[subprocess.CompletedProcess, dict]:
    req_path = tmp / f"{tag}_req.json"
    out_path = tmp / f"{tag}_res.json"
    req_path.write_text(json.dumps(req, ensure_ascii=False), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(SOLVE), "--in", str(req_path), "--out", str(out_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    res = json.loads(out_path.read_text(encoding="utf-8"))
    return proc, res


def cantilever_tip_req(method: str, n_points: int = 11) -> dict:
    return {
        "schema_version": "1.0",
        "bridge": dict(BRIDGE),
        "cases": [{"id": "LC3", "name": "自由端集中力", "kind": "point", "P": P_TIP, "x": L}],
        "solver": {"method": method, "n_points": n_points},
    }


class TestCantileverTipVMin(unittest.TestCase):
    """BUG-023：cantilever_tip 的 V_min 取值（DC-03）与位置（V_min_x）自洽。"""

    def _check_case(self, method: str) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proc, res = run_req(cantilever_tip_req(method), Path(tmp), method)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(res["ok"])
        case = res["results"][0]
        ext = case["extrema"]
        x, V = case["x"], case["V"]

        # 1) 取值按 README DC-03：V_max=P、V_min=0（0 仅存在于自由端外侧突变另一侧）
        self.assertAlmostEqual(ext["V_max"], P_TIP, delta=1e-6 * P_TIP)
        self.assertAlmostEqual(ext["V_min"], 0.0, delta=1e-6)

        # 2) 精确位置字段：V_max 最靠左 x=0；V_min(0) 位于自由端 x=L
        self.assertIn("V_max_x", ext)
        self.assertIn("V_min_x", ext)
        self.assertAlmostEqual(ext["V_max_x"], 0.0, delta=1e-9)
        self.assertAlmostEqual(ext["V_min_x"], L, delta=1e-9)
        self.assertEqual(x[0], 0.0)
        self.assertEqual(x[-1], L)

        # 3) V 序列按左极限取值恒为 P（min(V)≈P），修复前 post_export 用 argmin(V) 会把 0 错标到 x=0.00 m
        self.assertLessEqual(abs(min(V) - P_TIP), 1e-4)
        self.assertLessEqual(abs(max(V) - P_TIP), 1e-4)
        self.assertNotAlmostEqual(ext["V_min"], min(V), delta=1.0)
        self.assertAlmostEqual(ext["V_min_x"], x[-1], delta=1e-9)

    def test_analytic_vmin_and_position(self):
        self._check_case("analytic")

    def test_beam_fem_vmin_and_position(self):
        self._check_case("beam_fem")

    def test_non_trigger_fixtures_output_unchanged(self):
        """非触发工况不输出 V_max_x/V_min_x，fixtures 对应输出与基线逐字段一致（忽略 elapsed_ms）。"""
        for stem, btype in (("simple_uniform", "simply_supported"),
                            ("simple_midpoint", "simply_supported")):
            with self.subTest(stem=stem), tempfile.TemporaryDirectory() as tmp:
                req = json.loads((FIXTURES / f"req_{stem}.json").read_text(encoding="utf-8"))
                self.assertEqual(req["bridge"]["type"], btype)
                proc, res = run_req(req, Path(tmp), stem)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                got = res["results"][0]
                self.assertEqual(set(got["extrema"]), CONTRACT_EXTREMA_KEYS)
                expected = json.loads((FIXTURES / f"res_{stem}.json").read_text(encoding="utf-8"))
                exp = expected["results"][0]
                for d in (got, exp):
                    d["meta"].pop("elapsed_ms", None)
                self.assertEqual(got, exp)


if __name__ == "__main__":
    unittest.main(verbosity=2)
