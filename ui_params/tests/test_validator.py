# -*- coding: utf-8 -*-
"""ui_params 参数/工况校验、命令行、本地表单与求解器联调测试。

运行（在仓库根目录）：
    python -m unittest discover -s ui_params/tests -v
"""
from __future__ import annotations

import copy
import json
import math
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ui_params import form_spec, integration, param_ui, presets, req_cli, validator  # noqa: E402
from ui_params.validator import (  # noqa: E402
    E_INVALID_JSON,
    E_INVALID_LOAD_X,
    E_INVALID_VALUE,
    E_MISSING_FIELD,
    E_UNSUPPORTED_TYPE,
    ValidationError,
    build_request,
    validate,
    validate_form,
)

SOLVE = ROOT / "model_solver" / "solve.py"
FIXTURES = ROOT / "fixtures"


def base_raw():
    return {
        "schema_version": "1.0",
        "project": "SPQ-2026-G08 梁桥受力分析",
        "bridge": {
            "type": "simply_supported",
            "L": 20.0,
            "b": 0.3,
            "h": 0.8,
            "E": 3.0e10,
            "nu": 0.2,
        },
        "cases": [
            {"id": "LC1", "name": "全跨均布", "kind": "uniform", "q": 10000.0},
        ],
        "solver": {"method": "analytic", "n_points": 11},
    }


def point_raw(**case_overrides):
    raw = base_raw()
    case = {"id": "LC2", "name": "跨中集中力", "kind": "point", "P": 100000.0, "x": 10.0}
    case.update(case_overrides)
    raw["cases"] = [case]
    return raw


def issues(raw):
    return validate(raw)


def codes(raw):
    return [i.code for i in issues(raw)]


def fields(raw):
    return [i.field for i in issues(raw)]


def run_cmd(args, cwd=ROOT):
    return subprocess.run(
        [sys.executable, *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


class TestValidRequests(unittest.TestCase):
    def test_all_presets_are_valid(self):
        for name in presets.PRESETS:
            with self.subTest(preset=name):
                raw = presets.preset_raw(name)
                self.assertEqual(validate(raw), [])
                req = build_request(raw)
                self.assertEqual(req["schema_version"], "1.0")
                self.assertEqual(
                    list(req.keys()),
                    ["schema_version", "project", "bridge", "cases", "solver", "meta"],
                )
                self.assertGreaterEqual(len(req["cases"]), 1)
                self.assertIn(req["bridge"]["type"], ("simply_supported", "cantilever"))
                self.assertIsInstance(req["solver"]["n_points"], int)
                self.assertTrue(math.isfinite(req["bridge"]["E"]))

    def test_fixture_requests_round_trip_exactly(self):
        """界面校验/规范化后的结构与只读样例 req_*.json 完全一致。"""
        for name in ("req_simple_uniform.json", "req_simple_midpoint.json"):
            with self.subTest(fixture=name):
                raw = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
                self.assertEqual(validate(raw), [])
                self.assertEqual(build_request(raw), raw)

    def test_defaults_when_optional_sections_missing(self):
        raw = base_raw()
        raw.pop("solver")
        raw.pop("project")
        del raw["bridge"]["nu"]
        req = build_request(raw)
        self.assertEqual(req["solver"], {"method": "analytic", "n_points": 101})
        self.assertEqual(req["project"], "SPQ-2026-G08 梁桥受力分析")
        self.assertNotIn("nu", req["bridge"])
        self.assertEqual(req["meta"]["author"], "马法镇")

    def test_numeric_strings_from_form_inputs_are_normalized(self):
        raw = {
            "schema_version": "1.0",
            "bridge": {"type": "simply_supported", "L": "20", "b": "0.3", "h": "0.8", "E": "3e10", "nu": "0.2"},
            "cases": [
                {"id": "LC1", "kind": "uniform", "q": "10000"},
                {"id": "LC2", "kind": "point", "P": "100000", "x": "10"},
            ],
            "solver": {"method": "analytic", "n_points": "11"},
        }
        self.assertEqual(validate_form(raw), [])
        req = build_request(raw)
        self.assertEqual(req["bridge"]["L"], 20.0)
        self.assertEqual(req["bridge"]["E"], 3.0e10)
        self.assertEqual(req["cases"][0]["q"], 10000.0)
        self.assertEqual(req["cases"][1]["P"], 100000.0)
        self.assertEqual(req["cases"][1]["x"], 10.0)
        self.assertEqual(req["solver"]["n_points"], 11)
        self.assertIsInstance(req["solver"]["n_points"], int)

    def test_boundary_values_are_accepted(self):
        # nu = 0 与靠近 0.5 的下侧
        for nu in (0, 0.0, 0.499999):
            with self.subTest(nu=nu):
                raw = base_raw()
                raw["bridge"]["nu"] = nu
                self.assertEqual(validate(raw), [])
                self.assertEqual(build_request(raw)["bridge"]["nu"], float(nu))
        # x = 0 与 x = L
        for x in (0.0, 20.0, 20):
            with self.subTest(x=x):
                self.assertEqual(validate(point_raw(x=x)), [])
                self.assertEqual(build_request(point_raw(x=x))["cases"][0]["x"], float(x))
        # n_points = 5 与 10001；表单路径下 101.0 与 "101" 也接受并规范化为 int
        for n in (5, 10001, 101.0, "101"):
            with self.subTest(n_points=n):
                raw = base_raw()
                raw["solver"]["n_points"] = n
                self.assertEqual(validate_form(raw), [])
                self.assertIsInstance(build_request(raw)["solver"]["n_points"], int)
        # id 长度 16，字符集边界
        for cid in ("A", "L" * 16, "LC_1-a"):
            with self.subTest(cid=cid):
                raw = base_raw()
                raw["cases"][0]["id"] = cid
                self.assertEqual(validate(raw), [])

    def test_meta_passthrough_and_empty_nu_omitted(self):
        raw = base_raw()
        raw["meta"] = {"author": "tester", "note": "评审", "extra": [1, 2]}
        req = build_request(raw)
        self.assertEqual(req["meta"], {"author": "tester", "note": "评审", "extra": [1, 2]})
        raw = base_raw()
        raw["bridge"]["nu"] = ""
        req = build_request(raw)
        self.assertNotIn("nu", req["bridge"])

    def test_output_only_keeps_contract_keys(self):
        raw = point_raw()
        raw["cases"][0]["q"] = 10000.0  # point 工况多余的 q 不应带入输出
        raw["cases"][0]["unknown"] = "x"
        req = build_request(raw)
        self.assertEqual(set(req["cases"][0]), {"id", "name", "kind", "P", "x"})

        raw = base_raw()
        raw["cases"][0]["P"] = 100.0
        raw["cases"][0]["x"] = 1.0
        req = build_request(raw)
        self.assertEqual(set(req["cases"][0]), {"id", "name", "kind", "q"})

    def test_beam_fem_method_is_accepted(self):
        raw = base_raw()
        raw["solver"]["method"] = "beam_fem"
        self.assertEqual(validate(raw), [])
        self.assertEqual(build_request(raw)["solver"]["method"], "beam_fem")


class TestBridgeValidation(unittest.TestCase):
    def test_positive_fields_reject_zero_and_negative(self):
        for key in ("L", "b", "h", "E"):
            for bad in (0, 0.0, -1, -0.001):
                with self.subTest(key=key, value=bad):
                    raw = base_raw()
                    raw["bridge"][key] = bad
                    found = issues(raw)
                    self.assertEqual(len(found), 1)
                    self.assertEqual(found[0].code, E_INVALID_VALUE)
                    self.assertEqual(found[0].field, f"bridge.{key}")
                    self.assertIn("大于 0", found[0].message)
                    with self.assertRaises(ValidationError):
                        build_request(raw)

    def test_positive_fields_missing(self):
        for key in ("L", "b", "h", "E"):
            with self.subTest(key=key):
                raw = base_raw()
                del raw["bridge"][key]
                found = issues(raw)
                self.assertEqual([(i.field, i.code) for i in found], [(f"bridge.{key}", E_MISSING_FIELD)])

    def test_positive_fields_reject_non_numeric_and_non_finite(self):
        for key in ("L", "b", "h", "E"):
            # None / 缺省视为未填写；空白串在严格口径按“非数值”拒绝，表单口径仍视为未填（U-25）
            for missing in (None,):
                with self.subTest(key=key, missing=missing):
                    raw = base_raw()
                    raw["bridge"][key] = missing
                    found = issues(raw)
                    self.assertEqual([(i.field, i.code) for i in found], [(f"bridge.{key}", E_MISSING_FIELD)])
            for blank in ("", "   "):
                with self.subTest(key=key, blank=blank):
                    raw = base_raw()
                    raw["bridge"][key] = blank
                    found = issues(raw)
                    self.assertEqual([(i.field, i.code) for i in found], [(f"bridge.{key}", E_INVALID_VALUE)])
                    self.assertIn("必须是数值", found[0].message)
                    self.assertEqual(
                        [(i.field, i.code) for i in validate_form(raw)],
                        [(f"bridge.{key}", E_MISSING_FIELD)],
                    )
            for bad in ("abc", True, float("nan"), float("inf"), "NaN", "1e999", [1]):
                with self.subTest(key=key, value=bad):
                    raw = base_raw()
                    raw["bridge"][key] = bad
                    found = issues(raw)
                    self.assertEqual(len(found), 1)
                    self.assertEqual(found[0].code, E_INVALID_VALUE)
                    self.assertEqual(found[0].field, f"bridge.{key}")

    def test_nu_out_of_range_or_invalid(self):
        for bad in (-0.001, -1, 0.5, 0.500001, 1):
            with self.subTest(nu=bad):
                raw = base_raw()
                raw["bridge"]["nu"] = bad
                found = issues(raw)
                self.assertEqual(len(found), 1)
                self.assertEqual(found[0].code, E_INVALID_VALUE)
                self.assertEqual(found[0].field, "bridge.nu")
                self.assertIn("0 ≤ nu < 0.5", found[0].message)
        for bad in ("abc", True, float("nan"), float("inf"), [0.2]):
            with self.subTest(nu=bad):
                raw = base_raw()
                raw["bridge"]["nu"] = bad
                found = issues(raw)
                self.assertEqual([(i.field, i.code) for i in found], [("bridge.nu", E_INVALID_VALUE)])

    def test_continuous_is_unsupported_with_contract_code(self):
        raw = base_raw()
        raw["bridge"]["type"] = "continuous"
        found = issues(raw)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].code, E_UNSUPPORTED_TYPE)
        self.assertEqual(found[0].field, "bridge.type")
        self.assertIn("v1.1", found[0].message)

    def test_unknown_or_missing_type(self):
        raw = base_raw()
        raw["bridge"]["type"] = "truss"
        self.assertEqual(codes(raw), [E_INVALID_VALUE])
        raw = base_raw()
        del raw["bridge"]["type"]
        self.assertEqual(codes(raw), [E_MISSING_FIELD])

    def test_bridge_missing_or_wrong_type(self):
        raw = base_raw()
        del raw["bridge"]
        found = issues(raw)
        self.assertIn((("bridge"), E_MISSING_FIELD), [(i.field, i.code) for i in found])
        raw = base_raw()
        raw["bridge"] = ["not", "an", "object"]
        found = issues(raw)
        self.assertEqual([(i.field, i.code) for i in found], [("bridge", E_INVALID_VALUE)])

    def test_schema_version_must_be_1_0(self):
        raw = base_raw()
        raw["schema_version"] = "2.0"
        found = issues(raw)
        self.assertEqual([(i.field, i.code) for i in found], [("schema_version", E_INVALID_VALUE)])

    def test_non_object_root(self):
        for bad in ([], "text", 3, None):
            with self.subTest(bad=bad):
                found = issues(bad)
                self.assertEqual(found[0].code, "E_INVALID_JSON")


