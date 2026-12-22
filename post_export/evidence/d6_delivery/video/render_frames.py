#!/usr/bin/env python3
"""把 D6 交付/07 视频素材渲染为 1280×720 分镜帧（PNG）。

前置：Windows + Microsoft Edge（headless 截图）；先运行 run_cli_demo.py 生成
out/d6_video/ 与 transcripts/。
用法：
    python post_export/evidence/d6_delivery/video/render_frames.py

产出（post_export/evidence/d6_delivery/video/frames/）：
  00_title.png / 01~06 terminal_*.png / 07_curves_2x2.png /
  08~11 gui_*.png（构建机 D6/v2.0 实测截图，复制自 plugin_core/evidence/d6/uismoke/）/
  12_web_form.png（本机 ui_params/param_ui.py 实截，可选） / 13_closing.png
"""
import html
import io
import os
import shutil
import subprocess
import sys
import time
import urllib.request

VID = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(VID))))
WORK = os.path.join(ROOT, "out", "d6_video")
FRAMES = os.path.join(VID, "frames")
TMP = "C:/Temp/d6_video_render"
EDGE_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]

BASE_CSS = """
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; width: %(w)dpx; height: %(h)dpx; overflow: hidden;
  font-family: "Microsoft YaHei", "Segoe UI", sans-serif; }
body { background: %(bg)s; color: %(fg)s; }
.card { width: 100%%; height: 100%%; padding: %(pad)s; display: flex; flex-direction: column; }
h1 { font-size: 40px; margin: 0 0 12px 0; letter-spacing: 1px; }
.sub { font-size: 19px; opacity: 0.82; line-height: 1.55; }
.pill { display: inline-block; padding: 5px 14px; border-radius: 999px; font-size: 16px;
  background: rgba(255,255,255,0.12); margin-right: 10px; }
"""

TERM_CSS = """
.term { width: 100%%; height: 100%%; background: #0d1117; color: #e6edf3; border-radius: 0;
  display: flex; flex-direction: column; }
.term-bar { height: 44px; background: #161b22; display: flex; align-items: center; padding: 0 18px;
  border-bottom: 1px solid #30363d; font-size: 15px; color: #9da7b3; }
.dot { width: 12px; height: 12px; border-radius: 50%%; display: inline-block; margin-right: 8px; }
.dots { margin-right: 18px; }
.term-title { flex: 1; text-align: center; font-weight: 600; color: #c9d1d9; }
.term-body { flex: 1; padding: 18px 24px; font-family: Consolas, "Cascadia Mono", "Microsoft YaHei", monospace;
  font-size: %(fs)dpx; line-height: %(lh)s; white-space: pre-wrap; word-break: break-all; }
.term-body .cap { color: #58a6ff; font-weight: 700; }
.term-body .cmd { color: #7ee787; }
.term-body .err { color: #ffa198; }
.term-body .warn { color: #f2cc60; }
.term-body .ok { color: #7ee787; }
.badge { position: absolute; right: 26px; bottom: 18px; font-size: 14px; color: #8b949e; }
"""


def edge_path():
    for p in EDGE_CANDIDATES:
        if os.path.exists(p):
            return p
    raise SystemExit("未找到 Microsoft Edge，无法渲染分镜帧")


def shot(html_text, name, w, h, out_name):
    os.makedirs(TMP, exist_ok=True)
    hp = os.path.join(TMP, name + ".html")
    with io.open(hp, "w", encoding="utf-8") as f:
        f.write(html_text)
    out = os.path.join(FRAMES, out_name)
    cmd = [edge_path(), "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
           "--user-data-dir=" + os.path.join(TMP, "profile"), "--window-size=%d,%d" % (w, h),
           "--screenshot=" + out.replace("/", "\\"), "file:///" + hp.replace("\\", "/")]
    subprocess.run(cmd, capture_output=True, timeout=90)
    if not os.path.exists(out):
        raise SystemExit("渲染失败: " + out_name)
    return out


def terminal_html(title, text, fs=15, lh=1.55, badge="D6 交付素材 · main @ 5376f01 / v2.0"):
    lines = []
    for raw in text.splitlines():
        esc = html.escape(raw)
        if raw.startswith("$ python"):
            lines.append('<span class="cmd">%s</span>' % esc)
        elif raw.startswith("[镜头") or raw.startswith("### "):
            lines.append('<span class="cap">%s</span>' % esc)
        elif raw.startswith("[错误]") or raw.startswith("[exit code] 2"):
            lines.append('<span class="err">%s</span>' % esc)
        elif raw.startswith("[警告]"):
            lines.append('<span class="warn">%s</span>' % esc)
        elif raw.startswith("[完成]") or raw.startswith("[OK]") or raw.startswith("[输出]") or raw.startswith("演示结果"):
            lines.append('<span class="ok">%s</span>' % esc)
        else:
            lines.append(esc)
    body = "\n".join(lines)
    return """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
%s
%s
</style></head><body>
<div class="term">
  <div class="term-bar"><span class="dots"><span class="dot" style="background:#ff5f56"></span><span class="dot" style="background:#ffbd2e"></span><span class="dot" style="background:#27c93f"></span></span><span class="term-title">%s</span><span style="width:62px"></span></div>
  <div class="term-body" style="font-size:%dpx; line-height:%s">%s</div>
</div>
<div class="badge">%s</div>
</body></html>""" % (BASE_CSS % {"w": 1280, "h": 720, "bg": "#0d1117", "fg": "#e6edf3", "pad": "0"},
                      TERM_CSS % {"fs": fs, "lh": lh}, html.escape(title), fs, lh, body, html.escape(badge))


