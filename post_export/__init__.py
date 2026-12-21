# -*- coding: utf-8 -*-
"""
post_export 后处理与导出模块（王嘉程）。

对外只读取 res.json（字段与符号以 docs/data_contract.md v1.0 为准），
提供：读取与校验、极值定位、CSV 导出、SVG 曲线绘制、中文异常提示。
核心实现只依赖 Python 标准库，可在 FastCAE 之外独立运行。
"""

from .results import (
    CaseData,
    LoadResult,
    PostExportError,
    ARRAY_FIELDS,
    EXTREMA_KEYS,
    load_result_file,
)
from .csv_writer import CSV_HEADER, export_csv
from .svg_plot import render_all_plots, render_curve_svg

__all__ = [
    "CaseData",
    "LoadResult",
    "PostExportError",
    "ARRAY_FIELDS",
    "EXTREMA_KEYS",
    "load_result_file",
    "CSV_HEADER",
    "export_csv",
    "render_all_plots",
    "render_curve_svg",
]
