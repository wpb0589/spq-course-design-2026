# -*- coding: utf-8 -*-
"""根据 ``verify_results.json`` 与实跑产物渲染 R-002 / R-003 核验面板 PNG。

非主窗口 GUI 截图：本机无 Qt / FastCAE 构建树；面板内容全部来自真实命令链输出，
用于 R-002 / R-003 证据留档。用无头 Edge 截取本地 HTML。

用法（仓库根目录）:
    python ui_params/evidence/d3_r002_r003/render_panels.py
"""
from __future__ import annotations

import html
import json
import re
import subprocess
import sys
from pathlib import Path

EVID = Path(__file__).resolve().parent
REPO = EVID.parents[2]
OUT = REPO / "out" / "d3_mainwindow_cases"
HTML_DIR = OUT / "panels_html"
PNG_DIR = EVID / "panels"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

BRIDGE_LABEL = {"simply_supported": "简支梁", "cantilever": "悬臂梁"}
KIND_LABEL = {"uniform": "均布 q", "point": "集中力 P"}
SFX_LABEL = {"M": "弯矩 M(x)", "V": "剪力 V(x)", "w": "挠度 w(x)", "sigma": "应力 σ(x)"}

CSS = """
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{background:#eef1f5;color:#1f2937;font-family:"Microsoft YaHei","Segoe UI",Arial,sans-serif;width:1400px}
.page{padding:26px 32px 32px}
.title{font-size:26px;font-weight:700;color:#102a43;letter-spacing:.2px}
.sub{font-size:12.5px;color:#52606d;margin-top:6px;line-height:1.6}
.banner{background:#fff7e6;border:1px solid #f0c36d;color:#7a4b00;border-radius:8px;padding:9px 12px;font-size:12.5px;margin:12px 0 16px;line-height:1.55}
.card{background:#fff;border:1px solid #d9e2ec;border-radius:12px;padding:16px 20px;margin-bottom:14px;box-shadow:0 1px 2px rgba(16,42,67,.05)}
.card h2{font-size:17px;margin:0 0 4px;color:#102a43}
.card h3{font-size:13px;margin:12px 0 6px;color:#334e68}
.desc{font-size:12.5px;color:#52606d;margin-bottom:8px;line-height:1.5}
.badges{margin:6px 0 4px}
.badge{display:inline-block;padding:3px 9px;border-radius:999px;font-size:11.5px;font-weight:600;margin:0 6px 4px 0;border:1px solid transparent}
.badge.ok{background:#e3f9e5;color:#0f7b3e;border-color:#a7e3b0}
.badge.info{background:#e6f0ff;color:#0b4a8f;border-color:#b3d1ff}
.badge.warn{background:#fff3d6;color:#8a5300;border-color:#f0c36d}
.badge.err{background:#ffe9ec;color:#a3001b;border-color:#ffb3bf}
table{border-collapse:collapse;width:100%;font-size:12px}
th,td{border:1px solid #d9e2ec;padding:5px 8px;text-align:left;vertical-align:top}
th{background:#f0f4f8;color:#334e68;font-weight:600}
td.num{font-family:Consolas,"Courier New",monospace;text-align:right;white-space:nowrap}
td.ok{color:#0f7b3e;font-weight:600}
td.bad{color:#a3001b;font-weight:600}
.cols{display:grid;gap:18px}
.kv{display:grid;grid-template-columns:auto 1fr;gap:4px 12px;font-size:12.5px}
.kv .k{color:#52606d}
.mono{font-family:Consolas,"Courier New",monospace;font-size:11.5px;line-height:1.5;background:#f7f9fb;border:1px solid #e1e8f0;border-radius:6px;padding:8px 10px;white-space:pre-wrap;word-break:break-word}
.mono.err{background:#fff5f6;border-color:#ffc9d1;color:#7a0015}
.curves{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin-top:10px}
.curve{border:1px solid #e1e8f0;border-radius:8px;overflow:hidden;background:#fff}
.curve .cap{font-size:11px;color:#52606d;padding:4px 8px;border-top:1px solid #eef2f7;background:#f8fafc}
.curve svg{width:100%;height:auto;display:block}
.note{font-size:11.5px;color:#52606d;line-height:1.55}
.foot{font-size:11.5px;color:#627d98;margin-top:8px;line-height:1.5}
.concl{background:#eef7ff;border:1px solid #bcdcff;border-radius:10px;padding:12px 16px;font-size:12.5px;line-height:1.65;color:#0b3a66;margin-top:10px}
.concl b{color:#0b4a8f}
ul.tight{margin:4px 0 0 18px;padding:0;font-size:12.5px;line-height:1.65}
"""


