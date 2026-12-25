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
        """fixtures 成对样例与 solve.py 实跑结果一致（忽略 meta.elapsed_ms）。"""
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
        """样例结果数组长度/端点/极值字段集合符合契约。"""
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
        """V-001 简支梁全跨均布：M=qL²/8、w=5qL⁴/(384EI)、V=±qL/2、σ=M/W。"""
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
        """V-002 简支梁跨中集中力：M=PL/4、w=PL³/(48EI)，极值位置在跨中。"""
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
        """V-003 悬臂梁自由端集中力：M_fixed=-PL、w_free=PL³/(3EI)、σ=abs(M)/W。"""
        P = 50000.0
        req = base_req(type_="cantilever", cases=[{"id": "LC3", "kind": "point", "P": P, "x": 20.0}])
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 0)
        ext = res["results"][0]["extrema"]
        self.assertClose(ext["M_min"], -P * self.L)
        self.assertClose(ext["w_max"], P * self.L ** 3 / (3 * self.EI))
        self.assertClose(ext["sigma_max"], abs(P * self.L) / self.W)

    def test_v003_v_extrema_position_consistent(self):
        """V-003 悬臂自由端集中力（BUG-023 回归）：V 序列恒 +P 而 extrema.V_min=0，
        位置字段 V_max_x/V_min_x 必须与序列/突变口径自洽（V_min 在自由端 x=L 突变另一侧），
        不得把 V_min=0 标到采样点 x[argmin(V)]=0；其余工况不输出可选位置字段。"""
        P = 50000.0
        case = [{"id": "LC3", "kind": "point", "P": P, "x": self.L}]
        proc, res = run_req(base_req(type_="cantilever", cases=case))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        r = res["results"][0]
        ext = r["extrema"]
        # analytic：V 序列（左极限）11 点恒 +P；extrema 按 DC-03 计入突变两侧
        for v in r["V"]:
            self.assertClose(v, P)
        self.assertClose(ext["V_max"], P)
        self.assertClose(ext["V_min"], 0.0)
        self.assertClose(ext["V_max_x"], 0.0)
        self.assertClose(ext["V_min_x"], self.L)
        # 位置不得取自采样点 argmin(V)（那会把 0 标到 x=0）
        self.assertNotEqual(ext["V_min_x"], r["x"][r["V"].index(min(r["V"]))])
        # beam_fem：位置字段同样自洽（V_min 数值在 0 附近）
        fem = base_req(type_="cantilever", cases=case, n_points=11)
        fem["solver"]["method"] = "beam_fem"
        proc_f, res_f = run_req(fem)
        self.assertEqual(proc_f.returncode, 0, proc_f.stderr)
        ext_f = res_f["results"][0]["extrema"]
        self.assertClose(ext_f["V_max"], P)
        self.assertAlmostEqual(ext_f["V_min"], 0.0, delta=1e-5)
        self.assertClose(ext_f["V_max_x"], 0.0)
        self.assertClose(ext_f["V_min_x"], self.L)
        # 序列可体现 V 极值的工况不附加可选位置字段（fixtures 逐字段不变）
        proc2, res2 = run_req(base_req())
        self.assertEqual(proc2.returncode, 0, proc2.stderr)
        ext2 = res2["results"][0]["extrema"]
        self.assertNotIn("V_max_x", ext2)
        self.assertNotIn("V_min_x", ext2)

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

    def test_point_x_above_L(self):
        """集中力位置 x > L：E_INVALID_LOAD_X，退出码 2（含刚好超出 1e-6 的边界）。"""
        for bad in (20.01, 20.000001, 1.0e6):
            with self.subTest(x=bad):
                req = base_req(cases=[{"id": "LC2", "kind": "point", "P": 1000.0, "x": bad}])
                proc, res = run_req(req)
                self.assertEqual(proc.returncode, 2)
                self.assertFalse(res["ok"])
                self.assertFalse(res["results"][0]["ok"])
                self.assertEqual(res["results"][0]["error"]["code"], "E_INVALID_LOAD_X")

    def test_point_at_supports_is_valid(self):
        """x = 0 与 x = L 是闭区间端点，应合法：荷载直接传入支座，梁内零内力。"""
        for x in (0.0, 20.0):
            with self.subTest(x=x):
                req = base_req(cases=[{"id": "LC2", "kind": "point", "P": 100000.0, "x": x}])
                proc, res = run_req(req)
                self.assertEqual(proc.returncode, 0)
                self.assertTrue(res["ok"])
                r = res["results"][0]
                self.assertEqual(len(r["w"]), 11)
                self.assertAlmostEqual(r["extrema"]["M_max"], 0.0, places=9)
                self.assertAlmostEqual(r["extrema"]["w_max"], 0.0, places=12)
                self.assertAlmostEqual(r["extrema"]["V_max"], 0.0, places=9)

    def test_missing_load_fields(self):
        """缺荷载字段：uniform 缺 q、point 缺 P 为 E_INVALID_VALUE；point 缺 x 为 E_INVALID_LOAD_X。"""
        cases = (
            ({"id": "LC1", "kind": "uniform"}, "E_INVALID_VALUE"),
            ({"id": "LC2", "kind": "point", "x": 10.0}, "E_INVALID_VALUE"),
            ({"id": "LC2", "kind": "point", "P": 1000.0}, "E_INVALID_LOAD_X"),
        )
        for case, code in cases:
            with self.subTest(case=case):
                proc, res = run_req(base_req(cases=[case]))
                self.assertEqual(proc.returncode, 2)
                self.assertFalse(res["ok"])
                self.assertFalse(res["results"][0]["ok"])
                self.assertEqual(res["results"][0]["error"]["code"], code)

    def test_unknown_kind_and_method(self):
        """未知工况类型 / 未知求解方法：E_INVALID_VALUE，退出码 2。"""
        proc, res = run_req(base_req(cases=[{"id": "LC1", "kind": "triangle", "q": 1000.0}]))
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(res["results"][0]["error"]["code"], "E_INVALID_VALUE")

        req = base_req()
        req["solver"]["method"] = "fem2d"
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(res["error"]["code"], "E_INVALID_VALUE")

    def test_cases_key_missing(self):
        """缺少 cases 键：E_MISSING_FIELD，退出码 2。"""
        req = base_req()
        del req["cases"]
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(res["error"]["code"], "E_MISSING_FIELD")

    def test_nu_may_be_omitted(self):
        """nu 为可选字段：省略后仍应正常计算。"""
        req = base_req()
        del req["bridge"]["nu"]
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 0)
        self.assertTrue(res["ok"])
        self.assertNotIn("nu", res["bridge"])

    def test_non_numeric_or_bool_bridge_values(self):
        """非数值 / 布尔值冒充数值（true）应被拒绝：E_INVALID_VALUE。"""
        for bad in ("20", None, True, [20.0]):
            with self.subTest(L=bad):
                req = base_req()
                req["bridge"]["L"] = bad
                proc, res = run_req(req)
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(res["error"]["code"], "E_INVALID_VALUE")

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
        """工况 id 重复：第二个工况 E_INVALID_VALUE，退出码 2，第一个仍成功。

        另覆盖 Issue #8 回归场景：首个工况自身校验失败时，其 id 仍计入已用 id，
        后续同 id 工况按「id 重复」失败（T4-02）。
        """
        req = base_req(cases=[
            {"id": "LC1", "kind": "uniform", "q": 10000.0},
            {"id": "LC1", "kind": "uniform", "q": 8000.0},
        ])
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 2)
        self.assertTrue(res["results"][0]["ok"])
        self.assertFalse(res["results"][1]["ok"])
        self.assertEqual(res["results"][1]["error"]["code"], "E_INVALID_VALUE")

        with self.subTest("首个工况失败仍占用 id"):
            req = base_req(cases=[
                {"id": "LC1", "kind": "uniform", "q": -5.0},
                {"id": "LC1", "kind": "uniform", "q": 10000.0},
            ])
            proc, res = run_req(req)
            self.assertEqual(proc.returncode, 2)
            self.assertEqual(len(res["results"]), 2)
            self.assertFalse(res["results"][0]["ok"])
            self.assertFalse(res["results"][1]["ok"])
            self.assertEqual(res["results"][0]["error"]["code"], "E_INVALID_VALUE")
            self.assertEqual(res["results"][1]["error"]["code"], "E_INVALID_VALUE")
            self.assertIn("重复", res["results"][1]["error"]["message"])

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

    def test_bad_json(self):
        """JSON 语法错误：按契约应 E_INVALID_JSON / 顶层 ok=false / 退出码 2。

        回归用例：BUG-001 曾表现为桩实现直接冒泡返回退出码 3 且不写 res.json；
        黄训涛在 feat/beam-solver 修复（_write_input_error 统一写顶层错误），
        合入 main 后本用例由 expectedFailure 转为正常通过。
        """
        proc, res = run_raw_text('{"bridge": {"type": "simply_supported",,}}')
        self.assertEqual(proc.returncode, 2)
        self.assertIsNotNone(res, "坏 JSON 也必须写出 res.json")
        self.assertFalse(res["ok"])
        self.assertEqual(res["results"], [])
        self.assertEqual(res["error"]["code"], "E_INVALID_JSON")
        self.assertTrue(res["error"]["message"], "错误信息应为可读中文说明")

    def test_input_file_missing(self):
        """请求文件不存在：不崩溃、写顶层错误、退出码 2。"""
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            out_path = tmp / "res.json"
            proc, res = run_solver(tmp / "no_such_req.json", out_path)
        self.assertEqual(proc.returncode, 2)
        self.assertFalse(res["ok"])
        self.assertEqual(res["error"]["code"], "E_INVALID_JSON")

    def test_top_level_not_object(self):
        """顶层是 JSON 数组而非对象：E_INVALID_JSON，退出码 2。"""
        proc, res = run_raw_text('[{"id": "LC1"}]')
        self.assertEqual(proc.returncode, 2)
        self.assertFalse(res["ok"])
        self.assertEqual(res["error"]["code"], "E_INVALID_JSON")

    def test_missing_schema_version(self):
        """缺少 schema_version：E_INVALID_VALUE，退出码 2。"""
        req = base_req()
        del req["schema_version"]
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(res["error"]["code"], "E_INVALID_VALUE")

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
        """连续梁（continuous）为 v1.1 预留：返回 E_UNSUPPORTED_TYPE，退出码 2。"""
        req = base_req(type_="continuous")
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(res["error"]["code"], "E_UNSUPPORTED_TYPE")

    def test_partial_failure_keeps_good_case(self):
        """两个工况中第二个越界失败：第一个仍成功，整体 ok=false，退出码 2。"""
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
        """全部工况成功时顶层 ok=true、退出码 0。"""
        req = base_req()
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 0)
        self.assertTrue(res["ok"])

    def test_partial_failure_post_export_exports_good_case(self):
        """端到端（RV04 交叉测试反馈）：单工况失败时顶层 ok=false，但后处理仍导出成功工况（退出码 2）。"""
        req = base_req(cases=[
            {"id": "LC1", "kind": "uniform", "q": 10000.0},
            {"id": "LC2", "kind": "point", "P": 100000.0, "x": 30.0},
        ])
        post_export = ROOT / "post_export" / "post_export.py"
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            req_path = tmp / "req.json"
            res_path = tmp / "res.json"
            req_path.write_text(json.dumps(req, ensure_ascii=False), encoding="utf-8")
            proc, res = run_solver(req_path, res_path)
            self.assertEqual(proc.returncode, 2)
            self.assertFalse(res["ok"])
            self.assertEqual(
                [(r["case_id"], r["ok"]) for r in res["results"]],
                [("LC1", True), ("LC2", False)],
            )
            outdir = tmp / "post"
            post = subprocess.run(
                [sys.executable, str(post_export), "--res", str(res_path), "--outdir", str(outdir)],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
            )
            self.assertEqual(post.returncode, 2, post.stderr)
            self.assertNotIn("Traceback", post.stderr)
            self.assertIn("顶层 ok=false", post.stderr)
            self.assertIn("工况 LC2 计算失败", post.stderr)
            self.assertIn("LC1", post.stdout)
            names = sorted(p.name for p in outdir.iterdir())
            self.assertEqual(
                names,
                ["LC1.csv", "LC1_M.svg", "LC1_V.svg", "LC1_sigma.svg", "LC1_summary.txt", "LC1_w.svg"],
            )

    def test_vtk_output(self):
        """--vtk 输出可选的线网格 VTK，含 w 标量场。"""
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

    def test_unwritable_output_returns_3(self):
        """无法写出结果文件（输出目录不存在）：退出码 3，进程不崩溃。"""
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            req_path = tmp / "req.json"
            req_path.write_text(json.dumps(base_req()), encoding="utf-8")
            proc, res = run_solver(req_path, tmp / "no_such_dir" / "res.json")
        self.assertEqual(proc.returncode, 3)
        self.assertIsNone(res)
        self.assertTrue(proc.stderr.strip(), "退出码 3 时应在 stderr 给出可读原因")


