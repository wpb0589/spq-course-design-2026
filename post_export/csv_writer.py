# -*- coding: utf-8 -*-
"""CSV 导出：列固定为 x,M,V,w,sigma（只依赖标准库）。"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Sequence

from .results import CaseData, PostExportError

CSV_HEADER: Sequence[str] = ("x", "M", "V", "w", "sigma")


def format_csv_number(value: float) -> str:
    """用 12 位有效数字输出，去掉二进制浮点尾差同时保留足够精度。"""
    value = float(value)
    if value == 0.0:
        return "0"
    return format(value, ".12g")


def export_csv(case: CaseData, output_path: str | Path) -> Path:
    """
    把单个工况导出为 CSV，列为 x,M,V,w,sigma。

    写入失败时抛出 PostExportError(E_WRITE_FAILED)，message 为中文。
    """
    path = Path(output_path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(list(CSV_HEADER))
            for x, m, v, w, sigma in zip(case.x, case.M, case.V, case.w, case.sigma):
                writer.writerow(
                    [
                        format_csv_number(x),
                        format_csv_number(m),
                        format_csv_number(v),
                        format_csv_number(w),
                        format_csv_number(sigma),
                    ]
                )
    except OSError as exc:
        raise PostExportError(
            "E_WRITE_FAILED",
            "无法写入 CSV 文件：{}（{}）。请检查输出目录是否存在写权限、文件是否被占用。".format(
                path, exc
            ),
        )
    return path
