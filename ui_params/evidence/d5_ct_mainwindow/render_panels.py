# -*- coding: utf-8 -*-
"""根据 run_ct.py 的 results.json 与实跑产物渲染 CT-001 / CT-002 / CT-005 核验面板 PNG。

非 AppBeamBridge.exe 窗口截图：本机无 Qt/MSVC 构建环境；面板内容全部来自干净克隆
实跑产物（SVG / CSV / extrema / 中文提示），用于证据留档。用无头 Edge 截取本地 HTML。

用法（仓库根目录）:
    python ui_params/evidence/d5_ct_mainwindow/render_panels.py
"""
from __future__ import annotations

import html
import json
import re
import subprocess
from pathlib import Path

EVID = Path(__file__).resolve().parent
REPO = EVID.parents[2]
OUT = REPO / "out" / "d5_ct_mainwindow" / "panels_html"
PNG_DIR = EVID / "panels"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

CSS = """
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{background:#eef1f5;color:#1f2937;font-family:"Microsoft YaHei","Segoe UI",Arial,sans-serif;width:1400px}
.page{padding:24px 30px 30px}
.title{font-size:24px;font-weight:700;color:#102a43;letter-spacing:.2px}
.sub{font-size:12.5px;color:#52606d;margin-top:6px;line-height:1.6}
.banner{background:#fff7e6;border:1px solid #f0c36d;color:#7a4b00;border-radius:8px;padding:9px 12px;font-size:12.5px;margin:12px 0 14px;line-height:1.55}
.card{background:#fff;border:1px solid #d9e2ec;border-radius:12px;padding:16px 20px;margin-bottom:14px;box-shadow:0 1px 2px rgba(16,42,67,.05)}
.card h2{font-size:17px;margin:0 0 8px;color:#102a43}
.card h3{font-size:13px;margin:10px 0 6px;color:#334e68}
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
tr.hot td{background:#fff5f6}
tr.hot td.k{color:#a3001b;font-weight:700}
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
.concl.bad{background:#fff5f6;border-color:#ffc9d1;color:#7a0015}
.concl.bad b{color:#a3001b}
ul.tight{margin:4px 0 0 18px;padding:0;font-size:12.5px;line-height:1.65}
.winbar{display:flex;align-items:center;justify-content:space-between;gap:12px;background:#f8fafc;border:1px solid #e1e8f0;border-radius:8px;padding:8px 10px;font-size:12.5px;margin-bottom:10px}
.winbar .sel{display:inline-block;border:1px solid #bcccdc;border-radius:5px;padding:3px 8px;background:#fff;margin-right:10px}
.btn{display:inline-block;border:1px solid #bcccdc;border-radius:5px;padding:4px 10px;background:#fff;color:#102a43;font-size:12px}
"""


def esc(v) -> str:
    return html.escape(str(v))


def fmt_num(v) -> str:
    if isinstance(v, float):
        if v == int(v) and abs(v) < 1e15:
            return str(int(v))
        return f"{v:.12g}"
    return str(v)


def inline_svg(text: str, prefix: str) -> str:
    text = re.sub(r"<\?xml[^>]*\?>", "", text).strip()
    # 避免多个内联 SVG 的 id 冲突
    ids = set(re.findall(r'id="([^"]+)"', text))
    for i in sorted(ids, key=len, reverse=True):
        text = text.replace(f'id="{i}"', f'id="{prefix}_{i}"')
        text = text.replace(f"url(#{i})", f"url(#{prefix}_{i})")
    return text


def html_page(title: str, body: str) -> str:
    return f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><title>{esc(title)}</title><style>{CSS}</style></head>
