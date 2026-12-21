# -*- coding: utf-8 -*-
"""数据契约与解析解基线测试（杨喆负责：测试与质量度量）。

覆盖：契约/样例一致性、V-001~V-003 解析 oracle、边界值、异常输入、
单点失败不影响其余工况、CLI 退出码与 VTK 输出。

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
sys.path.insert(0, str(Path(__file__).resolve().parent))
import oracle as O  # noqa: E402 - 独立理论解 oracle（不依赖求解器）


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


def run_raw_text(raw_text):
    """把任意原始文本写入 req.json 后调用求解器（用于坏 JSON 等异常用例）。"""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        req_path = tmp / "req.json"
        out_path = tmp / "res.json"
        req_path.write_text(raw_text, encoding="utf-8")
        proc, res = run_solver(req_path, out_path)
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
        "cases": cases if cases is not None else [{"id": "LC1", "kind": "uniform", "q": 10000.0}],
        "solver": {"method": "analytic", "n_points": n_points},
    }


def assert_extrema(tc, got, expected, rel=1e-6):
    """用独立 oracle 的极值字典校验求解器 extrema。"""
    for key, val in expected.items():
        tc.assertTrue(math.isclose(got[key], val, rel_tol=rel, abs_tol=1e-9),
                      msg=f"extrema[{key!r}]={got[key]!r} 期望 {val!r}")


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
    """V-001 / V-002 / V-003 解析解基准（oracle 见 tests/oracle.py）。"""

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

    def test_v001_via_independent_oracle(self):
        """用独立 oracle 交叉校验简支均布（几何不同于基线）。"""
        L, q, b, h, E = 12.0, 8000.0, 0.25, 0.6, 2.0e11
        req = base_req(cases=[{"id": "LC1", "kind": "uniform", "q": q}])
        req["bridge"].update({"L": L, "b": b, "h": h, "E": E})
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 0)
        assert_extrema(self, res["results"][0]["extrema"],
                       O.simply_uniform_extrema(L, q, E, b, h))

    def test_v002_via_independent_oracle(self):
        """独立 oracle 校验简支跨中集中力。"""
        L, P, b, h, E = 15.0, 120000.0, 0.3, 0.9, 3.0e10
        req = base_req(cases=[{"id": "LC2", "kind": "point", "P": P, "x": L / 2}])
        req["bridge"].update({"L": L, "b": b, "h": h, "E": E})
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 0)
        assert_extrema(self, res["results"][0]["extrema"],
                       O.simply_point_extrema(L, P, L / 2, E, b, h))

    def test_v003_and_cantilever_uniform_via_oracle(self):
        """V-003 与悬臂均布两种工况都用独立 oracle 校验。"""
        L, b, h, E = 8.0, 0.2, 0.5, 2.1e11
        for case, expect in (
            ({"id": "CT1", "kind": "point", "P": 40000.0, "x": L},
             O.cantilever_point_extrema(L, 40000.0, L, E, b, h)),
            ({"id": "CT2", "kind": "uniform", "q": 5000.0},
             O.cantilever_uniform_extrema(L, 5000.0, E, b, h)),
        ):
            with self.subTest(case=case["id"]):
                req = base_req(type_="cantilever", cases=[case])
                req["bridge"].update({"L": L, "b": b, "h": h, "E": E})
                proc, res = run_req(req)
                self.assertEqual(proc.returncode, 0)
                assert_extrema(self, res["results"][0]["extrema"], expect)

    def test_offcenter_right_half_via_oracle(self):
        """集中力位于右半跨（a > L/2）时，oracle 与求解器一致。"""
        L, P, a, b, h, E = 20.0, 90000.0, 15.0, 0.3, 0.8, 3.0e10
        req = base_req(cases=[{"id": "LC4", "kind": "point", "P": P, "x": a}])
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 0)
        assert_extrema(self, res["results"][0]["extrema"],
                       O.simply_point_extrema(L, P, a, E, b, h))

    def test_sigma_equals_M_over_W_elementwise(self):
        """逐点校验 sigma = M / W，验证截面应力换算的一致性。"""
        proc, res = run_req(base_req())
        self.assertEqual(proc.returncode, 0)
        r = res["results"][0]
        W = self.W
        for m, s in zip(r["M"], r["sigma"]):
            self.assertClose(s, m / W)

    def test_n_points_boundaries(self):
        """n_points 合法上下界 5 与 10001 均应被接受，数组长度一致。"""
        for n in (5, 10001):
            with self.subTest(n_points=n):
                proc, res = run_req(base_req(n_points=n))
                self.assertEqual(proc.returncode, 0)
                r = res["results"][0]
                for key in ("x", "M", "V", "w", "sigma"):
                    self.assertEqual(len(r[key]), n, key)


class TestBoundaryValues(unittest.TestCase):
    """边界值测试：bridge 几何/材料、nu、荷载、工况位置与采样点。"""

    def test_bridge_dimensions_non_positive(self):
        """L / b / h / E ≤ 0 均为全局 E_INVALID_VALUE，退出码 2。"""
        for key in ("L", "b", "h", "E"):
            for bad in (0.0, -1.0):
                with self.subTest(key=key, value=bad):
                    req = base_req()
                    req["bridge"][key] = bad
                    proc, res = run_req(req)
                    self.assertEqual(proc.returncode, 2)
                    self.assertFalse(res["ok"])
                    self.assertEqual(res["results"], [])
                    self.assertEqual(res["error"]["code"], "E_INVALID_VALUE")

    def test_nu_out_of_range(self):
        """nu 必须满足 0 <= nu < 0.5。"""
        for bad in (-0.1, 0.5, 0.9):
            with self.subTest(nu=bad):
                req = base_req()
                req["bridge"]["nu"] = bad
                proc, res = run_req(req)
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(res["error"]["code"], "E_INVALID_VALUE")

    def test_uniform_load_q_non_positive(self):
        """均布荷载 q ≤ 0：工况级 E_INVALID_VALUE，退出码 2。"""
        for bad in (0.0, -100.0):
            with self.subTest(q=bad):
                req = base_req(cases=[{"id": "LC1", "kind": "uniform", "q": bad}])
                proc, res = run_req(req)
                self.assertEqual(proc.returncode, 2)
                self.assertFalse(res["ok"])
                self.assertFalse(res["results"][0]["ok"])
                self.assertEqual(res["results"][0]["error"]["code"], "E_INVALID_VALUE")

    def test_point_load_P_non_positive(self):
        """集中力 P ≤ 0：工况级 E_INVALID_VALUE，退出码 2。"""
        for bad in (0.0, -50.0):
            with self.subTest(P=bad):
                req = base_req(cases=[{"id": "LC2", "kind": "point", "P": bad, "x": 10.0}])
                proc, res = run_req(req)
                self.assertEqual(proc.returncode, 2)
                self.assertFalse(res["results"][0]["ok"])
                self.assertEqual(res["results"][0]["error"]["code"], "E_INVALID_VALUE")

    def test_point_x_negative(self):
        """集中力位置 x < 0：E_INVALID_LOAD_X，退出码 2。"""
        req = base_req(cases=[{"id": "LC2", "kind": "point", "P": 1000.0, "x": -0.01}])
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(res["results"][0]["error"]["code"], "E_INVALID_LOAD_X")

    def test_n_points_out_of_range(self):
        """n_points 越界（4 / 10002）：全局 E_INVALID_VALUE，退出码 2。"""
        for bad in (4, 10002, 5.5):
            with self.subTest(n_points=bad):
                req = base_req(n_points=bad)
                proc, res = run_req(req)
                self.assertEqual(proc.returncode, 2)
                self.assertFalse(res["ok"])
                self.assertEqual(res["error"]["code"], "E_INVALID_VALUE")

    def test_cases_empty(self):
        """cases 为空数组：全局 E_MISSING_FIELD，退出码 2。"""
        proc, res = run_req(base_req(cases=[]))
        self.assertEqual(proc.returncode, 2)
        self.assertFalse(res["ok"])
        self.assertEqual(res["results"], [])
        self.assertEqual(res["error"]["code"], "E_MISSING_FIELD")

    def test_duplicate_case_id(self):
        """工况 id 重复：第二个工况 E_INVALID_VALUE，退出码 2，第一个仍成功。"""
        req = base_req(cases=[
            {"id": "LC1", "kind": "uniform", "q": 10000.0},
            {"id": "LC1", "kind": "uniform", "q": 8000.0},
        ])
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 2)
        self.assertTrue(res["results"][0]["ok"])
        self.assertFalse(res["results"][1]["ok"])
        self.assertEqual(res["results"][1]["error"]["code"], "E_INVALID_VALUE")

    def test_invalid_case_id_format(self):
        """工况 id 非法（超长/含空格）应报 E_INVALID_VALUE。"""
        for bad in ("", "ABCD EFGH IJKLMNOP", "bad id"):
            with self.subTest(cid=bad):
                req = base_req(cases=[{"id": bad, "kind": "uniform", "q": 1000.0}])
                proc, res = run_req(req)
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(res["results"][0]["error"]["code"], "E_INVALID_VALUE")


class TestExceptions(unittest.TestCase):
    """异常输入测试：坏 JSON、缺字段、桥型未支持、部分工况失败仍继续。"""

    @unittest.expectedFailure
    def test_bad_json(self):
        """JSON 语法错误：按契约应 E_INVALID_JSON / 顶层 ok=false / 退出码 2。

        BUG-001（已记录，指派黄训涛）：当前桩实现在 json.load 抛 JSONDecodeError 时
        直接冒泡到顶层兜底，返回退出码 3 且不写 res.json，与 data_contract v1.0
        「E_INVALID_JSON → 退出码 2 + res.json」不符。修复后请移除 expectedFailure。
        """
        proc, res = run_raw_text('{"bridge": {"type": "simply_supported",,}}')
        self.assertEqual(proc.returncode, 2)
        self.assertFalse(res["ok"])
        self.assertEqual(res["results"], [])
        self.assertEqual(res["error"]["code"], "E_INVALID_JSON")

    def test_missing_bridge(self):
        """缺少 bridge：E_MISSING_FIELD，退出码 2。"""
        req = base_req()
        del req["bridge"]
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(res["error"]["code"], "E_MISSING_FIELD")
        self.assertEqual(res["results"], [])

    def test_missing_required_bridge_field(self):
        """bridge 缺少必填字段（L/b/h/E 逐一）：E_MISSING_FIELD。"""
        for key in ("L", "b", "h", "E"):
            with self.subTest(missing=key):
                req = base_req()
                del req["bridge"][key]
                proc, res = run_req(req)
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(res["error"]["code"], "E_MISSING_FIELD")

    def test_wrong_schema_version(self):
        """schema_version 非 1.0：E_INVALID_VALUE，退出码 2。"""
        req = base_req()
        req["schema_version"] = "9.9"
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 2)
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

    def test_partial_failure_multiple_cases_continue(self):
        """三个工况中两端成功、中间失败：仍全部处理且退出码 2。"""
        req = base_req(cases=[
            {"id": "A", "kind": "uniform", "q": 10000.0},
            {"id": "B", "kind": "point", "P": 1000.0, "x": 99.0},  # 越界
            {"id": "C", "kind": "uniform", "q": 7000.0},
        ])
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(len(res["results"]), 3)
        self.assertTrue(res["results"][0]["ok"])
        self.assertFalse(res["results"][1]["ok"])
        self.assertTrue(res["results"][2]["ok"])
        self.assertEqual(res["results"][1]["error"]["code"], "E_INVALID_LOAD_X")


class TestCli(unittest.TestCase):
    """命令行契约：退出码语义与 VTK 输出。"""

    def test_success_exit_code_zero(self):
        req = base_req()
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 0)
        self.assertTrue(res["ok"])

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
