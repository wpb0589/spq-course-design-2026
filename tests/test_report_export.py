# -*- coding: utf-8 -*-
"""report_export 的版本标签 / 环境行 / 全量口径渲染单测（D4 整改 R-012 / BUG-011 回归）。

只测纯函数（default_label / git_env_text / render_md），不调用求解器、不写文件，毫秒级。
"""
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


if __name__ == "__main__":
    unittest.main()
