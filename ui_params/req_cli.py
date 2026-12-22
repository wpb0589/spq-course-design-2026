#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""参数 / 工况命令行入口（ui_params 的独立脚本形态）。

不启动界面即可产出合法 req.json，供主流程、集成联调与批量脚本调用：

    python ui_params/req_cli.py --preset combo --out out/req_ui_combo.json
    python ui_params/req_cli.py --spec my_form.json --out out/req.json
    python ui_params/req_cli.py --check fixtures/req_simple_uniform.json
    python ui_params/req_cli.py --list-presets

D3 界面集成接口（Issue #6 路线 A / R-002、R-003）：
    python ui_params/req_cli.py --form-spec
    python ui_params/req_cli.py --spec out/ui_form.json --out out/req.json --report out/req_report.json
    python ui_params/req_cli.py --case-map out/req.json

退出码：0 成功；2 输入校验失败或文件无法解析/中文编码异常（不写出/不覆盖 req.json）；
3 写出失败或报告写出失败（输入校验失败且 --report 写出也失败时返回 3，stderr 同时保留
校验问题与报告写出错误）。

--spec 冻结口径（v1.0，2026-12-22，马法镇 ↔ 王鹏博）：
  - 输入：UTF-8 JSON 对象（raw form，结构同 presets[*].raw；数值可为数字或数字字符串，
    schema_version/project/meta/solver 可省略）；校验与规范化由 validator.py 统一执行。
  - 失败时 stderr 统一输出：[校验失败] <来源> …（共 N 项问题）： + 逐条
    [E_CODE] <field>：<中文原因>；坏 JSON / 非 UTF-8 / 文件不可读一律按
    [E_INVALID_JSON] 全局 报出，退出码 2，不打印 Python traceback。
  - req.json 只在退出码 0 时写出；失败时不生成、不覆盖已有 req.json。
  - --report 成功/失败均写出结构化报告（I/O 失败退出码 3）。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ui_params import integration, presets as presets_mod  # noqa: E402