def title_html():
    return """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
%s
body { background: linear-gradient(135deg, #0b1f3a 0%%, #123c69 55%%, #1f6f8b 100%%); color: #f4f8ff; }
</style></head><body><div class="card" style="justify-content:center; padding: 90px 100px;">
<div class="pill">SPQ 课程设计 · 第 08 组 · D6 交付</div>
<h1 style="font-size:58px; margin-top:22px;">AppBeamBridge 梁桥受力分析<br/>结果展示与导出演示</h1>
<div class="sub" style="font-size:25px; margin-top:26px; line-height:1.7;">
表单 → 校验/求解 → 极值表与 M/V/w/σ 曲线 → CSV 导出 → 异常提示<br/>
<span style="opacity:.85; font-size:20px;">汇报人：王嘉程（后处理、导出与异常提示） · 2026-12-22</span>
</div>
<div style="margin-top:44px; font-size:18px; opacity:.82;">
<span class="pill">post_export 42/42</span><span class="pill">全量 175/175</span><span class="pill">D6 交付核验 115/115</span><span class="pill">缺陷 24/24 关闭</span>
</div>
</div></body></html>""" % (BASE_CSS % {"w": 1280, "h": 720, "bg": "#0b1f3a", "fg": "#f4f8ff", "pad": "0"})


def closing_html():
    return """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
%s
body { background: #0f172a; color: #e8eefc; }
.row { display:flex; gap:18px; margin-top:20px; }
.box { flex:1; background:#1e293b; border:1px solid #334155; border-radius:14px; padding:20px 22px; }
.box .k { font-size:34px; font-weight:800; color:#7dd3fc; margin-bottom:6px; }
.box .v { font-size:16px; line-height:1.6; opacity:.9; }
</style></head><body><div class="card" style="padding:66px 72px;">
<div class="pill">D6 交付状态</div>
<h1 style="font-size:44px; margin-top:18px;">结果展示 · CSV 导出 · 异常提示 已打磨到交付状态</h1>
<div class="row">
  <div class="box"><div class="k">42/42</div><div class="v">post_export 单元测试<br/>（含 BUG-023 回归 4 项）</div></div>
  <div class="box"><div class="k">175/175</div><div class="v">全量自动化测试（v2.0）<br/>tests 61 · ui_params 72 · post_export 42</div></div>
  <div class="box"><div class="k">115/115</div><div class="v">D6 交付核验<br/>6 链路 10 工况 · 异常 8 项 · 非法输入 3 项</div></div>
</div>
<div class="row">
  <div class="box"><div class="k">6 文件/工况</div><div class="v">CSV + M/V/w/σ SVG + 摘要；<br/>主窗口同链路与导出当前工况一致</div></div>
  <div class="box"><div class="k">6 异常用例</div><div class="v">E-01~E-04 中文提示、退出码 2、<br/>不崩溃、不产出非法文件</div></div>
  <div class="box"><div class="k">24/24 缺陷关闭</div><div class="v">BUG-023 与 D6 BUG-024（#94）均已关闭<br/>05 操作说明 v0.6 · 07 素材就绪</div></div>
</div>
<div class="sub" style="margin-top:34px; font-size:17px; opacity:.85;">
证据：post_export/evidence/d6_delivery/（run_d6_delivery.py / verify_results.json / transcripts / frames）<br/>
05 操作说明：docs/05_操作说明.md；07 录制脚本：docs/07_汇报视频素材.md
</div>
</div></body></html>""" % (BASE_CSS % {"w": 1280, "h": 720, "bg": "#0f172a", "fg": "#e8eef8", "pad": "0"})