class TestCaseValidation(unittest.TestCase):
    def test_cases_empty_or_missing(self):
        raw = base_raw()
        raw["cases"] = []
        found = issues(raw)
        self.assertEqual([(i.field, i.code) for i in found], [("cases", E_MISSING_FIELD)])
        self.assertIn("至少", found[0].message)

        raw = base_raw()
        del raw["cases"]
        self.assertEqual([(i.field, i.code) for i in issues(raw)], [("cases", E_MISSING_FIELD)])

        raw = base_raw()
        raw["cases"] = {"id": "LC1"}
        self.assertEqual([(i.field, i.code) for i in issues(raw)], [("cases", E_INVALID_VALUE)])

    def test_case_item_not_object(self):
        raw = base_raw()
        raw["cases"] = ["LC1"]
        found = issues(raw)
        self.assertEqual([(i.field, i.code) for i in found], [("cases[0]", E_INVALID_VALUE)])

    def test_uniform_missing_q_and_non_positive_q(self):
        raw = base_raw()
        del raw["cases"][0]["q"]
        found = issues(raw)
        self.assertEqual([(i.field, i.code) for i in found], [("cases[0].q", E_MISSING_FIELD)])

        for bad in (0, 0.0, -1, -10000):
            with self.subTest(q=bad):
                raw = base_raw()
                raw["cases"][0]["q"] = bad
                found = issues(raw)
                self.assertEqual([(i.field, i.code) for i in found], [("cases[0].q", E_INVALID_VALUE)])
                self.assertIn("q", found[0].message)

        for bad in ("abc", "nan", float("nan"), float("inf"), True, [1]):
            with self.subTest(q=bad):
                raw = base_raw()
                raw["cases"][0]["q"] = bad
                found = issues(raw)
                self.assertEqual(found[0].code, E_INVALID_VALUE)
                self.assertEqual(found[0].field, "cases[0].q")

        for blank in ("", "  "):
            with self.subTest(q=blank):
                raw = base_raw()
                raw["cases"][0]["q"] = blank
                found = issues(raw)
                self.assertEqual([(i.field, i.code) for i in found], [("cases[0].q", E_INVALID_VALUE)])
                self.assertEqual(
                    [(i.field, i.code) for i in validate_form(raw)],
                    [("cases[0].q", E_MISSING_FIELD)],
                )

        raw = base_raw()
        raw["cases"][0]["q"] = None
        self.assertEqual([(i.field, i.code) for i in issues(raw)], [("cases[0].q", E_MISSING_FIELD)])

    def test_point_missing_P_or_x(self):
        raw = point_raw()
        del raw["cases"][0]["P"]
        found = issues(raw)
        self.assertEqual([(i.field, i.code) for i in found], [("cases[0].P", E_MISSING_FIELD)])

        raw = point_raw()
        del raw["cases"][0]["x"]
        found = issues(raw)
        self.assertEqual([(i.field, i.code) for i in found], [("cases[0].x", E_MISSING_FIELD)])

        raw = point_raw()
        raw["cases"][0]["P"] = ""
        self.assertEqual([(i.field, i.code) for i in issues(raw)], [("cases[0].P", E_INVALID_VALUE)])
        # 表单口径空白仍视为未填写（U-25）
        self.assertEqual([(i.field, i.code) for i in validate_form(raw)], [("cases[0].P", E_MISSING_FIELD)])

        # 两者都缺 → 两条问题都报出
        raw = point_raw()
        del raw["cases"][0]["P"]
        del raw["cases"][0]["x"]
        self.assertEqual(
            {(i.field, i.code) for i in issues(raw)},
            {("cases[0].P", E_MISSING_FIELD), ("cases[0].x", E_MISSING_FIELD)},
        )

    def test_point_non_positive_P(self):
        for bad in (0, -1, -100000):
            with self.subTest(P=bad):
                found = issues(point_raw(P=bad))
                self.assertEqual([(i.field, i.code) for i in found], [("cases[0].P", E_INVALID_VALUE)])

    def test_point_x_out_of_range(self):
        for bad in (-0.001, -1, 20.0001, 25, 100):
            with self.subTest(x=bad):
                found = issues(point_raw(x=bad))
                self.assertEqual([(i.field, i.code) for i in found], [("cases[0].x", E_INVALID_LOAD_X)])
                self.assertIn("超出梁长范围", found[0].message)

        found = issues(point_raw(x="abc"))
        self.assertEqual([(i.field, i.code) for i in found], [("cases[0].x", E_INVALID_VALUE)])

        # 非简支桥型同样以该桥型的 L 判定
        raw = point_raw(x=25.0)
        raw["bridge"]["type"] = "cantilever"
        self.assertEqual([(i.field, i.code) for i in issues(raw)], [("cases[0].x", E_INVALID_LOAD_X)])

    def test_kind_missing_or_invalid(self):
        raw = base_raw()
        del raw["cases"][0]["kind"]
        found = issues(raw)
        self.assertEqual([(i.field, i.code) for i in found], [("cases[0].kind", E_MISSING_FIELD)])

        raw = base_raw()
        raw["cases"][0]["kind"] = "distributed"
        found = issues(raw)
        self.assertEqual([(i.field, i.code) for i in found], [("cases[0].kind", E_INVALID_VALUE)])

    def test_id_rules(self):
        # 缺失 / 空
        for missing in (None, "", "   "):
            with self.subTest(missing=missing):
                raw = base_raw()
                if missing is None:
                    del raw["cases"][0]["id"]
                else:
                    raw["cases"][0]["id"] = missing
                found = issues(raw)
                self.assertIn(("cases[0].id", E_MISSING_FIELD), [(i.field, i.code) for i in found])

        # 格式不合法
        for bad in ("A" * 17, "LC 1", "工况1", "LC.1", "LC/1", "LC@1", 123, "LC\n1"):
            with self.subTest(bad=bad):
                raw = base_raw()
                raw["cases"][0]["id"] = bad
                found = issues(raw)
                self.assertEqual([(i.field, i.code) for i in found], [("cases[0].id", E_INVALID_VALUE)])

    def test_id_trailing_newline_and_whitespace_rejected(self):
        """D4-01：正则 $ 曾放行尾部换行 -> 改为 fullmatch，严格/表单口径均拒绝。"""
        for bad in ("LC1\n", "A" * 16 + "\n", "LC1\r", "LC1\r\n", " LC1", "LC1 ", "\tLC1"):
            with self.subTest(bad=bad):
                raw = base_raw()
                raw["cases"][0]["id"] = bad
                expected = [("cases[0].id", E_INVALID_VALUE)]
                self.assertEqual([(i.field, i.code) for i in issues(raw)], expected)
                self.assertEqual([(i.field, i.code) for i in validate_form(raw)], expected)
        # 边界：1 位与 16 位合法，且导出/--check/solve 均可用
        for good in ("A", "A" * 16):
            with self.subTest(good=good):
                raw = base_raw()
                raw["cases"][0]["id"] = good
                self.assertEqual(validate(raw), [])
                self.assertEqual(build_request(raw)["cases"][0]["id"], good)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            spec = tmp / "spec_id_newline.json"
            spec.write_text(json.dumps({
                "bridge": {"type": "simply_supported", "L": 20, "b": 0.3, "h": 0.8, "E": 3e10},
                "cases": [{"id": "LC1\n", "kind": "uniform", "q": 10000}],
            }), encoding="utf-8")
            out = tmp / "req.json"
            proc = run_cmd(["ui_params/req_cli.py", "--spec", str(spec), "--out", str(out)])
            self.assertEqual(proc.returncode, 2)
            self.assertIn("cases[0].id", proc.stderr)
            self.assertIn(E_INVALID_VALUE, proc.stderr)
            self.assertFalse(out.exists())

    def test_duplicate_case_ids(self):
        raw = base_raw()
        raw["cases"] = [
            {"id": "LC1", "kind": "uniform", "q": 10000.0},
            {"id": "LC2", "kind": "uniform", "q": 5000.0},
            {"id": "LC1", "kind": "point", "P": 1000.0, "x": 5.0},
        ]
        found = issues(raw)
        self.assertEqual([(i.field, i.code) for i in found], [("cases[2].id", E_INVALID_VALUE)])
        self.assertIn("重复", found[0].message)
        self.assertIn("LC1", found[0].message)
        self.assertIn("第 1 个工况", found[0].message)

    def test_name_must_be_text_when_present(self):
        raw = base_raw()
        raw["cases"][0]["name"] = 123
        found = issues(raw)
        self.assertEqual([(i.field, i.code) for i in found], [("cases[0].name", E_INVALID_VALUE)])

    def test_collects_multiple_issues_at_once(self):
        raw = {
            "schema_version": "1.0",
            "bridge": {"type": "simply_supported", "L": -1, "b": 0, "h": 0.8, "E": -3e10, "nu": 0.6},
            "cases": [],
            "solver": {"method": "fdm", "n_points": 3},
        }
        found = issues(raw)
        pairs = {(i.field, i.code) for i in found}
        self.assertEqual(
            pairs,
            {
                ("bridge.L", E_INVALID_VALUE),
                ("bridge.b", E_INVALID_VALUE),
                ("bridge.E", E_INVALID_VALUE),
                ("bridge.nu", E_INVALID_VALUE),
                ("cases", E_MISSING_FIELD),
                ("solver.method", E_INVALID_VALUE),
                ("solver.n_points", E_INVALID_VALUE),
            },
        )

    def test_invalid_point_still_reports_kind_and_id(self):
        raw = base_raw()
        raw["cases"] = [{"id": "LC9", "kind": "point", "P": 0, "x": 99}]
        self.assertEqual(
            {(i.field, i.code) for i in issues(raw)},
            {("cases[0].P", E_INVALID_VALUE), ("cases[0].x", E_INVALID_LOAD_X)},
        )


class TestSolverValidation(unittest.TestCase):
    def test_n_points_out_of_range(self):
        for bad in (4, 0, -1, 10002, 100000):
            with self.subTest(n_points=bad):
                raw = base_raw()
                raw["solver"]["n_points"] = bad
                found = issues(raw)
                self.assertEqual([(i.field, i.code) for i in found], [("solver.n_points", E_INVALID_VALUE)])

    def test_n_points_must_be_integer(self):
        for bad in (11.5, "11.5", "abc", True, [11]):
            with self.subTest(n_points=bad):
                raw = base_raw()
                raw["solver"]["n_points"] = bad
                found = issues(raw)
                self.assertEqual([(i.field, i.code) for i in found], [("solver.n_points", E_INVALID_VALUE)])

    def test_method_invalid_or_solver_wrong_type(self):
        raw = base_raw()
        raw["solver"]["method"] = "fdm"
        found = issues(raw)
        self.assertEqual([(i.field, i.code) for i in found], [("solver.method", E_INVALID_VALUE)])

        raw = base_raw()
        raw["solver"] = ["analytic"]
        found = issues(raw)
        self.assertEqual([(i.field, i.code) for i in found], [("solver", E_INVALID_VALUE)])