def extrema_scale(expected: dict, L: float) -> dict:
    """按量纲给出各极值字段的参考量级，用于零值附近的绝对容差。"""
    m = max(abs(expected["M_max"]), abs(expected["M_min"]), 1e-30)
    v = max(abs(expected["V_max"]), abs(expected["V_min"]), 1e-30)
    w = abs(expected["w_max"]) or 1e-30
    s = abs(expected["sigma_max"]) or 1e-30
    return {
        "M_max": m, "M_min": m, "M_max_x": L, "M_min_x": L,
        "V_max": v, "V_min": v,
        "w_max": w, "w_max_x": L, "sigma_max": s,
    }


def assert_extrema_rel(tc, got, expected, L, rel=1e-6):
    """FEM 极值校验：相对容差 rel，零值附近用同量纲参考量级 × rel 作绝对容差。"""
    scales = extrema_scale(expected, L)
    for key, val in expected.items():
        tol = rel * max(abs(val), scales[key])
        tc.assertLessEqual(abs(got[key] - val), tol,
                           msg=f"extrema[{key!r}]={got[key]!r} 期望 {val!r}（容差 {tol:g}）")


class TestBeamFem(unittest.TestCase):
    """method=beam_fem（2 节点 Euler-Bernoulli 梁单元）数值正确性与 meta 字段校验。

    按 model_solver/README.md 第 6 节的联动建议新增：FEM 结果用同一套独立 oracle
    校验 V-001~V-003 及悬臂均布/偏心力工况，并校验 error / convergence 字段。
    """

    L, b, h, E = 20.0, 0.3, 0.8, 3.0e10

    @staticmethod
    def fem_req(type_="simply_supported", cases=None, n_points=101):
        req = base_req(type_=type_, cases=cases, n_points=n_points)
        req["solver"]["method"] = "beam_fem"
        return req

    def test_fem_v001_uniform_matches_oracle(self):
        """FEM：简支全跨均布（V-001）极值应与 oracle 一致。"""
        q = 10000.0
        proc, res = run_req(self.fem_req())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(res["ok"])
        r = res["results"][0]
        self.assertEqual(r["meta"]["solver"], "beam-fem-eb2-v1")
        assert_extrema_rel(self, r["extrema"], O.simply_uniform_extrema(self.L, q, self.E, self.b, self.h), self.L)

    def test_fem_v002_midpoint_matches_oracle(self):
        """FEM：简支跨中集中力（V-002）极值应与 oracle 一致。"""
        P = 100000.0
        proc, res = run_req(self.fem_req(cases=[{"id": "LC2", "kind": "point", "P": P, "x": 10.0}]))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        assert_extrema_rel(self, res["results"][0]["extrema"],
                           O.simply_point_extrema(self.L, P, 10.0, self.E, self.b, self.h), self.L)

    def test_fem_v003_cantilever_tip_matches_oracle(self):
        """FEM：悬臂自由端集中力（V-003）极值应与 oracle 一致。"""
        P = 50000.0
        proc, res = run_req(self.fem_req(type_="cantilever", cases=[{"id": "LC3", "kind": "point", "P": P, "x": self.L}]))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        assert_extrema_rel(self, res["results"][0]["extrema"],
                           O.cantilever_point_extrema(self.L, P, self.L, self.E, self.b, self.h), self.L)

    def test_fem_cantilever_uniform_matches_oracle(self):
        """FEM：悬臂全跨均布极值应与 oracle 一致。"""
        q = 5000.0
        proc, res = run_req(self.fem_req(type_="cantilever", cases=[{"id": "CT2", "kind": "uniform", "q": q}]))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        assert_extrema_rel(self, res["results"][0]["extrema"],
                           O.cantilever_uniform_extrema(self.L, q, self.E, self.b, self.h), self.L)

    def test_fem_offcenter_point_matches_oracle(self):
        """FEM：偏心集中力（a=4 m，节点不在默认网格上需插点）极值应与 oracle 一致。"""
        P, a = 60000.0, 4.0
        proc, res = run_req(self.fem_req(cases=[{"id": "LC4", "kind": "point", "P": P, "x": a}]))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        r = res["results"][0]
        assert_extrema_rel(self, r["extrema"],
                           O.simply_point_extrema(self.L, P, a, self.E, self.b, self.h), self.L)
        # 集中力作用点应作为节点插入网格
        self.assertEqual(r["meta"]["fem"]["load_node_x"], a)

    def test_fem_load_near_node_fallback(self):
        """FEM：集中力距节点极近（10.01 m，<5% 单元长）走一致等效节点力分支，仍应满足精度。"""
        P, a = 60000.0, 10.01
        proc, res = run_req(self.fem_req(cases=[{"id": "LC5", "kind": "point", "P": P, "x": a}]))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        r = res["results"][0]
        self.assertIsNone(r["meta"]["fem"]["load_node_x"])
        self.assertIsNotNone(r["meta"]["fem"]["load_inside_element_x"])
        # T4-05：近节点一致等效节点力分支同样满足 FEM 极值 ≤1e-6 的统一容差（实测最大 5.34e-7）
        assert_extrema_rel(self, r["extrema"],
                           O.simply_point_extrema(self.L, P, a, self.E, self.b, self.h), self.L, rel=1e-6)

    def test_fem_arrays_shape_and_sigma(self):
        """FEM：x/M/V/w/sigma 数组长度等于 n_points、x 等距含端点、sigma = M/W。"""
        n = 101
        proc, res = run_req(self.fem_req(n_points=n))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        r = res["results"][0]
        for key in ("x", "M", "V", "w", "sigma"):
            self.assertEqual(len(r[key]), n, key)
        self.assertAlmostEqual(r["x"][0], 0.0, places=12)
        self.assertAlmostEqual(r["x"][-1], self.L, places=12)
        for i in (0, 1, n // 2, n - 1):
            self.assertAlmostEqual(r["x"][i], self.L * i / (n - 1), places=9)
        W = self.b * self.h ** 2 / 6.0
        for m, s in zip(r["M"], r["sigma"]):
            self.assertTrue(math.isclose(s, m / W, rel_tol=1e-9, abs_tol=1e-3), f"{s} != {m / W}")

    def test_fem_error_meta(self):
        """FEM：meta.error 字段齐全且相对解析参考解的误差在合理量级。"""
        proc, res = run_req(self.fem_req())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        meta = res["results"][0]["meta"]
        err = meta["error"]
        for key in ("reference", "grid", "rel_err_w", "rel_err_M", "rel_err_V", "rel_err_sigma",
                    "rel_err_w_max", "abs_err_M_max_x", "abs_err_w_max_x"):
            self.assertIn(key, err)
        self.assertEqual(err["reference"], "analytic")
        self.assertEqual(err["grid"], "n_points")
        self.assertLessEqual(err["rel_err_w"], 1e-6)
        self.assertLessEqual(err["rel_err_M"], 1e-6)
        self.assertLessEqual(err["rel_err_V"], 1e-6)
        self.assertLessEqual(err["rel_err_sigma"], 1e-6)
        self.assertLessEqual(err["rel_err_w_max"], 1e-6)
        # 误差字段应与独立 oracle 的偏差方向一致：FEM 极值误差不超过 error 字段宣称量级
        fem = res["results"][0]["extrema"]
        exp = O.simply_uniform_extrema(self.L, 10000.0, self.E, self.b, self.h)
        self.assertLessEqual(abs(fem["w_max"] - exp["w_max"]) / exp["w_max"], max(err["rel_err_w_max"], 1e-9) * 10 + 1e-9)

    def test_fem_convergence_fields_and_order(self):
        """FEM：meta.convergence 含 2/4/8/16/32/64 单元，V-001 挠度误差随加密单调下降且阶数≈4。"""
        proc, res = run_req(self.fem_req())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        conv = res["results"][0]["meta"]["convergence"]
        self.assertEqual([c["n_elements"] for c in conv], [2, 4, 8, 16, 32, 64])
        for row in conv:
            for key in ("n_nodes", "h_max", "rel_err_w", "max_abs_err_w"):
                self.assertIn(key, row)
            self.assertLessEqual(row["rel_err_w"], 0.02)
        errs = [row["rel_err_w"] for row in conv]
        for a, b in zip(errs, errs[1:]):
            self.assertLess(b, a, f"挠度误差应随单元加密下降: {errs}")
        # 相邻加密误差比应接近 2^4=16（三次 Hermite 插值 O(h^4)）
        for a, b in zip(errs, errs[1:]):
            order = math.log(a / b, 2)
            self.assertAlmostEqual(order, 4.0, delta=0.15, msg=f"收敛阶偏离 4: {order}")

    def test_fem_consistent_with_analytic(self):
        """FEM 与 analytic 在同一采样网格上的数组应一致（相对误差 ≤ 1e-4）。"""
        req = self.fem_req(n_points=51)
        proc, res_fem = run_req(req)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        req["solver"]["method"] = "analytic"
        proc, res_ana = run_req(req)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        a, f = res_ana["results"][0], res_fem["results"][0]
        for key in ("M", "V", "w", "sigma"):
            scale = max(max(abs(v) for v in a[key]), 1e-30)
            for va, vf in zip(a[key], f[key]):
                self.assertLessEqual(abs(vf - va), 1e-4 * scale, f"{key}: {vf} vs {va}")

    def test_fem_error_handling_matches_analytic(self):
        """FEM 下输入校验语义不变：continuous → E_UNSUPPORTED_TYPE；越界 x → E_INVALID_LOAD_X；退出码 2。"""
        req = self.fem_req(type_="continuous")
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(res["error"]["code"], "E_UNSUPPORTED_TYPE")

        req = self.fem_req(cases=[{"id": "LC2", "kind": "point", "P": 1000.0, "x": 25.0}])
        proc, res = run_req(req)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(res["results"][0]["error"]["code"], "E_INVALID_LOAD_X")

    def test_fem_n_points_boundaries(self):
        """FEM：n_points=5 与 10001 两个边界都应成功且数组长度一致。"""
        for n in (5, 10001):
            with self.subTest(n_points=n):
                proc, res = run_req(self.fem_req(n_points=n))
                self.assertEqual(proc.returncode, 0, proc.stderr)
                r = res["results"][0]
                for key in ("x", "M", "V", "w", "sigma"):
                    self.assertEqual(len(r[key]), n, key)


class TestCombinationAndPlotPoints(unittest.TestCase):
    """多工况线性叠加（combinations）与集中力绘图关键点（meta.plot_points）回归。

    理论期望全部由材料力学闭式公式独立计算（不读取求解器结果当期望）。
    """

    L, b, h, E = 20.0, 0.3, 0.8, 3.0e10
    q, P, a = 10000.0, 100000.0, 7.0
    I, W = b * h ** 3 / 12.0, b * h ** 2 / 6.0
    EI = E * I

    # ---- 独立闭式理论解（简支梁：全跨均布 + 距左端 a 处集中力） ----
    def _w_uniform(self, x: float) -> float:
        L, EI = self.L, self.EI
        return self.q * x * (L ** 3 - 2.0 * L * x * x + x ** 3) / (24.0 * EI)

    def _w_point(self, x: float, P: float = None, a: float = None) -> float:
        P = self.P if P is None else P
        a = self.a if a is None else a
        L, EI = self.L, self.EI
        bb = L - a
        if x <= a:
            return P * bb * x * (L * L - bb * bb - x * x) / (6.0 * L * EI)
        return P * a * (L - x) * (2.0 * L * x - x * x - a * a) / (6.0 * L * EI)

    def _M_uniform(self, x: float) -> float:
        return self.q * x * (self.L - x) / 2.0

    def _M_point(self, x: float, P: float = None, a: float = None) -> float:
        P = self.P if P is None else P
        a = self.a if a is None else a
        bb = self.L - a
        return P * bb * x / self.L if x <= a else P * a * (self.L - x) / self.L

    def _V_uniform(self, x: float) -> float:
        return self.q * (self.L / 2.0 - x)

    def _V_point(self, x: float, P: float = None, a: float = None) -> float:
        P = self.P if P is None else P
        a = self.a if a is None else a
        return P * (self.L - a) / self.L if x <= a else -P * a / self.L

    def _w_total(self, x: float) -> float:
        return self._w_uniform(x) + self._w_point(x)

    def _golden_max(self, func, lo: float = 0.0, hi: float = None) -> tuple[float, float]:
        """独立黄金分割求区间内单峰函数极大值（用于组合挠度 w_max 理论值）。"""
        hi = self.L if hi is None else hi
        gr = (math.sqrt(5.0) - 1.0) / 2.0
        c = hi - gr * (hi - lo)
        d = lo + gr * (hi - lo)
        for _ in range(120):
            if func(c) >= func(d):
                hi = d
            else:
                lo = c
            c = hi - gr * (hi - lo)
            d = lo + gr * (hi - lo)
        xm = 0.5 * (lo + hi)
        return xm, func(xm)

    def _base_req(self, method: str = "analytic", cases=None, combinations=None) -> dict:
        req = {
            "schema_version": "1.0",
            "project": "组合与绘图关键点回归",
            "bridge": {"type": "simply_supported", "L": self.L, "b": self.b, "h": self.h,
                       "E": self.E, "nu": 0.2},
            "cases": cases if cases is not None else [
                {"id": "LC1", "name": "全跨均布", "kind": "uniform", "q": self.q},
                {"id": "LC2", "name": "偏置集中力", "kind": "point", "P": self.P, "x": self.a},
            ],
            "solver": {"method": method, "n_points": 11},
        }
        if combinations is not None:
            req["combinations"] = combinations
        return req

    # ---------------- 偏置集中力：绘图关键点与极值 ----------------
    def test_offcenter_point_load_plot_points(self):
        """偏置集中力（x=7 不在 11 点网格）：补 plot_points 尖角/突变/极值点，采样数组仍等距。"""
        proc, res = run_req(self._base_req(cases=[
            {"id": "LC2", "kind": "point", "P": self.P, "x": self.a}
        ]))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(res["ok"])
        r = res["results"][0]
        # 契约数组保持 11 点等距（不插点）
        self.assertEqual(len(r["x"]), 11)
        self.assertEqual(r["x"], [self.L * i / 10.0 for i in range(11)])
        # 精确极值与独立理论解一致
        exp = O.simply_point_extrema(self.L, self.P, self.a, self.E, self.b, self.h)
        ext = r["extrema"]
        for key in ("M_max", "M_min", "V_max", "V_min", "sigma_max"):
            self.assertTrue(math.isclose(ext[key], exp[key], rel_tol=1e-9, abs_tol=1e-6),
                            f"{key}: {ext[key]} vs {exp[key]}")
        self.assertAlmostEqual(ext["M_max_x"], self.a, places=9)
        self.assertAlmostEqual(ext["w_max_x"], exp["w_max_x"], places=6)
        self.assertTrue(math.isclose(ext["w_max"], exp["w_max"], rel_tol=1e-9))
        self.assertAlmostEqual(ext.get("sigma_max_x"), self.a, places=9)

        pp = r["meta"].get("plot_points")
        self.assertIsInstance(pp, list)
        self.assertGreaterEqual(len(pp), 3)
        self.assertEqual([p["x"] for p in pp], sorted(p["x"] for p in pp))
        at_load = [p for p in pp if abs(p["x"] - self.a) < 1e-9]
        self.assertEqual(len(at_load), 2)
        # 集中力处弯矩连续（尖角顶点）且剪力左/右极限突降 P
        R1 = self.P * (self.L - self.a) / self.L
        for p in at_load:
            self.assertAlmostEqual(p["M"], exp["M_max"], places=6)
            self.assertAlmostEqual(p["sigma"], exp["M_max"] / self.W, places=3)
        self.assertEqual(sorted(round(p["V"], 6) for p in at_load),
                         sorted([round(R1, 6), round(R1 - self.P, 6)]))
        # w 极值点补入曲线，标记落在折线上
        w_pts = [p for p in pp if abs(p["x"] - exp["w_max_x"]) < 1e-6]
        self.assertEqual(len(w_pts), 1)
        self.assertTrue(math.isclose(w_pts[0]["w"], exp["w_max"], rel_tol=1e-9))
        self.assertTrue(math.isclose(w_pts[0]["M"], self._M_point(exp["w_max_x"]), rel_tol=1e-9))

    def test_aligned_grid_point_load_has_no_plot_points(self):
        """集中力/极值恰在采样网格上（跨中 q、x=10 集中力）时不写 plot_points（兼容既有 fixtures）。"""
        for cases in (
            [{"id": "LC1", "kind": "uniform", "q": self.q}],
            [{"id": "LC2", "kind": "point", "P": self.P, "x": 10.0}],
        ):
            with self.subTest(cases=cases):
                proc, res = run_req(self._base_req(cases=cases))
                self.assertEqual(proc.returncode, 0, proc.stderr)
                r = res["results"][0]
                self.assertNotIn("plot_points", r["meta"])
                self.assertNotIn("sigma_max_x", r["extrema"])

    # ---------------- 多工况叠加（线性弹性） ----------------
    def test_combination_analytic_linear_superposition(self):
        """analytic 组合：COMB1=LC1+LC2 数组/精确极值/plot_points 与闭式理论一致。"""
        combos = [{"id": "COMB1", "name": "基本组合",
                   "terms": [{"case": "LC1", "factor": 1.0}, {"case": "LC2", "factor": 1.0}]}]
        proc, res = run_req(self._base_req(combinations=combos))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(res["ok"])
        self.assertEqual([r["case_id"] for r in res["results"]], ["LC1", "LC2", "COMB1"])
        r = res["results"][2]
        meta = r["meta"]
        self.assertEqual(meta["solver"], "superposition-v1")
        self.assertEqual(meta["base_solver"], "analytic-stub-v0")
        self.assertTrue(meta["combined"])
        self.assertEqual(meta["terms"], [{"case": "LC1", "factor": 1.0},
                                         {"case": "LC2", "factor": 1.0}])
        # 采样网格上的线性叠加（逐点闭式理论对照）
        for i, x in enumerate(r["x"]):
            self.assertTrue(math.isclose(r["M"][i], self._M_uniform(x) + self._M_point(x), rel_tol=1e-9, abs_tol=1e-6))
            self.assertTrue(math.isclose(r["V"][i], self._V_uniform(x) + self._V_point(x), rel_tol=1e-9, abs_tol=1e-6))
            self.assertTrue(math.isclose(r["w"][i], self._w_total(x), rel_tol=1e-9, abs_tol=1e-12))
            self.assertTrue(math.isclose(r["sigma"][i], r["M"][i] / self.W, rel_tol=1e-9, abs_tol=1e-3))
        # 精确极值：M_max = qL²/8 + Pab/L = 910000 @ x=7；V 极值 = qL/2 + P b/L 等
        ext = r["extrema"]
        M_exp = self._M_uniform(self.a) + self._M_point(self.a)
        self.assertAlmostEqual(M_exp, 910000.0, places=6)
        self.assertAlmostEqual(ext["M_max"], M_exp, places=6)
        self.assertAlmostEqual(ext["M_max_x"], self.a, places=9)
        self.assertAlmostEqual(ext["M_min"], 0.0, places=6)
        self.assertAlmostEqual(ext["M_min_x"], 0.0, places=9)
        self.assertAlmostEqual(ext["V_max"], 165000.0, places=6)
        self.assertAlmostEqual(ext["V_min"], -135000.0, places=6)
        wx, wm = self._golden_max(self._w_total)
        self.assertAlmostEqual(ext["w_max"], wm, places=9)
        self.assertAlmostEqual(ext["w_max_x"], wx, places=4)
        self.assertAlmostEqual(ext["sigma_max"], M_exp / self.W, places=3)
        # plot_points：x=7 两侧 V 突变（95000 → -5000）与 w 极值点
        pp = meta.get("plot_points")
        self.assertIsInstance(pp, list)
        at_load = [p for p in pp if abs(p["x"] - self.a) < 1e-9]
        self.assertEqual(len(at_load), 2)
        self.assertEqual(sorted(round(p["V"], 3) for p in at_load), [-5000.0, 95000.0])
        for p in at_load:
            self.assertAlmostEqual(p["M"], M_exp, places=6)
        self.assertTrue(any(abs(p["x"] - wx) < 1e-4 for p in pp))

    def test_combination_factors_and_fem(self):
        """组合系数（0.5/2.0）正确；FEM 组合与解析参考一致且 meta 带 base_solver/error。"""
        combos = [{"id": "COMB2", "terms": [{"case": "LC1", "factor": 0.5},
                                            {"case": "LC2", "factor": 2.0}]}]
        proc, res = run_req(self._base_req(combinations=combos))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        c = res["results"][2]
        self.assertTrue(c["ok"])
        self.assertEqual(c["meta"]["terms"], [{"case": "LC1", "factor": 0.5},
                                              {"case": "LC2", "factor": 2.0}])
        for i, x in enumerate(c["x"]):
            m_exp = 0.5 * self._M_uniform(x) + 2.0 * self._M_point(x)
            w_exp = 0.5 * self._w_uniform(x) + 2.0 * self._w_point(x)
            self.assertTrue(math.isclose(c["M"][i], m_exp, rel_tol=1e-9, abs_tol=1e-6))
            self.assertTrue(math.isclose(c["w"][i], w_exp, rel_tol=1e-9, abs_tol=1e-12))
        self.assertAlmostEqual(c["extrema"]["M_max"], 0.5 * 455000.0 + 2.0 * 455000.0, places=4)
        self.assertAlmostEqual(c["extrema"]["V_max"], 0.5 * 100000.0 + 2.0 * 65000.0, places=4)
        self.assertAlmostEqual(c["extrema"]["V_min"], -0.5 * 100000.0 - 2.0 * 35000.0, places=4)

        combos1 = [{"id": "COMB1", "terms": [{"case": "LC1", "factor": 1.0},
                                             {"case": "LC2", "factor": 1.0}]}]
        proc, rf = run_req(self._base_req(method="beam_fem", combinations=combos1))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(rf["ok"])
        f = rf["results"][2]
        self.assertTrue(f["ok"])
        self.assertEqual(f["meta"]["solver"], "superposition-v1")
        self.assertEqual(f["meta"]["base_solver"], "beam-fem-eb2-v1")
        self.assertTrue(f["meta"]["combined"])
        self.assertIn("error", f["meta"])
        self.assertAlmostEqual(f["extrema"]["M_max"], 910000.0, delta=1e-4 * 910000.0)
        self.assertAlmostEqual(f["extrema"]["M_max_x"], self.a, delta=1e-6)
        self.assertAlmostEqual(f["extrema"]["w_max"], self._golden_max(self._w_total)[1], delta=1e-4 * 0.0925)
        self.assertAlmostEqual(f["extrema"]["V_max"], 165000.0, delta=1e-4 * 165000.0)
        self.assertAlmostEqual(f["extrema"]["V_min"], -135000.0, delta=1e-4 * 135000.0)
        self.assertIsInstance(f["meta"].get("plot_points"), list)

    def test_combination_cantilever_superposition(self):
        """悬臂梁：均布 q=5000 + 自由端 P=50000 叠加（analytic/FEM），V_min 右侧约定为 0。"""
        req = {
            "schema_version": "1.0",
            "bridge": {"type": "cantilever", "L": 20.0, "b": 0.3, "h": 0.8, "E": self.E, "nu": 0.2},
            "cases": [{"id": "LC1", "kind": "uniform", "q": 5000.0},
                      {"id": "LC2", "kind": "point", "P": 50000.0, "x": 20.0}],
            "solver": {"method": "analytic", "n_points": 11},
            "combinations": [{"id": "C1", "terms": [{"case": "LC1", "factor": 1.0},
                                                     {"case": "LC2", "factor": 1.0}]}],
        }
        EI = self.EI
        M_min_exp = -5000.0 * 20.0 ** 2 / 2.0 - 50000.0 * 20.0
        w_max_exp = 5000.0 * 20.0 ** 4 / (8.0 * EI) + 50000.0 * 20.0 ** 3 / (3.0 * EI)
        for method, tol_rel in (("analytic", 1e-9), ("beam_fem", 1e-4)):
            with self.subTest(method=method):
                req["solver"]["method"] = method
                proc, res = run_req(req)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                c = res["results"][2]
                self.assertTrue(c["ok"])
                ext = c["extrema"]
                self.assertTrue(math.isclose(ext["M_min"], M_min_exp, rel_tol=tol_rel, abs_tol=1e-4))
                self.assertAlmostEqual(ext["M_min_x"], 0.0, delta=1e-6)
                self.assertTrue(math.isclose(ext["V_max"], 150000.0, rel_tol=tol_rel))
                self.assertAlmostEqual(ext["V_min"], 0.0, delta=1e-4 * 150000.0)
                self.assertAlmostEqual(ext["V_min_x"], 20.0, delta=1e-6)
                self.assertTrue(math.isclose(ext["w_max"], w_max_exp, rel_tol=tol_rel))

    # ---------------- 组合输入校验与失败隔离 ----------------
    def test_combination_validation_errors(self):
        """非法 combinations：引用不存在工况/重复 id/空 terms/非法 factor/非数组 → E_INVALID_VALUE/E_MISSING_FIELD。"""
        valid_cases = [{"id": "LC1", "kind": "uniform", "q": self.q},
                       {"id": "LC2", "kind": "point", "P": self.P, "x": self.a}]
        bad_cases = [
            ([{"id": "COMB1", "terms": [{"case": "LC9", "factor": 1.0}]}], "E_INVALID_VALUE"),
            ([{"id": "LC1", "terms": [{"case": "LC1", "factor": 1.0}]}], "E_INVALID_VALUE"),
            ([{"id": "COMB1", "terms": []}], "E_MISSING_FIELD"),
            ([{"id": "COMB1", "terms": [{"case": "LC1", "factor": "1.5"}]}], "E_INVALID_VALUE"),
            ([{"id": "COMB1", "terms": [{"case": "LC1", "factor": 1.0}]},
              {"id": "COMB1", "terms": [{"case": "LC2", "factor": 1.0}]}], "E_INVALID_VALUE"),
            ("COMB1", "E_INVALID_VALUE"),
        ]
        for combos, code in bad_cases:
            with self.subTest(combos=combos):
                proc, res = run_req(self._base_req(cases=valid_cases, combinations=combos))
                self.assertEqual(proc.returncode, 2)
                self.assertFalse(res["ok"])
                self.assertEqual(res["error"]["code"], code)
                self.assertEqual(res["results"], [])

    def test_combination_base_case_failure(self):
        """组合依赖的工况失败：该工况 ok=false、组合 ok=false 且错误码 E_COMBINATION_BASE_FAILED（其余成功）。"""
        cases = [{"id": "LC1", "kind": "uniform", "q": self.q},
                 {"id": "LC2", "kind": "point", "P": self.P, "x": -1.0}]
        combos = [{"id": "COMB1", "terms": [{"case": "LC1", "factor": 1.0},
                                            {"case": "LC2", "factor": 1.0}]}]
        proc, res = run_req(self._base_req(cases=cases, combinations=combos))
        self.assertEqual(proc.returncode, 2)
        self.assertFalse(res["ok"])
        self.assertEqual([r["case_id"] for r in res["results"]], ["LC1", "LC2", "COMB1"])
        self.assertTrue(res["results"][0]["ok"])
        self.assertFalse(res["results"][1]["ok"])
        self.assertEqual(res["results"][1]["error"]["code"], "E_INVALID_LOAD_X")
        self.assertFalse(res["results"][2]["ok"])
        self.assertEqual(res["results"][2]["error"]["code"], "E_COMBINATION_BASE_FAILED")


if __name__ == "__main__":
    unittest.main()
