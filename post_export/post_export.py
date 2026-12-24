# -*- coding: utf-8 -*-
"""
后处理独立入口（王嘉程）：读取 res.json -> 校验 -> 导出 CSV + 绘制 M/V/w/sigma 曲线（SVG）。

用法：
    python post_export/post_export.py --res fixtures/res_simple_uniform.json --outdir out/post_export

退出码：0 全部成功；2 输入异常/存在被跳过的工况；3 输出文件写入失败。
所有错误均输出中文提示，不抛出未捕获异常。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional, TextIO, Tuple

if __package__ in (None, ""):  # 直接作为脚本运行：python post_export/post_export.py
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from post_export.csv_writer import CSV_HEADER, export_csv
from post_export.results import (
    CaseData,
    LoadResult,
    PostExportError,
    load_result_file,
    summarize_case,
)
from post_export.svg_plot import BRIDGE_TYPE_CN, fmt_extrema, render_all_plots


def _write_summary(
    case: CaseData,
    result: LoadResult,
    out_dir: Path,
    files: List[str],
) -> Path:
    bridge = result.bridge or {}
    bridge_type = str(bridge.get("type") or "")
    bridge_desc = BRIDGE_TYPE_CN.get(bridge_type, bridge_type or "未提供")
    length = bridge.get("L")
    b_val = bridge.get("b")
    h_val = bridge.get("h")

    def _num(value: object, digits: int = 2) -> str:
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return "{:.{d}f}".format(float(value), d=digits)
        return "—"

    def _v_position_desc(which: str) -> str:
        """V 极值位置说明（BUG-023）：

        - 位置来自 res.extrema 的可选字段 V_max_x/V_min_x（model_solver D6 起给出）：直接采用，不加“（采样点）”；
        - 未给出（旧 res.json / 契约 9 字段）：按采样点兜底，保留“（采样点）”后缀；
        - 极值只存在于突变另一侧、采样序列无法体现（如悬臂自由端集中力 V_min=0）：
          注明“突变另一侧约定值，README DC-03”，不再把该值错标到采样点 x[argmin(V)]。
        """
        in_samples = case.V_max_in_samples if which == "max" else case.V_min_in_samples
        from_res = case.V_max_x_from_res if which == "max" else case.V_min_x_from_res
        x_val = case.V_max_x if which == "max" else case.V_min_x
        if in_samples:
            suffix = "" if from_res else "（采样点）"
            return "@ x = {:.2f} m{}".format(x_val, suffix)
        if from_res:
            return "@ x = {:.2f} m（突变另一侧约定值，README DC-03）".format(x_val)
        return "@ 位置未提供（突变另一侧约定值，README DC-03）"

    lines = [
        "工况 {} 结果摘要".format(case.case_id),
        "=" * 36,
        "来源文件：{}".format(result.path),
        "梁型：{}（{}），L = {} m，b = {} m，h = {} m".format(
            bridge_desc, bridge_type or "—", _num(length), _num(b_val), _num(h_val)
        ),
        "采样点数：{}".format(case.n_points),
    ]
    if case.is_combined:
        lines.append("类型：荷载组合（线性叠加 {}；弹性小变形按叠加原理求解）".format(
            case.combined_terms_text or "—"
        ))
    if case.plot_points:
        lines.append("绘图关键点：{} 个（集中力突变两侧与采样网格外极值点已补入曲线，CSV 仍为原采样点）".format(
            len(case.plot_points)
        ))
    lines += [
        "",
        "极值（按 docs/data_contract.md v1.0，位置单位 m）：",
        "  M_max     = {} N·m   @ x = {:.2f} m".format(fmt_extrema(case.M_max), case.M_max_x),
        "  M_min     = {} N·m   @ x = {:.2f} m".format(fmt_extrema(case.M_min), case.M_min_x),
        "  V_max     = {} N     {}".format(fmt_extrema(case.V_max), _v_position_desc("max")),
        "  V_min     = {} N     {}".format(fmt_extrema(case.V_min), _v_position_desc("min")),
        "  w_max     = {} m     @ x = {:.2f} m".format(fmt_extrema(case.w_max), case.w_max_x),
        "  sigma_max = {} Pa    @ x = {:.2f} m{}".format(
            fmt_extrema(case.sigma_max),
            case.sigma_max_x,
            "" if "sigma_max_x" in case.extrema_from_res else "（采样点）",
        ),
        "",
        "导出文件：",
        "  CSV 列：{}".format(",".join(CSV_HEADER)),
    ]
    lines.extend("  - {}".format(name) for name in files)
    path = out_dir / "{}_summary.txt".format(case.case_id)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError as exc:
        raise PostExportError(
            "E_WRITE_FAILED",
            "无法写入摘要文件：{}（{}）。请检查输出目录是否存在写权限、文件是否被占用。".format(
                path, exc
            ),
        )
    return path


def run_export(
    res_path: str | Path,
    out_dir: str | Path,
    case_filter: Optional[str] = None,
    make_plots: bool = True,
    make_csv: bool = True,
    stream: Optional[TextIO] = None,
    err_stream: Optional[TextIO] = None,
) -> int:
    """执行一次完整导出，返回进程退出码（0/2/3），不抛出未捕获异常。"""
    out_stream = stream or sys.stdout
    error_stream = err_stream or sys.stderr

    try:
        loaded = load_result_file(res_path)
    except PostExportError as exc:
        print("[错误] {}（{}）".format(exc.message, exc.code), file=error_stream)
        return 2

    for warning in loaded.warnings:
        print("[警告] {}".format(warning), file=error_stream)

    if not loaded.cases:
        if not loaded.warnings:
            print("[错误] 结果文件中没有可用的工况数据，未生成图表与 CSV。", file=error_stream)
        return 2

    selected: List[CaseData] = loaded.cases
    if case_filter:
        selected = [case for case in loaded.cases if case.case_id == case_filter]
        if not selected:
            available = "、".join(case.case_id for case in loaded.cases)
            print(
                "[错误] 未找到工况 {}，可用的工况为：{}。".format(case_filter, available),
                file=error_stream,
            )
            return 2

    out_path = Path(out_dir)
    try:
        out_path.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(
            "[错误] 无法创建输出目录：{}（{}）。请检查路径是否合法、是否有写权限。".format(
                out_path, exc
            ),
            file=error_stream,
        )
        return 3

    has_case_problem = loaded.skipped_cases > 0
    had_write_error = False
    for case in selected:
        files: List[str] = []
        try:
            if make_csv:
                csv_path = export_csv(case, out_path / "{}.csv".format(case.case_id))
                files.append(csv_path.name)
            if make_plots:
                for plot_path in render_all_plots(case, out_path, bridge=loaded.bridge):
                    if plot_path.name not in files:
                        files.append(plot_path.name)
            summary_path = _write_summary(case, loaded, out_path, files)
            files.append(summary_path.name)
        except PostExportError as exc:
            print("[错误] {}（{}）".format(exc.message, exc.code), file=error_stream)
            had_write_error = True
            continue

        print("[完成] {}".format(summarize_case(case)), file=out_stream)
        print(
            "[输出] 工况 {}：已生成 {} 个文件 -> {}".format(
                case.case_id, len(files), out_path
            ),
            file=out_stream,
        )

    if had_write_error:
        return 3
    if has_case_problem:
        return 2
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="梁桥结果后处理：读取 res.json，标注极值，导出 CSV 并绘制 M/V/w/sigma 曲线（SVG）。"
    )
    parser.add_argument("--res", required=True, help="结果文件路径（res.json）")
    parser.add_argument(
        "--outdir",
        default="out/post_export",
        help="输出目录（默认 out/post_export）",
    )
    parser.add_argument("--case", default=None, help="只导出指定 case_id 的工况（默认导出全部）")
    parser.add_argument("--no-plot", action="store_true", help="不生成 SVG 图表")
    parser.add_argument("--no-csv", action="store_true", help="不生成 CSV")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:  # argparse 已输出中文/英文用法说明
        return int(exc.code) if isinstance(exc.code, int) else 2
    try:
        return run_export(
            res_path=args.res,
            out_dir=args.outdir,
            case_filter=args.case,
            make_plots=not args.no_plot,
            make_csv=not args.no_csv,
        )
    except KeyboardInterrupt:
        print("\n[提示] 已取消导出。", file=sys.stderr)
        return 130
    except Exception as exc:  # 兜底：任何未知异常都转成中文提示，避免界面/命令行崩溃
        print(
            "[错误] 后处理发生未预期异常：{}（{}）。请检查结果文件格式或联系开发人员。".format(
                exc, type(exc).__name__
            ),
            file=sys.stderr,
        )
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