class TestCommandLine(unittest.TestCase):
    def test_list_presets(self):
        proc = run_cmd(["ui_params/req_cli.py", "--list-presets"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for name in presets.PRESETS:
            self.assertIn(name, proc.stdout)

    def test_presets_export_and_solver_accepts(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for name in presets.PRESETS:
                with self.subTest(preset=name):
                    out = tmp / f"req_{name}.json"
                    proc = run_cmd(["ui_params/req_cli.py", "--preset", name, "--out", str(out)])
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    self.assertIn("[OK]", proc.stdout)
                    self.assertTrue(out.exists())
                    req = json.loads(out.read_text(encoding="utf-8"))
                    self.assertEqual(req, build_request(presets.preset_raw(name)))

                    res_path = tmp / f"res_{name}.json"
                    solved = run_cmd([
                        "model_solver/solve.py", "--in", str(out), "--out", str(res_path),
                    ])
                    self.assertEqual(solved.returncode, 0, solved.stderr)
                    res = json.loads(res_path.read_text(encoding="utf-8"))
                    self.assertTrue(res["ok"])
                    self.assertEqual(len(res["results"]), len(req["cases"]))
                    self.assertTrue(all(r["ok"] for r in res["results"]))

    def test_invalid_spec_exits_2_and_writes_nothing(self):
        raw = base_raw()
        raw["bridge"]["L"] = -1.0
        raw["cases"] = []
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            spec = tmp / "spec.json"
            spec.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
            out = tmp / "req.json"
            proc = run_cmd(["ui_params/req_cli.py", "--spec", str(spec), "--out", str(out)])
            self.assertEqual(proc.returncode, 2)
            self.assertFalse(out.exists())
            self.assertIn("校验失败", proc.stderr)
            self.assertIn("bridge.L", proc.stderr)
            self.assertIn("cases", proc.stderr)

    def test_bad_json_spec_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            spec = tmp / "bad.json"
            spec.write_text("{not json", encoding="utf-8")
            out = tmp / "req.json"
            proc = run_cmd(["ui_params/req_cli.py", "--spec", str(spec), "--out", str(out)])
            self.assertEqual(proc.returncode, 2)
            self.assertFalse(out.exists())
            self.assertIn("不是合法的 JSON", proc.stderr)

    def test_check_fixture_passes(self):
        proc = run_cmd(["ui_params/req_cli.py", "--check", "fixtures/req_simple_uniform.json"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("校验通过", proc.stdout)

    def test_check_invalid_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = base_raw()
            raw["bridge"]["nu"] = 0.5
            path = Path(tmp) / "req.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            proc = run_cmd(["ui_params/req_cli.py", "--check", str(path)])
            self.assertEqual(proc.returncode, 2)
            self.assertIn("bridge.nu", proc.stderr)


class TestExtremeInputRobustness(unittest.TestCase):
    """BUG-024：极大整数 / 超长数字串 / 深层 JSON / 全角数字不得导致崩溃（中文报错 + 退出码 2）。"""

    def test_huge_integer_rejected_without_overflow(self):
        raw = base_raw()
        raw["bridge"]["L"] = 10 ** 400
        raw["bridge"]["nu"] = -(10 ** 400)
        raw["cases"][0]["q"] = 10 ** 400
        for label, checker in (("strict", validate), ("form", validate_form)):
            with self.subTest(mode=label):
                found = checker(raw)
                pairs = {(i.field, i.code) for i in found}
                self.assertEqual(
                    pairs,
                    {
                        ("bridge.L", E_INVALID_VALUE),
                        ("bridge.nu", E_INVALID_VALUE),
                        ("cases[0].q", E_INVALID_VALUE),
                    },
                )
                self.assertTrue(all("有限数值" in i.message for i in found))

    def test_oversized_integer_string_for_n_points_rejected(self):
        raw = base_raw()
        raw["solver"]["n_points"] = "9" * 5000
        for label, checker in (("strict", validate), ("form", validate_form)):
            with self.subTest(mode=label):
                found = checker(raw)
                self.assertEqual(
                    [(i.field, i.code) for i in found],
                    [("solver.n_points", E_INVALID_VALUE)],
                )

    def test_unicode_digits_not_treated_as_numbers_in_form_mode(self):
        self.assertEqual(validator.parse_number("１００００"), (None, "not_number"))
        self.assertEqual(validator.parse_number("١٠٠٠٠"), (None, "not_number"))
        self.assertEqual(validator.parse_number("10000"), (10000.0, None))

        raw = base_raw()
        raw["bridge"]["L"] = "２０"
        raw["cases"][0]["q"] = "１００００"
        raw["solver"]["n_points"] = "１１"
        found = validate_form(raw)
        self.assertEqual(
            {(i.field, i.code) for i in found},
            {
                ("bridge.L", E_INVALID_VALUE),
                ("cases[0].q", E_INVALID_VALUE),
                ("solver.n_points", E_INVALID_VALUE),
            },
        )

    def test_cli_huge_values_exit_2_report_written_and_no_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            bad = base_raw()
            bad["bridge"]["L"] = 10 ** 400
            spec = tmp / "huge_int.json"
            spec.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")

            out = tmp / "req.json"
            out.write_text('{"sentinel": true}\n', encoding="utf-8")
            report = tmp / "report.json"
            proc = run_cmd([
                "ui_params/req_cli.py", "--spec", str(spec),
                "--out", str(out), "--report", str(report),
            ])
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertNotIn("Traceback", proc.stderr + proc.stdout)
            self.assertIn("[E_INVALID_VALUE]", proc.stderr)
            self.assertIn("bridge.L", proc.stderr)
            self.assertEqual(out.read_text(encoding="utf-8"), '{"sentinel": true}\n')
            payload = json.loads(report.read_text(encoding="utf-8"))
            self.assertFalse(payload["ok"])
            self.assertEqual(payload["exit_code"], 2)
            self.assertEqual(payload["issues"][0]["field"], "bridge.L")
            self.assertEqual(payload["issues"][0]["code"], E_INVALID_VALUE)

            report_check = tmp / "report_check.json"
            proc = run_cmd([
                "ui_params/req_cli.py", "--check", str(spec), "--report", str(report_check),
            ])
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertNotIn("Traceback", proc.stderr + proc.stdout)
            self.assertIn("[E_INVALID_VALUE]", proc.stderr)
            self.assertFalse(json.loads(report_check.read_text(encoding="utf-8"))["ok"])

            # 表单路径：超长数字字符串 n_points + 全角数字 q
            bad2 = base_raw()
            bad2["solver"]["n_points"] = "9" * 5000
            bad2["cases"][0]["q"] = "１００００"
            spec2 = tmp / "huge_strings.json"
            spec2.write_text(json.dumps(bad2, ensure_ascii=False), encoding="utf-8")
            out2 = tmp / "req2.json"
            proc = run_cmd([
                "ui_params/req_cli.py", "--spec", str(spec2), "--out", str(out2),
            ])
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertNotIn("Traceback", proc.stderr + proc.stdout)
            self.assertIn("[E_INVALID_VALUE]", proc.stderr)
            self.assertIn("solver.n_points", proc.stderr)
            self.assertIn("cases[0].q", proc.stderr)
            self.assertFalse(out2.exists())

    def test_cli_unparseable_deep_or_oversized_json_exits_2_invalid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            deep = tmp / "deep.json"
            deep.write_text("[" * 10000 + "]" * 10000, encoding="utf-8")
            out = tmp / "req.json"
            report = tmp / "report.json"
            proc = run_cmd([
                "ui_params/req_cli.py", "--spec", str(deep),
                "--out", str(out), "--report", str(report),
            ])
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertNotIn("Traceback", proc.stderr + proc.stdout)
            self.assertIn("[E_INVALID_JSON]", proc.stderr)
            self.assertFalse(out.exists())
            payload = json.loads(report.read_text(encoding="utf-8"))
            self.assertFalse(payload["ok"])
            self.assertEqual(payload["exit_code"], 2)
            self.assertEqual(payload["issues"][0]["code"], E_INVALID_JSON)
            self.assertEqual(payload["issues"][0]["field"], "")

            report_check = tmp / "report_check.json"
            proc = run_cmd([
                "ui_params/req_cli.py", "--check", str(deep), "--report", str(report_check),
            ])
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertNotIn("Traceback", proc.stderr + proc.stdout)
            self.assertIn("[E_INVALID_JSON]", proc.stderr)
            self.assertEqual(
                json.loads(report_check.read_text(encoding="utf-8"))["issues"][0]["code"],
                E_INVALID_JSON,
            )

            # 超过 Python int 字符串转换上限的 JSON 整数字面量（json.loads 抛 ValueError）
            text = json.dumps(base_raw(), ensure_ascii=False).replace('"L": 20.0', '"L": ' + "9" * 5000)
            huge_literal = tmp / "huge_literal.json"
            huge_literal.write_text(text, encoding="utf-8")
            proc = run_cmd(["ui_params/req_cli.py", "--spec", str(huge_literal), "--out", str(out)])
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertNotIn("Traceback", proc.stderr + proc.stdout)
            self.assertIn("[E_INVALID_JSON]", proc.stderr)
            self.assertFalse(out.exists())


class TestReportWriteFailure(unittest.TestCase):
    """D4-03：--report 写出失败（含校验/读文件失败分支）统一退出码 3。"""

    @staticmethod
    def _blocked_report(tmp: Path) -> Path:
        # 父路径是普通文件：write_json 的 mkdir(parents=True) 必抛 OSError（跨平台）
        blocker = tmp / "blocked"
        blocker.write_text("not a directory", encoding="utf-8")
        return blocker / "report.json"

    def test_report_write_failure_returns_exit_code_3(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            report = self._blocked_report(tmp)

            good_spec = tmp / "good_spec.json"
            good_spec.write_text(json.dumps(base_raw(), ensure_ascii=False), encoding="utf-8")
            bad_raw = base_raw()
            bad_raw["bridge"]["L"] = -1.0
            bad_spec = tmp / "bad_spec.json"
            bad_spec.write_text(json.dumps(bad_raw, ensure_ascii=False), encoding="utf-8")
            bad_req = tmp / "bad_req.json"
            bad_req.write_text(json.dumps(bad_raw, ensure_ascii=False), encoding="utf-8")
            good_req = tmp / "good_req.json"
            good_req.write_text(json.dumps(base_raw(), ensure_ascii=False), encoding="utf-8")

            # --check 合法 + 报告写失败：退出码 3，不打印 [OK]
            proc = run_cmd([
                "ui_params/req_cli.py", "--check", str(good_req), "--report", str(report),
            ])
            self.assertEqual(proc.returncode, 3, proc.stderr)
            self.assertIn("写出报告", proc.stderr)
            self.assertNotIn("[OK]", proc.stdout)

            # --check 非法 + 报告写失败：退出码 3（原为 2），校验问题与报告错误均保留
            proc = run_cmd([
                "ui_params/req_cli.py", "--check", str(bad_req), "--report", str(report),
            ])
            self.assertEqual(proc.returncode, 3, proc.stderr)
            self.assertIn("校验未通过", proc.stderr)
            self.assertIn("bridge.L", proc.stderr)
            self.assertIn("写出报告", proc.stderr)

            # --spec 非法 + 报告写失败：退出码 3，req.json 不生成/不覆盖
            out = tmp / "out_req.json"
            out.write_text('{"sentinel": true}\n', encoding="utf-8")
            proc = run_cmd([
                "ui_params/req_cli.py", "--spec", str(bad_spec), "--out", str(out),
                "--report", str(report),
            ])
            self.assertEqual(proc.returncode, 3, proc.stderr)
            self.assertIn("[校验失败]", proc.stderr)
            self.assertIn("bridge.L", proc.stderr)
            self.assertIn("写出报告", proc.stderr)
            self.assertEqual(out.read_text(encoding="utf-8"), '{"sentinel": true}\n')

            # --spec 读文件失败（缺文件）+ 报告写失败：退出码 3
            proc = run_cmd([
                "ui_params/req_cli.py", "--spec", str(tmp / "no_such.json"), "--out", str(out),
                "--report", str(report),
            ])
            self.assertEqual(proc.returncode, 3, proc.stderr)
            self.assertIn("无法读取文件", proc.stderr)
            self.assertIn("写出报告", proc.stderr)

            # --spec 合法 + 报告写失败：req.json 已写出，报告失败如实返回 3
            out_ok = tmp / "out_ok.json"
            proc = run_cmd([
                "ui_params/req_cli.py", "--spec", str(good_spec), "--out", str(out_ok),
                "--report", str(report),
            ])
            self.assertEqual(proc.returncode, 3, proc.stderr)
            self.assertIn("写出报告", proc.stderr)
            self.assertNotIn("[OK]", proc.stdout)
            self.assertTrue(out_ok.exists())
            self.assertEqual(validate(json.loads(out_ok.read_text(encoding="utf-8"))), [])


class TestExamples(unittest.TestCase):
    EXAMPLES = ROOT / "ui_params" / "examples"

    def load(self, name):
        return json.loads((self.EXAMPLES / name).read_text(encoding="utf-8"))

    def test_valid_examples_run_through_solver(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for name in ("valid_cantilever_tip.json", "valid_boundary.json"):
                with self.subTest(example=name):
                    raw = self.load(name)
                    self.assertEqual(validate(raw), [])
                    out = tmp / ("req_" + name)
                    res = tmp / ("res_" + name)
                    export = run_cmd(["ui_params/req_cli.py", "--spec", str(self.EXAMPLES / name), "--out", str(out)])
                    self.assertEqual(export.returncode, 0, export.stderr)
                    solved = run_cmd(["model_solver/solve.py", "--in", str(out), "--out", str(res)])
                    self.assertEqual(solved.returncode, 0, solved.stderr)
                    payload = json.loads(res.read_text(encoding="utf-8"))
                    self.assertTrue(payload["ok"])
                    self.assertTrue(all(r["ok"] for r in payload["results"]))

    def test_invalid_example_reports_all_expected_rules(self):
        raw = self.load("invalid_multi_errors.json")
        found = issues(raw)
        pairs = {(i.field, i.code) for i in found}
        self.assertEqual(
            pairs,
            {
                ("bridge.type", E_UNSUPPORTED_TYPE),
                ("bridge.nu", E_INVALID_VALUE),
                ("cases[0].q", E_INVALID_VALUE),
                ("cases[1].id", E_INVALID_VALUE),
                ("cases[1].x", E_INVALID_LOAD_X),
                ("solver.n_points", E_INVALID_VALUE),
            },
        )
        # 问题清单一次性全部给出，且不生成 req.json
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "req.json"
            proc = run_cmd(["ui_params/req_cli.py", "--spec", str(self.EXAMPLES / "invalid_multi_errors.json"), "--out", str(out)])
            self.assertEqual(proc.returncode, 2)
            self.assertFalse(out.exists())
            self.assertIn("共 6 项问题", proc.stderr)


def http_request(url, payload=None, raw_body=None, method=None):
    if raw_body is not None:
        data = raw_body
    elif payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    else:
        data = None
    request = urllib.request.Request(url, data=data, method=method or ("POST" if data is not None else "GET"))
    if data is not None:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return response.status, response.headers.get("Content-Type", ""), response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers.get("Content-Type", ""), exc.read()


class TestWebUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.tmp_path = Path(cls._tmp.name)
        cls.output_path = cls.tmp_path / "out" / "req.json"
        cls.server = param_ui.make_server("127.0.0.1", 0, output_path=cls.output_path)
        cls.port = cls.server.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        cls._tmp.cleanup()

    def test_index_page(self):
        status, ctype, body = http_request(self.base + "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", ctype)
        html = body.decode("utf-8")
        self.assertIn("参数与工况设置", html)
        self.assertIn("bridge.type", html)
        self.assertIn("/api/export", html)

    def test_bootstrap_contains_fields_and_placeholder(self):
        status, ctype, body = http_request(self.base + "/api/bootstrap")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        data = json.loads(body.decode("utf-8"))
        keys = [f["key"] for f in data["bridge_fields"]]
        self.assertEqual(keys, ["L", "b", "h", "E", "nu"])
        types = {t["value"]: t for t in data["bridge_types"]}
        self.assertTrue(types["simply_supported"]["enabled"])
        self.assertTrue(types["cantilever"]["enabled"])
        self.assertFalse(types["continuous"]["enabled"])
        self.assertIn("simple_uniform", data["presets"])
        placeholder = data["placeholder"]
        self.assertTrue(placeholder["ok"])
        self.assertEqual(placeholder["source"], "fixtures/res_simple_uniform.json")
        self.assertAlmostEqual(placeholder["extrema"]["M_max"], 500000.0)

    def test_fixture_result_endpoint(self):
        status, _, body = http_request(self.base + "/api/fixture-result")
        self.assertEqual(status, 200)
        data = json.loads(body.decode("utf-8"))
        self.assertTrue(data["ok"])
        self.assertEqual(set(data["extrema"]), {
            "M_max", "M_max_x", "M_min", "M_min_x", "V_max", "V_min",
            "w_max", "w_max_x", "sigma_max",
        })

    def test_presets_endpoint(self):
        status, ctype, body = http_request(self.base + "/api/presets")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        data = json.loads(body.decode("utf-8"))
        self.assertEqual(set(data), set(presets.PRESETS))
        for name, item in data.items():
            with self.subTest(preset=name):
                self.assertEqual(item["title"], presets.PRESETS[name]["title"])
                self.assertEqual(item["description"], presets.PRESETS[name]["description"])
                self.assertEqual(item["raw"], presets.preset_raw(name))

    def test_validate_valid_and_invalid(self):
        raw = presets.preset_raw("combo")
        status, _, body = http_request(self.base + "/api/validate", payload=raw)
        self.assertEqual(status, 200)
        data = json.loads(body.decode("utf-8"))
        self.assertTrue(data["ok"])
        self.assertEqual(data["req"], build_request(raw))
        self.assertEqual(data["issues"], [])

        bad = base_raw()
        bad["cases"] = [{"id": "LC1", "kind": "point", "P": 1000.0, "x": 25.0}]
        status, _, body = http_request(self.base + "/api/validate", payload=bad)
        self.assertEqual(status, 200)
        data = json.loads(body.decode("utf-8"))
        self.assertFalse(data["ok"])
        self.assertIsNone(data["req"])
        self.assertEqual(data["issues"][0]["code"], E_INVALID_LOAD_X)
        self.assertEqual(data["issues"][0]["field"], "cases[0].x")
        self.assertIn("超出梁长范围", data["issues"][0]["message"])

    def test_export_invalid_writes_nothing(self):
        if self.output_path.exists():
            self.output_path.unlink()
        bad = base_raw()
        bad["bridge"]["L"] = 0
        status, _, body = http_request(self.base + "/api/export", payload=bad)
        self.assertEqual(status, 200)
        data = json.loads(body.decode("utf-8"))
        self.assertFalse(data["ok"])
        self.assertEqual(data["issues"][0]["field"], "bridge.L")
        self.assertFalse(self.output_path.exists())

    def test_export_valid_writes_req_and_solver_accepts(self):
        raw = presets.preset_raw("combo")
        status, _, body = http_request(self.base + "/api/export", payload=raw)
        self.assertEqual(status, 200)
        data = json.loads(body.decode("utf-8"))
        self.assertTrue(data["ok"], data)
        self.assertEqual(data["req"], build_request(raw))
        self.assertTrue(self.output_path.exists())
        written = json.loads(self.output_path.read_text(encoding="utf-8"))
        self.assertEqual(written, build_request(raw))

        res_path = self.tmp_path / "res_combo.json"
        proc = run_cmd(["model_solver/solve.py", "--in", str(self.output_path), "--out", str(res_path)])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        res = json.loads(res_path.read_text(encoding="utf-8"))
        self.assertTrue(res["ok"])
        self.assertEqual([r["case_id"] for r in res["results"]], ["LC1", "LC2", "LC3", "LC4"])

    def test_malformed_and_unknown(self):
        status, _, body = http_request(self.base + "/api/export", raw_body=b"{bad json", method="POST")
        self.assertEqual(status, 400)
        data = json.loads(body.decode("utf-8"))
        self.assertFalse(data["ok"])
        self.assertEqual(data["issues"][0]["code"], "E_INVALID_JSON")
        self.assertIn("不是合法 JSON", data["issues"][0]["message"])

        status, _, _ = http_request(self.base + "/api/not-exist", payload={})
        self.assertEqual(status, 404)
        status, _, _ = http_request(self.base + "/nope")
        self.assertEqual(status, 404)

    def test_extreme_inputs_do_not_crash_server(self):
        # 极大整数 + 超长数字串 n_points：返回校验问题而非连接中断/500
        raw = base_raw()
        raw["bridge"]["L"] = 10 ** 400
        raw["solver"]["n_points"] = "9" * 5000
        status, _, body = http_request(self.base + "/api/validate", payload=raw)
        self.assertEqual(status, 200)
        data = json.loads(body.decode("utf-8"))
        self.assertFalse(data["ok"])
        pairs = {(i["field"], i["code"]) for i in data["issues"]}
        self.assertEqual(
            pairs,
            {("bridge.L", E_INVALID_VALUE), ("solver.n_points", E_INVALID_VALUE)},
        )

        # 深层嵌套 JSON：400 + E_INVALID_JSON，不崩溃
        status, _, body = http_request(
            self.base + "/api/validate",
            raw_body=("[" * 10000 + "]" * 10000).encode("utf-8"),
            method="POST",
        )
        self.assertEqual(status, 400)
        data = json.loads(body.decode("utf-8"))
        self.assertFalse(data["ok"])
        self.assertEqual(data["issues"][0]["code"], E_INVALID_JSON)


class TestStrictCheckMatchesSolver(unittest.TestCase):
    """issue #7：validate() / --check 与 model_solver/solve.py 入口校验严格一致。"""

    def test_missing_or_non_string_schema_version_rejected(self):
        # 缺失 / null / 数值 / 其它字符串：一律 E_INVALID_VALUE（与 solve.py 一致）
        raw = base_raw()
        del raw["schema_version"]
        self.assertEqual(
            [(i.field, i.code) for i in validate(raw)],
            [("schema_version", E_INVALID_VALUE)],
        )
        for bad in (None, 1.0, 1, "2.0"):
            with self.subTest(schema_version=bad):
                raw = base_raw()
                raw["schema_version"] = bad
                found = validate(raw)
                self.assertEqual([(i.field, i.code) for i in found], [("schema_version", E_INVALID_VALUE)])
                self.assertIn('"1.0"', found[0].message)

        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            req_path = tmp / "req_missing_schema.json"
            raw = base_raw()
            del raw["schema_version"]
            req_path.write_text(json.dumps(raw), encoding="utf-8")

            # --check：退出码 2，不写文件，报 E_INVALID_VALUE
            proc = run_cmd(["ui_params/req_cli.py", "--check", str(req_path)])
            self.assertEqual(proc.returncode, 2)
            self.assertIn("schema_version", proc.stderr)
            self.assertIn(E_INVALID_VALUE, proc.stderr)

            # solve.py 对同一请求同样是退出码 2 + E_INVALID_VALUE，确认口径一致
            out = tmp / "res.json"
            solved = run_cmd(["model_solver/solve.py", "--in", str(req_path), "--out", str(out)])
            self.assertEqual(solved.returncode, 2)
            payload = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(payload["error"]["code"], E_INVALID_VALUE)

            # 表单路径仍宽松：缺省 schema_version 由 build_request 补 "1.0"
            self.assertEqual(validate_form(raw), [])
            self.assertEqual(build_request(raw)["schema_version"], "1.0")

    def test_n_points_strict_int_only_and_form_normalizes(self):
        # 严格路径只接受 int：bool、整值 float 11.0、字符串、越界值均拒绝
        for bad in (11.0, 101.0, True, False, "11", "11.5", 11.5, None, [], 3):
            with self.subTest(n_points=bad):
                raw = base_raw()
                raw["solver"]["n_points"] = bad
                found = validate(raw)
                self.assertEqual([(i.field, i.code) for i in found], [("solver.n_points", E_INVALID_VALUE)])
        raw = base_raw()
        raw["solver"]["n_points"] = 11
        self.assertEqual(validate(raw), [])

        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            req_path = tmp / "req_float_n.json"
            raw = base_raw()
            raw["solver"]["n_points"] = 11.0
            req_path.write_text(json.dumps(raw), encoding="utf-8")

            proc = run_cmd(["ui_params/req_cli.py", "--check", str(req_path)])
            self.assertEqual(proc.returncode, 2)
            self.assertIn("solver.n_points", proc.stderr)
            self.assertIn(E_INVALID_VALUE, proc.stderr)

            out = tmp / "res.json"
            solved = run_cmd(["model_solver/solve.py", "--in", str(req_path), "--out", str(out)])
            self.assertEqual(solved.returncode, 2)
            payload = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(payload["error"]["code"], E_INVALID_VALUE)

        # 界面/表单路径保留宽松解析：11.0 / "11" 规范化为 int 11，不改变交互
        for form_value in (11.0, "11"):
            with self.subTest(form_n_points=form_value):
                raw = base_raw()
                raw["solver"]["n_points"] = form_value
                self.assertEqual(validate_form(raw), [])
                built = build_request(raw)
                self.assertEqual(built["solver"]["n_points"], 11)
                self.assertIsInstance(built["solver"]["n_points"], int)

    def test_numeric_strings_rejected_strict_and_match_solver(self):
        """issue #26（BUG-002）：严格口径只接受 JSON 数值，数字字符串与 solve.py 一致拒绝。"""
        def with_field(field, value):
            raw = point_raw() if field in ("cases[0].P", "cases[0].x") else base_raw()
            if field.startswith("bridge."):
                raw["bridge"][field.split(".")[1]] = value
            elif field == "cases[0].q":
                raw["cases"][0]["q"] = value
            elif field == "cases[0].P":
                raw["cases"][0]["P"] = value
            else:
                raw["cases"][0]["x"] = value
            return raw

        cases = [
            ("bridge.L", "20"),
            ("bridge.b", "0.3"),
            ("bridge.h", "0.8"),
            ("bridge.E", "3e10"),
            ("bridge.nu", "0.2"),
            ("cases[0].q", "10000"),
            ("cases[0].q", " 10000 "),
            ("cases[0].q", "1e4"),
            ("cases[0].P", "100000"),
            ("cases[0].x", "10"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for idx, (field, text) in enumerate(cases):
                with self.subTest(field=field, value=text):
                    raw = with_field(field, text)
                    # 严格口径：只报该字段 E_INVALID_VALUE；build_request(strict=True) 拒绝
                    found = validate(raw)
                    self.assertEqual([(i.field, i.code) for i in found], [(field, E_INVALID_VALUE)])
                    self.assertIn("必须是数值", found[0].message)
                    with self.assertRaises(ValidationError):
                        build_request(raw, strict=True)

                    # 严格口径 --check 与 solve.py 对同一请求行为一致（退出码 2 + E_INVALID_VALUE）
                    req_path = tmp / f"str_{idx}.json"
                    req_path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
                    proc = run_cmd(["ui_params/req_cli.py", "--check", str(req_path)])
                    self.assertEqual(proc.returncode, 2, proc.stdout)
                    self.assertIn(field, proc.stderr)
                    self.assertIn(E_INVALID_VALUE, proc.stderr)

                    res_path = tmp / f"res_{idx}.json"
                    solved = run_cmd([
                        "model_solver/solve.py", "--in", str(req_path), "--out", str(res_path),
                    ])
                    self.assertEqual(solved.returncode, 2)
                    payload = json.loads(res_path.read_text(encoding="utf-8"))
                    err = payload.get("error") or next(
                        r.get("error") for r in payload.get("results", []) if not r.get("ok")
                    )
                    # x 为非数值时 solve.py 沿用 E_INVALID_LOAD_X（契约 U-17 中 ui_params 报 E_INVALID_VALUE）
                    expected = (E_INVALID_LOAD_X,) if field == "cases[0].x" else (E_INVALID_VALUE,)
                    self.assertIn(err["code"], expected)

                    # 界面/表单路径仍宽松：数字字符串解析为数值并规范化，不改变交互
                    self.assertEqual(validate_form(raw), [])
                    built = build_request(raw)
                    self.assertIsInstance(built["bridge"]["L"], float)
                    if field in ("cases[0].P", "cases[0].x"):
                        self.assertIsInstance(built["cases"][0]["P"], float)
                        self.assertIsInstance(built["cases"][0]["x"], float)
                    else:
                        self.assertIsInstance(built["cases"][0]["q"], float)

    def test_form_spec_path_accepts_numeric_strings_while_check_rejects(self):
        """同一份字符串数值表单：--spec 宽松导出成功，--check 严格拒绝全部 8 个数值字段。"""
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            raw = {
                "schema_version": "1.0",
                "bridge": {"type": "simply_supported", "L": "20", "b": "0.3", "h": "0.8", "E": "3e10", "nu": "0.2"},
                "cases": [
                    {"id": "LC1", "kind": "uniform", "q": "10000"},
                    {"id": "LC2", "kind": "point", "P": "100000", "x": "10"},
                ],
                "solver": {"method": "analytic", "n_points": 21},
            }
            spec_path = tmp / "form_strings.json"
            spec_path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")

            # 表单路径：导出成功，req.json 全为 JSON 数值且可被 solver 接受
            out_path = tmp / "req.json"
            proc = run_cmd(["ui_params/req_cli.py", "--spec", str(spec_path), "--out", str(out_path)])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            req = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(req["bridge"]["L"], 20.0)
            self.assertEqual(req["bridge"]["E"], 3.0e10)
            self.assertEqual(req["cases"][0]["q"], 10000.0)
            self.assertEqual(req["cases"][1]["P"], 100000.0)
            self.assertEqual(req["cases"][1]["x"], 10.0)
            self.assertEqual(req["solver"]["n_points"], 21)
            self.assertEqual(validate(req), [])
            solved = run_cmd([
                "model_solver/solve.py", "--in", str(out_path), "--out", str(tmp / "res.json"),
            ])
            self.assertEqual(solved.returncode, 0, solved.stderr)

            # 严格 --check 同一份原始字符串表单：退出码 2，逐字段列出 8 项 E_INVALID_VALUE
            proc = run_cmd(["ui_params/req_cli.py", "--check", str(spec_path)])
            self.assertEqual(proc.returncode, 2)
            for field in (
                "bridge.L", "bridge.b", "bridge.h", "bridge.E", "bridge.nu",
                "cases[0].q", "cases[1].P", "cases[1].x",
            ):
                self.assertIn(field, proc.stderr)
            self.assertEqual(proc.stderr.count(E_INVALID_VALUE), 8)

    def test_blank_nu_and_null_or_blank_method_rejected_strict_like_solver(self):
        """D4-02：严格口径不再把 nu 空白串、method null/空白串静默视为缺省。"""
        cases = [
            ("bridge.nu", "   ", lambda raw: raw["bridge"].__setitem__("nu", "   ")),
            ("bridge.nu", "", lambda raw: raw["bridge"].__setitem__("nu", "")),
            ("solver.method", None, lambda raw: raw["solver"].__setitem__("method", None)),
            ("solver.method", "   ", lambda raw: raw["solver"].__setitem__("method", "   ")),
            ("solver.method", "", lambda raw: raw["solver"].__setitem__("method", "")),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for idx, (field, bad, change) in enumerate(cases):
                with self.subTest(field=field, value=bad):
                    raw = base_raw()
                    change(raw)
                    # 严格口径：报 E_INVALID_VALUE（与 solve.py 同因同码）
                    found = validate(raw)
                    self.assertEqual([(i.field, i.code) for i in found], [(field, E_INVALID_VALUE)])
                    # 表单口径保留宽松：nu 空白省略、method 空白取默认 analytic
                    self.assertEqual(validate_form(raw), [])
                    built = build_request(raw)
                    if field == "bridge.nu":
                        self.assertNotIn("nu", built["bridge"])
                    else:
                        self.assertEqual(built["solver"]["method"], "analytic")

                    # --check 与 solve.py 对同一请求均退出码 2 + E_INVALID_VALUE
                    req_path = tmp / f"bad_{idx}.json"
                    req_path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
                    proc = run_cmd(["ui_params/req_cli.py", "--check", str(req_path)])
                    self.assertEqual(proc.returncode, 2, proc.stdout)
                    self.assertIn(field, proc.stderr)
                    self.assertIn(E_INVALID_VALUE, proc.stderr)

                    res_path = tmp / f"res_{idx}.json"
                    solved = run_cmd([
                        "model_solver/solve.py", "--in", str(req_path), "--out", str(res_path),
                    ])
                    self.assertEqual(solved.returncode, 2)
                    payload = json.loads(res_path.read_text(encoding="utf-8"))
                    self.assertEqual(payload["error"]["code"], E_INVALID_VALUE)

            # nu = null 两侧都按“省略”通过
            raw = base_raw()
            raw["bridge"]["nu"] = None
            self.assertEqual(validate(raw), [])
            null_req = tmp / "nu_null.json"
            null_req.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
            proc = run_cmd(["ui_params/req_cli.py", "--check", str(null_req)])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            solved = run_cmd([
                "model_solver/solve.py", "--in", str(null_req), "--out", str(tmp / "res_null.json"),
            ])
            self.assertEqual(solved.returncode, 0, solved.stderr)

            # 表单路径的宽松规范化结果（空白 nu 省略 / null method 取默认）可被 solve 接受
            raw = base_raw()
            raw["bridge"]["nu"] = "   "
            raw["solver"]["method"] = None
            form_req = tmp / "form_normalized.json"
            form_req.write_text(
                json.dumps(build_request(raw), ensure_ascii=False), encoding="utf-8"
            )
            self.assertEqual(validate(json.loads(form_req.read_text(encoding="utf-8"))), [])
            solved = run_cmd([
                "model_solver/solve.py", "--in", str(form_req), "--out", str(tmp / "res_form.json"),
            ])
            self.assertEqual(solved.returncode, 0, solved.stderr)


class TestD3IntegrationSupport(unittest.TestCase):
    """D3 主窗口集成支持（Issue #6 路线 A / R-002）：元数据、结构化报告、id→name 映射（R-003）。"""

    def test_form_spec_export_matches_single_source(self):
        proc = run_cmd(["ui_params/req_cli.py", "--form-spec"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["schema_version"], "1.0")
        self.assertEqual(data["bridge_types"], form_spec.BRIDGE_TYPES)
        self.assertEqual(data["bridge_fields"], form_spec.BRIDGE_FIELDS)
        self.assertEqual(data["case_kinds"], form_spec.CASE_KINDS)
        self.assertEqual(data["case_fields"], form_spec.CASE_FIELDS)
        self.assertEqual(data["solver_methods"], form_spec.SOLVER_METHODS)
        self.assertEqual(data["solver_limits"], form_spec.SOLVER_LIMITS)
        self.assertEqual(data["default_preset"], presets.DEFAULT_PRESET)
        # 连续梁置灰提示、n_points 范围与缺省值必须随元数据下发给 Qt 表单
        continuous = next(t for t in data["bridge_types"] if t["value"] == "continuous")
        self.assertFalse(continuous["enabled"])
        self.assertIn("v1.1", continuous["label"])
        self.assertEqual(data["solver_limits"]["n_points_min"], 5)
        self.assertEqual(data["solver_limits"]["n_points_max"], 10001)
        self.assertEqual(data["solver_limits"]["n_points_default"], 101)
        self.assertEqual(set(data["presets"]), set(presets.PRESETS))
        self.assertEqual(data["presets"]["combo"]["raw"], presets.preset_raw("combo"))
        self.assertIn("validate_export", data["cli"])
        self.assertIn("case_map", data["cli"])
        self.assertIn("example", data["raw_form"])

    def test_report_written_on_export_success_and_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            # 表单原始输入（无 schema_version、含未命名工况）仍按宽松表单口径导出
            raw = base_raw()
            del raw["schema_version"]
            raw["cases"].append({"id": "LC2", "kind": "point", "P": 100000.0, "x": 10.0})
            spec = tmp / "ui_form.json"
            spec.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
            out = tmp / "req.json"
            report_path = tmp / "report.json"
            proc = run_cmd([
                "ui_params/req_cli.py", "--spec", str(spec), "--out", str(out), "--report", str(report_path),
            ])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertTrue(report["ok"])
            self.assertEqual(report["mode"], "export")
            self.assertEqual(report["exit_code"], 0)
            self.assertEqual(report["source"], str(spec))
            self.assertEqual(report["req_path"], str(out))
            self.assertEqual(report["issues"], [])
            self.assertIn("桥型", report["summary"])
            self.assertEqual(report["case_map"], {"LC1": "全跨均布", "LC2": "LC2"})
            self.assertEqual(
                [(c["id"], c["name"], c["display_name"]) for c in report["cases"]],
                [("LC1", "全跨均布", "全跨均布"), ("LC2", "", "LC2")],
            )
            # 主窗口拿到 req.json 后可交给 solve.py，再用 report.case_map 映射结果工况名
            res_path = tmp / "res.json"
            solved = run_cmd(["model_solver/solve.py", "--in", str(out), "--out", str(res_path)])
            self.assertEqual(solved.returncode, 0, solved.stderr)
            res = json.loads(res_path.read_text(encoding="utf-8"))
            self.assertTrue(all(r["case_id"] in report["case_map"] for r in res["results"]))

            # 校验失败：report 仍写出（exit_code=2 + 全量 issues），req.json 不生成
            bad = base_raw()
            bad["bridge"]["L"] = -5
            bad["cases"][0]["q"] = 0
            bad_spec = tmp / "bad_form.json"
            bad_spec.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
            bad_out = tmp / "bad_req.json"
            bad_report_path = tmp / "bad_report.json"
            proc = run_cmd([
                "ui_params/req_cli.py", "--spec", str(bad_spec), "--out", str(bad_out),
                "--report", str(bad_report_path),
            ])
            self.assertEqual(proc.returncode, 2)
            self.assertFalse(bad_out.exists())
            report = json.loads(bad_report_path.read_text(encoding="utf-8"))
            self.assertFalse(report["ok"])
            self.assertEqual(report["exit_code"], 2)
            self.assertIsNone(report["req_path"])
            self.assertIsNone(report["summary"])
            self.assertEqual(report["case_map"], {})
            self.assertEqual(report["cases"], [])
            self.assertEqual(
                [(i["field"], i["code"]) for i in report["issues"]],
                [("bridge.L", E_INVALID_VALUE), ("cases[0].q", E_INVALID_VALUE)],
            )
            self.assertTrue(all(set(i) == {"field", "code", "message"} for i in report["issues"]))

            # 坏 JSON：report 同样写出 E_INVALID_JSON，不写 req.json
            malformed = tmp / "bad.json"
            malformed.write_text("{bad json", encoding="utf-8")
            malformed_out = tmp / "malformed_req.json"
            malformed_report = tmp / "malformed_report.json"
            proc = run_cmd([
                "ui_params/req_cli.py", "--spec", str(malformed), "--out", str(malformed_out),
                "--report", str(malformed_report),
            ])
            self.assertEqual(proc.returncode, 2)
            self.assertFalse(malformed_out.exists())
            report = json.loads(malformed_report.read_text(encoding="utf-8"))
            self.assertEqual(report["issues"][0]["code"], "E_INVALID_JSON")
            self.assertEqual(report["exit_code"], 2)

    def test_report_on_check_strict(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            good_report = tmp / "check_ok.json"
            proc = run_cmd([
                "ui_params/req_cli.py", "--check", "fixtures/req_simple_uniform.json",
                "--report", str(good_report),
            ])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            report = json.loads(good_report.read_text(encoding="utf-8"))
            self.assertTrue(report["ok"])
            self.assertEqual(report["mode"], "check")
            self.assertEqual(report["exit_code"], 0)
            self.assertEqual(report["req_path"], str(Path("fixtures/req_simple_uniform.json")))
            self.assertEqual(report["case_map"], {"LC1": "全跨均布"})

            raw = base_raw()
            del raw["schema_version"]
            raw["solver"]["n_points"] = 11.0
            bad_req = tmp / "bad_req.json"
            bad_req.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
            bad_report = tmp / "check_bad.json"
            proc = run_cmd([
                "ui_params/req_cli.py", "--check", str(bad_req), "--report", str(bad_report),
            ])
            self.assertEqual(proc.returncode, 2)
            report = json.loads(bad_report.read_text(encoding="utf-8"))
            self.assertFalse(report["ok"])
            self.assertEqual(report["mode"], "check")
            self.assertEqual(report["exit_code"], 2)
            self.assertEqual(
                [(i["field"], i["code"]) for i in report["issues"]],
                [("schema_version", E_INVALID_VALUE), ("solver.n_points", E_INVALID_VALUE)],
            )

    def test_case_map_command_for_result_display(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            req = base_raw()
            req["cases"] = [
                {"id": "LC1", "name": "全跨均布", "kind": "uniform", "q": 10000.0},
                {"id": "LC2", "kind": "point", "P": 100000.0, "x": 10.0},
                {"id": "LC4", "name": " 附加均布 ", "kind": "uniform", "q": 5000.0},
            ]
            req_path = tmp / "req.json"
            req_path.write_text(json.dumps(req, ensure_ascii=False), encoding="utf-8")
            proc = run_cmd(["ui_params/req_cli.py", "--case-map", str(req_path)])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(proc.stdout)
            self.assertTrue(data["ok"])
            self.assertEqual(data["case_map"], {"LC1": "全跨均布", "LC2": "LC2", "LC4": "附加均布"})
            self.assertEqual([c["id"] for c in data["cases"]], ["LC1", "LC2", "LC4"])
            self.assertEqual(data["cases"][2]["kind"], "uniform")
            self.assertEqual(data["cases"][2]["display_name"], "附加均布")

            # 非法 req.json（缺 schema_version）按严格口径拒绝，stdout 不输出映射
            bad = base_raw()
            del bad["schema_version"]
            bad_path = tmp / "bad_req.json"
            bad_path.write_text(json.dumps(bad), encoding="utf-8")
            proc = run_cmd(["ui_params/req_cli.py", "--case-map", str(bad_path)])
            self.assertEqual(proc.returncode, 2)
            self.assertEqual(proc.stdout.strip(), "")
            self.assertIn("E_INVALID_VALUE", proc.stderr)


class TestSpecInterfaceFreeze(unittest.TestCase):
    """--spec v1.0 接口冻结（2026-12-22，马法镇 ↔ 王鹏博）：元数据、示例、错误矩阵与稳定退出码。"""

    EXAMPLES = ROOT / "ui_params" / "examples"

    def run_spec_error(self, raw, expected, label, spec_path=None):
        """--spec 非法输入：退出码 2、不写/不覆盖 req.json、stderr 中文清单 + report 同源。"""
        where_of = lambda field: field or "全局"  # noqa: E731
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            if spec_path is not None:
                spec = Path(spec_path)
            else:
                spec = tmp / "spec.json"
                if isinstance(raw, bytes):
                    spec.write_bytes(raw)
                else:
                    spec.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
            out = tmp / "req.json"
            out.write_text('{"sentinel": true}\n', encoding="utf-8")
            report_path = tmp / "report.json"
            proc = run_cmd([
                "ui_params/req_cli.py", "--spec", str(spec), "--out", str(out),
                "--report", str(report_path),
            ])
            self.assertEqual(proc.returncode, 2, f"{label}: {proc.stderr}")
            self.assertEqual(proc.stdout, "", label)
            self.assertIn("[校验失败]", proc.stderr, label)
            self.assertNotIn("Traceback", proc.stderr, label)
            self.assertEqual(out.read_text(encoding="utf-8"), '{"sentinel": true}\n', label)
            self.assertTrue(report_path.exists(), label)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertFalse(report["ok"], label)
            self.assertEqual(report["exit_code"], 2, label)
            self.assertIsNone(report["req_path"], label)
            self.assertEqual(len(report["issues"]), len(expected), label)
            for field, code, fragment in expected:
                self.assertIn(f"[{code}] {where_of(field)}：", proc.stderr, f"{label}: {fragment}")
                self.assertIn(fragment, proc.stderr, label)
                self.assertTrue(
                    any(
                        i["field"] == field and i["code"] == code and fragment in i["message"]
                        for i in report["issues"]
                    ),
                    f"{label}: report 缺少 {field}/{code}/{fragment}: {report['issues']}",
                )
            return proc, report

    def test_form_spec_frozen_metadata(self):
        """form_spec.py 字段/默认值/约束/选项与冻结契约一致（与主窗口表单对照见 FORM_ALIGNMENT.md）。"""
        self.assertEqual([f["key"] for f in form_spec.BRIDGE_FIELDS], ["L", "b", "h", "E", "nu"])
        self.assertEqual([f["unit"] for f in form_spec.BRIDGE_FIELDS], ["m", "m", "m", "Pa", ""])
        self.assertEqual(
            [f["default"] for f in form_spec.BRIDGE_FIELDS],
            [20.0, 0.3, 0.8, 30000000000.0, 0.2],
        )
        self.assertEqual(
            [f["rule"] for f in form_spec.BRIDGE_FIELDS],
            ["L > 0", "b > 0", "h > 0", "E > 0", "0 <= nu < 0.5"],
        )
        self.assertEqual(
            [(t["value"], t["enabled"]) for t in form_spec.BRIDGE_TYPES],
            [("simply_supported", True), ("cantilever", True), ("continuous", False)],
        )
        self.assertEqual([k["value"] for k in form_spec.CASE_KINDS], ["uniform", "point"])
        self.assertEqual(list(form_spec.CASE_FIELDS), ["id", "name", "q", "P", "x"])
        self.assertEqual(form_spec.CASE_FIELDS["q"]["unit"], "N/m")
        self.assertEqual(form_spec.CASE_FIELDS["P"]["unit"], "N")
        self.assertEqual(form_spec.CASE_FIELDS["x"]["unit"], "m")
        self.assertEqual([m["value"] for m in form_spec.SOLVER_METHODS], ["analytic", "beam_fem"])
        self.assertEqual(
            form_spec.SOLVER_LIMITS,
            {"n_points_min": 5, "n_points_max": 10001, "n_points_default": 101, "method_default": "analytic"},
        )
        self.assertEqual(
            form_spec.NUMERIC_LIMITS,
            {"id_min_len": 1, "id_max_len": 16, "nu_min": 0.0, "nu_max_exclusive": 0.5},
        )
        payload = integration.form_spec_payload()
        self.assertEqual(payload["bridge_fields"], form_spec.BRIDGE_FIELDS)
        self.assertEqual(payload["case_fields"], form_spec.CASE_FIELDS)

    def test_spec_valid_example_exports_and_solver_accepts(self):
        example = self.EXAMPLES / "spec_valid_form.json"
        raw = json.loads(example.read_text(encoding="utf-8"))
        self.assertEqual(validate_form(raw), [])
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            out = tmp / "req.json"
            report_path = tmp / "report.json"
            proc = run_cmd([
                "ui_params/req_cli.py", "--spec", str(example), "--out", str(out),
                "--report", str(report_path),
            ])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stderr, "")
            self.assertIn("[OK] 已生成", proc.stdout)
            req = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(
                list(req.keys()),
                ["schema_version", "project", "bridge", "cases", "solver", "meta"],
            )
            self.assertEqual(req["schema_version"], "1.0")
            self.assertEqual(req["project"], "SPQ-2026-G08 梁桥受力分析")
            self.assertEqual(
                req["bridge"],
                {"type": "simply_supported", "L": 20.0, "b": 0.3, "h": 0.8, "E": 30000000000.0, "nu": 0.2},
            )
            self.assertEqual(
                req["cases"],
                [
                    {"id": "LC1", "name": "全跨均布", "kind": "uniform", "q": 10000.0},
                    {"id": "LC2", "name": "跨中集中力", "kind": "point", "P": 100000.0, "x": 10.0},
                ],
            )
            self.assertEqual(req["solver"], {"method": "analytic", "n_points": 21})
            self.assertIsInstance(req["solver"]["n_points"], int)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertTrue(report["ok"])
            self.assertEqual(report["exit_code"], 0)
            self.assertEqual(report["issues"], [])
            self.assertEqual(report["case_map"], {"LC1": "全跨均布", "LC2": "跨中集中力"})
            self.assertEqual(report["req_path"], str(out))

            solved = run_cmd(["model_solver/solve.py", "--in", str(out), "--out", str(tmp / "res.json")])
            self.assertEqual(solved.returncode, 0, solved.stderr)
            payload = json.loads((tmp / "res.json").read_text(encoding="utf-8"))
            self.assertTrue(payload["ok"])
            self.assertEqual(len(payload["results"]), 2)
            self.assertTrue(all(r["ok"] for r in payload["results"]))

            check = run_cmd(["ui_params/req_cli.py", "--check", str(out)])
            self.assertEqual(check.returncode, 0, check.stderr)

            # 边界：nu=0、x=0 / x=L、n_points=5 在 --spec 表单路径仍合法
            boundary = base_raw()
            boundary["bridge"]["nu"] = 0
            boundary["cases"] = [
                {"id": "LC0", "kind": "point", "P": 1.0, "x": 0.0},
                {"id": "LC_END", "kind": "point", "P": 1.0, "x": 20.0},
            ]
            boundary["solver"]["n_points"] = 5
            bspec = tmp / "boundary.json"
            bspec.write_text(json.dumps(boundary, ensure_ascii=False), encoding="utf-8")
            bout = tmp / "boundary_req.json"
            bproc = run_cmd(["ui_params/req_cli.py", "--spec", str(bspec), "--out", str(bout)])
            self.assertEqual(bproc.returncode, 0, bproc.stderr)
            self.assertEqual(json.loads(bout.read_text(encoding="utf-8"))["solver"]["n_points"], 5)

    def test_spec_invalid_example_lists_all_issues_and_preserves_existing(self):
        example = self.EXAMPLES / "spec_invalid_common.json"
        raw = json.loads(example.read_text(encoding="utf-8"))
        expected = [
            ("bridge.L", E_INVALID_VALUE, "跨径 L 必须大于 0（单位 m），当前为 0"),
            ("bridge.b", E_INVALID_VALUE, "截面宽 b 必须大于 0（单位 m），当前为 -0.3"),
            ("bridge.h", E_MISSING_FIELD, "缺少必填参数 截面高 h（bridge.h）"),
            ("bridge.E", E_INVALID_VALUE, "弹性模量 E 必须大于 0（单位 Pa），当前为 0"),
            ("bridge.nu", E_INVALID_VALUE, "泊松比 nu 必须满足 0 ≤ nu < 0.5，当前为 0.5"),
            ("cases[0].q", E_INVALID_VALUE, "均布荷载 q 必须大于 0（N/m），当前为 0"),
            ("cases[1].id", E_INVALID_VALUE, "工况编号 id 重复：LC1（与第 1 个工况相同）"),
            ("cases[1].P", E_INVALID_VALUE, "集中力 P 必须大于 0（N），当前为 -100"),
            ("cases[1].x", E_INVALID_LOAD_X, "集中力位置 x=-1 超出梁长范围 [0, L]（m）"),
            ("cases[2].x", E_MISSING_FIELD, "第 3 个工况（LC3）缺少集中力作用位置 x（m）"),
            ("cases[3].P", E_MISSING_FIELD, "第 4 个工况（LC4）缺少集中力 P（N）"),
            ("cases[4].id", E_MISSING_FIELD, "第 5 个工况缺少工况编号 id"),
        ]
        found = validate_form(raw)
        self.assertEqual(
            [(i.field, i.code, i.message) for i in found],
            expected,
        )
        proc, report = self.run_spec_error(
            raw, expected, "spec_invalid_common", spec_path=example
        )
        self.assertIn("共 12 项问题", proc.stderr)
        self.assertEqual(report["source"], str(example))
        self.assertEqual(report["mode"], "export")
        self.assertEqual(report["summary"], None)
        self.assertEqual(report["cases"], [])
        self.assertEqual(report["case_map"], {})
        self.assertEqual(
            [(i["field"], i["code"], i["message"]) for i in report["issues"]],
            expected,
        )

    def test_spec_cli_required_error_matrix(self):
        valid_bridge = {
            "type": "simply_supported", "L": 20.0, "b": 0.3, "h": 0.8, "E": 3e10, "nu": 0.2,
        }
        uniform = {"id": "LC1", "kind": "uniform", "q": 100.0}
        case_unit = [
            ("missing_bridge", {"cases": [uniform]}, [("bridge", E_MISSING_FIELD, "缺少 bridge（桥梁参数）")]),
            ("missing_cases", {"bridge": valid_bridge}, [("cases", E_MISSING_FIELD, "缺少工况列表 cases")]),
            ("empty_cases", {"bridge": valid_bridge, "cases": []}, [("cases", E_MISSING_FIELD, "工况列表 cases 为空")]),
            (
                "missing_geo",
                {"bridge": {"type": "simply_supported"}, "cases": [uniform]},
                [
                    ("bridge.L", E_MISSING_FIELD, "缺少必填参数 跨径 L（bridge.L）"),
                    ("bridge.b", E_MISSING_FIELD, "缺少必填参数 截面宽 b（bridge.b）"),
                    ("bridge.h", E_MISSING_FIELD, "缺少必填参数 截面高 h（bridge.h）"),
                    ("bridge.E", E_MISSING_FIELD, "缺少必填参数 弹性模量 E（bridge.E）"),
                ],
            ),
            (
                "missing_type",
                {"bridge": {"L": 20, "b": 0.3, "h": 0.8, "E": 3e10}, "cases": [uniform]},
                [("bridge.type", E_MISSING_FIELD, "缺少桥型 bridge.type")],
            ),
            (
                "missing_case_fields",
                {
                    "bridge": valid_bridge,
                    "cases": [
                        {"kind": "uniform", "q": 100},
                        {"id": "LC2", "kind": "uniform"},
                        {"id": "LC3", "kind": "point"},
                        {"id": "LC4"},
                    ],
                },
                [
                    ("cases[0].id", E_MISSING_FIELD, "第 1 个工况缺少工况编号 id"),
                    ("cases[1].q", E_MISSING_FIELD, "第 2 个工况（LC2）缺少均布荷载 q（N/m）"),
                    ("cases[2].P", E_MISSING_FIELD, "第 3 个工况（LC3）缺少集中力 P（N）"),
                    ("cases[2].x", E_MISSING_FIELD, "第 3 个工况（LC3）缺少集中力作用位置 x（m）"),
                    ("cases[3].kind", E_MISSING_FIELD, "第 4 个工况（LC4）缺少荷载类型 kind"),
                ],
            ),
            (
                "bridge_non_positive",
                {
                    "bridge": {"type": "simply_supported", "L": 0, "b": -0.3, "h": 0, "E": -1, "nu": 0.5},
                    "cases": [uniform],
                },
                [
                    ("bridge.L", E_INVALID_VALUE, "跨径 L 必须大于 0"),
                    ("bridge.b", E_INVALID_VALUE, "截面宽 b 必须大于 0"),
                    ("bridge.h", E_INVALID_VALUE, "截面高 h 必须大于 0"),
                    ("bridge.E", E_INVALID_VALUE, "弹性模量 E 必须大于 0"),
                    ("bridge.nu", E_INVALID_VALUE, "泊松比 nu 必须满足 0 ≤ nu < 0.5"),
                ],
            ),
            (
                "loads_non_positive",
                {
                    "bridge": valid_bridge,
                    "cases": [
                        {"id": "LC1", "kind": "uniform", "q": 0},
                        {"id": "LC2", "kind": "point", "P": -100, "x": 10},
                    ],
                },
                [
                    ("cases[0].q", E_INVALID_VALUE, "均布荷载 q 必须大于 0"),
                    ("cases[1].P", E_INVALID_VALUE, "集中力 P 必须大于 0"),
                ],
            ),
            (
                "x_out_of_range",
                {
                    "bridge": valid_bridge,
                    "cases": [
                        {"id": "LC1", "kind": "point", "P": 100, "x": -0.001},
                        {"id": "LC2", "kind": "point", "P": 100, "x": 20.001},
                    ],
                },
                [
                    ("cases[0].x", E_INVALID_LOAD_X, "集中力位置 x=-0.001 超出梁长范围 [0, 20]（m）"),
                    ("cases[1].x", E_INVALID_LOAD_X, "集中力位置 x=20.001 超出梁长范围 [0, 20]（m）"),
                ],
            ),
            (
                "duplicate_id",
                {
                    "bridge": valid_bridge,
                    "cases": [uniform, {"id": "LC1", "kind": "uniform", "q": 200}],
                },
                [("cases[1].id", E_INVALID_VALUE, "工况编号 id 重复：LC1（与第 1 个工况相同）")],
            ),
            (
                "bad_id_format",
                {
                    "bridge": valid_bridge,
                    "cases": [
                        {"id": "LC 1", "kind": "uniform", "q": 100},
                        {"id": "A" * 17, "kind": "uniform", "q": 100},
                    ],
                },
                [
                    ("cases[0].id", E_INVALID_VALUE, "只能为 1~16 位字母、数字、下划线或短横线"),
                    ("cases[1].id", E_INVALID_VALUE, "只能为 1~16 位字母、数字、下划线或短横线"),
                ],
            ),
            (
                "continuous",
                {"bridge": {**valid_bridge, "type": "continuous"}, "cases": [uniform]},
                [("bridge.type", E_UNSUPPORTED_TYPE, "v1.1 预留")],
            ),
            (
                "non_numeric",
                {
                    "bridge": {**valid_bridge, "L": "abc", "E": True},
                    "cases": [{"id": "LC1", "kind": "uniform", "q": "1e4x"}],
                },
                [
                    ("bridge.L", E_INVALID_VALUE, "必须是数值"),
                    ("bridge.E", E_INVALID_VALUE, "必须是数值"),
                    ("cases[0].q", E_INVALID_VALUE, "必须是数值"),
                ],
            ),
            (
                "n_points_range",
                {"bridge": valid_bridge, "cases": [uniform], "solver": {"n_points": 3}},
                [("solver.n_points", E_INVALID_VALUE, "采样点数 n_points 必须在 5~10001 之间")],
            ),
            (
                "root_array",
                [],
                [("", E_INVALID_JSON, "请求内容必须是 JSON 对象")],
            ),
        ]
        for label, raw, expected in case_unit:
            with self.subTest(case=label):
                self.run_spec_error(raw, expected, label)

    def test_spec_parse_and_read_errors_exit2_without_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            cases = [
                ("malformed", b"{bad json", "不是合法的 JSON"),
                ("non_utf8", b"\xff\xfe\x00", "不是 UTF-8 编码的文本"),
            ]
            for label, payload, fragment in cases:
                with self.subTest(case=label):
                    spec = tmp / f"{label}.json"
                    spec.write_bytes(payload)
                    out = tmp / f"{label}_req.json"
                    out.write_text('{"sentinel": true}\n', encoding="utf-8")
                    report_path = tmp / f"{label}_report.json"
                    proc = run_cmd([
                        "ui_params/req_cli.py", "--spec", str(spec), "--out", str(out),
                        "--report", str(report_path),
                    ])
                    self.assertEqual(proc.returncode, 2, proc.stderr)
                    self.assertEqual(proc.stdout, "")
                    self.assertIn("[校验失败]", proc.stderr)
                    self.assertIn(f"[{E_INVALID_JSON}] 全局：", proc.stderr)
                    self.assertIn(fragment, proc.stderr)
                    self.assertNotIn("Traceback", proc.stderr)
                    self.assertEqual(out.read_text(encoding="utf-8"), '{"sentinel": true}\n')
                    report = json.loads(report_path.read_text(encoding="utf-8"))
                    self.assertFalse(report["ok"])
                    self.assertEqual(report["exit_code"], 2)
                    self.assertEqual(len(report["issues"]), 1)
                    self.assertEqual(report["issues"][0]["field"], "")
                    self.assertEqual(report["issues"][0]["code"], E_INVALID_JSON)
                    self.assertIn(fragment, report["issues"][0]["message"])

            # 文件不存在 / 路径为目录：同样按 E_INVALID_JSON 退出码 2，不抛出 traceback
            missing = tmp / "no_such_spec.json"
            dir_spec = tmp / "a_dir"
            dir_spec.mkdir()
            for label, path in (("missing_file", missing), ("directory", dir_spec)):
                with self.subTest(case=label):
                    out = tmp / f"{label}_req.json"
                    proc = run_cmd(["ui_params/req_cli.py", "--spec", str(path), "--out", str(out)])
                    self.assertEqual(proc.returncode, 2, proc.stderr)
                    self.assertFalse(out.exists())
                    self.assertIn("[校验失败]", proc.stderr)
                    self.assertIn(f"[{E_INVALID_JSON}] 全局：", proc.stderr)
                    self.assertIn("无法读取文件", proc.stderr)
                    self.assertNotIn("Traceback", proc.stderr)


class TestFormSpecValidatorSingleSource(unittest.TestCase):
    """D4-04：validator 的枚举/边界常量由 form_spec.py 派生，--form-spec 与校验行为不漂移。"""

    def test_validator_constants_derived_from_form_spec(self):
        self.assertEqual(
            set(validator.SUPPORTED_TYPES),
            {t["value"] for t in form_spec.BRIDGE_TYPES if t["enabled"]},
        )
        self.assertEqual(
            set(validator.UNSUPPORTED_TYPES),
            {t["value"] for t in form_spec.BRIDGE_TYPES if not t["enabled"]},
        )
        self.assertEqual(
            set(validator.SUPPORTED_TYPES) | set(validator.UNSUPPORTED_TYPES),
            {t["value"] for t in form_spec.BRIDGE_TYPES},
        )
        self.assertEqual(validator.CASE_KINDS, tuple(k["value"] for k in form_spec.CASE_KINDS))
        self.assertEqual(validator.SOLVER_METHODS, tuple(m["value"] for m in form_spec.SOLVER_METHODS))
        self.assertEqual(validator.DEFAULT_SOLVER_METHOD, form_spec.SOLVER_LIMITS["method_default"])
        self.assertEqual(
            (validator.N_POINTS_MIN, validator.N_POINTS_MAX, validator.N_POINTS_DEFAULT),
            (
                form_spec.SOLVER_LIMITS["n_points_min"],
                form_spec.SOLVER_LIMITS["n_points_max"],
                form_spec.SOLVER_LIMITS["n_points_default"],
            ),
        )
        self.assertEqual(
            (validator.NU_MIN, validator.NU_MAX_EXCLUSIVE),
            (form_spec.NUMERIC_LIMITS["nu_min"], form_spec.NUMERIC_LIMITS["nu_max_exclusive"]),
        )
        self.assertEqual(
            (validator.ID_MIN_LEN, validator.ID_MAX_LEN),
            (form_spec.NUMERIC_LIMITS["id_min_len"], form_spec.NUMERIC_LIMITS["id_max_len"]),
        )
        self.assertEqual(
            list(validator._BRIDGE_POSITIVE_FIELDS),
            [
                (f["key"], f["label"], f["unit"])
                for f in form_spec.BRIDGE_FIELDS
                if f["key"] != "nu"
            ],
        )
        # 边界与校验行为一致（id 最大长度取 NUMERIC_LIMITS，n_points 缺省取 SOLVER_LIMITS）
        raw = base_raw()
        raw["cases"][0]["id"] = "A" * form_spec.NUMERIC_LIMITS["id_max_len"]
        self.assertEqual(validate(raw), [])
        raw["cases"][0]["id"] = "A" * (form_spec.NUMERIC_LIMITS["id_max_len"] + 1)
        self.assertEqual([(i.field, i.code) for i in validate(raw)], [("cases[0].id", E_INVALID_VALUE)])

        raw = base_raw()
        del raw["solver"]["n_points"]
        self.assertEqual(
            build_request(raw)["solver"]["n_points"],
            form_spec.SOLVER_LIMITS["n_points_default"],
        )
        raw = base_raw()
        raw["solver"]["method"] = "beam_fem"
        raw["cases"][0]["kind"] = form_spec.CASE_KINDS[0]["value"]
        raw["bridge"]["type"] = form_spec.BRIDGE_TYPES[0]["value"]
        self.assertEqual(validate(raw), [])

        # --form-spec 下发给 Qt 表单的边界与 validator 实际使用值一致
        proc = run_cmd(["ui_params/req_cli.py", "--form-spec"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["solver_limits"], form_spec.SOLVER_LIMITS)
        self.assertEqual(data["numeric_limits"], form_spec.NUMERIC_LIMITS)
        self.assertEqual(data["solver_limits"]["n_points_min"], validator.N_POINTS_MIN)
        self.assertEqual(data["solver_limits"]["n_points_max"], validator.N_POINTS_MAX)
        self.assertEqual(data["solver_limits"]["n_points_default"], validator.N_POINTS_DEFAULT)
        self.assertEqual(data["solver_limits"]["method_default"], validator.DEFAULT_SOLVER_METHOD)
        self.assertEqual(data["numeric_limits"]["id_min_len"], validator.ID_MIN_LEN)
        self.assertEqual(data["numeric_limits"]["id_max_len"], validator.ID_MAX_LEN)
        self.assertEqual(data["numeric_limits"]["nu_min"], validator.NU_MIN)
        self.assertEqual(data["numeric_limits"]["nu_max_exclusive"], validator.NU_MAX_EXCLUSIVE)


class TestStrictSolverDiffMatrix(unittest.TestCase):
    """D4-05：ui_params 严格口径 ↔ solve.py 入口校验的已知差异矩阵（对应 STRICT_CHECK_DIFF.md）。

    - 双方 rc=2 且错误码不同：仅字段分类/错误码细化，双方均拒绝；
    - solve 侧偏宽项：PR #61 合入后 unicode id / meta 非对象 / solver 非对象已收敛为
      rc=2 + E_INVALID_VALUE（精确断言）；仅 project/name 非文本仍为 solve 侧偏宽
      （rc=0，ui_params 严格拒绝），已在 STRICT_CHECK_DIFF.md §2.2 记录。
    """

    @staticmethod
    def _without(raw, *path):
        node = raw
        for key in path[:-1]:
            node = node[key]
        node.pop(path[-1], None)
        return raw

    @staticmethod
    def _solve(tmp: Path, label: str, raw: dict) -> tuple[int, str | None]:
        req_path = tmp / f"{label}.json"
        req_path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
        res_path = tmp / f"{label}_res.json"
        proc = run_cmd(["model_solver/solve.py", "--in", str(req_path), "--out", str(res_path)])
        payload = json.loads(res_path.read_text(encoding="utf-8")) if res_path.exists() else {}
        err = payload.get("error") or next(
            (r.get("error") for r in payload.get("results", []) if not r.get("ok")), None
        )
        return proc.returncode, (err or {}).get("code")

    def test_known_diff_matrix(self):
        def base():
            return base_raw()

        def point(**kwargs):
            return point_raw(**kwargs)

        rows = [
            # --- 两侧都拒绝且错误码一致（D4-01/D4-02 修复后对齐） ---
            ("nu_ws", lambda: self._set(base(), ("bridge", "nu"), "   "),
             "bridge.nu", E_INVALID_VALUE, 2, E_INVALID_VALUE),
            ("method_null", lambda: self._set(base(), ("solver", "method"), None),
             "solver.method", E_INVALID_VALUE, 2, E_INVALID_VALUE),
            ("q_str", lambda: self._set(base(), ("cases", 0, "q"), "10000"),
             "cases[0].q", E_INVALID_VALUE, 2, E_INVALID_VALUE),
            ("n_points_float", lambda: self._set(base(), ("solver", "n_points"), 11.0),
             "solver.n_points", E_INVALID_VALUE, 2, E_INVALID_VALUE),
            ("schema_missing", lambda: self._without(base(), "schema_version"),
             "schema_version", E_INVALID_VALUE, 2, E_INVALID_VALUE),
            ("point_x_25", lambda: point(x=25.0),
             "cases[0].x", E_INVALID_LOAD_X, 2, E_INVALID_LOAD_X),
            # --- 两侧都拒绝，错误码/字段分类不同（ui_params 按契约语义细化） ---
            ("bridge_list", lambda: self._set(base(), ("bridge",), []),
             "bridge", E_INVALID_VALUE, 2, "E_MISSING_FIELD"),
            ("missing_kind", lambda: self._without(base(), "cases", 0, "kind"),
             "cases[0].kind", E_MISSING_FIELD, 2, E_INVALID_VALUE),
            ("missing_id", lambda: self._without(base(), "cases", 0, "id"),
             "cases[0].id", E_MISSING_FIELD, 2, E_INVALID_VALUE),
            ("cases_not_array", lambda: self._set(base(), ("cases",), {"id": "LC1"}),
             "cases", E_INVALID_VALUE, 2, "E_MISSING_FIELD"),
            ("case_not_object", lambda: self._set(base(), ("cases",), [1]),
             "cases[0]", E_INVALID_VALUE, 2, E_INVALID_JSON),
            ("point_missing_x", lambda: self._without(point(), "cases", 0, "x"),
             "cases[0].x", E_MISSING_FIELD, 2, E_INVALID_LOAD_X),
            ("point_x_abc", lambda: point(x="abc"),
             "cases[0].x", E_INVALID_VALUE, 2, E_INVALID_LOAD_X),
            # --- PR #61 合入后已对齐：solve 侧同拒 rc=2 + E_INVALID_VALUE（精确断言） ---
            ("unicode_id", lambda: self._set(base(), ("cases", 0, "id"), "工况1"),
             "cases[0].id", E_INVALID_VALUE, 2, E_INVALID_VALUE),
            ("solver_list", lambda: self._set(base(), ("solver",), []),
             "solver", E_INVALID_VALUE, 2, E_INVALID_VALUE),
            ("meta_str", lambda: self._set(base(), ("meta",), "x"),
             "meta", E_INVALID_VALUE, 2, E_INVALID_VALUE),
            # --- solve 侧仍偏宽（project/name 非文本未校验）：ui_params 严格拒绝，solve 仍退出 0 ---
            ("project_int", lambda: self._set(base(), ("project",), 123),
             "project", E_INVALID_VALUE, None, E_INVALID_VALUE),
            ("name_int", lambda: self._set(base(), ("cases", 0, "name"), 123),
             "cases[0].name", E_INVALID_VALUE, None, E_INVALID_VALUE),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for label, make, ui_field, ui_code, solve_rc, solve_code in rows:
                with self.subTest(case=label):
                    raw = make()
                    found = validate(raw)
                    self.assertEqual(
                        [(i.field, i.code) for i in found],
                        [(ui_field, ui_code)],
                        f"{label}: ui_params 严格口径变化，请同步 STRICT_CHECK_DIFF.md / 本矩阵",
                    )
                    rc, code = self._solve(tmp, label, raw)
                    if solve_rc is None:
                        # solve 侧偏宽项：修复前 rc=0；修复后 rc=2 且错误码为 E_INVALID_VALUE
                        self.assertIn(
                            rc, (0, 2),
                            f"{label}: solve.py 返回了未预期退出码 {rc}",
                        )
                        if rc == 2:
                            self.assertEqual(
                                code,
                                solve_code,
                                f"{label}: solve.py 拒绝时错误码应为 {solve_code}",
                            )
                    else:
                        self.assertEqual(
                            (rc, code),
                            (solve_rc, solve_code),
                            f"{label}: solve.py 行为已变化，请同步 STRICT_CHECK_DIFF.md / 本矩阵",
                        )

    @staticmethod
    def _set(raw: dict, path: tuple, value):
        node = raw
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] = value
        return raw


class TestCombinationValidation(unittest.TestCase):
    """可选荷载组合 combinations（多工况线性叠加）的表单表达式 / req.json 规范化校验。"""

    @staticmethod
    def _raw():
        raw = base_raw()
        raw["cases"].append({"id": "LC2", "name": "偏置集中力", "kind": "point", "P": 100000.0, "x": 7.0})
        return raw

    def test_expr_parsed_to_terms_and_strict_roundtrip(self):
        raw = self._raw()
        raw["combinations"] = [{"id": "COMB1", "name": "基本组合", "expr": "LC1*1.0 + LC2*0.5"}]
        self.assertEqual(validate_form(raw), [])
        req = build_request(raw)
        self.assertEqual(req["combinations"], [{
            "id": "COMB1", "name": "基本组合",
            "terms": [{"case": "LC1", "factor": 1.0}, {"case": "LC2", "factor": 0.5}],
        }])
        self.assertEqual(validate(req), [])
        self.assertEqual(build_request(req, strict=True), req)
        self.assertIn("荷载组合 1 个", validator.summarize_request(req))
        cmap = integration.case_map(req)
        self.assertEqual(cmap["COMB1"], "基本组合")
        self.assertEqual(cmap["LC2"], "偏置集中力")

    def test_terms_form_and_strict_factor_rules(self):
        raw = self._raw()
        raw["combinations"] = [{"id": "COMB1", "terms": [
            {"case": "LC1", "factor": "1.5"}, {"case": "LC2"}]}]
        req = build_request(raw)
        self.assertEqual(req["combinations"][0]["terms"], [
            {"case": "LC1", "factor": 1.5}, {"case": "LC2", "factor": 1.0}])
        # 严格口径（--check）：req.json 的 factor 必须是 JSON 数值，不接受数字字符串
        bad = json.loads(json.dumps(req))
        bad["combinations"][0]["terms"][0]["factor"] = "1.5"
        self.assertEqual([(i.field, i.code) for i in validate(bad)],
                         [("combinations[0].terms[0].factor", E_INVALID_VALUE)])

    def test_absent_or_empty_combinations_keeps_req_shape(self):
        raw = self._raw()
        self.assertNotIn("combinations", build_request(raw))
        raw["combinations"] = []
        self.assertEqual(validate_form(raw), [])
        self.assertNotIn("combinations", build_request(raw))

    def test_invalid_combinations(self):
        rows = [
            ("not_list", "COMB1", False, [("combinations", E_INVALID_VALUE)]),
            ("item_not_obj", ["COMB1"], False, [("combinations[0]", E_INVALID_VALUE)]),
            ("missing_id", [{"terms": [{"case": "LC1"}]}], False, [("combinations[0].id", E_MISSING_FIELD)]),
            ("bad_id", [{"id": "COMB 1", "terms": [{"case": "LC1"}]}], False, [("combinations[0].id", E_INVALID_VALUE)]),
            ("id_case_dup", [{"id": "LC1", "terms": [{"case": "LC1"}]}], False, [("combinations[0].id", E_INVALID_VALUE)]),
            ("id_combo_dup", [{"id": "COMB1", "terms": [{"case": "LC1"}]},
                              {"id": "COMB1", "terms": [{"case": "LC2"}]}], False,
             [("combinations[1].id", E_INVALID_VALUE)]),
            ("missing_case_ref", [{"id": "COMB1", "terms": [{"case": "LC9"}]}], False,
             [("combinations[0].terms[0].case", E_INVALID_VALUE)]),
            ("empty_terms", [{"id": "COMB1", "terms": []}], False, [("combinations[0].terms", E_MISSING_FIELD)]),
            ("no_terms_no_expr", [{"id": "COMB1"}], False, [("combinations[0].terms", E_MISSING_FIELD)]),
            ("bad_name", [{"id": "COMB1", "name": 1, "expr": "LC1"}], False,
             [("combinations[0].name", E_INVALID_VALUE)]),
            ("bad_factor", [{"id": "COMB1", "terms": [{"case": "LC1", "factor": "abc"}]}], False,
             [("combinations[0].terms[0].factor", E_INVALID_VALUE)]),
            ("empty_expr", [{"id": "COMB1", "expr": "  "}], False, [("combinations[0].expr", E_MISSING_FIELD)]),
            ("bad_expr_tokens", [{"id": "COMB1", "expr": "LC1*1.0*2"}], False,
             [("combinations[0].expr", E_INVALID_VALUE)]),
            ("expr_missing_case", [{"id": "COMB1", "expr": "LC1 + LC9"}], False,
             [("combinations[0].expr", E_INVALID_VALUE)]),
            ("expr_bad_factor", [{"id": "COMB1", "expr": "LC1*abc"}], False,
             [("combinations[0].expr", E_INVALID_VALUE)]),
            ("strict_rejects_expr_only", [{"id": "COMB1", "expr": "LC1"}], True,
             [("combinations[0].terms", E_MISSING_FIELD)]),
        ]
        for label, combos, strict, expected in rows:
            with self.subTest(label=label):
                raw = self._raw()
                raw["combinations"] = combos
                got = validate(raw) if strict else validate_form(raw)
                self.assertEqual([(i.field, i.code) for i in got], expected,
                                 msg="\n".join(str(i) for i in got))
                if expected:
                    with self.assertRaises(ValidationError):
                        build_request(raw, strict=strict)

    def test_expr_accepts_default_factor_and_various_separators(self):
        for expr, expected in (
            ("LC1 + LC2", [{"case": "LC1", "factor": 1.0}, {"case": "LC2", "factor": 1.0}]),
            ("LC1*2, LC2×0.5", [{"case": "LC1", "factor": 2.0}, {"case": "LC2", "factor": 0.5}]),
            ("LC2*0.8；LC1*1.2", [{"case": "LC2", "factor": 0.8}, {"case": "LC1", "factor": 1.2}]),
        ):
            with self.subTest(expr=expr):
                raw = self._raw()
                raw["combinations"] = [{"id": "COMB1", "expr": expr}]
                req = build_request(raw)
                self.assertEqual(req["combinations"][0]["terms"], expected)

    def test_cli_spec_with_combinations_and_case_map(self):
        raw = self._raw()
        raw["combinations"] = [{"id": "COMB1", "name": "基本组合", "expr": "LC1 + LC2*2"}]
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            raw_p = d / "form.json"
            req_p = d / "req.json"
            raw_p.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
            res = run_cmd(["ui_params/req_cli.py", "--spec", str(raw_p), "--out", str(req_p)])
            self.assertEqual(res.returncode, 0, res.stderr)
            req = json.loads(req_p.read_text(encoding="utf-8"))
            self.assertEqual(req["combinations"], [{
                "id": "COMB1", "name": "基本组合",
                "terms": [{"case": "LC1", "factor": 1.0}, {"case": "LC2", "factor": 2.0}],
            }])
            chk = run_cmd(["ui_params/req_cli.py", "--check", str(req_p)])
            self.assertEqual(chk.returncode, 0, chk.stderr)
            cm = run_cmd(["ui_params/req_cli.py", "--case-map", str(req_p)])
            self.assertEqual(cm.returncode, 0, cm.stderr)
            data = json.loads(cm.stdout)
            self.assertEqual(data["case_map"]["COMB1"], "基本组合")
            self.assertEqual(data["cases"][-1]["kind"], "combination")


if __name__ == "__main__":
    unittest.main(verbosity=2)
