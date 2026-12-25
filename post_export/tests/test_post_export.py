# -*- coding: utf-8 -*-
"""
post_export 单元测试（只依赖标准库 unittest）。

运行：
    python -m unittest discover -s post_export/tests -t . -v
"""

from __future__ import annotations

import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from post_export.csv_writer import CSV_HEADER, export_csv  # noqa: E402
from post_export.post_export import run_export  # noqa: E402
from post_export.results import PostExportError, load_result_file  # noqa: E402
from post_export.svg_plot import render_all_plots, render_curve_svg  # noqa: E402

FIXTURE = REPO_ROOT / "fixtures" / "res_simple_uniform.json"
MIDPOINT_FIXTURE = REPO_ROOT / "fixtures" / "res_simple_midpoint.json"
TESTCASES = REPO_ROOT / "post_export" / "testcases"
CLI = REPO_ROOT / "post_export" / "post_export.py"


def _expected_names(case_id: str) -> list:
    return sorted(
        [
            "{}.csv".format(case_id),
            "{}_M.svg".format(case_id),
            "{}_V.svg".format(case_id),
            "{}_w.svg".format(case_id),
            "{}_sigma.svg".format(case_id),
            "{}_summary.txt".format(case_id),
        ]
    )


def _fixture_data() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def _write_json(directory: Path, name: str, payload: object) -> Path:
    path = directory / name
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return path


