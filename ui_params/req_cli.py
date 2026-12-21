#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""参数 / 工况命令行入口（ui_params 的独立脚本形态）。

不启动界面即可产出合法 req.json，供主流程、集成联调与批量脚本调用：

    python ui_params/req_cli.py --preset combo --out out/req_ui_combo.json
    python ui_params/req_cli.py --spec my_form.json --out out/req.json
    python ui_params/req_cli.py --check fixtures/req_simple_uniform.json
    python ui_params/req_cli.py --list-presets

退出码：0 成功；2 输入校验失败或文件无法解析（不写出 req.json）；3 写出失败。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ui_params import presets as presets_mod  # noqa: E402
from ui_params.validator import (  # noqa: E402
    Issue,
    ValidationError,
    build_request,
    summarize_request,
    validate,
)


def read_json(path: Path):
    """读取 JSON 文件，返回 (数据, 错误信息)。"""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        return None, f"无法读取文件 {path}：{exc}"
    try:
        return json.loads(text), None
    except json.JSONDecodeError as exc:
        return None, f"文件 {path} 不是合法的 JSON：第 {exc.lineno} 行第 {exc.colno} 列，{exc.msg}"


def write_request(path: Path, req: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fp:
        json.dump(req, fp, ensure_ascii=False, indent=2)
        fp.write("\n")


def print_issues(issues: list[Issue], header: str = "校验失败，未生成 req.json") -> None:
    print(f"[校验失败] {header}（共 {len(issues)} 项问题）：", file=sys.stderr)
    for idx, issue in enumerate(issues, 1):
        where = issue.field or "全局"
        print(f"  {idx}. [{issue.code}] {where}：{issue.message}", file=sys.stderr)


def cmd_list_presets() -> int:
    print("内置示例工况（--preset）：")
    for name, item in presets_mod.PRESETS.items():
        print(f"  {name:<20} {item['title']}")
        print(f"  {'':<20} {item['description']}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="梁桥参数/工况输入校验与 req.json 生成（数据契约 v1.0，ui_params 模块）"
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--preset", choices=list(presets_mod.PRESETS), help="使用内置示例工况")
    source.add_argument("--spec", metavar="RAW_JSON", help="读取原始表单 JSON 并校验后导出")
    source.add_argument("--check", metavar="REQ_JSON", help="仅校验已有 req.json（不写文件）")
    parser.add_argument(
        "--out",
        metavar="PATH",
        default=None,
        help="输出 req.json 路径（默认：仓库根目录 out/req.json）",
    )
    parser.add_argument("--list-presets", action="store_true", help="列出内置示例工况")
    args = parser.parse_args(argv)

    if args.list_presets:
        return cmd_list_presets()
    if not (args.preset or args.spec or args.check):
        parser.error("请指定 --preset、--spec 或 --check 之一（或用 --list-presets 查看示例）")

    out_path = Path(args.out) if args.out else ROOT / "out" / "req.json"
    if not out_path.is_absolute():
        out_path = (Path.cwd() / out_path).resolve()

    if args.check:
        check_path = Path(args.check)
        raw, error = read_json(check_path)
        if error:
            print(f"[错误] {error}", file=sys.stderr)
            return 2
        # --check 针对已有 req.json：严格口径，与 model_solver/solve.py 入口校验一致
        issues = validate(raw, strict=True)
        if issues:
            print_issues(issues, f"{check_path} 校验未通过")
            return 2
        req = build_request(raw, strict=True)
        print(f"[OK] 校验通过：{check_path}")
        print(f"     {summarize_request(req)}")
        return 0

    if args.preset:
        raw = presets_mod.preset_raw(args.preset)
        label = f"示例工况 {args.preset}"
    else:
        spec_path = Path(args.spec)
        raw, error = read_json(spec_path)
        if error:
            print(f"[错误] {error}", file=sys.stderr)
            return 2
        label = str(spec_path)

    try:
        req = build_request(raw)
    except ValidationError as exc:
        print_issues(exc.issues, f"{label} 校验未通过")
        return 2

    try:
        write_request(out_path, req)
    except OSError as exc:
        print(f"[错误] 写出 req.json 失败：{exc}", file=sys.stderr)
        return 3

    print(f"[OK] 已生成 {out_path}")
    print(f"     {summarize_request(req)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