def main():
    os.makedirs(FRAMES, exist_ok=True)
    tr = os.path.join(VID, "transcripts")
    if not os.path.isdir(tr) or not os.listdir(tr):
        raise SystemExit("请先运行 run_cli_demo.py 生成 transcripts/")
    # 1) 标题/结尾
    shot(title_html(), "00_title", 1280, 720, "00_title.png")
    shot(closing_html(), "13_closing", 1280, 720, "13_closing.png")
    # 2) 终端帧
    mapping = [
        ("01_form_req.txt", "01_terminal_form_req.png", "① 表单 → 校验 / 生成 req.json（ui_params/req_cli.py）", 17, 1.55),
        ("02_solve.txt", "02_terminal_solve.png", "② 求解（model_solver/solve.py，成功静默）", 18, 1.6),
        ("03_post_extrema_curves.txt", "03_terminal_post_extrema_curves.png", "③ 极值 / 曲线 / CSV（post_export/post_export.py）", 15, 1.5),
        ("04_export_case.txt", "04_terminal_export_case.png", "④ 导出当前工况 CSV（--case LC1）", 18, 1.6),
        ("05_cantilever_bug023.txt", "05_terminal_cantilever_bug023.png", "⑤ 悬臂端部集中力（V-003 / BUG-023 修复后）", 15, 1.5),
        ("06_exception_demo.txt", "06_terminal_exception_demo.png", "⑥ 异常演示（中文提示 + 退出码 2 + 无 Traceback）", 13, 1.5),
    ]
    for src, dst, title, fs, lh in mapping:
        text = io.open(os.path.join(tr, src), encoding="utf-8").read()
        shot(terminal_html(title, text, fs, lh), dst.replace(".png", ""), 1280, 720, dst)

    # 3) 曲线 2×2 拼图：先由 SVG 渲染 4 张 PNG（960×540），再拼 1720×1040
    postdir = os.path.join(WORK, "post")
    tmp_png = os.path.join(TMP, "svg_png")
    os.makedirs(tmp_png, exist_ok=True)
    cells = []
    for suf, label in (("M", "弯矩 M(x)"), ("V", "剪力 V(x)"), ("w", "挠度 w(x)"), ("sigma", "弯曲正应力 σ(x)")):
        svg = os.path.join(postdir, "LC1_%s.svg" % suf)
        png = os.path.join(tmp_png, "LC1_%s.png" % suf)
        cmd = [edge_path(), "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
               "--user-data-dir=" + os.path.join(TMP, "profile"), "--window-size=960,540",
               "--screenshot=" + png.replace("/", "\\"), "file:///" + svg.replace("\\", "/")]
        subprocess.run(cmd, capture_output=True, timeout=90)
        cells.append((label, png.replace("\\", "/")))
    grid = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body { margin:0; background:#0b1220; color:#e8eefc; font-family:"Microsoft YaHei",sans-serif; width:1720px; height:1040px; }
.hd { height:64px; display:flex; align-items:center; justify-content:space-between; padding:0 26px; font-size:22px; font-weight:700; }
.hd span { font-size:15px; font-weight:400; opacity:.8; }
.grid { display:grid; grid-template-columns: 1fr 1fr; gap:12px; padding: 0 14px 14px; }
.cell { background:#fff; border-radius:10px; overflow:hidden; position:relative; height:470px; }
.cell img { width:100%%; height:100%%; object-fit:contain; display:block; }
.cap { position:absolute; left:12px; top:10px; background:rgba(15,23,42,.82); color:#fff; font-size:15px; padding:4px 10px; border-radius:6px; }
</style></head><body>
<div class="hd">LC1 · 全跨均布：M / V / w / σ 四张曲线（post_export 输出 SVG，960×540，含极值标注）<span>main @ 5376f01（v2.0）· 实跑输出</span></div>
<div class="grid">%s</div></body></html>""" % "".join(
        '<div class="cell" title="%s"><img src="file:///%s"/></div>' % (html.escape(lb), p) for lb, p in cells)
    shot(grid, "07_curves_2x2", 1720, 1040, "07_curves_2x2.png")

    # 4) 复制构建机 GUI 截图（来源如实标注于 README/07 文档）
    src_gui = os.path.join(ROOT, "plugin_core", "evidence", "d6", "uismoke")
    for src, dst in (("gui_simply_uniform.png", "08_gui_simply_uniform.png"),
                     ("gui_cantilever_tip.png", "09_gui_cantilever_tip.png"),
                     ("gui_invalid_input.png", "10_gui_invalid_input.png"),
                     ("gui_post_fail.png", "11_gui_post_fail.png")):
        shutil.copyfile(os.path.join(src_gui, src), os.path.join(FRAMES, dst))

    # 5) Web 表单截图（本机实截，可选；失败不阻塞）
    try:
        env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        p = subprocess.Popen([sys.executable, "ui_params/param_ui.py", "--no-browser", "--port", "8765"],
                             cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        ok = False
        for _ in range(24):
            time.sleep(0.4)
            try:
                urllib.request.urlopen("http://127.0.0.1:8765/", timeout=2).read()
                ok = True
                break
            except Exception:
                continue
        if ok:
            out = os.path.join(FRAMES, "12_web_form.png")
            cmd = [edge_path(), "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
                   "--user-data-dir=" + os.path.join(TMP, "profile_web"), "--window-size=1280,900",
                   "--screenshot=" + out.replace("/", "\\"), "http://127.0.0.1:8765/"]
            subprocess.run(cmd, capture_output=True, timeout=90)
            print("web form screenshot:", os.path.exists(out))
        p.terminate()
        try:
            p.communicate(timeout=5)
        except Exception:
            p.kill()
    except Exception as ex:
        print("web form screenshot skipped:", ex)

    print("frames:", sorted(os.listdir(FRAMES)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
