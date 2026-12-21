# -*- coding: utf-8 -*-
"""数据契约与解析解基线测试（D1 骨架，杨喆负责扩充为完整用例集）。

运行: python -m unittest discover -s tests -v
"""
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOLVE = ROOT / "model_solver" / "solve.py"
FIXTURES = ROOT / "fixtures"


def run_solver(req_path, out_path, vtk_path=None):
    cmd = [sys.executable, str(SOLVE), "--in", str(req_path), "--out", str(out_path)]
    if vtk_path:
        cmd += ["--vtk", str(vtk_path)]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return proc, json.loads(Path(out_path).read_text(encoding="utf-8")) if Path(out_path).exists() else None


def run_req(req, vtk=False):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        req_path = tmp / "req.json"
        out_path = tmp / "res.json"
        req_path.write_text(json.dumps(req, ensure_ascii=False), encoding="utf-8")
        proc, res = run_solver(req_path, out_path, tmp / "res.vtk" if vtk else None)
        return proc, res


def strip_elapsed(case):
    """忽略随运行波动的 meta.elapsed_ms，再比较其余结果字段。"""
    case = json.loads(json.dumps(case))
    meta = case.get("meta")
    if isinstance(meta, dict):
        meta.pop("elapsed_ms", None)
    return case


def base_req(type_="simply_supported", cases=None, n_points=11):
    return {
        "schema_version": "1.0",
        "bridge": {"type": type_, "L": 20.0, "b": 0.3, "h": 0.8, "E": 3.0e10, "nu": 0.2},
        "cases": cases or [{"id": "LC1", "kind": "uniform", "q": 10000.0}],
        "solver": {"method": "analytic", "n_points": n_points},
    }


class TestFixtures(unittest.TestCase):
    def test_fixture_pair_matches_solver(self):
        for stem in ("simple_uniform", "simple_midpoint"):
            with self.subTest(stem=stem):
                req = FIXTURES / f"req_{stem}.json"
                expected = json.loads((FIXTURES / f"res_{stem}.json").read_text(encoding="utf-8"))
                with tempfile.TemporaryDirectory() as tmp:
                    out = Path(tmp) / "res.json"
                    proc, got = run_solver(req, out)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertTrue(got["ok"], got)
                self.assertEqual([strip_elapsed(c) for c in got["results"]],
                                 [strip_elapsed(c) for c in expected["results"]])

    def test_result_arrays_shape(self):
        res = json.loads((FIXTURES / "res_simple_uniform.json").read_text(encoding="utf-8"))
        r = res["results"][0]
        for key in ("x", "M", "V", "w", "sigma"):
            self.assertEqual(len(r[key]), 11, key)
        self.assertEqual(r["x"][0], 0.0)
        self.assertEqual(r["x"][-1], 20.0)
        self.assertEqual(set(r["extrema"]), {
            "M_max", "M_max_x", "M_min", "M_min_x", "V_max", "V_min",
            "w_max", "w_max_x", "sigma_max",
        })


