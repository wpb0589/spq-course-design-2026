# -*- coding: utf-8 -*-
"""
SVG 曲线绘制（只依赖标准库，不依赖 matplotlib）。

每张图包含：坐标轴与刻度、网格、曲线与面积填充、极值点标记与中文标注，
以及底部关键极值摘要（M_max / w_max / sigma_max 及其位置）。
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from xml.sax.saxutils import escape

from .results import CaseData, PostExportError

CANVAS_W = 960
CANVAS_H = 540
MARGIN_LEFT = 96
MARGIN_RIGHT = 46
MARGIN_TOP = 78
MARGIN_BOTTOM = 88
PLOT_W = CANVAS_W - MARGIN_LEFT - MARGIN_RIGHT
PLOT_H = CANVAS_H - MARGIN_TOP - MARGIN_BOTTOM

BRIDGE_TYPE_CN = {
    "simply_supported": "简支梁",
    "cantilever": "悬臂梁",
    "continuous": "连续梁",
}

CHART_CONFIG: Dict[str, Dict[str, Any]] = {
    "M": {
        "title": "弯矩图 M(x)",
        "ylabel": "弯矩 M (N·m)",
        "unit": "N·m",
        "color": "#d9480f",
        "fill": "#ffa94d",
    },
    "V": {
        "title": "剪力图 V(x)",
        "ylabel": "剪力 V (N)",
        "unit": "N",
        "color": "#1971c2",
        "fill": "#74c0fc",
    },
    "w": {
        "title": "挠度图 w(x)",
        "ylabel": "挠度 w (m，向下为正)",
        "unit": "m",
        "color": "#2b8a3e",
        "fill": "#8ce99a",
    },
    "sigma": {
        "title": "弯曲正应力图 σ(x)",
        "ylabel": "下缘应力 σ (Pa)",
        "unit": "Pa",
        "color": "#9c36b5",
        "fill": "#d0bfff",
    },
}


def fmt_engineering(value: float, digits: int = 4) -> str:
    """工程记数（与原生界面 ResultLoader::formatSci 一致）：

    - 0.01 <= |v| < 1e6：定点小数（去尾随 0），如 910000、0.054253；
    - |v| < 1e-6：视为计算尘埃，输出 0；
    - 其余：科学计数法，大写 E、不带 + 号、指数不补零，如 1.5625E7、9.1E6、8.06E-7。
    """
    value = float(value)
    if value == 0.0 or not math.isfinite(value):
        return "0" if value == 0.0 else str(value)
    magnitude = abs(value)
    if magnitude < 1e-6:
        return "0"
    if 1e-2 <= magnitude < 1e6:
        text = "{:.{d}f}".format(value, d=digits).rstrip("0").rstrip(".")
        return "0" if text in ("-0", "") else text
    # 科学计数法统一给到 6 位小数再裁剪尾随 0：15625000 → 1.5625E7（而非 1.562E7）、
    # 28437500 → 2.84375E7、9100000 → 9.1E6、1000000 → 1E6
    dec = max(digits, 6)
    mantissa, exp = "{:.{d}e}".format(value, d=dec).split("e")
    mantissa = mantissa.rstrip("0").rstrip(".") if "." in mantissa else mantissa
    return "{}E{}".format(mantissa, int(exp))


def fmt_sci(value: float, digits: int = 4) -> str:
    """兼容旧名：等同于 fmt_engineering（摘要/标注统一用工程记数，不再出现 5.000e+05）。"""
    return fmt_engineering(value, digits=digits)


def _fmt_tick(value: float) -> str:
    """坐标轴刻度：工程记数（与 fmt_engineering 一致，刻度最多 3 位小数），极小值归 0。"""
    return fmt_engineering(value, digits=3)


def fmt_extrema(value: float) -> str:
    """极值标注/摘要数值：至少 4 位有效数字（如 500000、0.05425、1.562E7），小数位最多 6 位。"""
    return fmt_engineering(value, digits=6)


def _nice_step(span: float, target_ticks: int = 6) -> float:
    if span <= 0 or not math.isfinite(span):
        return 1.0
    raw = span / max(1, target_ticks)
    exponent = math.floor(math.log10(raw))
    fraction = raw / (10 ** exponent)
    if fraction <= 1.0:
        nice = 1.0
    elif fraction <= 2.0:
        nice = 2.0
    elif fraction <= 2.5:
        nice = 2.5
    elif fraction <= 5.0:
        nice = 5.0
    else:
        nice = 10.0
    return nice * (10 ** exponent)


def _ticks(lo: float, hi: float, target_ticks: int = 6) -> List[float]:
    step = _nice_step(hi - lo, target_ticks)
    start = math.ceil(lo / step - 1e-9) * step
    ticks: List[float] = []
    value = start
    guard = 0
    while value <= hi + step * 1e-9 and guard < 200:
        if abs(value) < step * 1e-9:
            value = 0.0
        ticks.append(value)
        value += step
        guard += 1
    return ticks


def _text_width(text: str, font_size: float) -> float:
    width = 0.0
    for ch in text:
        if ord(ch) > 127:
            width += font_size * 1.02
        else:
            width += font_size * 0.58
    return width


def _bridge_subtitle(case: CaseData, bridge: Optional[Dict[str, Any]]) -> str:
    if case.is_combined:
        parts = ["荷载组合 {}".format(case.case_id)]
        terms_text = case.combined_terms_text
        if terms_text:
            parts.append("叠加 {}".format(terms_text))
    else:
        parts = ["工况 {}".format(case.case_id)]
    if bridge:
        bridge_type = bridge.get("type")
        if bridge_type:
            parts.append(BRIDGE_TYPE_CN.get(str(bridge_type), str(bridge_type)))
        for key, label, digits in (("L", "L", 2), ("b", "b", 2), ("h", "h", 2)):
            value = bridge.get(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                parts.append("{} = {:.{d}f} m".format(label, float(value), d=digits))
    parts.append("采样点 {}".format(case.n_points))
    if case.plot_points:
        parts.append("绘图关键点 +{}".format(len(case.plot_points)))
    return " · ".join(parts)


def _series_for(case: CaseData, field: str) -> List[float]:
    return getattr(case, field)


def _annotations_for(case: CaseData, field: str, unit: str) -> List[Tuple[Optional[float], float, str]]:
    """返回 (x, y, 标注文字) 列表；同一字段只标注有意义的极值。

    x 为 None 表示该极值是“突变另一侧约定值”且 res.extrema 未给出位置（旧 res.json），
    此时不画极值点/引线（避免误标到采样点 x[argmin(V)]），只在图内给出约定口径说明。
    """
    annotations: List[Tuple[Optional[float], float, str]] = []
    if field == "M":
        annotations.append(
            (
                case.M_max_x,
                case.M_max,
                "M_max = {} {}  @ x = {:.2f} m".format(fmt_extrema(case.M_max), unit, case.M_max_x),
            )
        )
        scale = max(1.0, abs(case.M_max))
        if case.M_min < -1e-9 * scale:
            annotations.append(
                (
                    case.M_min_x,
                    case.M_min,
                    "M_min = {} {}  @ x = {:.2f} m".format(fmt_extrema(case.M_min), unit, case.M_min_x),
                )
            )
    elif field == "V":
        # BUG-023：V 极值位置优先用 res.extrema 的可选字段 V_max_x/V_min_x（model_solver D6 起给出）；
        # 若极值只存在于突变另一侧（如悬臂自由端集中力 V_min=0，采样序列按左极限全为 +P），
        # 标注注明“突变另一侧约定值，README DC-03”，不再借用采样点位置。
        for which, value, x_val, in_samples, from_res in (
            ("max", case.V_max, case.V_max_x, case.V_max_in_samples, case.V_max_x_from_res),
            ("min", case.V_min, case.V_min_x, case.V_min_in_samples, case.V_min_x_from_res),
        ):
            if which == "min" and abs(case.V_min - case.V_max) <= 1e-9 * max(1.0, abs(case.V_max)):
                continue
            label = "V_{} = {} {}".format(which, fmt_extrema(value), unit)
            if in_samples:
                annotations.append((x_val, value, "{}  @ x = {:.2f} m".format(label, x_val)))
            elif from_res:
                annotations.append((
                    x_val,
                    value,
                    "{}  @ x = {:.2f} m（突变另一侧约定值，README DC-03）".format(label, x_val),
                ))
            else:
                annotations.append((
                    None,
                    value,
                    "{}（突变另一侧约定值，README DC-03；位置未提供）".format(label),
                ))
    elif field == "w":
        annotations.append(
            (
                case.w_max_x,
                case.w_max,
                "w_max = {} {}  @ x = {:.2f} m".format(fmt_extrema(case.w_max), unit, case.w_max_x),
            )
        )
    elif field == "sigma":
        annotations.append(
            (
                case.sigma_max_x,
                case.sigma_max,
                "sigma_max = {} {}  @ x = {:.2f} m".format(
                    fmt_extrema(case.sigma_max), unit, case.sigma_max_x
                ),
            )
        )
    return annotations


def _footer_summary(case: CaseData) -> str:
    return (
        "关键极值：M_max = {} N·m @ x = {:.2f} m   |   w_max = {} m @ x = {:.2f} m   |   "
        "sigma_max = {} Pa @ x = {:.2f} m".format(
            fmt_extrema(case.M_max),
            case.M_max_x,
            fmt_extrema(case.w_max),
            case.w_max_x,
            fmt_extrema(case.sigma_max),
            case.sigma_max_x,
        )
    )


def _render_svg(case: CaseData, field: str, bridge: Optional[Dict[str, Any]]) -> str:
    config = CHART_CONFIG[field]
    color = config["color"]
    fill = config["fill"]
    unit = config["unit"]
    # 原等距采样点 + meta.plot_points 关键点（集中力突变两侧 / 采样网格外的极值点），
    # 使弯矩图在集中力处呈真实尖角、剪力图呈陡跳、极值标记落在折线上；
    # 无 plot_points 时与旧行为完全一致（既有 fixtures / 证据不变）。
    xs, ys = case.curve_points(field)
    annotations = _annotations_for(case, field, unit)

    x_min, x_max = min(xs), max(xs)
    if x_max <= x_min:
        x_max = x_min + 1.0
    y_min_raw, y_max_raw = min(ys), max(ys)
    # BUG-023：extrema 给出、但采样序列无法体现的极值（如悬臂自由端集中力 V_min=0 位于突变另一侧）
    # 也纳入纵轴范围，使极值标点落在真实数值位置而不是被钳制到图框边缘；
    # 极值本就在采样值域内的工况（fixtures 等）纵轴范围保持不变。
    scale_ref = max(1.0, abs(y_max_raw), abs(y_min_raw))
    for _xv, yv, _text in annotations:
        if yv < y_min_raw - 1e-9 * scale_ref:
            y_min_raw = yv
        elif yv > y_max_raw + 1e-9 * scale_ref:
            y_max_raw = yv
    y_span = y_max_raw - y_min_raw
    if y_span <= 1e-12 * max(1.0, abs(y_max_raw), abs(y_min_raw)):
        pad = max(abs(y_max_raw) * 0.1, 1.0 if field in ("M", "V", "sigma") else 0.001)
    else:
        pad = y_span * 0.10
    y_lo = y_min_raw - pad
    y_hi = y_max_raw + pad

    def map_x(value: float) -> float:
        return MARGIN_LEFT + (value - x_min) / (x_max - x_min) * PLOT_W

    def map_y(value: float) -> float:
        return MARGIN_TOP + (y_hi - value) / (y_hi - y_lo) * PLOT_H

    x_ticks = _ticks(x_min, x_max, 6)
    y_ticks = _ticks(y_lo, y_hi, 6)

    lines: List[str] = []
    add = lines.append

    add('<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">'.format(
        w=CANVAS_W,
        h=CANVAS_H,
        label=escape(config["title"] + " " + case.case_id, {'"': "&quot;"}),
    ))
    add("<defs>")
    add('<linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">')
    add('<stop offset="0%" stop-color="{c}" stop-opacity="0.26"/>'.format(c=fill))
    add('<stop offset="100%" stop-color="{c}" stop-opacity="0.03"/>'.format(c=fill))
    add("</linearGradient>")
    add('<filter id="shadow" x="-10%" y="-10%" width="120%" height="130%">')
    add('<feDropShadow dx="0" dy="1" stdDeviation="2" flood-color="#000000" flood-opacity="0.12"/>')
    add("</filter>")
    add("</defs>")
    add('<rect x="0" y="0" width="{w}" height="{h}" fill="#ffffff"/>'.format(w=CANVAS_W, h=CANVAS_H))
    add('<g font-family="Microsoft YaHei, PingFang SC, Noto Sans CJK SC, Arial, sans-serif" fill="#1f2933">')

    # 标题与副标题
    add('<text x="{x}" y="34" font-size="22" font-weight="700" fill="#111827">{t}</text>'.format(
        x=MARGIN_LEFT - 64, t=escape(config["title"])
    ))
    add('<text x="{x}" y="57" font-size="13" fill="#52606d">{s}</text>'.format(
        x=MARGIN_LEFT - 64, s=escape(_bridge_subtitle(case, bridge))
    ))

    # 网格与 y 轴刻度
    for tick in y_ticks:
        py = map_y(tick)
        add('<line x1="{x1}" y1="{y:.2f}" x2="{x2}" y2="{y:.2f}" stroke="#e4e7eb" stroke-width="1"/>'.format(
            x1=MARGIN_LEFT, x2=MARGIN_LEFT + PLOT_W, y=py
        ))
        add('<text x="{x}" y="{y:.2f}" font-size="12" text-anchor="end" fill="#52606d">{label}</text>'.format(
            x=MARGIN_LEFT - 10, y=py + 4, label=escape(_fmt_tick(tick))
        ))
    for tick in x_ticks:
        px = map_x(tick)
        add('<line x1="{px:.2f}" y1="{y1}" x2="{px:.2f}" y2="{y2}" stroke="#eef1f4" stroke-width="1"/>'.format(
            px=px, y1=MARGIN_TOP, y2=MARGIN_TOP + PLOT_H
        ))
        add('<line x1="{px:.2f}" y1="{y2}" x2="{px:.2f}" y2="{y2b}" stroke="#52606d" stroke-width="1.2"/>'.format(
            px=px, y2=MARGIN_TOP + PLOT_H, y2b=MARGIN_TOP + PLOT_H + 6
        ))
        add('<text x="{px:.2f}" y="{y}" font-size="12" text-anchor="middle" fill="#52606d">{label}</text>'.format(
            px=px, y=MARGIN_TOP + PLOT_H + 24, label=escape(_fmt_tick(tick))
        ))

    # 零线
    if y_lo < 0 < y_hi:
        py0 = map_y(0.0)
        add('<line x1="{x1}" y1="{y:.2f}" x2="{x2}" y2="{y:.2f}" stroke="#9aa5b1" stroke-width="1.3" stroke-dasharray="6 4"/>'.format(
            x1=MARGIN_LEFT, x2=MARGIN_LEFT + PLOT_W, y=py0
        ))

    # 坐标轴
    add('<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#9aa5b1" stroke-width="1.2"/>'.format(
        x=MARGIN_LEFT, y=MARGIN_TOP, w=PLOT_W, h=PLOT_H
    ))

    # 面积与曲线
    points = ["{:.2f},{:.2f}".format(map_x(xv), map_y(yv)) for xv, yv in zip(xs, ys)]
    area_points = "{},{} {} {},{}".format(
        map_x(xs[0]),
        map_y(y_lo),
        " ".join(points),
        map_x(xs[-1]),
        map_y(y_lo),
    )
    add('<polygon points="{pts}" fill="url(#areaGrad)" stroke="none"/>'.format(pts=area_points))
    add('<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>'.format(
        pts=" ".join(points), c=color
    ))

    # 采样点（点较少时显示）
    if len(xs) <= 40:
        for xv, yv in zip(xs, ys):
            add('<circle cx="{:.2f}" cy="{:.2f}" r="2.6" fill="#ffffff" stroke="{}" stroke-width="1.6"/>'.format(
                map_x(xv), map_y(yv), color
            ))

    # 极值标记与标注
    def point_in_plot(xv: float, yv: float) -> Tuple[float, float]:
        return map_x(xv), map_y(yv)

    for xv, yv, text in annotations:
        if xv is None:
            # 约定口径极值且旧 res.json 未给出位置：不画极值点/引线，图内左下角给出说明
            font_size = 12.5
            box_w = _text_width(text, font_size) + 24
            box_h = 30
            bx = MARGIN_LEFT + 8
            by = MARGIN_TOP + PLOT_H - box_h - 8
            add('<g filter="url(#shadow)">')
            add('<rect x="{:.2f}" y="{:.2f}" width="{:.2f}" height="{}" rx="7" fill="#ffffff" stroke="{}" stroke-width="1.5"/>'.format(
                bx, by, box_w, box_h, color
            ))
            add("</g>")
            add('<text x="{:.2f}" y="{:.2f}" font-size="{}" font-weight="700" fill="{}">{}</text>'.format(
                bx + 12, by + 20, font_size, color, escape(text)
            ))
            continue
        # 若标注位置超出当前采样范围（理论上不会），则用最近采样点兜底
        px, py = point_in_plot(xv, yv)
        px = min(max(px, MARGIN_LEFT + 4), MARGIN_LEFT + PLOT_W - 4)
        py = min(max(py, MARGIN_TOP + 4), MARGIN_TOP + PLOT_H - 4)

        font_size = 12.5
        box_w = _text_width(text, font_size) + 24
        box_h = 30
        bx = px - box_w / 2
        by = py - box_h - 14
        if by < 62:
            by = py + 16
        bx = min(max(bx, MARGIN_LEFT + 4), MARGIN_LEFT + PLOT_W - box_w - 4)
        by = min(max(by, 62), MARGIN_TOP + PLOT_H - box_h - 4)

        # 引线
        anchor_x = min(max(px, bx), bx + box_w)
        anchor_y = min(max(py, by), by + box_h)
        add('<line x1="{:.2f}" y1="{:.2f}" x2="{:.2f}" y2="{:.2f}" stroke="{}" stroke-width="1.3" stroke-dasharray="4 3" opacity="0.85"/>'.format(
            px, py, anchor_x, anchor_y, color
        ))
        add('<circle cx="{:.2f}" cy="{:.2f}" r="10" fill="{}" opacity="0.16"/>'.format(px, py, color))
        add('<circle cx="{:.2f}" cy="{:.2f}" r="5" fill="#ffffff" stroke="{}" stroke-width="2.6"/>'.format(px, py, color))
        add('<g filter="url(#shadow)">')
        add('<rect x="{:.2f}" y="{:.2f}" width="{:.2f}" height="{}" rx="7" fill="#ffffff" stroke="{}" stroke-width="1.5"/>'.format(
            bx, by, box_w, box_h, color
        ))
        add("</g>")
        add('<text x="{:.2f}" y="{:.2f}" font-size="{}" font-weight="700" fill="{}">{}</text>'.format(
            bx + 12, by + 20, font_size, color, escape(text)
        ))

    # 轴标题
    add('<text x="{x:.2f}" y="{y}" font-size="13" text-anchor="middle" fill="#323f4b">位置 x (m)</text>'.format(
        x=MARGIN_LEFT + PLOT_W / 2, y=MARGIN_TOP + PLOT_H + 52
    ))
    add('<text x="26" y="{y:.2f}" font-size="13" text-anchor="middle" fill="#323f4b" transform="rotate(-90 26 {y:.2f})">{label}</text>'.format(
        y=MARGIN_TOP + PLOT_H / 2, label=escape(config["ylabel"])
    ))

    # 底部极值摘要
    add('<line x1="32" y1="{y}" x2="{x2}" y2="{y}" stroke="#e4e7eb" stroke-width="1"/>'.format(
        y=CANVAS_H - 32, x2=CANVAS_W - 32
    ))
    add('<text x="{x}" y="{y}" font-size="11.5" text-anchor="middle" fill="#323f4b">{text}</text>'.format(
        x=CANVAS_W / 2, y=CANVAS_H - 12, text=escape(_footer_summary(case))
    ))

    add("</g>")
    add("</svg>")
    return "\n".join(lines)


def render_curve_svg(
    case: CaseData,
    field: str,
    output_path: str | Path,
    bridge: Optional[Dict[str, Any]] = None,
) -> Path:
    """绘制单条曲线（field ∈ M/V/w/sigma）到 SVG 文件。"""
    if field not in CHART_CONFIG:
        raise PostExportError(
            "E_INVALID_VALUE",
            "不支持的曲线类型：{}（可选 M、V、w、sigma）。".format(field),
        )
    path = Path(output_path)
    svg = _render_svg(case, field, bridge)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(svg, encoding="utf-8")
    except OSError as exc:
        raise PostExportError(
            "E_WRITE_FAILED",
            "无法写入图表文件：{}（{}）。请检查输出目录是否存在写权限、文件是否被占用。".format(
                path, exc
            ),
        )
    return path


def render_all_plots(
    case: CaseData,
    output_dir: str | Path,
    bridge: Optional[Dict[str, Any]] = None,
    prefix: Optional[str] = None,
) -> List[Path]:
    """生成 M/V/w/sigma 四张 SVG 曲线图，返回文件路径列表。"""
    out_dir = Path(output_dir)
    stem = prefix or case.case_id or "case"
    paths: List[Path] = []
    for field, suffix in (("M", "M"), ("V", "V"), ("w", "w"), ("sigma", "sigma")):
        paths.append(render_curve_svg(case, field, out_dir / "{}_{}.svg".format(stem, suffix), bridge))
    return paths
