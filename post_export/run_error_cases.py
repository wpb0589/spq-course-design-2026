# -*- coding: utf-8 -*-
"""
异常用例演示脚本（王嘉程）：逐个运行异常 res.json，展示中文提示且程序不崩溃。

用法：
    python post_export/run_error_cases.py
    python post_export/run_error_cases.py --outdir out/error_demo

覆盖 3 类必需异常：
  E-01 结果文件缺失
  E-02 JSON 文件损坏
  E-03 顶层 ok=false / 数组长度不一致 / 单工况 ok=false（其余工况继续导出）
另附 E-04 缺少字段（缺少 sigma 数组）。
"""

from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path
from typing import List, Tuple

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from post_export.post_export import run_export

HERE = Path(__file__).resolve().parent
CASES = HERE / "testcases"


def _demo_cases() -> List[Tuple[str, str, Path, int, Tuple[str, ...]]]:
    return [
        ("E-01", "结果文件缺失", CASES / "not_exists_res.json", 2, ("结果文件不存在",)),
        ("E-02", "JSON 文件损坏", CASES / "bad_json.json", 2, ("JSON 格式损坏",)),
        ("E-03a", "顶层 ok=false", CASES / "ok_false.json", 2, ("ok=false",)),
        (
            "E-03b",
            "数组长度不一致",
            CASES / "array_length_mismatch.json",
            2,
            ("数组长度不一致",),
        ),
        (
            "E-03c",
            "单工况 ok=false（其余工况继续）",
            CASES / "case_failed.json",
            2,
            ("计算失败", "LC1"),
        ),
        ("E-04", "缺少字段 sigma", CASES / "missing_field.json", 2, ("缺少字段",)),
    ]


def run_demos(outdir: Path) -> int:
    print("=" * 72)
    print("post_export 异常用例演示（中文提示、不崩溃）")
    print("=" * 72)
    all_ok = True
    for code, title, res_path, expect_exit, expect_text in _demo_cases():
        out_stream = io.StringIO()
        err_stream = io.StringIO()
        exit_code = run_export(
            res_path=res_path,
            out_dir=outdir / code,
            stream=out_stream,
            err_stream=err_stream,
        )
        merged = out_stream.getvalue() + err_stream.getvalue()
        matched = exit_code == expect_exit and all(token in merged for token in expect_text)
        all_ok = all_ok and matched
        print("\n[{}] {} -> 退出码 {}（期望 {}，{}）".format(
            code, title, exit_code, expect_exit, "通过" if matched else "未通过"
        ))
        print("  输入：{}".format(res_path))
        for line in merged.strip().splitlines():
            print("  " + line)
        if code == "E-03c":
            exported = sorted(p.name for p in (outdir / code).glob("*")) if (outdir / code).exists() else []
            print("  已产出文件：{}".format("、".join(exported) if exported else "（无）"))
            if "LC1.csv" not in exported:
                all_ok = False
    print("\n" + "=" * 72)
    print("演示结果：{}".format("全部通过" if all_ok else "存在未通过项，请检查上方输出"))
    return 0 if all_ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="运行 post_export 异常用例演示")
    parser.add_argument("--outdir", default="out/error_demo", help="演示输出目录（默认 out/error_demo）")
    args = parser.parse_args()
    try:
        return run_demos(Path(args.outdir))
    except Exception as exc:  # 演示脚本本身也不应崩溃
        print("[错误] 异常用例演示脚本运行失败：{}（{}）".format(exc, type(exc).__name__), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