from ui_params.validator import (  # noqa: E402
    E_INVALID_JSON,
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
    except UnicodeDecodeError as exc:
        return None, f"文件 {path} 不是 UTF-8 编码的文本（字节位置 {exc.start}：{exc.reason}）"
    except OSError as exc:
        return None, f"无法读取文件 {path}：{exc}"
    try:
        return json.loads(text), None
    except json.JSONDecodeError as exc:
        return None, f"文件 {path} 不是合法的 JSON：第 {exc.lineno} 行第 {exc.colno} 列，{exc.msg}"
    except RecursionError:
        return None, f"文件 {path} 不是合法的 JSON：嵌套层数过深，无法解析"
    except ValueError as exc:
        # 例如超过 Python int 字符串转换上限的整数字面量（json.loads 抛 ValueError）
        return None, f"文件 {path} 不是合法的 JSON：数值或内容超出可解析范围（{exc}）"


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fp:
        json.dump(payload, fp, ensure_ascii=False, indent=2)
        fp.write("\n")


def write_request(path: Path, req: dict) -> None:
    write_json(path, req)


def print_json(payload) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def emit_report(path: Path | None, report: dict) -> bool:
    """写出 --report 报告；未指定路径时视为成功。"""
    if path is None:
        return True
    try:
        write_json(path, report)
        return True
    except OSError as exc:
        print(f"[错误] 写出报告 {path} 失败：{exc}", file=sys.stderr)
        return False


def resolve_path(path_text: str | None) -> Path | None:
    if not path_text:
        return None
    path = Path(path_text)
    return path if path.is_absolute() else (Path.cwd() / path).resolve()


def print_issues(issues: list[Issue], header: str = "校验失败，未生成 req.json") -> None:
    print(f"[校验失败] {header}（共 {len(issues)} 项问题）：", file=sys.stderr)
    for idx, issue in enumerate(issues, 1):
        where = issue.field or "全局"
        print(f"  {idx}. [{issue.code}] {where}：{issue.message}", file=sys.stderr)


def print_read_error(path: Path, error: str) -> Issue:
    """读取/解析失败按 E_INVALID_JSON 全局问题输出，返回对应 Issue（供 --report 复用）。"""
    issue = Issue("", E_INVALID_JSON, error)
    print_issues([issue], f"{path} 无法解析")
    return issue


def cmd_list_presets() -> int:
    print("内置示例工况（--preset）：")
    for name, item in presets_mod.PRESETS.items():
        print(f"  {name:<20} {item['title']}")
        print(f"  {'':<20} {item['description']}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="梁桥参数/工况输入校验与 req.json 生成（数据契约 v1.0，ui_params 模块；含 D3 集成接口）"
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--preset", choices=list(presets_mod.PRESETS), help="使用内置示例工况")
    source.add_argument("--spec", metavar="RAW_JSON", help="读取原始表单 JSON 并校验后导出")
    source.add_argument("--check", metavar="REQ_JSON", help="仅校验已有 req.json（不写文件，严格口径）")
    source.add_argument(
        "--form-spec",
        action="store_true",
        help="输出表单字段/选项/默认值元数据 JSON（供主窗口生成 Qt 表单，不写 req.json）",
    )
    source.add_argument(
        "--case-map",
        metavar="REQ_JSON",
        help="读取 req.json 并输出工况 id→显示名映射 JSON（R-003：res.json 不含 cases[].name）",
    )
    parser.add_argument(
        "--out",
        metavar="PATH",
        default=None,
        help="输出 req.json 路径（默认：仓库根目录 out/req.json）",
    )
    parser.add_argument(
        "--report",
        metavar="PATH",
        default=None,
        help="写出机器可读校验/导出报告 JSON（--spec/--preset/--check；失败时也写出）",
    )
    parser.add_argument("--list-presets", action="store_true", help="列出内置示例工况")
    args = parser.parse_args(argv)

    if args.list_presets:
        return cmd_list_presets()
    if args.form_spec:
        print_json(integration.form_spec_payload())
        return 0
    if not (args.preset or args.spec or args.check or args.case_map):
        parser.error("请指定 --preset、--spec、--check、--case-map 或 --form-spec 之一（或用 --list-presets 查看示例）")

    if args.case_map:
        req_path = Path(args.case_map)
        raw, error = read_json(req_path)
        if error:
            print_read_error(req_path, error)
            return 2
        issues = validate(raw, strict=True)
        if issues:
            print_issues(issues, f"{req_path} 校验未通过")
            return 2
        req = build_request(raw, strict=True)
        print_json({
            "schema_version": integration.REPORT_SCHEMA_VERSION,
            "module": "ui_params",
            "ok": True,
            "source": str(req_path),
            "cases": integration.case_entries(req),
            "case_map": integration.case_map(req),
        })
        return 0

    out_path = resolve_path(args.out) if args.out else ROOT / "out" / "req.json"
    report_path = resolve_path(args.report)

    if args.check:
        check_path = Path(args.check)
        raw, error = read_json(check_path)
        if error:
            issue = print_read_error(check_path, error)
            report = integration.build_report(
                mode="check",
                source=str(check_path),
                ok=False,
                exit_code=2,
                issues=[issue],
            )
            if not emit_report(report_path, report):
                return 3
            return 2
        # --check 针对已有 req.json：严格口径，入口主要规则与 model_solver/solve.py 一致
        issues = validate(raw, strict=True)
        if issues:
            print_issues(issues, f"{check_path} 校验未通过")
            report = integration.build_report(
                mode="check", source=str(check_path), ok=False, exit_code=2, issues=issues
            )
            if not emit_report(report_path, report):
                return 3
            return 2
        req = build_request(raw, strict=True)
        summary = summarize_request(req)
        report = integration.build_report(
            mode="check",
            source=str(check_path),
            ok=True,
            exit_code=0,
            req=req,
            req_path=str(check_path),
            summary=summary,
        )
        if not emit_report(report_path, report):
            return 3
        print(f"[OK] 校验通过：{check_path}")
        print(f"     {summary}")
        return 0

    if args.preset:
        raw = presets_mod.preset_raw(args.preset)
        label = f"示例工况 {args.preset}"
    else:
        spec_path = Path(args.spec)
        raw, error = read_json(spec_path)
        if error:
            issue = print_read_error(spec_path, error)
            report = integration.build_report(
                mode="export",
                source=str(spec_path),
                ok=False,
                exit_code=2,
                issues=[issue],
            )
            if not emit_report(report_path, report):
                return 3
            return 2
        label = str(spec_path)

    try:
        req = build_request(raw)
    except ValidationError as exc:
        print_issues(exc.issues, f"{label} 校验未通过")
        report = integration.build_report(
            mode="export", source=label, ok=False, exit_code=2, issues=exc.issues
        )
        if not emit_report(report_path, report):
            return 3
        return 2

    try:
        write_request(out_path, req)
    except OSError as exc:
        print(f"[错误] 写出 req.json 失败：{exc}", file=sys.stderr)
        report = integration.build_report(
            mode="export",
            source=label,
            ok=False,
            exit_code=3,
            issues=[Issue("", "E_IO_ERROR", f"写出 req.json 失败：{exc}")],
        )
        emit_report(report_path, report)
        return 3

    summary = summarize_request(req)
    report = integration.build_report(
        mode="export",
        source=label,
        ok=True,
        exit_code=0,
        req=req,
        req_path=str(out_path),
        summary=summary,
    )
    if not emit_report(report_path, report):
        return 3
    print(f"[OK] 已生成 {out_path}")
    print(f"     {summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