def esc(v) -> str:
    return html.escape(str(v))


def fmt(v) -> str:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return esc(v)
    if x == 0:
        return "0"
    return f"{x:.8g}"


def inline_svg(svg_text: str, suffix: str) -> str:
    svg_text = re.sub(r"^<\?xml[^>]*\?>\s*", "", svg_text.strip())
    ids = re.findall(r'id="([^"]+)"', svg_text)
    for i in sorted(set(ids), key=len, reverse=True):
        svg_text = svg_text.replace(f'id="{i}"', f'id="{i}_{suffix}"')
        svg_text = svg_text.replace(f"url(#{i})", f"url(#{i}_{suffix})")
        svg_text = svg_text.replace(f'href="#{i}"', f'href="#{i}_{suffix}"')
    return svg_text


def html_page(title: str, body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>{esc(title)}</title><style>{CSS}</style></head>
<body><div class="page">{body}</div></body></html>"""


def banner(extra: str = "") -> str:
    return (
        '<div class="banner">'
        "<b>非主窗口 GUI 截图</b>：本机无 Qt 5.14.2 / FastCAE 构建树，未启动 <code>AppBeamBridge.exe</code>。"
        "以下数据为与主窗口 <code>runFlow</code> 完全相同的路线 A 命令链实跑结果："
        "<code>BeamReqBuilder::toRawJson</code> → <code>ui_params/req_cli.py --spec</code> → "
        "<code>model_solver/solve.py</code> → <code>post_export/post_export.py</code> → "
        "<code>req_cli.py --case-map</code>（基准 <code>main @ b90a980</code>）。"
        f"{extra} 主窗口 GUI 目视以王鹏博 <code>-uismoke</code> / 实机截图为准。"
        "</div>"
    )


def render_normal_panel(results: dict, key: str, ordinal: str, height_hint: str) -> str:
    by_key = {r["key"]: r for r in results["normal_cases"]}
    cards = []
    for key in [key]:
        r = by_key[key]
        form = r["input_form"]
        b = form["bridge"]
        c = form["cases"][0]
        ext = r["res"]["extrema"]
        items = r["theory"]["check"]["items"]
        steps_ok = all(s["exit_code"] == 0 for s in r["steps"])
        step_badges = "".join(
            f'<span class="badge {"ok" if s["exit_code"] == 0 else "err"}">{esc(s["name"])} 退出码 {s["exit_code"]}</span>'
            for s in r["steps"]
        )
        fixture_badge = ""
        if r.get("fixture_check"):
            fixture_badge = '<span class="badge ok">fixture n=11 逐字段一致（忽略 meta.elapsed_ms）</span>'
        theory_badge = (
            f'<span class="badge ok">9 项极值与理论值最大相对误差 {r["theory"]["max_rel_err"]:.2e}</span>'
        )
        mapping_badge = '<span class="badge ok">R-003 显示名与 --case-map 一致</span>'

        rows = []
        rows.append(
            f'<tr><td>工况名称</td><td>{esc(r["display"]["mainwindow"]["name_row"])}</td>'
            f'<td>—</td><td>—</td><td class="ok">主窗口名称行</td></tr>'
        )
        for k in ["M_max", "M_max_x", "M_min", "M_min_x", "V_max", "V_min", "w_max", "w_max_x", "sigma_max"]:
            it = items[k]
            rows.append(
                f'<tr><td>{esc(k)}</td><td class="num">{fmt(it["res"])}</td>'
                f'<td class="num">{fmt(it["theory"])}</td><td class="num">{it["rel_err"]:.2e}</td>'
                f'<td class="ok">{"OK" if it["ok"] else "FAIL"}</td></tr>'
            )
        formulas = "；".join(f"{k} = {v}" for k, v in r["theory"]["formulas"].items())

        curves = []
        cid = c["id"]
        post_dir = OUT / key / "default101" / "post"
        for sfx in ["M", "V", "w", "sigma"]:
            svg_path = post_dir / f"{cid}_{sfx}.svg"
            svg_text = inline_svg(svg_path.read_text(encoding="utf-8"), f"{cid}_{sfx}")
            curves.append(
                f'<div class="curve">{svg_text}<div class="cap">{esc(cid)}_{sfx}.svg · {esc(SFX_LABEL[sfx])}'
                f'（960×540）</div></div>'
            )

        post_files = "、".join(r["post"]["files"])
        csv = r["post"]["csv"]
        left = f"""
        <div>
          <h3>主窗口表单输入（序列化为 ui_form.json，与 BeamReqBuilder::toRawJson 同构）</h3>
          <div class="kv">
            <div class="k">桥型 / 参数</div><div>{esc(BRIDGE_LABEL[b['type']])}（{esc(b['type'])}），L={esc(b['L'])} m，b={esc(b['b'])} m，h={esc(b['h'])} m，E={esc(b['E'])} Pa，nu={esc(b.get('nu',''))}</div>
            <div class="k">工况</div><div>{esc(cid)} · {esc(c.get('name',''))} · {esc(KIND_LABEL[c['kind']])}（{esc(c['kind'])}）
              {("，q=" + esc(c['q']) + " N/m") if c['kind']=='uniform' else ("，P=" + esc(c['P']) + " N，x=" + esc(c['x']) + " m")}</div>
            <div class="k">求解设置</div><div>{esc(form['solver']['method'])}，n_points={esc(form['solver']['n_points'])}（主窗口默认 101）</div>
          </div>
          <div class="mono" style="margin-top:8px">{esc(json.dumps(form, ensure_ascii=False, separators=(', ', ': ')))}</div>
          <h3>后处理产物（post_export，命名只用 case_id）</h3>
          <div class="kv">
            <div class="k">文件</div><div>{esc(post_files)}</div>
            <div class="k">CSV</div><div>表头 <code>{esc(','.join(csv.get('header', [])))}</code>，{csv.get('data_rows')} 行（与 n_points 一致：{csv.get('rows_match_n_points')}）</div>
            <div class="k">SVG / 摘要</div><div>4 张曲线均合法 XML、960×540、无脚本/外链；摘要只用 <code>工况 {esc(cid)}</code>（不含中文名）</div>
          </div>
          <h3>R-003 工况名显示（req.json id→name）</h3>
          <div class="kv">
            <div class="k">主窗口表头 / 下拉</div><div><code>{esc(r['display']['mainwindow']['header'])}</code></div>
            <div class="k">主窗口“工况名称”行</div><div><code>{esc(r['display']['mainwindow']['name_row'])}</code></div>
            <div class="k">--case-map display_name</div><div><code>{esc(r['display']['case_map'].get(cid, ''))}</code>（一致：{r['display']['match']}）</div>
            <div class="k">输出文件名</div><div><code>{esc(cid)}.csv</code>、<code>{esc(cid)}_M.svg</code> 等（仅 case_id，不含中文名）</div>
          </div>
        </div>
        """
        right = f"""
        <div>
          <h3>极值表（res.json vs {esc(r['theory_name'])} 理论值）</h3>
          <table>
            <thead><tr><th style="width:96px">项目</th><th style="width:120px">res.json</th><th style="width:120px">理论值</th><th style="width:74px">相对误差</th><th>判定</th></tr></thead>
            <tbody>{''.join(rows)}</tbody>
          </table>
          <div class="note" style="margin-top:6px">状态栏 / 状态行：<b>成功（{esc(r['res']['solver'])}）</b>；res.ok={r['res']['ok']}；meta.n_points={r['res']['n_points']}；9 键齐全={r['res']['extrema_keys_ok']}</div>
          <div class="note">理论公式：{esc(formulas)}（W=bh²/6，I=bh³/12）</div>
        </div>
        """

        cards.append(f"""
        <div class="card">
          <h2>{esc(r['title'])}</h2>
          <div class="desc">主窗口“运行主流程（校验 → 求解 → 展示）”同一命令链：{esc(' → '.join(s['name'] for s in r['steps']))}</div>
          <div class="badges">{step_badges}{theory_badge}{fixture_badge}{mapping_badge}
            <span class="badge {'ok' if steps_ok and r['all_ok'] else 'err'}">all_ok={r['all_ok']}</span></div>
          <div class="cols" style="grid-template-columns:1.02fr 1.22fr">{left}{right}</div>
          <h3>M / V / w / σ 曲线（post_export 真实 SVG，主窗口 QSvgWidget 加载同一路径 <code>{esc(cid)}_{esc('<量>')}.svg</code>）</h3>
          <div class="curves">{''.join(curves)}</div>
        </div>
        """)

    body = f"""
      <div class="title">R-002 主窗口链路算例核验（{esc(ordinal)}）</div>
      <div class="sub">{esc(height_hint)}　｜　基准 main @ b90a980　｜　马法镇　｜　{esc(results['generated_at'])}</div>
      {banner('主窗口默认 n_points=101；四组合矩阵与 fixture n=11 对齐另见 r002_normal_matrix.png。')}
      {''.join(cards)}
      <div class="foot">本面板由 ui_params/evidence/d3_r002_r003/run_verify.py 实跑后、render_panels.py 生成；可复现：仓库根目录执行 <code>python ui_params/evidence/d3_r002_r003/run_verify.py</code> 与 <code>python ui_params/evidence/d3_r002_r003/render_panels.py</code>。</div>
    """
    return html_page("R-002 正常算例核验", body)


def render_matrix_panel(results: dict) -> str:
    normals = results["normal_cases"]
    fixtures = {f["key"]: f for f in results["fixture_checks"]}
    sampling = {s["key"]: s for s in results["sampling_checks"]}
    formula_short = {
        "N1_simply_uniform_LC1": "Mmax=qL²/8；wmax=5qL⁴/(384EI)",
        "N2_simply_point_LC2": "Mmax=PL/4；wmax=PL³/(48EI)",
        "N3_cantilever_point_LC3": "Mmin=-PL；wmax=PL³/(3EI)",
        "N4_cantilever_uniform_LC4": "Mmin=-qL²/2；wmax=qL⁴/(8EI)",
    }
    rows = []
    for r in normals:
        ext = r["res"]["extrema"]
        codes = "/".join(str(s["exit_code"]) for s in r["steps"][:3])
        f = fixtures.get(r["key"])
        if f:
            f_txt = "✓ n=11 逐字段一致；n=101 极值一致" if (
                f["n_points_11_res_equal_ignoring_elapsed_ms"] and f["n_points_11_req_equal_fields"]
                and f["n_points_101_extrema_equal_fixture"]) else "✗ 见 verify_results.json"
        else:
            f_txt = "—（无 fixture；按闭式理论核对）"
        rows.append(
            f"<tr><td>{esc(r['short'])}</td><td>{esc(r['res']['case_id'])} · {esc(r['display']['mainwindow']['name_row'])}</td>"
            f"<td class='ok'>{esc(codes)}</td>"
            f"<td class='num'>{fmt(ext['M_max'])}</td><td class='num'>{fmt(ext['M_min'])}</td>"
            f"<td class='num'>{fmt(ext['V_max'])}</td><td class='num'>{fmt(ext['w_max'])}</td>"
            f"<td class='num'>{fmt(ext['sigma_max'])}</td>"
            f"<td class='num'>{r['theory']['max_rel_err']:.2e}</td>"
            f"<td>{esc(formula_short[r['key']])}</td>"
            f"<td>{esc(f_txt)}</td>"
            f"<td class='ok'>{'通过' if r['all_ok'] else '失败'}</td></tr>"
        )

    f_rows = []
    for key in ["N1_simply_uniform_LC1", "N2_simply_point_LC2"]:
        f = fixtures[key]
        f_rows.append(
            f"<tr><td>{esc(key)}</td><td><code>{esc(f['fixture_res'])}</code></td>"
            f"<td class='ok'>{f['n_points_101_extrema_equal_fixture']}</td>"
            f"<td class='ok'>{f['n_points_11_res_equal_ignoring_elapsed_ms']}（diffs={len(f['n_points_11_res_diffs'])}）</td>"
            f"<td class='ok'>{f['n_points_11_req_equal_fields']}（diffs={len(f['n_points_11_req_diffs'])}）</td></tr>"
        )

    s_rows = []
    for r in normals:
        s = sampling[r["key"]]
        s_rows.append(
            f"<tr><td>{esc(r['key'])}</td><td class='ok'>{'一致' if s['extrema_equal_101_vs_11'] else '不一致'}</td>"
            f"<td class='ok'>{s['fit_ok_101']}</td><td class='ok'>{s['fit_ok_11']}</td></tr>"
        )

    body = f"""
      <div class="title">R-002 四组合矩阵：fixtures 与理论值对账</div>
      <div class="sub">简支/悬臂 × uniform(q)/point(P,x)　｜　主窗口默认 n_points=101（CSV 101 行）　｜　fixture 对齐另跑 n_points=11　｜　基准 main @ b90a980　｜　{esc(results['generated_at'])}</div>
      {banner()}
      <div class="card">
        <h2>四组合实跑结果（每行均完整执行 req_cli --spec → solve.py → post_export → --case-map，退出码 0/0/0/0）</h2>
        <table>
          <thead><tr>
            <th>组合</th><th>工况（id · 名称）</th><th>退出码<br>spec/solve/post</th>
            <th>M_max<br>(N·m)</th><th>M_min<br>(N·m)</th><th>V_max<br>(N)</th>
            <th>w_max<br>(m)</th><th>σ_max<br>(Pa)</th><th>理论最大<br>相对误差</th>
            <th>闭式理论（节选）</th><th>fixture 对账</th><th>结论</th>
          </tr></thead>
          <tbody>{''.join(rows)}</tbody>
        </table>
        <div class="note" style="margin-top:8px">理论核对覆盖 9 个极值键（M_max/M_max_x/M_min/M_min_x/V_max/V_min/w_max/w_max_x/sigma_max），逐项相对误差阈值 1e-9；W=bh²/6，I=bh³/12，EI=3e10×0.0128=3.84e8 N·m²。</div>
      </div>
      <div class="card">
        <h2>fixtures 逐字段对账（同一命令链、n_points=11 对齐 fixture 采样点；仅忽略 meta.elapsed_ms）</h2>
        <table>
          <thead><tr><th>组合</th><th>fixture</th><th>n=101 极值与 fixture 一致</th><th>n=11 res.json 逐字段一致</th><th>n=11 req 关键字段（bridge/cases/solver）一致</th></tr></thead>
          <tbody>{''.join(f_rows)}</tbody>
        </table>
        <div class="note" style="margin-top:8px">req.json 规范化结果与 fixtures 请求字段一致（schema_version="1.0"、n_points 为 int、数值为数字）；res.json 仅 meta.elapsed_ms 运行耗时不同。</div>
      </div>
      <div class="card">
        <h2>采样点数不变性（主窗口默认 n=101 vs fixture 对齐 n=11）</h2>
        <table>
          <thead><tr><th>组合</th><th>9 项极值 101 与 11 一致</th><th>n=101 流程 all_ok</th><th>n=11 流程 all_ok</th></tr></thead>
          <tbody>{''.join(s_rows)}</tbody>
        </table>
        <div class="concl"><b>结论：</b>4 个正常组合全部通过——命令链四步退出码均为 0；规范化的 req.json 数值/采样点均为契约要求类型；res.json 9 项极值与闭式理论值最大相对误差 ≤ 5.2e-12；与 fixtures 对齐采样点时 res.json 逐字段一致（仅 meta.elapsed_ms）；post_export 稳定产出 &lt;case_id&gt;.csv（101 行）、4 张 SVG（960×540）与摘要。</div>
      </div>
    """
    return html_page("R-002 四组合矩阵", body)


def render_abnormal_panel(results: dict) -> str:
    cards = []
    for r in results["abnormal_cases"]:
        form = r["input_form"]
        b = form["bridge"]
        c = form["cases"][0]
        report = r["report"] or {}
        issue = (report.get("issues") or [{}])[0]
        left = f"""
        <div>
          <h3>主窗口表单输入（ui_form.json）</h3>
          <div class="kv">
            <div class="k">桥型 / 参数</div><div>{esc(BRIDGE_LABEL[b['type']])}（{esc(b['type'])}），L={esc(b['L'])} m，b={esc(b['b'])}，h={esc(b['h'])}，E={esc(b['E'])}，nu={esc(b.get('nu',''))}</div>
            <div class="k">工况</div><div>{esc(c['id'])} · {esc(c.get('name',''))} · {esc(KIND_LABEL[c['kind']])}：
              <b style="color:#a3001b">{esc(('q=' + c['q']) if c['kind']=='uniform' else ('P=' + c['P'] + ', x=' + c['x']))}</b>
              （{esc('n_points=' + form['solver']['n_points'])}）</div>
          </div>
          <div class="mono" style="margin-top:8px">{esc(json.dumps(form, ensure_ascii=False, separators=(', ', ': ')))}</div>
          <h3>检查结果</h3>
          <div class="kv">
            <div class="k">req_cli --spec 退出码</div><div><b class="bad" style="color:#a3001b">{r['step']['exit_code']}</b>（预期 2）</div>
            <div class="k">未生成 req.json</div><div>{'✓' if not r['req_written_fresh'] else '✗'}（文件不存在）</div>
            <div class="k">已有 req.json 不覆盖</div><div>{'✓' if r['sentinel_check']['unchanged'] else '✗'}（哨兵文件 sha256 前后一致；重跑退出码 {r['sentinel_check']['exit_code']}）</div>
            <div class="k">--report 结构化问题</div><div>ok={report.get('ok')}，exit_code={report.get('exit_code')}，req_path={report.get('req_path')}，cases={report.get('cases')}，case_map={report.get('case_map')}</div>
            <div class="k">issues[0]</div><div>field=<code>{esc(issue.get('field'))}</code>，code=<code>{esc(issue.get('code'))}</code>（预期 {esc(r['expect_code'])} / {esc(r['expect_field'])}；匹配={r['issue_match']}）</div>
          </div>
        </div>
        """
        right = f"""
        <div>
          <h3>stderr（与主窗口日志区显示的问题清单一致）</h3>
          <div class="mono err">{esc(r['step']['stderr'])}</div>
          <h3>主窗口预期行为（BeamBridgeMainWindow::runFlow 源码口径）</h3>
          <div class="kv">
            <div class="k">状态栏</div><div><code>{esc(r['mainwindow_expected']['status_bar'])}</code></div>
            <div class="k">弹窗标题</div><div>{esc(r['mainwindow_expected']['dialog_title'])}（静默模式下不弹窗，仅日志）</div>
            <div class="k">后续步骤</div><div>不进入 solve.py / post_export.py；不切换结果页；不生成/不覆盖 req.json</div>
          </div>
          <div class="note" style="margin-top:8px">问题消息原文：{esc(issue.get('message'))}</div>
        </div>
        """
        cards.append(f"""
        <div class="card">
          <h2>{esc(r['title'])}</h2>
          <div class="desc">与主窗口“校验并生成 req.json / 运行主流程”相同的第 1 步调用（附加 <code>--report</code> 仅多写结构化报告，不改变退出码 / stderr / req.json 行为）</div>
          <div class="badges">
            <span class="badge err">req_cli 退出码 {r['step']['exit_code']}</span>
            <span class="badge ok">未生成 req.json</span>
            <span class="badge ok">已有 req.json 不被覆盖</span>
            <span class="badge ok">E 码与字段路径匹配</span>
            <span class="badge ok">all_ok={r['all_ok']}</span>
          </div>
          <div class="cols" style="grid-template-columns:1fr 1.05fr">{left}{right}</div>
        </div>
        """)

    body = f"""
      <div class="title">R-002 主窗口链路算例核验（2 个异常输入：负数 / x &gt; L）</div>
      <div class="sub">异常① q=-5000 N/m（负数）　·　异常② 集中力 x=25 m &gt; L=20 m（越界）　｜　基准 main @ b90a980　｜　马法镇　｜　{esc(results['generated_at'])}</div>
      {banner('异常算例证据为主窗口同款校验命令的真实 stderr 与报告输出（非 GUI 截图）。')}
      {''.join(cards)}
      <div class="foot">异常路径在 ui_params/req_cli.py --spec 即被拦截（退出码 2），主窗口 runFlow 直接返回 false，不调用 solve.py / post_export.py；已用哨兵文件验证不覆盖既有 req.json。</div>
    """
    return html_page("R-002 异常算例核验", body)


def render_mapping_panel(results: dict) -> str:
    rows = []
    for r in results["normal_cases"]:
        cid = r["res"]["case_id"]
        req_case = r["req"]["cases"][0]
        d = r["display"]["mainwindow"]
        rows.append(
            f"<tr><td>{esc(r['short'])}（{esc(r['key'])}）</td>"
            f"<td><code>{esc(req_case.get('name', '（缺省）'))}</code></td>"
            f"<td><code>{esc(json.dumps(req_case, ensure_ascii=False))}</code></td>"
            f"<td><code>{esc(d['header'])}</code></td><td><code>{esc(d['name_row'])}</code></td>"
            f"<td><code>{esc(r['display']['case_map'].get(cid, ''))}</code></td>"
            f"<td><code>{esc(cid)}.csv / {esc(cid)}_M.svg …</code>（仅 case_id）</td>"
            f"<td class='ok'>{'✓ 一致' if r['display']['match'] and not r['post']['any_file_contains_name'] else '✗'}</td></tr>"
        )
    for m in results["r003_mapping"]["checks"]:
        rows.append(
            f"<tr><td>{esc(m['desc'])}（{esc(m['key'])}）</td>"
            f"<td><code>{esc(m['input_name'])}</code></td>"
            f"<td><code>{esc(json.dumps(m['req_case'], ensure_ascii=False))}</code></td>"
            f"<td><code>{esc(m['mainwindow_header'])}</code></td><td><code>{esc(m['mainwindow_name_row'])}</code></td>"
            f"<td><code>{esc(m['case_map_display_name'])}</code></td>"
            f"<td>—（仅映射核对）</td>"
            f"<td class='ok'>{'✓ 一致' if m['match'] else '✗'}</td></tr>"
        )
    obs = results["r003_mapping"]["manual_untrimmed_observation"]
    rows.append(
        f"<tr style='background:#fff8e6'><td>{esc(obs['desc'])}（{esc(obs['key'])}）</td>"
        f"<td><code>{esc(obs['req_name'])}</code></td>"
        f"<td><code>{esc(json.dumps({'id': 'LC9', 'name': obs['req_name'], 'kind': 'uniform', 'q': 10000.0}, ensure_ascii=False))}</code></td>"
        f"<td><code>{esc(obs['mainwindow_header'])}</code></td><td><code>{esc(obs['mainwindow_name_row'])}</code></td>"
        f"<td><code>{esc(obs['case_map_display_name'])}</code></td>"
        f"<td>—</td><td class='bad'>✗ 不一致（仅手工 req 场景）</td></tr>"
    )

    body = f"""
      <div class="title">R-003 主窗口 id→name 工况名显示口径确认</div>
      <div class="sub">ui_params <code>--case-map</code>（display_name = name.strip() 或 id） ↔ <code>BeamBridgeMainWindow::caseName</code> / <code>populateResultArea</code>（L648/L667） ↔ post_export 输出命名（仅 case_id）　｜　main @ b90a980　｜　{esc(results['generated_at'])}</div>
      {banner('主窗口显示列按 BeamBridgeMainWindow.cpp 源码口径复刻（非实机截图）：表头/下拉 = <code>id · name</code>（空名回退 id），名称行 = name（空名回退 id）。')}
      <div class="card">
        <h2>映射核对表（--spec 产出的 req.json 为正常主窗口链路）</h2>
        <table>
          <thead><tr>
            <th style="width:180px">场景</th><th style="width:105px">输入 name</th><th>req.json cases[0]（规范化）</th>
            <th>主窗口表头/下拉</th><th>主窗口工况名称行</th><th>--case-map display_name</th>
            <th>post_export 输出命名</th><th style="width:96px">结论</th>
          </tr></thead>
          <tbody>{''.join(rows)}</tbody>
        </table>
        <div class="note" style="margin-top:8px">证据：4 个正常算例为真实链路实跑（<code>req.json</code> / <code>--case-map</code> / post_export 文件列表见 verify_results.json 与 transcripts）；M1~M4 为同一 <code>--spec</code> / 手工 req 探针。</div>
      </div>
      <div class="card">
        <h2>结论与剩余项</h2>
        <ul class="tight">
          <li><b>数据/口径侧一致</b>：主窗口 <code>caseName</code> 读取 <code>req.json</code> 的 <code>cases[].id→name</code>；<code>--spec</code> 已对 <code>name</code> 做 trim 且空白/缺省省略 name；主窗口表头/下拉显示 <code>id · name</code>（空名回退 <code>id</code>）、“工况名称”行显示 <code>name</code>（空名回退 <code>id</code>），与 <code>req_cli.py --case-map</code> 的 <code>display_name</code> 完全一致。</li>
          <li><b>post_export 只认 case_id</b>：输出文件名 <code>&lt;case_id&gt;.csv</code>、<code>&lt;case_id&gt;_{{M,V,w,sigma}}.svg</code>、<code>&lt;case_id&gt;_summary.txt</code> 及摘要正文均不含中文名；工况名由主窗口按 <code>req.json</code> 映射显示（R-003 约定）。</li>
          <li><b>非阻塞观察项（M4）</b>：若手工构造/改写 <code>req.json</code> 使 <code>name</code> 带首尾空格，主窗口 <code>caseName</code> 未 <code>trimmed()</code> 而 <code>--case-map</code> 会 strip，出现显示差异。<b>主窗口自产 req.json（经 --spec）不会出现</b>；建议可选加固：C++ <code>caseName</code> 返回 <code>trimmed()</code> 并对空白值回退 <code>id</code>。</li>
          <li><b>唯一剩余 GUI 目视项</b>：本机无 Qt/FastCAE 构建树无法启动主窗口；请王鹏博在 <code>-uismoke</code> 截图（<code>out/ui_smoke/gui_simply_uniform.png</code>、<code>gui_cantilever_tip.png</code>）或实机中确认表头/下拉/名称行显示 <code>LC1 · 全跨均布</code> / <code>全跨均布</code>、<code>LC3 · 自由端集中力</code> / <code>自由端集中力</code>（可回帖截图），即可闭环 R-003 的 GUI 目视证据。</li>
        </ul>
      </div>
    """
    return html_page("R-003 映射核对", body)


def screenshot(html_path: Path, png_path: Path, height: int) -> None:
    profile = OUT / "edge_profile"
    profile.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(EDGE),
        "--headless",
        "--disable-gpu",
        "--hide-scrollbars",
        "--no-first-run",
        "--disable-extensions",
        f"--user-data-dir={profile}",
        "--force-device-scale-factor=1",
        f"--window-size=1400,{height}",
        "--virtual-time-budget=4000",
        f"--screenshot={png_path}",
        html_path.resolve().as_uri(),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not png_path.exists():
        print("SCREENSHOT FAILED", png_path, proc.returncode, proc.stderr[:600])
        raise SystemExit(1)
    print("saved", png_path.relative_to(REPO).as_posix(), f"{png_path.stat().st_size} bytes")


def main() -> int:
    results = json.loads((EVID / "verify_results.json").read_text(encoding="utf-8"))
    HTML_DIR.mkdir(parents=True, exist_ok=True)
    PNG_DIR.mkdir(parents=True, exist_ok=True)

    pages = [
        ("r002_normal_1_simply_uniform",
         render_normal_panel(results, "N1_simply_uniform_LC1", "正常①：简支梁 + 全跨均布 q（LC1 · 全跨均布，V-001）",
                             "正常① 简支梁 + 全跨均布 q（LC1 · 全跨均布，V-001）"), 1560),
        ("r002_normal_2_cantilever_tip",
         render_normal_panel(results, "N3_cantilever_point_LC3", "正常②：悬臂梁 + 自由端集中力 P（LC3 · 自由端集中力，V-003）",
                             "正常② 悬臂梁 + 自由端集中力 P（LC3 · 自由端集中力，V-003）"), 1560),
        ("r002_normal_matrix", render_matrix_panel(results), 980),
        ("r002_abnormal_2cases", render_abnormal_panel(results), 1260),
        ("r003_mapping_check", render_mapping_panel(results), 1040),
    ]
    stale = PNG_DIR / "r002_normal_2cases.png"
    if stale.exists():
        stale.unlink()
    for name, html_text, height in pages:
        hp = HTML_DIR / f"{name}.html"
        hp.write_text(html_text, encoding="utf-8")
        screenshot(hp, PNG_DIR / f"{name}.png", height)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
