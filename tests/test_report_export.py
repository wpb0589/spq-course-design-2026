# -*- coding: utf-8 -*-
"""report_export 的版本标签 / 环境行 / 全量口径 / 通过率口径 / 执行命令行单测（D4 整改 R-012 / BUG-011 回归）。"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import report_export as R  # noqa: E402


def _report(**over):
    """最小可渲染报告（字段与 report_export.main 输出一致）。"""
    report = {
        "generated_at": "2026-12-22 12:00:00",
        "label": "V1.0",
        "label_source": "auto",
        "args": [],
        "environment": {
            "python": "3.13.0",
            "platform": "Windows 11",
            "git": {
                "branch": "test/v1.0-evidence",
                "commit": "3eaffff",
                "tag": "v1.0",
                "dirty": False,
                "describe": "v1.0",
            },
        },
        "tests": {
            "total": 1,
            "counts": {"passed": 1, "failed": 0, "error": 0, "skipped": 0,
                       "expected_failure": 0, "unexpected_success": 0},
            "passed_rate": 1.0,
            "elapsed_s": 0.01,
            "records": [{"class": "TestCli", "name": "test_demo", "status": "passed",
                         "ms": 1.0, "doc": "示例用例"}],
        },
        "theory": [],
        "batch": None,
        "other_suites": None,
    }
    report.update(over)
    return report


def _env_line(md: str) -> str:
    return next(line for line in md.splitlines() if line.startswith("- 环境："))


class TestReportExport(unittest.TestCase):
    def test_default_label_prefers_exact_tag(self):
        """有精确 tag 用 tag；无 tag 回退 分支@提交；dirty 追加 -dirty。"""
        self.assertEqual(R.default_label(
            {"tag": "v1.0", "commit": "3eaffff", "branch": "test/v1.0-evidence", "dirty": False}), "v1.0")
        self.assertEqual(R.default_label(
            {"tag": "v1.0", "commit": "3eaffff", "branch": "x", "dirty": True}), "v1.0-dirty")
        self.assertEqual(R.default_label(
            {"tag": "", "commit": "abc1234", "branch": "feat/x", "dirty": False}), "feat/x@abc1234")
        self.assertEqual(R.default_label(
            {"tag": "", "commit": "abc1234", "branch": "HEAD", "dirty": False}), "detached@abc1234")

    def test_render_md_env_line_uses_tag_when_exact_match(self):
        """精确 tag 匹配时环境行写 `git <tag> @ <commit>`，不再显示特性分支名；无 tag 时保持分支@提交。"""
        md = R.render_md(_report())
        line = _env_line(md)
        self.assertIn("git v1.0 @ 3eaffff", line)
        self.assertNotIn("test/v1.0-evidence", line)

        no_tag = _report()
        no_tag["environment"]["git"] = {
            "branch": "feat/x", "commit": "abc1234", "tag": "", "dirty": False, "describe": "abc1234",
        }
        line2 = _env_line(R.render_md(no_tag))
        self.assertIn("git feat/x @ abc1234", line2)

        dirty = _report()
        dirty["environment"]["git"] = {
            "branch": "test/v1.0-evidence", "commit": "3eaffff", "tag": "v1.0",
            "dirty": True, "describe": "v1.0-dirty",
        }
        self.assertIn("git v1.0 @ 3eaffff", _env_line(R.render_md(dirty)))
        self.assertIn("未提交改动", _env_line(R.render_md(dirty)))

    def test_render_md_other_suites_counts_and_footnote(self):
        """未传 --all-suites 时给出 tests 套件口径脚注；传入时列出另两套件实跑计数与全量合计。"""
        md = R.render_md(_report())
        self.assertIn("只统计 `tests/` 套件", md)
        self.assertIn("--all-suites", md)

        with_other = _report(other_suites=[
            {"suite": "ui_params", "total": 60, "ok": True, "returncode": 0, "elapsed_s": 12.30},
            {"suite": "post_export", "total": 31, "ok": True, "returncode": 0, "elapsed_s": 0.60},
        ])
        md2 = R.render_md(with_other)
        self.assertIn("| ui_params | 60 | OK | 12.30 |", md2)
        self.assertIn("| post_export | 31 | OK | 0.60 |", md2)
        self.assertIn("全量合计 92 条", md2)

    def test_passed_rate_excludes_skipped_and_expected_failure(self):
        """T4-03：通过率 = passed / total，跳过与预期失败不计为通过；OK 判定只看失败/错误/意外通过。"""
        counts = {"passed": 3, "failed": 0, "error": 0, "skipped": 1,
                  "expected_failure": 1, "unexpected_success": 0}
        self.assertEqual(R.pass_rate(counts, 5), 0.6)
        self.assertEqual(R.pass_rate(counts, 0), 0.0)
        self.assertTrue(R.tests_ok(counts))
        self.assertFalse(R.tests_ok(dict(counts, failed=1)))
        self.assertFalse(R.tests_ok(dict(counts, error=1)))
        self.assertFalse(R.tests_ok(dict(counts, unexpected_success=1)))
        # 渲染口径说明与 OK 判定：有跳过但无失败时，全量表中 tests 仍为 OK
        rep = _report()
        rep["tests"]["counts"] = counts
        rep["tests"]["passed_rate"] = 0.6
        rep["tests"]["ok"] = True
        rep["other_suites"] = [{"suite": "ui_params", "total": 10, "ok": True, "returncode": 0, "elapsed_s": 1.0}]
        md = R.render_md(rep)
        self.assertIn("不计为通过", md)
        self.assertIn("| tests（本报告第 1 节） | 1 | OK |", md)

    def test_render_md_command_line_and_label_source(self):
        """T4-04：报告记录实际参数 args 与 label_source，Markdown 渲染实际命令行与标签来源。"""
        manual = _report(label_source="manual",
                         args=["--label", "V1.0", "--repeat", "3", "--all-suites"])
        md = R.render_md(manual)
        self.assertIn("- 执行命令：`python tests/report_export.py --label V1.0 --repeat 3 --all-suites`", md)
        self.assertIn("版本标签：V1.0（手工指定 --label）", md)

        auto = _report(label="feat/x@abc1234", label_source="auto", args=[])
        md2 = R.render_md(auto)
        self.assertIn("- 执行命令：`python tests/report_export.py`", md2)
        self.assertIn("版本标签：feat/x@abc1234（自动取 git tag/分支@提交）", md2)

        # 带空格的参数加引号；旧报告无 args/label_source 时向后兼容
        legacy = _report(args=["--out", "out/my report.json"])
        legacy.pop("label_source")
        self.assertEqual(R.command_text(legacy),
                         'python tests/report_export.py --out "out/my report.json"')
        self.assertIn("版本标签：V1.0", R.render_md(legacy))


if __name__ == "__main__":
    unittest.main()