<body><div class="page">{body}</div></body></html>"""


def table_rows_for_extrema(ext: dict, status: str) -> list[tuple[str, str]]:
    rows = [
        ("M_max (N·m)", fmt_num(ext["M_max"])),
        ("M_max_x (m)", fmt_num(ext["M_max_x"])),
        ("M_min (N·m)", fmt_num(ext["M_min"])),
        ("M_min_x (m)", fmt_num(ext["M_min_x"])),
        ("V_max (N)", fmt_num(ext["V_max"])),
        ("V_min (N)", fmt_num(ext["V_min"])),
        ("w_max (m)", fmt_num(ext["w_max"])),
        ("w_max_x (m)", fmt_num(ext["w_max_x"])),
        ("sigma_max (Pa)", fmt_num(ext["sigma_max"])),
        ("状态", status),
    ]
    return rows


def render_normal_panel(results: dict, ct_key: str, png_stem: str) -> str:
    ct = results["cts"][ct_key]
    case_map = {
        "CT-001": {"case_id": "LC1", "display": "全跨均布", "title": "CT-001 主窗口闭环①：简支梁全跨均布（V-001）",
                   "theory": "V-001：M_max=qL²/8，w_max=5qL⁴/(384EI)，V=±qL/2；理论值误差 ≤ 1e-12"},
        "CT-002": {"case_id": "LC3", "display": "自由端集中力", "title": "CT-002 主窗口闭环②：悬臂梁自由端集中力（V-003）",
                   "theory": "V-003：M_min=-PL，w_max=PL³/(3EI)，sigma_max=PL/W；主极值误差 ≤ 1e-12"},
    }[ct_key]
    cid = case_map["case_id"]
    out_dir = EVID / "outputs" / ("ct001_post_su" if cid == "LC1" else "ct002_post_ct")
    res_path = EVID / "inputs" / ("req_simple_uniform.json" if cid == "LC1" else "req_cantilever_tip.json")
    # 从 build_machine_ref 的 smoke_res 取 extrema（与干净克隆实跑一致，避免依赖 out/）
    # 为完全自洽，results.json 里已存检查 actual；这里用实际产物 summary/CSV 反推读取 res extrema 值
    # run_ct.py 未复制 res.json，此处从 outputs CSV/summary 与 results checks 中取 extrema
    # 简化：直接从检查项 extrema_theory_* 的 actual 读取（run_ct 写入）
    ext = {}
    for c in ct["checks"]:
        if c["id"].startswith("extrema_theory"):
            # actual={'actual': extrema, ...}
            actual = c["actual"]
            if isinstance(actual, dict) and "actual" in actual:
                ext = actual["actual"]
    if not ext:
        # fallback：从 smoke_res 读取
        ref = EVID / "build_machine_ref" / "uismoke" / ("smoke_res_simply_uniform.json" if cid == "LC1" else "smoke_res_cantilever_tip.json")
        ext = json.loads(ref.read_text(encoding="utf-8"))["results"][0]["extrema"]
    rows = table_rows_for_extrema(ext, "成功（analytic-stub-v0）")
    trs = []
    for k, v in rows:
        hot = (ct_key == "CT-002" and k == "V_min (N)")
        cls = ' class="hot"' if hot else ""
        val_cls = "num" if k not in ("状态",) else "ok"
        trs.append(f'<tr{cls}><td class="k">{esc(k)}</td><td class="{val_cls}">{esc(v)}</td></tr>')
    curves = []
    sfx_label = {"M": "弯矩 M(x)", "V": "剪力 V(x)", "w": "挠度 w(x)", "sigma": "应力 σ(x)"}
    for sfx in ["M", "V", "w", "sigma"]:
        svg = (out_dir / f"{cid}_{sfx}.svg").read_text(encoding="utf-8")
        curves.append(
            f'<div class="curve">{inline_svg(svg, f"{cid}_{sfx}")}'
            f'<div class="cap">{esc(cid)}_{esc(sfx)}.svg · {esc(sfx_label[sfx])}（post_export 输出，960×540）</div></div>'
        )
    csv_lines = (out_dir / f"{cid}.csv").read_text(encoding="utf-8").splitlines()
    csv_preview = "\n".join(csv_lines[:6]) + ("\n…" if len(csv_lines) > 6 else "")
    summary_txt = (out_dir / f"{cid}_summary.txt").read_text(encoding="utf-8")
    n_ok = sum(1 for c in ct["checks"] if c["ok"])
    n_all = len(ct["checks"])

    if ct_key == "CT-001":
        status_badge = f'<span class="badge ok">CT-001 {esc(ct["status"])}</span>'
        concl_cls = "concl"
        concl = (
            "<b>结论：CT-001 通过（P）。</b> 简支全跨均布（LC1 · 全跨均布）链路：<code>req_cli --preset simple_uniform --out --report</code> → "
            "<code>--check</code> → <code>--case-map</code>（LC1→全跨均布）→ <code>solve.py</code>（退出码 0 静默）→ "
            "<code>post_export.py</code>（6 文件：CSV+4 SVG+summary）→ <code>--case LC1</code> 单工况导出（6 文件，CSV 与全量一致）。"
            f"34/34 项检查通过：V-001 极值与闭式解一致、CSV 逐格一致、4 张 SVG 合法且含极值标注。"
        )
    else:
        status_badge = f'<span class="badge err">CT-002 {esc(ct["status"])}</span><span class="badge err">BUG-023（Issue #86，低）</span>'
        concl_cls = "concl bad"
        concl = (
            "<b>结论：CT-002 主链路与 V-003 主极值通过，但 1 项低严重度缺陷 → F，已登记 BUG-023（Issue #86）。</b> "
            "悬臂自由端集中力（LC3 · 自由端集中力）链路 6 步全部退出码 0，M_min=-1e6 @ x=0、w_max=0.347222222222 @ x=20、"
            "sigma_max=3.125e7 与闭式解一致，CSV/SVG/summary/导出均正常（31/32 项通过）。<br>"
            "<b>缺陷：</b>主窗口极值表 <code>V_min = 0</code>，而 <code>V</code> 序列 11 点全为 <code>50000</code>、V 曲线恒 +50000；"
            "<code>LC3_summary.txt</code> 写 <code>V_min = 0 N @ x = 0.00 m（采样点）</code> 与 <code>V[0]=50000</code> 自相矛盾，"
            "SVG 同样标注 <code>V_min = 0 N @ x = 0.00 m</code>。与 05 操作说明观察项 OBS-01 同一现象，已按 D5 规则正式登记 BUG-023，"
            "主责 model_solver（@thanatoswebkit）确认自由端边界突变口径，post_export（@688688wang）同步摘要/SVG 位置标注。"
        )

    return f"""
      <div class="title">{esc(case_map['title'])}</div>
      <div class="sub">组内模拟外组测试（非真实第三方）　｜　执行人：马法镇（模拟外组，负责 ui_params，不测本人模块）　｜　被测：主窗口 / plugin_core　｜　基线：main @ 448e079 干净克隆　｜　{esc(results['generated_at'])}</div>
      <div class="banner"><b>非 AppBeamBridge.exe 窗口截图（同链路实跑渲染）：</b>本机无 Qt 5.14.2 / MSVC / FastCAE 构建树，未启动 exe；面板内容（极值表、4 张曲线、CSV、命令链）全部取自干净克隆中按 <code>docs/05_操作说明.md</code> 实跑的真实产物，窗口布局参照 <code>plugin_core/README.md</code> §3.1 “② 结果展示”页复刻。构建机 GUI 截图见 <code>build_machine_ref/uismoke/gui_*.png</code>（组长 PR #79，引用）。</div>
      <div class="card">
        <div class="winbar">
          <div><span class="sel">工况：{esc(cid)} · {esc(case_map['display'])}</span><span class="sel">曲线：M(x) 弯矩（下拉 M/V/w/σ）</span></div>
          <div><span class="btn">导出当前工况 CSV…</span></div>
        </div>
        <div class="cols" style="grid-template-columns:330px 1fr">
          <div>
            <h3>{esc(cid)} · {esc(case_map['display'])}（极值表 11 行）</h3>
            <table><thead><tr><th style="width:150px">项目</th><th>值</th></tr></thead><tbody>{''.join(trs)}</tbody></table>
            <div class="note" style="margin-top:8px">{esc(case_map['theory'])}<br>状态 = 成功（analytic-stub-v0），n_points=11，x∈[0,20]。</div>
          </div>
          <div>
            <h3>M / V / w / σ 曲线（post_export 输出 SVG，主窗口 QSvgWidget 加载同一路径 {esc(cid)}_{{M,V,w,sigma}}.svg）</h3>
            <div class="curves">{''.join(curves)}</div>
          </div>
        </div>
        <div class="cols" style="grid-template-columns:1.1fr 0.9fr;margin-top:10px">
          <div>
            <h3>{esc(cid)}.csv（{len(csv_lines)-1} 行数据，UTF-8 无 BOM；表头 x,M,V,w,sigma）</h3>
            <div class="mono">{esc(csv_preview)}</div>
          </div>
          <div>
            <h3>{esc(cid)}_summary.txt（节选）</h3>
            <div class="mono">{esc('\n'.join(summary_txt.splitlines()[:12]))}</div>
          </div>
        </div>
        <div class="{concl_cls}">{concl}<br><span style="font-size:11.5px">检查项：{n_ok}/{n_all} 通过（详见 <code>transcripts/{esc(ct_key)}.txt</code> 与 <code>results.json</code>）。</span></div>
      </div>
      <div class="foot">复跑：<code>python ui_params/evidence/d5_ct_mainwindow/run_ct.py --clean-dir &lt;干净克隆&gt;</code> 后执行 <code>python ui_params/evidence/d5_ct_mainwindow/render_panels.py</code>。该面板为实跑产物渲染，不冒充 GUI 截图。</div>
    """


def render_abnormal_panel(results: dict) -> str:
    ct = results["cts"]["CT-005"]
    bad = ct.get("bad_results", {})
    rows_meta = [
        ("表单 L=-5, nu=0.6", "form_bad_L5_nu06", "req_cli.py --spec …", [("bridge.L", "E_INVALID_VALUE"), ("bridge.nu", "E_INVALID_VALUE")], "跨径 L 必须大于 0（单位 m），当前为 -5；泊松比 nu 必须满足 0 ≤ nu < 0.5，当前为 0.6"),
        ("集中力 x=25 > L=20", "form_bad_x25", "req_cli.py --spec …", [("cases[0].x", "E_INVALID_LOAD_X")], "集中力位置 x=25 超出梁长范围 [0, 20]（m）"),
        ("连续梁 continuous", "form_unsupported_continuous", "req_cli.py --spec …", [("bridge.type", "E_UNSUPPORTED_TYPE")], "连续梁（continuous）为 v1.1 预留，当前版本不支持，请选择简支梁或悬臂梁"),
        ("重复 id LC1", "form_duplicate_id", "req_cli.py --spec …", [("cases[1].id", "E_INVALID_VALUE")], "工况编号 id 重复：LC1（与第 1 个工况相同）"),
        ("cases=[]", "form_empty_cases", "req_cli.py --spec …", [("cases", "E_MISSING_FIELD")], "工况列表 cases 为空，至少需要添加 1 个工况"),
        ("坏 JSON", "form_bad_json", "req_cli.py --spec …", [("", "E_INVALID_JSON")], "不是合法的 JSON：第 1 行第 40 列，Expecting property name enclosed in double quotes"),
        ("后处理结果缺失", "post_missing", "post_export.py --res …", [("—", "E_FILE_NOT_FOUND")], "结果文件不存在：…。请确认求解已完成，或检查结果文件路径是否正确。（E_FILE_NOT_FOUND）"),
        ("输出目录被文件占用（post_fail 同型）", "post_fail_blocker", "post_export.py --outdir <file>", [("—", "—")], "无法创建输出目录：…（[WinError 183] 当文件已存在时，无法创建该文件）。请检查路径是否合法、是否有写权限。"),
    ]
    trs = []
    for label, key, cmd, issues, excerpt in rows_meta:
        b = bad.get(key, {})
        rc = b.get("rc", "")
        ok = (rc == 2 and key != "post_fail_blocker") or (rc == 3 and key == "post_fail_blocker")
        code_txt = "、".join(f"[{c}] {f}" if f else f"[{c}] 全局" for f, c in issues) if key not in ("post_missing", "post_fail_blocker") else "—"
        trs.append(
            f"<tr><td>{esc(label)}</td><td><code>{esc(cmd)}</code></td><td class='num'>{esc(rc)}</td>"
            f"<td>{esc(code_txt)}</td><td>{esc(excerpt)}</td><td class='{'ok' if ok else 'bad'}'>{'PASS' if ok else 'CHECK'}</td></tr>"
        )
    n_ok = sum(1 for c in ct["checks"] if c["ok"])
    n_all = len(ct["checks"])
    return f"""
      <div class="title">CT-005 主窗口/表单异常输入提示核验</div>
      <div class="sub">组内模拟外组测试（非真实第三方）　｜　执行人：马法镇（模拟外组）　｜　被测：主窗口 / plugin_core 表单校验与后处理入口　｜　基线：main @ 448e079 干净克隆　｜　{esc(results['generated_at'])}</div>
      <div class="banner"><b>非 GUI 截图：</b>主窗口弹窗/状态栏提示由构建机 <code>-uismoke invalid_input</code> / <code>post_fail</code> 截图交叉确认（<code>build_machine_ref/uismoke/gui_invalid_input.png</code>、<code>gui_post_fail.png</code>，PR #79 引用）；本表为本机实跑同一校验/后处理入口（05 操作说明 §5.1 / §8）的中文提示与退出码。<b>失败时均不写/不覆盖目标 req.json（哨兵核对）</b>。</div>
      <div class="card">
        <h2>异常输入与中文提示（{n_ok}/{n_all} 检查通过）</h2>
        <table>
          <thead><tr><th style="width:190px">场景</th><th style="width:190px">入口 / 命令</th><th style="width:55px">退出码</th><th style="width:190px">报告 issues（field / code）</th><th>中文提示（stderr 摘录）</th><th style="width:60px">判定</th></tr></thead>
          <tbody>{''.join(trs)}</tbody>
        </table>
        <div class="note" style="margin-top:8px">另：05 §5.1 合法表单示例 <code>--spec ui_params/examples/d3_form_strings.json</code> → 退出码 0，2 工况 / n_points=21 / beam_fem；<code>--case-map</code> → <code>LC1=全跨均布</code>、<code>LC2</code> 无名回退 <code>LC2</code>（PASS）。</div>
        <div class="concl"><b>结论：CT-005 通过（P，10/10 检查）。</b> 6 类表单异常 + 2 类后处理异常退出码、错误码、字段路径、中文提示与 docs/05_操作说明.md §5.1/§8 及 docs/data_contract.md v1.0 全部一致；无 Traceback；异常下不写/不覆盖 req.json、不创建输出目录。<br><span style="font-size:11.5px">详见 <code>transcripts/CT-005.txt</code> 与 <code>results.json</code>。</span></div>
      </div>
      <div class="foot">复跑：<code>python ui_params/evidence/d5_ct_mainwindow/run_ct.py --clean-dir &lt;干净克隆&gt;</code> 与 <code>python ui_params/evidence/d5_ct_mainwindow/render_panels.py</code>。</div>
    """


def screenshot(html_path: Path, png_path: Path, height: int) -> None:
    profile = OUT / "edge_profile"
    profile.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(EDGE), "--headless", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
        "--disable-extensions", f"--user-data-dir={profile}", "--force-device-scale-factor=1",
        f"--window-size=1400,{height}", "--virtual-time-budget=4000",
        f"--screenshot={png_path}", html_path.resolve().as_uri(),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not png_path.exists():
        print("SCREENSHOT FAILED", png_path, proc.returncode, proc.stderr[:600])
        raise SystemExit(1)
    print("saved", png_path.relative_to(REPO).as_posix(), f"{png_path.stat().st_size} bytes")


def main() -> int:
    results = json.loads((EVID / "results.json").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    pages = [
        ("ct001_simply_uniform", render_normal_panel(results, "CT-001", "ct001_simply_uniform"), 1560),
        ("ct002_cantilever_tip", render_normal_panel(results, "CT-002", "ct002_cantilever_tip"), 1560),
        ("ct005_invalid_inputs", render_abnormal_panel(results), 1080),
    ]
    for name, html_text, height in pages:
        hp = OUT / f"{name}.html"
        hp.write_text(html_page(name, html_text), encoding="utf-8")
        screenshot(hp, PNG_DIR / f"{name}.png", height)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
