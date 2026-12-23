#!/usr/bin/env python3
"""生成 D7 答辩截图（1600×900 PNG，后处理 / 导出 / 异常提示）。

前置：已运行 run_d7_verify.py（产出 out/d7_final/ 与 out/post_export/）；Windows + Microsoft Edge。
用法：
    python post_export/evidence/d7_final/render_defense.py

产出：post_export/evidence/d7_final/defense/01~08_*.png（索引见该目录 README.md）
"""
import html
import io
import json
import os
import subprocess
import sys

EV = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(EV)))
WORK = os.path.join(ROOT, "out", "d7_final")
OUT = os.path.join(EV, "defense")
TR = os.path.join(EV, "transcripts")
TMP = "C:/Temp/d7_defense_render"
EDGE = None
for _p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
           r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"):
    if os.path.exists(_p):
        EDGE = _p
        break
if not EDGE:
    raise SystemExit("未找到 Microsoft Edge")


def esc(s):
    return html.escape(str(s))


def shot(html_text, name, w=1600, h=900):
    os.makedirs(TMP, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    hp = os.path.join(TMP, name + ".html")
    with io.open(hp, "w", encoding="utf-8") as f:
        f.write(html_text)
    out = os.path.join(OUT, name + ".png")
    cmd = [EDGE, "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
           "--user-data-dir=" + os.path.join(TMP, "profile"), "--window-size=%d,%d" % (w, h),
           "--screenshot=" + out.replace("/", "\\"), "file:///" + hp.replace("\\", "/")]
    subprocess.run(cmd, capture_output=True, timeout=90)
    if not os.path.exists(out):
        raise SystemExit("渲染失败: " + name)
    print("rendered", os.path.basename(out))


def shell(body, title="", subtitle="", w=1600, h=900, bg="#0b1220"):
    return """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
* { box-sizing: border-box; }
html, body { margin:0; padding:0; width:%dpx; height:%dpx; overflow:hidden;
  font-family:"Microsoft YaHei","Segoe UI",sans-serif; background:%s; color:#e8eefc; }
.wrap { width:100%%; height:100%%; padding:38px 46px 30px; display:flex; flex-direction:column; }
.title { font-size:34px; font-weight:800; letter-spacing:.5px; margin:0 0 6px; }
.sub { font-size:17px; color:#9fb3ce; margin-bottom:18px; }
.body { flex:1; min-height:0; }
.foot { font-size:14px; color:#8298b6; margin-top:14px; display:flex; justify-content:space-between; }
.badge { display:inline-block; padding:6px 14px; border-radius:999px; font-size:16px; font-weight:700;
  background:#16243b; color:#7dd3fc; border:1px solid #27405f; margin-right:10px; }
.card { background:#111d31; border:1px solid #263c59; border-radius:14px; padding:18px 20px; }
</style></head><body><div class="wrap">
<div class="title">%s</div><div class="sub">%s</div>
<div class="body">%s</div>
<div class="foot"><span>第 08 组 · 王嘉程（后处理、导出与异常提示）· 2026-12-23</span><span>main @ 7ef206b（代码基线 v2.0 @ 8311882）</span></div>
</div></body></html>""" % (w, h, bg, esc(title), esc(subtitle), body)


def slide1():
    def box(t, d, color="#7dd3fc"):
        return ('<div class="card" style="flex:1; text-align:center; padding:20px 10px;">'
                '<div style="font-size:21px;font-weight:800;color:%s;margin-bottom:8px;">%s</div>'
                '<div style="font-size:15px;color:#b9c9de;line-height:1.55;">%s</div></div>' % (color, t, d))
    arrow = '<div style="font-size:32px;color:#4d6f96;display:flex;align-items:center;padding:0 6px;">→</div>'
    flow = '<div style="display:flex;align-items:stretch;gap:2px;margin-top:16px;">' + arrow.join([
        box("参数 / 工况", "ui_params/req_cli.py<br/>表单 / 预设 / Web 表单"),
        box("req.json", "契约 v1.0<br/>字段校验与中文错误码"),
        box("求解 solve.py", "analytic / beam_fem<br/>res.json（极值 + 5 数组）"),
        box("后处理 post_export.py", "只读 res.json<br/>CSV + 4 张 SVG + 摘要"),
        box("6 个文件 / 工况", "LC1.csv<br/>LC1_M/V/w/sigma.svg<br/>LC1_summary.txt", "#7ee787"),
    ]) + '</div>'
    lower = ('<div style="display:flex;gap:18px;margin-top:22px;">'
             '<div class="card" style="flex:1.15;"><div style="font-size:20px;font-weight:700;color:#7dd3fc;margin-bottom:8px;">主窗口结果区（AppBeamBridge）</div>'
             '<div style="font-size:16px;line-height:1.85;color:#c6d4e6;">填参数 → 生成 req.json → 运行主流程 → 极值表 11 行 + QSvgWidget 预览 M/V/w/σ 曲线 → 点“导出当前工况 CSV…”（同一入口 + --case）<br/>工况名显示 `id · name`（空名回退 `id`）；异常时日志给出中文问题清单 + 处理建议</div></div>'
             '<div class="card" style="flex:1;"><div style="font-size:20px;font-weight:700;color:#f2cc60;margin-bottom:8px;">异常提示（贯穿全链路）</div>'
             '<div style="font-size:16px;line-height:1.85;color:#c6d4e6;">E-01 文件缺失 · E-02 JSON 损坏 · E-03a 顶层 ok=false · E-03b 数组长度不一致 · E-03c 单工况失败 · E-04 缺字段<br/>统一中文提示、退出码 2/3、无 Traceback、不产出非法文件（E-03c 仅导出正常工况）</div></div>'
             '</div>')
    badges = ('<div style="margin-top:20px;font-size:16px;">'
              '<span class="badge">post_export 42/42</span><span class="badge">全量 175/175</span>'
              '<span class="badge">D6 交付核验 115/115</span><span class="badge">D7 终验 44/44</span>'
              '<span class="badge">异常演示 6/6</span><span class="badge">缺陷 24/24 关闭</span></div>')
    extra = ('<div style="display:flex;gap:14px;margin-top:20px;">'
             '<div class="card" style="flex:1;"><div style="font-size:18px;font-weight:700;color:#7dd3fc;margin-bottom:6px;">契约驱动</div>'
             '<div style="font-size:14.5px;line-height:1.6;color:#b9c9de;">只读 <code>res.json</code>；字段/单位/符号/错误码统一按 <code>docs/data_contract.md</code> v1.0；模块间不互相 import。</div></div>'
             '<div class="card" style="flex:1;"><div style="font-size:18px;font-weight:700;color:#7ee787;margin-bottom:6px;">确定性输出</div>'
             '<div style="font-size:14.5px;line-height:1.6;color:#b9c9de;">每成功工况 6 文件：CSV + M/V/w/σ 四张 SVG（960×540）+ 中文摘要；无脚本/外链/时间戳，同平台字节一致。</div></div>'
             '<div class="card" style="flex:1;"><div style="font-size:18px;font-weight:700;color:#f2cc60;margin-bottom:6px;">输入加固与异常</div>'
             '<div style="font-size:14.5px;line-height:1.6;color:#b9c9de;">顶层/单工况 <code>ok</code> 布尔校验、<code>case_id</code> 契约校验与路径穿越防护、写出失败保留 <code>E_WRITE_FAILED</code>。</div></div>'
             '</div>')
    shot(shell(flow + lower + badges + extra, "后处理与导出：从 res.json 到 CSV / SVG / 摘要",
               "核心链路：只读结果文件、确定性输出、中文异常提示；模块间以文件契约解耦（不互相 import）"), "01_流程总览")


def slide2():
    img = os.path.join(ROOT, "plugin_core", "evidence", "d6", "uismoke", "gui_simply_uniform.png")
    body = ('<div style="height:100%;display:flex;flex-direction:column;">'
            '<div style="flex:1;min-height:0;background:#0f1b2e;border:1px solid #263c59;border-radius:14px;padding:12px;display:flex;align-items:center;justify-content:center;">'
            '<img src="file:///__IMG__" style="max-width:100%;max-height:100%;object-fit:contain;border-radius:8px;"/>'
            '</div>'
            '<div style="margin-top:14px;font-size:16px;color:#b9c9de;line-height:1.55;">'
            '构建机 D6/v2.0 `-uismoke` 实测截图（<code>plugin_core/evidence/d6/uismoke/gui_simply_uniform.png</code>，4/4 通过，<code>hint_shown=true</code>）：'
            '页面②结果展示 = 工况下拉（<code>LC1 · 全跨均布</code>）+ 极值表 11 行 + M/V/w/σ 曲线预览 + “导出当前工况 CSV…” + 执行日志。</div>'
            '</div>').replace("__IMG__", img.replace("\\", "/"))
    shot(shell(body, "主窗口结果区：极值表 + 曲线 + 导出 CSV",
               "填参数 → 生成 req.json → 运行主流程（校验 → 求解 → 展示）→ 查看极值/曲线 → 导出 CSV"), "02_主窗口结果区")


def slide3():
    tmp_png = os.path.join(TMP, "svg_png")
    os.makedirs(tmp_png, exist_ok=True)
    cells = []
    postdir = os.path.join(ROOT, "out", "post_export")
    for suf, label in (("M", "弯矩 M(x)"), ("V", "剪力 V(x)"), ("w", "挠度 w(x)"), ("sigma", "弯曲正应力 σ(x)")):
        svg = os.path.join(postdir, "LC1_%s.svg" % suf)
        png = os.path.join(tmp_png, "LC1_%s.png" % suf)
        subprocess.run([EDGE, "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
                        "--user-data-dir=" + os.path.join(TMP, "profile"), "--window-size=960,540",
                        "--screenshot=" + png.replace("/", "\\"), "file:///" + svg.replace("\\", "/")],
                       capture_output=True, timeout=90)
        cells.append((label, png.replace("\\", "/")))
    grid_cells = "".join(
        '<div class="card" style="padding:6px;background:#f8fbff;overflow:hidden;display:flex;align-items:center;justify-content:center;">'
        '<img src="file:///%s" style="max-width:100%%;max-height:100%%;width:auto;height:auto;object-fit:contain;display:block;border-radius:6px;"/></div>' % p
        for _, p in cells)
    grid = '<div style="display:grid;grid-template-columns:1fr 1fr;grid-template-rows:1fr 1fr;gap:10px;height:100%;">' + grid_cells + '</div>'
    shot(shell(grid, "极值 / 曲线：M(x)、V(x)、w(x)、σ(x) 四图与极值标注",
               "LC1 极值：M_max=5.000e+05 N·m @ x=10.00 m；w_max=5.425e-02 m @ x=10.00 m；sigma_max=1.562e+07 Pa @ x=10.00 m（每张 SVG 960×540、无脚本/外链/时间戳）"),
         "03_四曲线与极值")


def read_transcript(name):
    p = os.path.join(TR, name)
    lines = io.open(p, encoding="utf-8").read().splitlines()
    seg = []
    mode = False
    for l in lines:
        if l.startswith("----- stderr -----") or l.startswith("----- stdout -----"):
            mode = True
            continue
        if l.startswith("$ python") or l.startswith("[exit code]"):
            continue
        if mode and l.strip():
            seg.append(l.strip())
    return " ".join(seg)


def slide4():
    term = read_transcript("chain_6_case.txt")
    postdir = os.path.join(ROOT, "out", "d7_final", "chain", "post_lc2")
    files = sorted(os.listdir(postdir)) if os.path.isdir(postdir) else []
    csv_lines = io.open(os.path.join(ROOT, "out", "d7_final", "chain", "post", "LC2.csv"), encoding="utf-8").read().splitlines()[:10]
    left = ('<div class="card" style="flex:1;background:#0d1117;border-color:#30363d;font-family:Consolas,\'Microsoft YaHei\',monospace;font-size:15.5px;line-height:1.62;">'
            '<div style="color:#7ee787;margin-bottom:8px;">$ python post_export/post_export.py --res out/d7_final/chain/res.json --outdir out/d7_final/chain/post_lc2 --case LC2</div>'
            '<div style="color:#e6edf3;white-space:pre-wrap;">%s</div>'
            '<div style="color:#58a6ff;margin-top:10px;">生成 6 个文件（仅 LC2）：</div>'
            '<div style="color:#c9d1d9;white-space:pre-wrap;">%s</div>'
            '<div style="color:#9da7b3;margin-top:10px;">主窗口“导出当前工况 CSV…”即同一调用（--case &lt;case_id&gt;）；CSV 与全量导出逐字节一致。</div>'
            '</div>') % (esc(term), esc("、".join(files)))
    right = ('<div class="card" style="flex:1;display:flex;flex-direction:column;">'
             '<div style="font-size:19px;font-weight:700;color:#7dd3fc;margin-bottom:8px;">LC2.csv（combo 跨中集中力，前 10 行 / 共 101 数据行）</div>'
             '<pre style="flex:1;margin:0;background:#0d1117;border-radius:10px;padding:14px;color:#e6edf3;font-family:Consolas,monospace;font-size:14.5px;line-height:1.55;overflow:hidden;">%s</pre>'
             '<div style="margin-top:10px;font-size:15px;color:#b9c9de;line-height:1.55;">列固定 <code>x,M,V,w,sigma</code>；UTF-8 无 BOM；12 位有效数字；每行一个采样点（x 递增），与 <code>res.json</code> 数组逐格一致。</div>'
             '</div>') % esc("\n".join(csv_lines))
    body = '<div style="display:flex;gap:18px;height:100%;">' + left + right + '</div>'
    shot(shell(body, "CSV 导出：单工况 6 文件 + 逐格一致的数据",
               "post_export.py --case LC2（主窗口导出按钮同一链路）；导出全部工况时另一工况照常输出 24 文件（4 工况）"), "04_CSV导出")


def slide5():
    cards = [
        ("E-01 结果文件缺失", "error_E-01.txt", "E_FILE_NOT_FOUND"),
        ("E-02 JSON 损坏", "error_E-02.txt", "E_INVALID_JSON"),
        ("E-03a 顶层 ok=false", "error_E-03a.txt", "E_TOP_LEVEL_NOT_OK"),
        ("E-03b 数组长度不一致", "error_E-03b.txt", ""),
        ("E-03c 单工况失败（其余继续）", "error_E-03c.txt", "E_INVALID_LOAD_X"),
        ("E-04 缺少字段 sigma", "error_E-04.txt", ""),
    ]
    html_cards = []
    for title, tr, code in cards:
        msg = read_transcript(tr)
        color = "#ffa198" if msg.startswith("[错误]") else "#f2cc60"
        html_cards.append(
            '<div class="card" style="padding:14px 18px;">'
            '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">'
            '<span style="font-size:18px;font-weight:700;color:#e8eefc;">%s</span>'
            '<span style="font-size:14px;color:#7ee787;">退出码 2</span></div>'
            '<div style="font-size:14.5px;line-height:1.55;color:%s;white-space:pre-wrap;word-break:break-all;">%s</div>'
            '</div>' % (esc(title), color, esc(msg)))
    body = ('<div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;height:calc(100% - 46px);">__CARDS__</div>'
            '<div style="margin-top:8px;font-size:14.5px;color:#b9c9de;">统一中文提示、无 Traceback、不崩溃；输入级失败不创建输出目录；'
            '单工况/数组/缺字段仅跳过该工况（E-03c 只产出 LC1 6 个合法文件）。一键演示：<code>python post_export/run_error_cases.py</code> → 6/6，退出码 0。</div>').replace("__CARDS__", "".join(html_cards))
    shot(shell(body, "异常提示（命令行）：6 类结果文件异常实测",
               "E-01~E-04 共 6 个用例：退出码均为 2，提示含中文原因与错误码（E_FILE_NOT_FOUND / E_INVALID_JSON / E_TOP_LEVEL_NOT_OK / E_INVALID_LOAD_X）"), "05_异常提示_命令行")


def slide6():
    i1 = os.path.join(ROOT, "plugin_core", "evidence", "d6", "uismoke", "gui_invalid_input.png").replace("\\", "/")
    i2 = os.path.join(ROOT, "plugin_core", "evidence", "d6", "uismoke", "gui_post_fail.png").replace("\\", "/")
    col1 = ('<div class="card" style="flex:1;display:flex;flex-direction:column;">'
            '<div style="font-size:19px;font-weight:700;color:#f2cc60;margin-bottom:8px;">① 非法输入：L=-5、nu=0.6</div>'
            '<div style="flex:1;min-height:0;background:#0f1b2e;border-radius:8px;padding:8px;display:flex;align-items:center;justify-content:center;">'
            '<img src="file:///%s" style="max-width:100%%;max-height:100%%;object-fit:contain;"/></div>'
            '<div style="font-size:14.5px;color:#c6d4e6;line-height:1.55;margin-top:8px;">日志列出 2 条 <code>[E_INVALID_VALUE]</code> + “处理建议”；状态栏“输入校验失败（退出码 2），未生成 req.json”；不写 req.json。</div></div>') % i1
    col2 = ('<div class="card" style="flex:1;display:flex;flex-direction:column;">'
            '<div style="font-size:19px;font-weight:700;color:#f2cc60;margin-bottom:8px;">② 后处理输出目录不可写</div>'
            '<div style="flex:1;min-height:0;background:#0f1b2e;border-radius:8px;padding:8px;display:flex;align-items:center;justify-content:center;">'
            '<img src="file:///%s" style="max-width:100%%;max-height:100%%;object-fit:contain;"/></div>'
            '<div style="font-size:14.5px;color:#c6d4e6;line-height:1.55;margin-top:8px;">求解成功但后处理退出码 3；日志 <code>[错误] 无法创建输出目录…（WinError 185）</code> + “处理建议”；状态栏“求解成功但后处理失败（退出码 3），详见日志”。</div></div>') % i2
    body = '<div style="display:flex;gap:18px;height:100%;">' + col1 + col2 + '</div>'
    shot(shell(body, "异常提示（主窗口）：中文问题清单 + 处理建议",
               "构建机 D6/v2.0 `-uismoke` 实测（`plugin_core/evidence/d6/uismoke/`）：`post_fail` / `invalid_input` 的 `hint_shown=true`，4/4 通过"), "06_异常提示_主窗口")


def slide7():
    b = os.path.join(ROOT, "post_export", "evidence", "d6_bug023", "before", "V.png").replace("\\", "/")
    a = os.path.join(ROOT, "post_export", "evidence", "d6_bug023", "after", "V.png").replace("\\", "/")
    col1 = ('<div class="card" style="flex:1;display:flex;flex-direction:column;">'
            '<div style="font-size:19px;font-weight:700;color:#ffa198;margin-bottom:8px;">修复前：V_min=0 被标到采样点 x=0.00 m（与 V 曲线恒 +50 kN 矛盾）</div>'
            '<div style="flex:1;min-height:0;background:#fff;border-radius:8px;padding:8px;display:flex;align-items:center;justify-content:center;">'
            '<img src="file:///%s" style="max-width:100%%;max-height:100%%;object-fit:contain;"/></div></div>') % b
    col2 = ('<div class="card" style="flex:1;display:flex;flex-direction:column;">'
            '<div style="font-size:19px;font-weight:700;color:#7ee787;margin-bottom:8px;">修复后：V_min = 0 N @ x = 20.00 m（突变另一侧约定值，README DC-03）</div>'
            '<div style="flex:1;min-height:0;background:#fff;border-radius:8px;padding:8px;display:flex;align-items:center;justify-content:center;">'
            '<img src="file:///%s" style="max-width:100%%;max-height:100%%;object-fit:contain;"/></div></div>') % a
    body = ('<div style="display:flex;gap:18px;height:calc(100% - 62px);">__C1____C2__</div>'
            '<div style="margin-top:8px;font-size:14.5px;color:#b9c9de;line-height:1.55;">BUG-023（#86）：取值口径不变（V_min=0，README DC-03），model_solver（PR #90）只增可选位置字段 V_max_x/V_min_x；'
            'post_export（PR #91）改用该位置并注明约定口径，V 图纵轴含 0；CSV 与曲线数据不变（sha256 一致）；复验 run_d6_bug023.py 9/9、组长复验关闭。</div>').replace("__C1__", col1).replace("__C2__", col2)
    shot(shell(body, "缺陷闭环示例：BUG-023 悬臂自由端 V 极值位置标注",
               "`cantilever_tip`（V-003，P=50 kN @ x=20 m）：V 序列按左极限 11 点恒 +50000 N；extrema.V_min=0 位于自由端外侧约定口径"), "07_BUG023修复对比")


def slide8():
    def card(k, v, sub):
        return ('<div class="card" style="flex:1;min-width:0;"><div style="font-size:34px;font-weight:800;color:#7dd3fc;margin-bottom:4px;">%s</div>'
                '<div style="font-size:19px;font-weight:700;margin-bottom:4px;">%s</div>'
                '<div style="font-size:14px;color:#9fb3ce;line-height:1.5;">%s</div></div>' % (k, v, sub))
    row1 = '<div style="display:flex;gap:14px;">' + "".join([
        card("42/42", "post_export 单测", "含 BUG-023 回归 4 项<br/>run_error_cases 6/6"),
        card("175/175", "全量自动化测试", "tests 61 · ui_params 72<br/>post_export 42（v2.0）"),
        card("115/115", "D6 交付核验", "6 链路 10 工况 + 异常 8 项<br/>非法输入 3 + GUI 4/4"),
        card("44/44", "D7 终验实跑", "README/05 命令一致 12 项<br/>快速开始 + 全链路 + 异常"),
    ]) + '</div>'
    row2 = '<div style="display:flex;gap:14px;margin-top:14px;">' + "".join([
        card("24/24", "缺陷全部关闭", "BUG-001~024（高 0 / 中 6 / 低 18）<br/>BUG-023 / BUG-024 均复验关闭"),
        card("6/6", "异常用例演示", "E-01~E-04：中文提示<br/>退出码 2/3、无 Traceback"),
        card("9/9", "BUG-023 复验", "摘要 / SVG / CSV / 旧 res 兼容<br/>`run_d6_bug023.py`"),
        card("95.8→100%", "缺陷修复率", "累计 24 条全部关闭<br/>高/中 6/6 = 100%"),
    ]) + '</div>'
    note = ('<div class="card" style="margin-top:16px;font-size:15.5px;line-height:1.9;color:#c6d4e6;">'
            '<b style="color:#7dd3fc;">交付与证据：</b>05 操作说明 <code>docs/05_操作说明.md</code> v0.7（D7 终稿，与 README 命令逐字一致）；'
            '后处理模块 <code>post_export/</code>（42 项测试 + 6 异常用例 + 稳定调用约定）；'
            'D5 回归 <code>post_export/evidence/d5_regression/</code>（93/93）；D5 模拟外组 <code>d5_sim_external_model_solver/</code>（CT-006~010，97/97）；'
            'D6 交付 <code>d6_delivery/</code>（115/115）；D7 终验与答辩截图 <code>d7_final/</code>（44/44 + 8 张截图）；'
            '主窗口检查 <code>plugin_core/evidence/d6/uismoke/</code>（4/4、hint_shown=true）。</div>')
    steps = ["D1 后处理脚本<br/>SVG/CSV/异常用例", "D3 主窗口接入<br/>R-002 / R-003 证据", "D4 交叉评审<br/>发现 6 条 + 整改 7 测试", "D5 回归与 CT<br/>93/93 · 97/97", "D6 BUG-023 / 交付<br/>42 测试 · 115/115", "D7 05 终稿<br/>答辩截图 · 个人总结"]
    timeline = ('<div style="display:flex;gap:8px;margin-top:16px;">' + "".join(
        '<div class="card" style="flex:1;padding:12px 10px;text-align:center;"><div style="font-size:14.5px;font-weight:700;color:#7dd3fc;line-height:1.5;">%s</div></div>' % x for x in steps) + '</div>')
    shot(shell(row1 + row2 + note + timeline, "交付状态与质量数据（汇总）",
               "D7 收尾：05 终稿 · 后处理/导出/异常提示答辩截图 · 个人总结 · 打包提交"), "08_交付与测试数据")


def main():
    slide1(); slide2(); slide3(); slide4(); slide5(); slide6(); slide7(); slide8()
    print("done:", sorted(os.listdir(OUT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