class TestTheory(unittest.TestCase):
    """V-001 / V-002 / V-003 解析解基准（杨喆的 oracle 起点）。"""

    L, b, h, E = 20.0, 0.3, 0.8, 3.0e10
    I = b * h ** 3 / 12.0
    W = b * h ** 2 / 6.0
    EI = E * I

    def assertClose(self, a, b, rel=1e-6):
        self.assertTrue(math.isclose(a, b, rel_tol=rel, abs_tol=1e-9), f"{a} != {b}")

    def test_v001_simple_uniform(self):
        q = 10000.0
        proc, res = run_req(base_req())
        self.assertEqual(proc.returncode, 0)
        ext = res["results"][0]["extrema"]
        self.assertClose(ext["M_max"], q * self.L ** 2 / 8)
        self.assertClose(ext["w_max"], 5 * q * self.L ** 4 / (384 * self.EI))
        self.assertClose(ext["sigma_max"], q * self.L ** 2 / 8 / self.W)
        self.assertClose(ext["V_max"], q * self.L / 2)
        self.assertClose(ext["V_min"], -q * self.L / 2)

    def test_v002_simple_midpoint(self):
        P = 100000.0
        req = base_req(cases=[{"id": "LC2", "kind": "point", "P": P, "x": 10.0}])
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 0)
        ext = res["results"][0]["extrema"]
        self.assertClose(ext["M_max"], P * self.L / 4)
        self.assertClose(ext["w_max"], P * self.L ** 3 / (48 * self.EI))
        self.assertClose(ext["M_max_x"], 10.0)
        self.assertClose(ext["w_max_x"], 10.0)

    def test_v003_cantilever_tip(self):
        P = 50000.0
        req = base_req(type_="cantilever", cases=[{"id": "LC3", "kind": "point", "P": P, "x": 20.0}])
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 0)
        ext = res["results"][0]["extrema"]
        self.assertClose(ext["M_min"], -P * self.L)
        self.assertClose(ext["w_max"], P * self.L ** 3 / (3 * self.EI))
        self.assertClose(ext["sigma_max"], abs(P * self.L) / self.W)

    def test_offcenter_point_load(self):
        """非跨中集中力：a=4 m，核对特征弯矩与反力。"""
        P, a = 60000.0, 4.0
        L = self.L
        req = base_req(cases=[{"id": "LC4", "kind": "point", "P": P, "x": a}])
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 0)
        r = res["results"][0]
        ext = r["extrema"]
        self.assertClose(ext["M_max"], P * a * (L - a) / L)
        self.assertClose(ext["M_max_x"], a)
        self.assertClose(ext["V_max"], P * (L - a) / L)
        self.assertClose(ext["V_min"], -P * a / L)
        # 跨中采样点（x=10 > a=4，取右段公式）挠度校核
        xm = 10.0
        w_expected = P * a * (L - xm) * (2 * L * xm - xm ** 2 - a ** 2) / (6 * L * self.EI)
        idx = r["x"].index(xm)
        self.assertClose(r["w"][idx], w_expected)


class TestValidation(unittest.TestCase):
    def test_point_load_out_of_range(self):
        req = base_req(cases=[{"id": "LC9", "kind": "point", "P": 1000.0, "x": 25.0}])
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 2)
        self.assertFalse(res["ok"])
        r = res["results"][0]
        self.assertFalse(r["ok"])
        self.assertEqual(r["error"]["code"], "E_INVALID_LOAD_X")

    def test_negative_L_global_error(self):
        req = base_req()
        req["bridge"]["L"] = -1.0
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 2)
        self.assertFalse(res["ok"])
        self.assertEqual(res["results"], [])
        self.assertEqual(res["error"]["code"], "E_INVALID_VALUE")

    def test_continuous_not_supported_yet(self):
        req = base_req(type_="continuous")
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(res["error"]["code"], "E_UNSUPPORTED_TYPE")

    def test_partial_failure_keeps_good_case(self):
        req = base_req(cases=[
            {"id": "LC1", "kind": "uniform", "q": 10000.0},
            {"id": "LC2", "kind": "point", "P": 100000.0, "x": 30.0},
        ])
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 2)
        self.assertFalse(res["ok"])
        self.assertTrue(res["results"][0]["ok"])
        self.assertFalse(res["results"][1]["ok"])

    def test_vtk_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            req = base_req()
            req_path = tmp / "req.json"
            req_path.write_text(json.dumps(req), encoding="utf-8")
            vtk_path = tmp / "res.vtk"
            proc, _ = run_solver(req_path, tmp / "res.json", vtk_path)
            self.assertEqual(proc.returncode, 0)
            txt = vtk_path.read_text(encoding="ascii")
            self.assertIn("DATASET UNSTRUCTURED_GRID", txt)
            self.assertIn("SCALARS w float 1", txt)


if __name__ == "__main__":
    unittest.main()