class TestLoadResult(unittest.TestCase):
    def test_fixture_loads_successfully(self):
        loaded = load_result_file(FIXTURE)
        self.assertEqual(loaded.warnings, [])
        self.assertEqual(len(loaded.cases), 1)
        self.assertEqual(loaded.total_cases, 1)
        self.assertEqual(loaded.skipped_cases, 0)
        case = loaded.cases[0]
        self.assertEqual(case.case_id, "LC1")
        self.assertEqual(case.n_points, 11)
        self.assertEqual(
            len({len(case.x), len(case.M), len(case.V), len(case.w), len(case.sigma)}), 1
        )
        self.assertAlmostEqual(case.M_max, 500000.0, places=6)
        self.assertAlmostEqual(case.M_max_x, 10.0, places=6)
        self.assertAlmostEqual(case.w_max, 0.054253472222, places=9)
        self.assertAlmostEqual(case.w_max_x, 10.0, places=6)
        self.assertAlmostEqual(case.sigma_max, 15624999.999999996, places=3)
        self.assertAlmostEqual(case.sigma_max_x, 10.0, places=6)
        self.assertEqual(loaded.bridge.get("type"), "simply_supported")

    def test_missing_file_raises_chinese_error(self):
        with self.assertRaises(PostExportError) as ctx:
            load_result_file(TESTCASES / "not_exists_res.json")
        self.assertEqual(ctx.exception.code, "E_FILE_NOT_FOUND")
        self.assertIn("结果文件不存在", ctx.exception.message)
        self.assertIn("请确认求解已完成", ctx.exception.message)

    def test_corrupted_json_raises_chinese_error(self):
        with self.assertRaises(PostExportError) as ctx:
            load_result_file(TESTCASES / "bad_json.json")
        self.assertEqual(ctx.exception.code, "E_INVALID_JSON")
        self.assertIn("JSON 格式损坏", ctx.exception.message)
        self.assertIn("第 ", ctx.exception.message)

    def test_top_level_ok_false_raises_chinese_error(self):
        with self.assertRaises(PostExportError) as ctx:
            load_result_file(TESTCASES / "ok_false.json")
        self.assertEqual(ctx.exception.code, "E_TOP_LEVEL_NOT_OK")
        self.assertIn("ok=false", ctx.exception.message)
        self.assertIn("E_INVALID_VALUE", ctx.exception.message)
        self.assertIn("超出梁长范围", ctx.exception.message)

    def test_top_level_ok_must_be_bool(self):
        for label, value in (("string", "false"), ("number", 0), ("null", None)):
            with self.subTest(kind=label), tempfile.TemporaryDirectory() as tmp:
                data = _fixture_data()
                data["ok"] = value
                path = _write_json(Path(tmp), "ok_type.json", data)
                with self.assertRaises(PostExportError) as ctx:
                    load_result_file(path)
                self.assertEqual(ctx.exception.code, "E_INVALID_VALUE")
                self.assertIn("ok", ctx.exception.message)
                self.assertIn("布尔", ctx.exception.message)

    def test_case_ok_non_bool_or_missing_is_skipped(self):
        mutations = (
            ("string", lambda case: case.__setitem__("ok", "true"), "布尔"),
            ("number", lambda case: case.__setitem__("ok", 1), "布尔"),
            ("null", lambda case: case.__setitem__("ok", None), "布尔"),
            ("missing", lambda case: case.pop("ok", None), "缺少字段 ok"),
        )
        for label, mutate, expected_fragment in mutations:
            with self.subTest(kind=label), tempfile.TemporaryDirectory() as tmp:
                data = _fixture_data()
                second = json.loads(json.dumps(data["results"][0]))
                second["case_id"] = "LC2"
                mutate(second)
                data["results"].append(second)
                path = _write_json(Path(tmp), "case_ok_type.json", data)
                loaded = load_result_file(path)
                self.assertEqual([c.case_id for c in loaded.cases], ["LC1"])
                self.assertEqual(loaded.skipped_cases, 1)
                joined = "\n".join(loaded.warnings)
                self.assertIn("LC2", joined)
                self.assertIn(expected_fragment, joined)
                self.assertIn("已跳过", joined)

    def test_invalid_case_id_is_skipped(self):
        invalid_ids = (
            ("traversal", "../escaped"),
            ("slash", "a/b"),
            ("backslash", "a\\b"),
            ("quote", 'a"b'),
            ("colon", "LC1:2"),
            ("too_long", "A" * 17),
            ("trailing_newline", "LC1\n"),
            ("space", "LC 1"),
            ("empty", ""),
            ("missing", None),
        )
        for label, case_id in invalid_ids:
            with self.subTest(kind=label), tempfile.TemporaryDirectory() as tmp:
                data = _fixture_data()
                if case_id is None:
                    data["results"][0].pop("case_id")
                else:
                    data["results"][0]["case_id"] = case_id
                path = _write_json(Path(tmp), "bad_case_id.json", data)
                loaded = load_result_file(path)
                self.assertEqual(loaded.cases, [])
                self.assertEqual(loaded.skipped_cases, 1)
                joined = "\n".join(loaded.warnings)
                self.assertIn("case_id", joined)
                self.assertIn("已跳过", joined)
        # 合法边界：16 位字母仍可正常读取
        with tempfile.TemporaryDirectory() as tmp:
            data = _fixture_data()
            data["results"][0]["case_id"] = "A" * 16
            path = _write_json(Path(tmp), "max_case_id.json", data)
            loaded = load_result_file(path)
            self.assertEqual([c.case_id for c in loaded.cases], ["A" * 16])

    def test_array_length_mismatch_skips_case_with_warning(self):
        loaded = load_result_file(TESTCASES / "array_length_mismatch.json")
        self.assertEqual(loaded.cases, [])
        self.assertEqual(loaded.total_cases, 1)
        self.assertEqual(loaded.skipped_cases, 1)
        joined = "\n".join(loaded.warnings)
        self.assertIn("LC1", joined)
        self.assertIn("数组长度不一致", joined)
        self.assertIn("M=10", joined)
        self.assertIn("已跳过", joined)

    def test_missing_field_skips_case_with_warning(self):
        loaded = load_result_file(TESTCASES / "missing_field.json")
        self.assertEqual(loaded.cases, [])
        joined = "\n".join(loaded.warnings)
        self.assertIn("缺少字段", joined)
        self.assertIn("sigma", joined)

    def test_case_ok_false_skips_only_that_case(self):
        loaded = load_result_file(TESTCASES / "case_failed.json")
        self.assertEqual(loaded.total_cases, 2)
        self.assertEqual([c.case_id for c in loaded.cases], ["LC1"])
        self.assertEqual(loaded.skipped_cases, 1)
        joined = "\n".join(loaded.warnings)
        self.assertIn("工况 LC2 计算失败", joined)
        self.assertIn("E_INVALID_LOAD_X", joined)
        self.assertIn("其余工况继续处理", joined)

    def test_partial_top_level_ok_false_keeps_successful_case(self):
        """solve.py 部分失败：顶层 ok=false 但 results 含成功工况、无顶层 error → 仅跳过失败工况。"""
        with tempfile.TemporaryDirectory() as tmp:
            data = _fixture_data()
            data["results"].append(
                {"case_id": "LC2", "ok": False, "error": {"code": "E_INVALID_LOAD_X", "message": "越界"}}
            )
            data["ok"] = False
            path = _write_json(Path(tmp), "partial_top_ok_false.json", data)
            loaded = load_result_file(path)
            self.assertEqual([c.case_id for c in loaded.cases], ["LC1"])
            self.assertEqual(loaded.skipped_cases, 1)
            joined = "\n".join(loaded.warnings)
            self.assertIn("顶层 ok=false", joined)
            self.assertIn("1 个成功工况", joined)
            self.assertIn("仅导出成功工况", joined)
            self.assertIn("工况 LC2 计算失败", joined)

    def test_top_level_ok_false_with_error_or_no_success_still_rejected(self):
        """全局错误（带顶层 error）或全部工况失败时，顶层 ok=false 仍整批拒绝。"""
        base = _fixture_data()
        failed_case = {"case_id": "LC2", "ok": False, "error": {"code": "E_INVALID_LOAD_X", "message": "越界"}}
        scenarios = (
            (
                "with_error",
                {
                    "ok": False,
                    "results": base["results"],
                    "error": {"code": "E_INVALID_VALUE", "message": "全局错误"},
                },
            ),
            ("no_success", {"ok": False, "results": [failed_case]}),
        )
        for label, patch in scenarios:
            with self.subTest(kind=label), tempfile.TemporaryDirectory() as tmp:
                data = _fixture_data()
                data.update(patch)
                path = _write_json(Path(tmp), "top_ok_false.json", data)
                with self.assertRaises(PostExportError) as ctx:
                    load_result_file(path)
                self.assertEqual(ctx.exception.code, "E_TOP_LEVEL_NOT_OK")

    def test_non_numeric_and_bool_values_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = _fixture_data()
            data["results"][0]["M"][0] = True
            path = _write_json(Path(tmp), "bool_value.json", data)
            loaded = load_result_file(path)
            self.assertEqual(loaded.cases, [])
            self.assertIn("不是有效数值", "\n".join(loaded.warnings))

    def test_unsorted_x_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = _fixture_data()
            data["results"][0]["x"][1], data["results"][0]["x"][2] = (
                data["results"][0]["x"][2],
                data["results"][0]["x"][1],
            )
            path = _write_json(Path(tmp), "unsorted_x.json", data)
            loaded = load_result_file(path)
            self.assertEqual(loaded.cases, [])
            self.assertIn("严格递增", "\n".join(loaded.warnings))

    def test_missing_extrema_falls_back_to_samples(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = _fixture_data()
            data["results"][0].pop("extrema")
            path = _write_json(Path(tmp), "no_extrema.json", data)
            loaded = load_result_file(path)
            self.assertEqual(len(loaded.cases), 1)
            case = loaded.cases[0]
            self.assertAlmostEqual(case.M_max, 500000.0, places=6)
            self.assertAlmostEqual(case.w_max_x, 10.0, places=6)
            self.assertAlmostEqual(case.sigma_max_x, 10.0, places=6)
            self.assertIn("缺少 extrema 字段", "\n".join(loaded.warnings))

    def test_sigma_max_x_uses_leftmost_position(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = _fixture_data()
            # 令 |sigma| 在 x=4 与 x=16 同时最大，取最靠左位置 x=4
            data["results"][0]["sigma"] = [0.0, 5.0, 9.0, 5.0, 9.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0]
            path = _write_json(Path(tmp), "sigma_leftmost.json", data)
            loaded = load_result_file(path)
            self.assertEqual(len(loaded.cases), 1)
            self.assertAlmostEqual(loaded.cases[0].sigma_max_x, 4.0, places=6)

    def test_not_a_file(self):
        with self.assertRaises(PostExportError) as ctx:
            load_result_file(REPO_ROOT / "fixtures")
        self.assertEqual(ctx.exception.code, "E_FILE_NOT_FOUND")
        self.assertIn("文件夹而不是文件", ctx.exception.message)

    def test_empty_results_is_handled_with_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = _fixture_data()
            data["results"] = []
            path = _write_json(Path(tmp), "empty_results.json", data)
            loaded = load_result_file(path)
            self.assertEqual(loaded.cases, [])
            self.assertIn("results 为空", "\n".join(loaded.warnings))


class TestCsvExport(unittest.TestCase):
    def test_csv_header_and_values(self):
        case = load_result_file(FIXTURE).cases[0]
        with tempfile.TemporaryDirectory() as tmp:
            path = export_csv(case, Path(tmp) / "LC1.csv")
            self.assertTrue(path.exists())
            rows = list(csv.reader(path.read_text(encoding="utf-8").splitlines()))
        self.assertEqual(tuple(rows[0]), tuple(CSV_HEADER))
        self.assertEqual(tuple(rows[0]), ("x", "M", "V", "w", "sigma"))
        self.assertEqual(len(rows), 1 + 11)
        header = rows[0]
        for row in rows[1:]:
            record = dict(zip(header, map(float, row)))
            index = int(round(record["x"] / 2.0))
            self.assertAlmostEqual(record["x"], case.x[index], places=9)
            self.assertAlmostEqual(record["M"], case.M[index], delta=abs(case.M[index]) * 1e-9 + 1e-6)
            self.assertAlmostEqual(record["V"], case.V[index], delta=1e-6)
            self.assertAlmostEqual(record["w"], case.w[index], delta=1e-11)
            self.assertAlmostEqual(record["sigma"], case.sigma[index], delta=1e-3)
        # 跨中一行抽查
        mid = dict(zip(header, map(float, rows[6])))
        self.assertAlmostEqual(mid["x"], 10.0)
        self.assertAlmostEqual(mid["M"], 500000.0)
        self.assertAlmostEqual(mid["sigma"], 15625000.0, delta=1.0)

    def test_csv_write_failure_raises_chinese_error(self):
        case = load_result_file(FIXTURE).cases[0]
        with tempfile.TemporaryDirectory() as tmp:
            conflict = Path(tmp) / "blocked.csv"
            conflict.mkdir()  # 同名目录导致无法写文件
            with self.assertRaises(PostExportError) as ctx:
                export_csv(case, conflict)
        self.assertEqual(ctx.exception.code, "E_WRITE_FAILED")
        self.assertIn("无法写入 CSV 文件", ctx.exception.message)


class TestSvgPlot(unittest.TestCase):
    def test_all_plots_are_well_formed_and_annotated(self):
        loaded = load_result_file(FIXTURE)
        case = loaded.cases[0]
        with tempfile.TemporaryDirectory() as tmp:
            paths = render_all_plots(case, Path(tmp), bridge=loaded.bridge)
            self.assertEqual([p.name for p in paths], ["LC1_M.svg", "LC1_V.svg", "LC1_w.svg", "LC1_sigma.svg"])
            texts = {p.name: p.read_text(encoding="utf-8") for p in paths}
            for name, text in texts.items():
                root = ET.fromstring(text)  # 必须是合法 XML
                self.assertTrue(text.startswith("<svg "))
                self.assertIn('width="960"', text)
                self.assertIn("关键极值", text)
                self.assertIn("M_max", text)
                self.assertIn("w_max", text)
                self.assertIn("sigma_max", text)

            # 各图标题与专属极值标注
            self.assertIn("弯矩图 M(x)", texts["LC1_M.svg"])
            self.assertIn("M_max = 500000 N·m  @ x = 10.00 m", texts["LC1_M.svg"])
            self.assertIn("剪力图 V(x)", texts["LC1_V.svg"])
            self.assertIn("V_max = 100000 N", texts["LC1_V.svg"])
            self.assertIn("V_min = -100000 N", texts["LC1_V.svg"])
            self.assertIn("挠度图 w(x)", texts["LC1_w.svg"])
            self.assertIn("w_max = 0.054253 m  @ x = 10.00 m", texts["LC1_w.svg"])
            self.assertIn("弯曲正应力图 σ(x)", texts["LC1_sigma.svg"])
            self.assertIn("sigma_max = 1.5625E7 Pa  @ x = 10.00 m", texts["LC1_sigma.svg"])
            # 底部摘要包含三个关键极值及位置
            for text in texts.values():
                self.assertIn("M_max = 500000 N·m @ x = 10.00 m", text)
                self.assertIn("w_max = 0.054253 m @ x = 10.00 m", text)
                self.assertIn("sigma_max = 1.5625E7 Pa @ x = 10.00 m", text)

    def test_negative_moment_chart_annotates_m_min(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = _fixture_data()
            case_raw = data["results"][0]
            # 改写为悬臂梁负弯矩形态
            case_raw["M"] = [0.0, -2.0, -4.0, -6.0, -8.0, -10.0, -12.0, -14.0, -16.0, -18.0, -20.0]
            case_raw["extrema"]["M_max"] = 0.0
            case_raw["extrema"]["M_max_x"] = 0.0
            case_raw["extrema"]["M_min"] = -20.0
            case_raw["extrema"]["M_min_x"] = 20.0
            path = _write_json(Path(tmp), "neg_moment.json", data)
            case = load_result_file(path).cases[0]
            svg_path = render_curve_svg(case, "M", Path(tmp) / "M.svg")
            text = svg_path.read_text(encoding="utf-8")
            self.assertIn("M_min = -20 N·m  @ x = 20.00 m", text)
            ET.fromstring(text)

    def test_unsupported_field_raises_chinese_error(self):
        case = load_result_file(FIXTURE).cases[0]
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(PostExportError) as ctx:
                render_curve_svg(case, "Q", Path(tmp) / "bad.svg")
        self.assertEqual(ctx.exception.code, "E_INVALID_VALUE")
        self.assertIn("不支持的曲线类型", ctx.exception.message)

    def test_aria_label_escapes_double_quotes(self):
        case = load_result_file(FIXTURE).cases[0]
        case.case_id = 'LC"1&<'
        with tempfile.TemporaryDirectory() as tmp:
            path = render_curve_svg(case, "M", Path(tmp) / "quoted.svg")
            text = path.read_text(encoding="utf-8")
            root = ET.fromstring(text)  # 含引号/尖括号的 case_id 仍必须是合法 XML
            self.assertEqual(root.get("aria-label"), '弯矩图 M(x) LC"1&<')
            self.assertIn('aria-label="弯矩图 M(x) LC&quot;1&amp;&lt;"', text)


class TestRunExport(unittest.TestCase):
    def test_success_exports_all_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            err = io.StringIO()
            code = run_export(FIXTURE, tmp, stream=out, err_stream=err)
            self.assertEqual(code, 0)
            self.assertEqual(err.getvalue(), "")
            names = sorted(p.name for p in Path(tmp).iterdir())
            self.assertEqual(
                names,
                ["LC1.csv", "LC1_M.svg", "LC1_V.svg", "LC1_sigma.svg", "LC1_summary.txt", "LC1_w.svg"],
            )
            self.assertIn("M_max=500000", out.getvalue())
            summary = (Path(tmp) / "LC1_summary.txt").read_text(encoding="utf-8")
            self.assertIn("工况 LC1 结果摘要", summary)
            self.assertIn("sigma_max", summary)
            self.assertIn("x,M,V,w,sigma", summary)

    def test_missing_file_returns_2_without_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            err = io.StringIO()
            code = run_export(TESTCASES / "not_exists_res.json", tmp, stream=out, err_stream=err)
            self.assertEqual(code, 2)
            self.assertIn("结果文件不存在", err.getvalue())
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_corrupted_json_returns_2_without_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            err = io.StringIO()
            code = run_export(TESTCASES / "bad_json.json", tmp, stream=out, err_stream=err)
            self.assertEqual(code, 2)
            self.assertIn("JSON 格式损坏", err.getvalue())

    def test_ok_false_returns_2_without_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            err = io.StringIO()
            code = run_export(TESTCASES / "ok_false.json", tmp, stream=out, err_stream=err)
            self.assertEqual(code, 2)
            self.assertIn("ok=false", err.getvalue())

    def test_top_level_ok_non_bool_returns_2_and_writes_nothing(self):
        for label, value in (("string", "false"), ("number", 0), ("null", None)):
            with self.subTest(kind=label), tempfile.TemporaryDirectory() as tmp:
                data = _fixture_data()
                data["ok"] = value
                path = _write_json(Path(tmp), "ok_type.json", data)
                outdir = Path(tmp) / "out"
                out = io.StringIO()
                err = io.StringIO()
                code = run_export(path, outdir, stream=out, err_stream=err)
                self.assertEqual(code, 2)
                self.assertIn("E_INVALID_VALUE", err.getvalue())
                self.assertIn("布尔", err.getvalue())
                self.assertFalse(outdir.exists())
                self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), ["ok_type.json"])

    def test_invalid_case_id_blocks_path_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            data = _fixture_data()
            data["results"][0]["case_id"] = "../escaped"
            res_path = _write_json(tmp_path, "traversal.json", data)
            outdir = tmp_path / "out"
            out = io.StringIO()
            err = io.StringIO()
            code = run_export(res_path, outdir, stream=out, err_stream=err)
            self.assertEqual(code, 2)
            self.assertIn("case_id", err.getvalue())
            self.assertIn("已跳过", err.getvalue())
            # 不得创建输出目录，也不得在 outdir 之外（tmp_path）落任何导出文件
            self.assertFalse(outdir.exists())
            self.assertEqual(sorted(p.name for p in tmp_path.iterdir()), ["traversal.json"])

    def test_write_failure_reports_error_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            outdir = Path(tmp) / "out"
            (outdir / "LC1.csv").mkdir(parents=True)  # 同名目录阻塞 CSV 写入
            out = io.StringIO()
            err = io.StringIO()
            code = run_export(FIXTURE, outdir, stream=out, err_stream=err)
            self.assertEqual(code, 3)
            self.assertIn("无法写入 CSV 文件", err.getvalue())
            self.assertIn("E_WRITE_FAILED", err.getvalue())

    def test_length_mismatch_returns_2_and_no_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            err = io.StringIO()
            code = run_export(TESTCASES / "array_length_mismatch.json", tmp, stream=out, err_stream=err)
            self.assertEqual(code, 2)
            self.assertIn("数组长度不一致", err.getvalue())
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_partial_case_failure_exports_valid_case_and_returns_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            err = io.StringIO()
            code = run_export(TESTCASES / "case_failed.json", tmp, stream=out, err_stream=err)
            self.assertEqual(code, 2)
            self.assertIn("工况 LC2 计算失败", err.getvalue())
            self.assertIn("E_INVALID_LOAD_X", err.getvalue())
            self.assertTrue((Path(tmp) / "LC1.csv").exists())
            self.assertFalse((Path(tmp) / "LC2.csv").exists())
            self.assertIn("LC1", out.getvalue())

    def test_partial_top_level_ok_false_exports_successful_case(self):
        """端到端导出：顶层 ok=false 的部分失败结果仅导出成功工况，退出码 2。"""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            data = _fixture_data()
            data["ok"] = False
            data["results"].append(
                {"case_id": "LC2", "ok": False, "error": {"code": "E_INVALID_LOAD_X", "message": "越界"}}
            )
            res_path = _write_json(tmp_path, "partial.json", data)
            outdir = tmp_path / "out"
            out = io.StringIO()
            err = io.StringIO()
            code = run_export(res_path, outdir, stream=out, err_stream=err)
            self.assertEqual(code, 2)
            self.assertIn("顶层 ok=false", err.getvalue())
            self.assertIn("工况 LC2 计算失败", err.getvalue())
            self.assertIn("LC1", out.getvalue())
            names = sorted(p.name for p in outdir.iterdir())
            self.assertEqual(
                names,
                ["LC1.csv", "LC1_M.svg", "LC1_V.svg", "LC1_sigma.svg", "LC1_summary.txt", "LC1_w.svg"],
            )

    def test_case_filter(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            err = io.StringIO()
            code = run_export(FIXTURE, tmp, case_filter="LC1", stream=out, err_stream=err)
            self.assertEqual(code, 0)
            self.assertTrue((Path(tmp) / "LC1.csv").exists())
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            err = io.StringIO()
            code = run_export(FIXTURE, tmp, case_filter="LC99", stream=out, err_stream=err)
            self.assertEqual(code, 2)
            self.assertIn("未找到工况 LC99", err.getvalue())
            self.assertIn("LC1", err.getvalue())

    def test_outdir_is_file_returns_3(self):
        with tempfile.TemporaryDirectory() as tmp:
            blocker = Path(tmp) / "not_a_dir"
            blocker.write_text("x", encoding="utf-8")
            out = io.StringIO()
            err = io.StringIO()
            code = run_export(FIXTURE, blocker, stream=out, err_stream=err)
            self.assertEqual(code, 3)
            self.assertIn("无法创建输出目录", err.getvalue())

    def test_no_plot_and_no_csv_options(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            err = io.StringIO()
            code = run_export(FIXTURE, tmp, make_plots=False, make_csv=False, stream=out, err_stream=err)
            self.assertEqual(code, 0)
            names = sorted(p.name for p in Path(tmp).iterdir())
            self.assertEqual(names, ["LC1_summary.txt"])


class TestD3StabilityConvention(unittest.TestCase):
    """D3 主窗口对接约定：两个 fixture 的文件名/内容约定与重复运行字节级稳定。"""

    def test_both_fixtures_follow_filename_and_svg_convention(self):
        for fixture, case_id in ((FIXTURE, "LC1"), (MIDPOINT_FIXTURE, "LC2")):
            with self.subTest(fixture=fixture.name), tempfile.TemporaryDirectory() as tmp:
                out = io.StringIO()
                err = io.StringIO()
                code = run_export(fixture, tmp, stream=out, err_stream=err)
                self.assertEqual(code, 0)
                self.assertEqual(err.getvalue(), "")
                self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), _expected_names(case_id))

                csv_path = Path(tmp) / "{}.csv".format(case_id)
                raw_csv = csv_path.read_bytes()
                self.assertFalse(raw_csv.startswith(b"\xef\xbb\xbf"))
                rows = list(csv.reader(raw_csv.decode("utf-8").splitlines()))
                self.assertEqual(rows[0], ["x", "M", "V", "w", "sigma"])
                self.assertEqual(len(rows) - 1, 11)

                for suffix in ("_M", "_V", "_w", "_sigma"):
                    svg_raw = (Path(tmp) / "{}{}.svg".format(case_id, suffix)).read_bytes()
                    self.assertFalse(svg_raw.startswith(b"\xef\xbb\xbf"))
                    svg_text = svg_raw.decode("utf-8")
                    root = ET.fromstring(svg_text)
                    self.assertEqual(root.get("width"), "960")
                    self.assertEqual(root.get("height"), "540")
                    self.assertEqual(root.get("viewBox"), "0 0 960 540")
                    self.assertNotIn("<script", svg_text)
                    self.assertNotIn("<image", svg_text)
                    self.assertIn("工况 {}".format(case_id), svg_text)
                    self.assertIn("关键极值", svg_text)

                summary = (Path(tmp) / "{}_summary.txt".format(case_id)).read_text(encoding="utf-8")
                self.assertIn("工况 {} 结果摘要".format(case_id), summary)
                self.assertIn("来源文件：", summary)
                self.assertIn("x,M,V,w,sigma", summary)

    def test_repeated_runs_are_byte_identical(self):
        for fixture, case_id in ((FIXTURE, "LC1"), (MIDPOINT_FIXTURE, "LC2")):
            with self.subTest(fixture=fixture.name):
                with tempfile.TemporaryDirectory() as tmp1, tempfile.TemporaryDirectory() as tmp2:
                    self.assertEqual(run_export(fixture, tmp1, stream=io.StringIO(), err_stream=io.StringIO()), 0)
                    self.assertEqual(run_export(fixture, tmp2, stream=io.StringIO(), err_stream=io.StringIO()), 0)
                    names = _expected_names(case_id)
                    self.assertEqual(names, sorted(p.name for p in Path(tmp1).iterdir()))
                    for name in names:
                        self.assertEqual(
                            (Path(tmp1) / name).read_bytes(),
                            (Path(tmp2) / name).read_bytes(),
                            msg="{} 两次运行输出不一致".format(name),
                        )


class TestCommandLine(unittest.TestCase):
    def test_script_entry_exit_code_and_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [sys.executable, str(CLI), "--res", str(FIXTURE), "--outdir", tmp],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertTrue((Path(tmp) / "LC1.csv").exists())
            self.assertTrue((Path(tmp) / "LC1_M.svg").exists())
            self.assertIn("[完成] 工况 LC1", proc.stdout)
            self.assertIn("M_max=500000", proc.stdout)
            self.assertIn("已生成 6 个文件", proc.stdout)

    def test_script_entry_missing_file_chinese_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [sys.executable, str(CLI), "--res", str(TESTCASES / "not_exists_res.json"), "--outdir", tmp],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(proc.returncode, 2)
            self.assertIn("结果文件不存在", proc.stderr)


class TestBug023VExtremaAnnotation(unittest.TestCase):
    """D6 BUG-023（#86）：悬臂自由端集中力 V 极值位置与取值口径一致。

    - res.extrema 给出可选 V_max_x / V_min_x 时，摘要/SVG 采用该位置；
      采样序列无法体现的极值（V_min=0 位于自由端外侧）注明“突变另一侧约定值，README DC-03”；
    - 旧 res.json（无 V 位置字段）不再把 V_min=0 错标到采样点 x[argmin(V)]=0.00 m；
    - CSV 仅由 x/M/V/w/sigma 数组决定，本修复不改动 CSV 与曲线数据。
    """

    @staticmethod
    def _cantilever_tip_payload(with_v_positions=True, with_extrema=True):
        L, b, h, E = 20.0, 0.3, 0.8, 3.0e10
        EI = E * b * h ** 3 / 12.0
        W = b * h ** 2 / 6.0
        xs = [float(i * 2) for i in range(11)]
        P = 50000.0
        V = [P] * 11                       # 左极限口径：采样序列全段 +P
        M = [-P * (L - xi) for xi in xs]   # 固端 -P·L → 自由端 0
        w = [P * xi * xi * (3.0 * L - xi) / (6.0 * EI) for xi in xs]
        sigma = [mi / W for mi in M]
        extrema = {
            "M_max": 0.0, "M_max_x": L,
            "M_min": -P * L, "M_min_x": 0.0,
            "V_max": P, "V_min": 0.0,
            "w_max": P * L ** 3 / (3.0 * EI), "w_max_x": L,
            "sigma_max": P * L / W,
        }
        if with_v_positions:
            extrema["V_max_x"] = 0.0
            extrema["V_min_x"] = L
        result = {"case_id": "LC3", "ok": True, "x": xs, "M": M, "V": V, "w": w, "sigma": sigma,
                  "meta": {"solver": "beam-fem-eb2-v1", "n_points": 11, "warnings": []}}
        if with_extrema:
            result["extrema"] = extrema
        return {
            "schema_version": "1.0", "ok": True,
            "bridge": {"type": "cantilever", "L": L, "b": b, "h": h, "E": E, "nu": 0.2},
            "results": [result],
            "meta": {"generated_by": "model_solver/solve.py", "contract_version": "1.0"},
        }

    def test_v_min_position_from_res_annotated_as_convention(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = _write_json(Path(tmp), "cantilever_fixed.json", self._cantilever_tip_payload(with_v_positions=True))
            out = Path(tmp) / "out"
            self.assertEqual(run_export(src, out, stream=io.StringIO(), err_stream=io.StringIO()), 0)
            summary = (out / "LC3_summary.txt").read_text(encoding="utf-8")
            self.assertIn("V_min     = 0 N     @ x = 20.00 m（突变另一侧约定值，README DC-03）", summary)
            self.assertIn("V_max     = 50000 N     @ x = 0.00 m\n", summary)
            self.assertNotIn("V_max     = 50000 N     @ x = 0.00 m（采样点）", summary)
            v_lines = [ln for ln in summary.splitlines() if ln.strip().startswith("V_")]
            self.assertEqual(len(v_lines), 2)
            self.assertFalse(any("（采样点）" in ln for ln in v_lines), msg=v_lines)

            v_svg = (out / "LC3_V.svg").read_text(encoding="utf-8")
            ET.fromstring(v_svg)
            self.assertIn("V_min = 0 N  @ x = 20.00 m（突变另一侧约定值，README DC-03）", v_svg)
            self.assertIn("V_max = 50000 N  @ x = 0.00 m", v_svg)
            self.assertIn(">0</text>", v_svg)  # 纵轴纳入突变另一侧 V_min=0，标点落在真实数值处

            rows = list(csv.reader((out / "LC3.csv").read_text(encoding="utf-8").splitlines()))
            self.assertEqual(rows[0], ["x", "M", "V", "w", "sigma"])
            self.assertEqual(len(rows) - 1, 11)
            self.assertTrue(all(row[2] == "50000.0" or float(row[2]) == 50000.0 for row in rows[1:]))

    def test_legacy_res_without_v_positions_does_not_mislabel_sample_point(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = _write_json(Path(tmp), "cantilever_legacy.json", self._cantilever_tip_payload(with_v_positions=False))
            out = Path(tmp) / "out"
            self.assertEqual(run_export(src, out, stream=io.StringIO(), err_stream=io.StringIO()), 0)
            summary = (out / "LC3_summary.txt").read_text(encoding="utf-8")
            self.assertIn("V_min     = 0 N     @ 位置未提供（突变另一侧约定值，README DC-03）", summary)
            self.assertNotIn("V_min     = 0 N     @ x = 0.00 m", summary)
            # 旧 res.json 下 V_max 仍在采样序列中且无位置字段：保留“（采样点）”兜底
            self.assertIn("V_max     = 50000 N     @ x = 0.00 m（采样点）", summary)
            v_svg = (out / "LC3_V.svg").read_text(encoding="utf-8")
            ET.fromstring(v_svg)
            self.assertIn("V_min = 0 N（突变另一侧约定值，README DC-03；位置未提供）", v_svg)
            self.assertIn(">0</text>", v_svg)

    def test_in_sequence_v_positions_from_res_drop_sample_suffix(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = _fixture_data()
            data["results"][0]["extrema"]["V_max_x"] = 0.0
            data["results"][0]["extrema"]["V_min_x"] = 20.0
            src = _write_json(Path(tmp), "uniform_with_vpos.json", data)
            out = Path(tmp) / "out"
            self.assertEqual(run_export(src, out, stream=io.StringIO(), err_stream=io.StringIO()), 0)
            summary = (out / "LC1_summary.txt").read_text(encoding="utf-8")
            self.assertIn("V_max     = 100000 N     @ x = 0.00 m\n", summary)
            self.assertIn("V_min     = -100000 N     @ x = 20.00 m\n", summary)
            self.assertNotIn("V_max     = 100000 N     @ x = 0.00 m（采样点）", summary)
            v_svg = (out / "LC1_V.svg").read_text(encoding="utf-8")
            self.assertNotIn("突变另一侧", v_svg)
            self.assertIn("V_max = 100000 N  @ x = 0.00 m", v_svg)
            # CSV 不受位置扩展字段影响（与纯 fixture 输出逐字节一致）
            base_out = Path(tmp) / "base"
            self.assertEqual(run_export(FIXTURE, base_out, stream=io.StringIO(), err_stream=io.StringIO()), 0)
            self.assertEqual((out / "LC1.csv").read_bytes(), (base_out / "LC1.csv").read_bytes())

    def test_csv_identical_with_and_without_v_extensions(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_fix = _write_json(Path(tmp), "fix.json", self._cantilever_tip_payload(with_v_positions=True))
            src_old = _write_json(Path(tmp), "old.json", self._cantilever_tip_payload(with_v_positions=False))
            out_fix, out_old = Path(tmp) / "fix", Path(tmp) / "old"
            self.assertEqual(run_export(src_fix, out_fix, stream=io.StringIO(), err_stream=io.StringIO()), 0)
            self.assertEqual(run_export(src_old, out_old, stream=io.StringIO(), err_stream=io.StringIO()), 0)
            self.assertEqual((out_fix / "LC3.csv").read_bytes(), (out_old / "LC3.csv").read_bytes())
            # 缺失 extrema 时按采样点兜底：V 极值退化为序列极值（50000），不再出现约定口径标注
            src_none = _write_json(Path(tmp), "none.json", self._cantilever_tip_payload(with_v_positions=False, with_extrema=False))
            out_none = Path(tmp) / "none"
            self.assertEqual(run_export(src_none, out_none, stream=io.StringIO(), err_stream=io.StringIO()), 0)
            summary = (out_none / "LC3_summary.txt").read_text(encoding="utf-8")
            self.assertIn("V_max     = 50000 N     @ x = 0.00 m（采样点）", summary)
            self.assertNotIn("突变另一侧", summary)
            self.assertEqual((out_none / "LC3.csv").read_bytes(), (out_fix / "LC3.csv").read_bytes())


class TestEngineeringNotation(unittest.TestCase):
    """数值展示统一为工程记数：0.01 ≤ |v| < 1e6 定点、|v| < 1e-6 视为 0、其余大写 E 科学计数法（无 + 号/不补零指数）。"""

    def test_fmt_engineering_examples(self):
        from post_export.svg_plot import _fmt_tick, fmt_engineering, fmt_extrema

        # 定点小数（去尾随 0）；极小尘埃量归 0；大数/极小数用大写 E
        self.assertEqual(fmt_extrema(500000.0), "500000")
        self.assertEqual(fmt_extrema(-1.6666667e-9), "0")
        self.assertEqual(fmt_extrema(0.054253472222), "0.054253")
        self.assertEqual(fmt_extrema(15624999.999999996), "1.5625E7")
        self.assertEqual(fmt_extrema(9100000.0), "9.1E6")
        self.assertEqual(fmt_extrema(910000.0), "910000")
        self.assertEqual(fmt_extrema(0.092517763), "0.092518")
        self.assertEqual(fmt_extrema(0.00123456), "1.23456E-3")
        self.assertEqual(fmt_extrema(0.0), "0")
        # 旧格式化器的缺陷：整数/小值被写成 5.000e+05 / -2.000e+01 / -1.667e-09
        for bad in ("e+0", "e-0", "e+", "e-"):
            self.assertNotIn(bad, fmt_extrema(500000.0) + fmt_extrema(-20.0) + fmt_extrema(15625000.0))
        # 刻度与通用工程记数
        self.assertEqual(_fmt_tick(0.0), "0")
        self.assertEqual(_fmt_tick(500000.0), "500000")
        self.assertEqual(_fmt_tick(1.5e7), "1.5E7")
        self.assertEqual(fmt_engineering(0.054253472222, digits=3), "0.054")
        self.assertEqual(fmt_engineering(-2000000.0, digits=3), "-2E6")


class TestPlotPointsAndCombined(unittest.TestCase):
    """meta.plot_points（绘图关键点）与荷载组合（meta.combined）展示回归。"""

    def _payload_with_plot_points(self) -> dict:
        data = _fixture_data()
        data["results"][0]["meta"]["plot_points"] = [
            {"x": 7.0, "M": 470000.0, "V": 65000.0, "w": 0.04, "sigma": 11750000.0},
            {"x": 7.0, "M": 470000.0, "V": -35000.0, "w": 0.04, "sigma": 11750000.0},
            {"x": 9.183346, "M": 378582.88, "V": -35000.0, "w": 0.0384498, "sigma": 9464572.0},
        ]
        return data

    def test_plot_points_merge_curve_and_keep_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            src = _write_json(d, "pp.json", self._payload_with_plot_points())
            loaded = load_result_file(src)
            self.assertEqual(loaded.warnings, [])
            case = loaded.cases[0]
            self.assertEqual(case.n_points, 11)
            self.assertEqual(len(case.plot_points), 3)
            xs, ys = case.curve_points("V")
            self.assertEqual(len(xs), 14)
            self.assertEqual(xs, sorted(xs))
            around = [(x, y) for x, y in zip(xs, ys) if abs(x - 7.0) < 1e-9]
            self.assertEqual([round(y, 3) for _, y in around], [65000.0, -35000.0])
            mx, my = case.curve_points("M")
            self.assertEqual([y for x, y in zip(mx, my) if abs(x - 7.0) < 1e-9], [470000.0, 470000.0])

            out = d / "out"
            base = d / "base"
            self.assertEqual(run_export(src, out, stream=io.StringIO(), err_stream=io.StringIO()), 0)
            self.assertEqual(run_export(FIXTURE, base, stream=io.StringIO(), err_stream=io.StringIO()), 0)
            # CSV 仍为原采样点（与无 plot_points 的 fixture 输出逐字节一致）
            self.assertEqual((out / "LC1.csv").read_bytes(), (base / "LC1.csv").read_bytes())
            svg = (out / "LC1_V.svg").read_text(encoding="utf-8")
            import re
            m = re.search(r'<polyline points="([^"]+)"', svg)
            self.assertIsNotNone(m)
            self.assertEqual(len(m.group(1).split()), 14)
            self.assertIn("绘图关键点 +3", svg)
            summary = (out / "LC1_summary.txt").read_text(encoding="utf-8")
            self.assertIn("绘图关键点：3 个", summary)

    def test_invalid_plot_points_ignored_with_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = _fixture_data()
            data["results"][0]["meta"]["plot_points"] = [
                {"x": 7.0},  # 缺字段
                {"x": 7.0, "M": 1.0, "V": 2.0, "w": 3.0, "sigma": 4.0},
                {"x": 99.0, "M": 1.0, "V": 2.0, "w": 3.0, "sigma": 4.0},  # 超出梁长
            ]
            src = _write_json(Path(tmp), "bad_pp.json", data)
            loaded = load_result_file(src)
            case = loaded.cases[0]
            self.assertEqual([p["x"] for p in case.plot_points], [7.0])
            self.assertTrue(any("meta.plot_points" in w and "已忽略" in w for w in loaded.warnings))
            self.assertEqual(case.curve_points("M")[0][0], 0.0)

            data = _fixture_data()
            data["results"][0]["meta"]["plot_points"] = "bad"
            src2 = _write_json(Path(tmp), "bad_pp_type.json", data)
            loaded2 = load_result_file(src2)
            self.assertEqual(loaded2.cases[0].plot_points, [])
            self.assertTrue(any("不是数组" in w for w in loaded2.warnings))

    def test_combined_case_summary_svg_and_sigma_position(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            data = self._payload_with_plot_points()
            r = data["results"][0]
            r["case_id"] = "COMB1"
            r["meta"].update({
                "solver": "superposition-v1",
                "base_solver": "analytic-stub-v0",
                "combined": True,
                "terms": [{"case": "LC1", "factor": 1.0}, {"case": "LC2", "factor": 0.5}],
            })
            r["extrema"]["sigma_max_x"] = 7.0
            src = _write_json(d, "comb.json", data)
            loaded = load_result_file(src)
            case = loaded.cases[0]
            self.assertTrue(case.is_combined)
            self.assertEqual(case.combined_terms_text, "LC1×1 + LC2×0.5")
            self.assertAlmostEqual(case.sigma_max_x, 7.0, places=9)

            out = d / "out"
            self.assertEqual(run_export(src, out, stream=io.StringIO(), err_stream=io.StringIO()), 0)
            summary = (out / "COMB1_summary.txt").read_text(encoding="utf-8")
            self.assertIn("类型：荷载组合（线性叠加 LC1×1 + LC2×0.5", summary)
            self.assertIn("sigma_max = 1.5625E7 Pa    @ x = 7.00 m\n", summary)
            self.assertNotIn("sigma_max = 1.5625E7 Pa    @ x = 7.00 m（采样点）", summary)
            m_svg = (out / "COMB1_M.svg").read_text(encoding="utf-8")
            self.assertIn("荷载组合 COMB1", m_svg)
            self.assertIn("叠加 LC1×1 + LC2×0.5", m_svg)
            self.assertIn("M_max = 500000 N·m  @ x = 10.00 m", m_svg)


if __name__ == "__main__":
    unittest.main()
