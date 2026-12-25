# -*- coding: utf-8 -*-
"""
res.json 读取、校验与极值整理（只依赖标准库）。

设计要点：
- 全局错误（文件缺失、JSON 损坏、顶层 ok=false 且 results 为空/带顶层 error、
  无任何成功工况等）抛出 PostExportError，
  错误信息均为中文可读说明，并带稳定的错误码，供 CLI / FastCAE 侧统一展示。
- 单个工况失败（ok=false、数组长度不一致等）不中断整体流程：
  记录中文警告到 LoadResult.warnings，跳过该工况，其余工况继续。
- 部分失败（solve.py 顶层 ok=false，但 results 中仍有成功工况且无顶层 error）：
  按单工况失败处理，仅导出成功工况（退出码 2），不整批拒绝。
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

ARRAY_FIELDS: Tuple[str, ...] = ("x", "M", "V", "w", "sigma")

# 契约 cases[].id / results[].case_id：1~16 位字母、数字、下划线或短横线
CASE_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,16}")

EXTREMA_KEYS: Tuple[str, ...] = (
    "M_max",
    "M_max_x",
    "M_min",
    "M_min_x",
    "V_max",
    "V_min",
    "w_max",
    "w_max_x",
    "sigma_max",
)

# 便于界面显示的工况/字段中文名
FIELD_LABELS: Dict[str, str] = {
    "x": "位置 x",
    "M": "弯矩 M",
    "V": "剪力 V",
    "w": "挠度 w",
    "sigma": "应力 sigma",
}


class PostExportError(Exception):
    """后处理输入/输出错误基类，message 为中文可读提示。"""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message

    def __str__(self) -> str:  # pragma: no cover - 简单转发
        return self.message


class CaseDataError(PostExportError):
    """单个工况数据错误（内部使用，由加载器转为警告并跳过该工况）。"""


@dataclass
class CaseData:
    """单个成功工况的曲线数据与极值。"""

    case_id: str
    x: List[float]
    M: List[float]
    V: List[float]
    w: List[float]
    sigma: List[float]
    extrema: Dict[str, float]
    meta: Dict[str, Any] = field(default_factory=dict)
    # res.extrema 中显式给出（而非按采样点兜底）的可选位置字段：sigma_max_x / V_max_x / V_min_x
    extrema_from_res: Set[str] = field(default_factory=set)
    # 可选绘图关键点（meta.plot_points）：集中力突变两侧极限点与采样网格外极值点，
    # 仅用于绘图时补充到原等距采样曲线上（CSV 与契约数组仍保持原 n_points 采样）
    plot_points: List[Dict[str, float]] = field(default_factory=list)

    @property
    def n_points(self) -> int:
        return len(self.x)

    @property
    def is_combined(self) -> bool:
        """是否为荷载组合（线性叠加）结果：meta.combined == true 且 solver=superposition-v1。"""
        return bool(self.meta.get("combined"))

    @property
    def combined_terms_text(self) -> str:
        """荷载组合叠加式中文文本，如 ``LC1×1 + LC2×1.5``；非组合返回空串。"""
        if not self.is_combined:
            return ""
        terms = self.meta.get("terms")
        if not isinstance(terms, list):
            return ""
        parts: List[str] = []
        for term in terms:
            if not isinstance(term, dict):
                continue
            cid = str(term.get("case") or "")
            factor = term.get("factor", 1.0)
            if not _is_number(factor):
                continue
            parts.append("{}×{:g}".format(cid, float(factor)))
        return " + ".join(parts)

    def curve_points(self, field: str) -> Tuple[List[float], List[float]]:
        """返回用于绘图的 (x, y) 曲线点：原采样点 + meta.plot_points 关键点。

        - plot_points 为空（旧 res.json / 既有 fixtures）：原样返回 (x, 字段值)；
        - 否则剔除与关键点同 x 的原采样点，补入关键点（同一 x 可保留左/右两条，
          如集中力处 V 的左侧极限与右侧极限），并按 x 升序稳定排序。
        """
        ys = getattr(self, field)
        if not self.plot_points:
            return list(self.x), list(ys)
        scale = max(1.0, max((abs(v) for v in self.x), default=0.0))
        tol = 1e-9 * scale
        plot_xs = [p["x"] for p in self.plot_points]
        pairs: List[Tuple[float, float]] = []
        for xv, yv in zip(self.x, ys):
            if any(abs(xv - px) <= tol for px in plot_xs):
                continue
            pairs.append((xv, yv))
        for point in self.plot_points:
            pairs.append((point["x"], point[field]))
        pairs.sort(key=lambda item: item[0])
        return [p[0] for p in pairs], [p[1] for p in pairs]

    @property
    def M_max(self) -> float:
        return self.extrema["M_max"]

    @property
    def M_max_x(self) -> float:
        return self.extrema["M_max_x"]

    @property
    def M_min(self) -> float:
        return self.extrema["M_min"]

    @property
    def M_min_x(self) -> float:
        return self.extrema["M_min_x"]

    @property
    def V_max(self) -> float:
        return self.extrema["V_max"]

    @property
    def V_min(self) -> float:
        return self.extrema["V_min"]

    @property
    def w_max(self) -> float:
        return self.extrema["w_max"]

    @property
    def w_max_x(self) -> float:
        return self.extrema["w_max_x"]

    @property
    def sigma_max(self) -> float:
        return self.extrema["sigma_max"]

    @property
    def sigma_max_x(self) -> float:
        """sigma_max 对应位置：契约未提供 sigma_max_x，按采样点 |sigma| 最大处确定。"""
        if "sigma_max_x" in self.extrema:
            return self.extrema["sigma_max_x"]
        idx = max(range(len(self.sigma)), key=lambda i: abs(self.sigma[i]))
        return self.x[idx]

    @property
    def V_max_x(self) -> float:
        return self.extrema.get("V_max_x", self.x[max(range(len(self.V)), key=lambda i: self.V[i])])

    @property
    def V_min_x(self) -> float:
        return self.extrema.get("V_min_x", self.x[min(range(len(self.V)), key=lambda i: self.V[i])])

    @property
    def V_max_x_from_res(self) -> bool:
        """V_max 位置是否来自 res.extrema 的可选字段 V_max_x；False 表示按采样点兜底。"""
        return "V_max_x" in self.extrema_from_res

    @property
    def V_min_x_from_res(self) -> bool:
        """V_min 位置是否来自 res.extrema 的可选字段 V_min_x；False 表示按采样点兜底。"""
        return "V_min_x" in self.extrema_from_res

    @staticmethod
    def _extreme_in_samples(value: float, seq_value: float) -> bool:
        """extrema 的 V 极值是否能在采样序列（按左极限取值）中找到。

        悬臂梁自由端集中力时 V 序列全段为左极限 +P，而 extrema.V_min=0 位于突变
        另一侧（自由端外侧 x=L，约定口径见 model_solver/README.md DC-03），
        采样序列无法体现该值，此时返回 False，由摘要/SVG 标注为“突变另一侧约定值”。
        """
        scale = max(1.0, abs(value), abs(seq_value))
        return abs(value - seq_value) <= 1e-9 * scale

    @property
    def V_max_in_samples(self) -> bool:
        return self._extreme_in_samples(self.V_max, max(self.V))

    @property
    def V_min_in_samples(self) -> bool:
        return self._extreme_in_samples(self.V_min, min(self.V))


@dataclass
class LoadResult:
    """整份 res.json 的读取结果。"""

    path: str
    schema_version: str
    bridge: Dict[str, Any]
    cases: List[CaseData] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    meta: Dict[str, Any] = field(default_factory=dict)
    total_cases: int = 0

    @property
    def skipped_cases(self) -> int:
        return max(0, self.total_cases - len(self.cases))


def _is_number(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return math.isfinite(float(value))


def _format_error_obj(error: Any) -> str:
    """把 res.json 的 error 对象转成中文说明。"""
    if isinstance(error, dict):
        code = str(error.get("code") or "E_UNKNOWN")
        message = str(error.get("message") or "").strip()
        if message:
            return "错误码 {}：{}".format(code, message)
        return "错误码 {}".format(code)
    if isinstance(error, str) and error.strip():
        return error.strip()
    return "未提供错误详情"


def _read_text(path: Path) -> str:
    if path.is_dir():
        raise PostExportError(
            "E_FILE_NOT_FOUND",
            "结果文件路径指向的是文件夹而不是文件：{}。请指定 res.json 文件。".format(path),
        )
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        raise PostExportError(
            "E_FILE_NOT_FOUND",
            "结果文件不存在：{}。请确认求解已完成，或检查结果文件路径是否正确。".format(path),
        )
    except PermissionError:
        raise PostExportError(
            "E_FILE_READ_FAILED",
            "没有权限读取结果文件：{}。请检查文件权限或是否被其他程序占用。".format(path),
        )
    except OSError as exc:
        raise PostExportError(
            "E_FILE_READ_FAILED",
            "读取结果文件失败：{}（{}）。请检查磁盘与文件状态。".format(path, exc),
        )
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise PostExportError(
            "E_INVALID_JSON",
            "结果文件不是有效的 UTF-8 文本，可能已损坏：{}。请重新运行求解生成结果文件。".format(path),
        )


def _parse_json(text: str, path: Path) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise PostExportError(
            "E_INVALID_JSON",
            "结果文件 JSON 格式损坏，无法解析：{}（第 {} 行第 {} 列：{}）。"
            "请重新运行求解，或检查文件是否写入完整。".format(path, exc.lineno, exc.colno, exc.msg),
        )
    except RecursionError:
        raise PostExportError(
            "E_INVALID_JSON",
            "结果文件 JSON 嵌套层级过深，无法解析：{}。请检查文件内容是否正确。".format(path),
        )


def _derive_extrema(
    x: List[float],
    M: List[float],
    V: List[float],
    w: List[float],
    sigma: List[float],
) -> Dict[str, float]:
    """按采样点推导极值（仅在 extrema 缺失/非法时作为兜底）。"""
    i_mmax = max(range(len(M)), key=lambda i: M[i])
    i_mmin = min(range(len(M)), key=lambda i: M[i])
    i_vmax = max(range(len(V)), key=lambda i: V[i])
    i_vmin = min(range(len(V)), key=lambda i: V[i])
    i_wmax = max(range(len(w)), key=lambda i: w[i])
    i_smax = max(range(len(sigma)), key=lambda i: abs(sigma[i]))
    return {
        "M_max": float(M[i_mmax]),
        "M_max_x": float(x[i_mmax]),
        "M_min": float(M[i_mmin]),
        "M_min_x": float(x[i_mmin]),
        "V_max": float(V[i_vmax]),
        "V_max_x": float(x[i_vmax]),
        "V_min": float(V[i_vmin]),
        "V_min_x": float(x[i_vmin]),
        "w_max": float(w[i_wmax]),
        "w_max_x": float(x[i_wmax]),
        "sigma_max": float(abs(sigma[i_smax])),
        "sigma_max_x": float(x[i_smax]),
    }


def _build_extrema(
    raw_extrema: Any,
    x: List[float],
    M: List[float],
    V: List[float],
    w: List[float],
    sigma: List[float],
) -> Tuple[Dict[str, float], List[str], Set[str]]:
    """优先采用契约给出的精确 extrema，缺失字段按采样点兜底并给出警告。

    返回 (extrema, warnings, provided)：provided 为 raw extrema 中显式给出的
    可选位置字段集合（sigma_max_x / V_max_x / V_min_x）。
    """
    derived = _derive_extrema(x, M, V, w, sigma)
    warnings: List[str] = []
    extrema: Dict[str, float] = dict(derived)
    provided: Set[str] = set()
    if isinstance(raw_extrema, dict):
        missing: List[str] = []
        for key in EXTREMA_KEYS:
            value = raw_extrema.get(key)
            if _is_number(value):
                extrema[key] = float(value)
            else:
                missing.append(key)
        # 可选扩展字段：sigma_max_x（后续契约）与 V_max_x / V_min_x（D6 BUG-023 只增扩展）
        for key in ("sigma_max_x", "V_max_x", "V_min_x"):
            value = raw_extrema.get(key)
            if _is_number(value):
                extrema[key] = float(value)
                provided.add(key)
        if missing:
            warnings.append(
                "extrema 缺少或包含非法字段（{}），已按采样点重新计算。".format("、".join(missing))
            )
    else:
        warnings.append("缺少 extrema 字段，已按采样点重新计算极值。")
    return extrema, warnings, provided


def _validate_arrays(raw: Dict[str, Any], case_id: str) -> Dict[str, List[float]]:
    missing = [f for f in ARRAY_FIELDS if f not in raw]
    if missing:
        raise CaseDataError(
            "E_MISSING_FIELD",
            "工况 {} 缺少字段：{}，无法绘图或导出 CSV".format(case_id, "、".join(missing)),
        )

    arrays: Dict[str, List[float]] = {}
    for field_name in ARRAY_FIELDS:
        value = raw[field_name]
        if not isinstance(value, list):
            raise CaseDataError(
                "E_INVALID_VALUE",
                "工况 {} 的字段 {} 应为数值数组，实际类型为 {}".format(
                    case_id, field_name, type(value).__name__
                ),
            )
        if len(value) < 2:
            raise CaseDataError(
                "E_INVALID_VALUE",
                "工况 {} 的字段 {} 只有 {} 个采样点，至少需要 2 个才能绘制曲线".format(
                    case_id, field_name, len(value)
                ),
            )
        numbers: List[float] = []
        for index, item in enumerate(value):
            if not _is_number(item):
                raise CaseDataError(
                    "E_INVALID_VALUE",
                    "工况 {} 的字段 {} 第 {} 个元素不是有效数值：{!r}".format(
                        case_id, field_name, index + 1, item
                    ),
                )
            numbers.append(float(item))
        arrays[field_name] = numbers

    lengths = {f: len(arrays[f]) for f in ARRAY_FIELDS}
    if len(set(lengths.values())) != 1:
        detail = "，".join("{}={}".format(f, lengths[f]) for f in ARRAY_FIELDS)
        raise CaseDataError(
            "E_ARRAY_LENGTH_MISMATCH",
            "工况 {} 数组长度不一致（{}），无法绘图或导出 CSV".format(case_id, detail),
        )

    x_values = arrays["x"]
    for index in range(len(x_values) - 1):
        if x_values[index] >= x_values[index + 1]:
            raise CaseDataError(
                "E_INVALID_VALUE",
                "工况 {} 的 x 坐标未按严格递增顺序排列（第 {} 个点 x={:g}，第 {} 个点 x={:g}）".format(
                    case_id, index + 1, x_values[index], index + 2, x_values[index + 1]
                ),
            )
    return arrays


PLOT_POINT_FIELDS: Tuple[str, ...] = ("x", "M", "V", "w", "sigma")


def _parse_plot_points(raw_meta: Any, case_id: str, x_values: List[float]) -> Tuple[List[Dict[str, float]], List[str]]:
    """解析可选 meta.plot_points（绘图关键点，向后兼容：缺失或非法时忽略并给出中文警告）。"""
    if not isinstance(raw_meta, dict) or "plot_points" not in raw_meta:
        return [], []
    raw_points = raw_meta.get("plot_points")
    if not isinstance(raw_points, list):
        return [], ["工况 {}：meta.plot_points 不是数组，已忽略（曲线仍按原采样点绘制）。".format(case_id)]
    x_lo, x_hi = (min(x_values), max(x_values)) if x_values else (0.0, 0.0)
    tol = 1e-9 * max(1.0, abs(x_lo), abs(x_hi))
    points: List[Dict[str, float]] = []
    skipped = 0
    for item in raw_points:
        if not isinstance(item, dict):
            skipped += 1
            continue
        parsed: Dict[str, float] = {}
        for key in PLOT_POINT_FIELDS:
            value = item.get(key)
            if not _is_number(value):
                break
            parsed[key] = float(value)
        if len(parsed) != len(PLOT_POINT_FIELDS):
            skipped += 1
            continue
        if parsed["x"] < x_lo - tol or parsed["x"] > x_hi + tol:
            skipped += 1
            continue
        if points and parsed["x"] < points[-1]["x"] - tol:
            skipped += 1
            continue
        points.append(parsed)
    warnings: List[str] = []
    if skipped:
        warnings.append(
            "工况 {}：meta.plot_points 中 {} 个关键点格式非法或超出梁长范围，已忽略（曲线按剩余采样点绘制）。".format(
                case_id, skipped
            )
        )
    return points, warnings


def _parse_case(raw: Any, index: int) -> Tuple[Optional[CaseData], List[str]]:
    """解析单个工况；失败时返回 (None, [中文警告])，不抛出到加载器外。"""
    case_label = "第 {} 个工况".format(index + 1)
    if not isinstance(raw, dict):
        return None, ["{}格式错误：应为 JSON 对象，已跳过。".format(case_label)]

    # case_id 必须符合契约 ID 规则，避免非法字符/路径穿越进入输出文件名
    raw_case_id = raw.get("case_id")
    if not isinstance(raw_case_id, str) or CASE_ID_PATTERN.fullmatch(raw_case_id) is None:
        if raw_case_id is None or (isinstance(raw_case_id, str) and not raw_case_id.strip()):
            return None, [
                "{}缺少有效的 case_id（须为 1~16 位字母/数字/下划线/短横线），已跳过。".format(case_label)
            ]
        return None, [
            "{}的 case_id {!r} 不合法（须为 1~16 位字母/数字/下划线/短横线），已跳过。".format(
                case_label, raw_case_id
            )
        ]
    case_id = raw_case_id
    warnings: List[str] = []

    # 单工况 ok 必须是布尔值（缺失或非布尔不能当成功）
    if "ok" not in raw:
        warnings.append(
            "工况 {} 缺少字段 ok，无法确认计算状态，已跳过。其余工况继续处理。".format(case_id)
        )
        return None, warnings
    ok_value = raw.get("ok")
    if not isinstance(ok_value, bool):
        warnings.append(
            "工况 {} 的字段 ok 必须为布尔值 true 或 false，实际类型为 {}，无法确认计算状态，已跳过。其余工况继续处理。".format(
                case_id, type(ok_value).__name__
            )
        )
        return None, warnings
    if ok_value is False:
        desc = _format_error_obj(raw.get("error"))
        warnings.append(
            "工况 {} 计算失败，已跳过（{}）。其余工况继续处理。".format(case_id, desc)
        )
        return None, warnings

    try:
        arrays = _validate_arrays(raw, case_id)
        extrema, ext_warnings, ext_provided = _build_extrema(
            raw.get("extrema"),
            arrays["x"],
            arrays["M"],
            arrays["V"],
            arrays["w"],
            arrays["sigma"],
        )
    except CaseDataError as exc:
        prefix = "工况 {} ".format(case_id)
        if exc.message.startswith(prefix):
            warnings.append("{}，已跳过。".format(exc.message))
        else:
            warnings.append("{}已跳过：{}。".format(prefix, exc.message))
        return None, warnings

    for message in ext_warnings:
        warnings.append("工况 {}：{}".format(case_id, message))

    meta = raw.get("meta") if isinstance(raw.get("meta"), dict) else {}
    plot_points, plot_warnings = _parse_plot_points(meta, case_id, arrays["x"])
    for message in plot_warnings:
        warnings.append(message)
    case = CaseData(
        case_id=case_id,
        x=arrays["x"],
        M=arrays["M"],
        V=arrays["V"],
        w=arrays["w"],
        sigma=arrays["sigma"],
        extrema=extrema,
        meta=meta,
        extrema_from_res=ext_provided,
        plot_points=plot_points,
    )
    return case, warnings


def load_result_file(path: str | Path) -> LoadResult:
    """
    读取并校验 res.json。

    - 全局错误抛出 PostExportError（中文 message）。
    - 单工况错误转为 LoadResult.warnings 并跳过该工况。
    """
    path_obj = Path(path)
    text = _read_text(path_obj)
    data = _parse_json(text, path_obj)

    if not isinstance(data, dict):
        raise PostExportError(
            "E_INVALID_SCHEMA",
            "结果文件顶层应为 JSON 对象，实际为 {}，无法读取。".format(type(data).__name__),
        )

    if "ok" not in data:
        raise PostExportError(
            "E_MISSING_FIELD",
            "结果文件缺少顶层字段 ok，无法确认求解状态。请重新运行求解生成完整结果文件。",
        )
    top_ok = data.get("ok")
    if not isinstance(top_ok, bool):
        raise PostExportError(
            "E_INVALID_VALUE",
            "结果文件顶层字段 ok 必须为布尔值 true 或 false，实际类型为 {}。"
            "无法确认求解状态，请重新运行求解生成完整结果文件。".format(type(top_ok).__name__),
        )
    results = data.get("results")
    partial_failure_warning = None
    if top_ok is False:
        # 区分“全局错误”与“部分工况失败”：
        # - 全局错误：results 为空，或带顶层 error（solve.py 对整份请求失败即如此输出）；
        # - 部分工况失败：results 非空且至少有一条 ok=true、无顶层 error（solve.py 对
        #   单工况失败仍写顶层 ok=false，但其余工况继续求解并保留成功结果）。
        top_error = data.get("error")
        has_top_error = bool(top_error) if isinstance(top_error, (dict, str, list)) else top_error is not None
        ok_count = 0
        if isinstance(results, list):
            for item in results:
                if isinstance(item, dict) and item.get("ok") is True:
                    ok_count += 1
        if ok_count > 0 and not has_top_error:
            partial_failure_warning = (
                "结果文件顶层 ok=false（存在失败工况），但包含 {} 个成功工况；"
                "按单工况失败处理，仅导出成功工况，其余工况继续处理。".format(ok_count)
            )
        else:
            raise PostExportError(
                "E_TOP_LEVEL_NOT_OK",
                "结果文件标记求解失败（ok=false，{}）。请根据错误提示修正输入后重新求解。".format(
                    _format_error_obj(top_error)
                ),
            )

    if not isinstance(results, list):
        raise PostExportError(
            "E_MISSING_FIELD",
            "结果文件缺少 results 数组（或类型错误），无法读取工况结果。",
        )

    bridge = data.get("bridge") if isinstance(data.get("bridge"), dict) else {}
    meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
    load_result = LoadResult(
        path=str(path_obj),
        schema_version=str(data.get("schema_version") or ""),
        bridge=bridge,
        meta=meta,
        total_cases=len(results),
    )

    if partial_failure_warning:
        load_result.warnings.append(partial_failure_warning)

    if not results:
        load_result.warnings.append("结果文件 results 为空，没有可展示的工况。")
        return load_result

    for index, raw_case in enumerate(results):
        case, warnings = _parse_case(raw_case, index)
        load_result.warnings.extend(warnings)
        if case is not None:
            load_result.cases.append(case)

    if not load_result.cases:
        load_result.warnings.append("结果文件中没有可用的工况数据，未生成图表与 CSV。")

    return load_result


def summarize_case(case: CaseData) -> str:
    """生成中文工况摘要（供 CLI / 控制台 / 文档演示使用；数值用工程记数，与结果页一致）。"""
    from .svg_plot import fmt_extrema as fmt_engineering

    return (
        "工况 {cid}：M_max={m} N·m @ x={mx:.2f} m；"
        "w_max={w} m @ x={wx:.2f} m；"
        "sigma_max={s} Pa @ x={sx:.2f} m".format(
            cid=case.case_id,
            m=fmt_engineering(case.M_max),
            mx=case.M_max_x,
            w=fmt_engineering(case.w_max),
            wx=case.w_max_x,
            s=fmt_engineering(case.sigma_max),
            sx=case.sigma_max_x,
        )
    )
