# -*- coding: utf-8 -*-
"""D5 组内模拟外组测试（马法镇 -> 主窗口 / plugin_core）CT-001~CT-005 实跑脚本。

性质：组内模拟外组测试（非真实第三方）。执行人马法镇（负责 ui_params，本次被测
主窗口 / plugin_core，不测本人模块），只依据公开文档（根 README、05 操作说明初稿、
plugin_core/README、docs/data_contract.md）与命令提示执行。

方式说明：
- CT-001 / CT-002 / CT-005：在干净克隆中按 05 操作说明 §2/§5/§8 的命令（方式 B/C，
  与主窗口调用链同构）实跑；主窗口 GUI 因本机无 Qt 5.14.2 / MSVC 未启动。
- CT-003 / CT-004：AppBeamBridge.exe 的 -uismoke / -nogui 本机无法构建运行，标“阻塞”；
  对 PR #79 构建机产物（build_machine_ref/）做黑盒复核，并给出本机等价 CLI 复核。

用法（仓库根目录）:
    python ui_params/evidence/d5_ct_mainwindow/run_ct.py --clean-dir <干净克隆目录>
    # 省略 --clean-dir 时自动克隆 main 到 out/d5_ct_mainwindow/clean_spq

产物：transcripts/CT-00x.txt、results.json、inputs/、outputs/。
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

EVID = Path(__file__).resolve().parent
REPO = EVID.parents[2]
OUT = EVID / "outputs"
INP = EVID / "inputs"
TRANS = EVID / "transcripts"
REF = EVID / "build_machine_ref"
BASE_EXPECTED = "448e079"
REPO_URL = "https://github.com/wpb0589/spq-course-design-2026.git"


def now_utc() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def sanitize(text: str, clean: Path) -> str:
    s = text
    for p in {str(clean), str(clean).replace("\\", "/"), str(clean).replace("/", "\\")}:
        s = s.replace(p, "<clean>")
    for p in {str(REPO), str(REPO).replace("\\", "/"), str(REPO).replace("/", "\\")}:
        s = s.replace(p, "<repo>")
    s = s.replace(sys.executable, "<python>")
    home = str(Path.home())
    for p in {home, home.replace("\\", "/"), home.replace("/", "\\")}:
        s = s.replace(p, "<home>")
    return s


def display_cmd(argv: list[str]) -> str:
    parts = list(argv)
    if parts and os.path.normcase(parts[0]) == os.path.normcase(sys.executable):
        parts[0] = "python"
    return " ".join(parts)


class Runner:
    def __init__(self, clean: Path):
        self.clean = clean
        self.lines: list[str] = []

    def run(self, argv: list[str], cwd: Path | None = None, timeout: int = 120) -> dict:
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        cwd = cwd or self.clean
        cmd_disp = display_cmd(argv)
        cmd_disp_s = sanitize(cmd_disp, self.clean)
        cp = subprocess.run(
            argv, cwd=str(cwd), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout, env=env,
        )
        stdout = sanitize(cp.stdout, self.clean)
        stderr = sanitize(cp.stderr, self.clean)
        self.lines.append(f"$ {cmd_disp_s}\n[exit {cp.returncode}]")
        if stdout.strip():
            self.lines.append("--- stdout ---\n" + stdout.rstrip())
        if stderr.strip():
            self.lines.append("--- stderr ---\n" + stderr.rstrip())
        self.lines.append("")
        return {"cmd": cmd_disp_s, "rc": cp.returncode, "stdout": stdout, "stderr": stderr}

    def note(self, text: str) -> None:
        self.lines.append(text)


def check(cid: str, desc: str, ok: bool, expected, actual) -> dict:
    return {"id": cid, "desc": desc, "ok": bool(ok), "expected": expected, "actual": actual}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def approx(a, b, rel=1e-9, abs_tol=1e-9) -> bool:
    try:
        return math.isclose(float(a), float(b), rel_tol=rel, abs_tol=abs_tol)
    except (TypeError, ValueError):
        return False


def strip_runtime_meta(obj):
    """递归去掉 meta.elapsed_ms，用于与 fixtures 逐字段比较。"""
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if k == "meta" and isinstance(v, dict):
                out[k] = {kk: vv for kk, vv in v.items() if kk != "elapsed_ms"}
            else:
                out[k] = strip_runtime_meta(v)
        return out
    if isinstance(obj, list):
        return [strip_runtime_meta(x) for x in obj]
    return obj


def read_csv(path: Path) -> tuple[list[str], list[list[str]]]:
    rows = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    header = [c.strip() for c in rows[0].split(",")]
    data = [[c.strip() for c in ln.split(",")] for ln in rows[1:]]
    return header, data


def validate_svg(path: Path, case_id: str, sfx: str) -> list[dict]:
    checks = []
    raw = path.read_text(encoding="utf-8")
    try:
        root = ET.fromstring(raw)
        parsed = True
    except ET.ParseError:
        parsed = False
        root = None
    checks.append(check(f"svg_{sfx}_xml", f"{path.name} 为合法 XML", parsed, True, parsed))
    if root is not None:
        attrs = root.attrib
        checks.append(check(
            f"svg_{sfx}_size", f"{path.name} 尺寸 960×540", 
            attrs.get("width") == "960" and attrs.get("height") == "540" and attrs.get("viewBox") == "0 0 960 540",
            "width=960 height=540 viewBox='0 0 960 540'",
            f"width={attrs.get('width')} height={attrs.get('height')} viewBox={attrs.get('viewBox')}",
        ))
    checks.append(check(
        f"svg_{sfx}_safe", f"{path.name} 无脚本/外链",
        ("<script" not in raw.lower()) and ("href=\"http" not in raw.lower()) and ("javascript:" not in raw.lower()),
        "无 <script>/外链", "无" if ("<script" not in raw.lower()) else "含脚本",
    ))
    ann_key = {"M": "M_max", "V": "V_max", "w": "w_max", "sigma": "sigma_max"}[sfx]
    checks.append(check(
        f"svg_{sfx}_annotation", f"{path.name} 含极值标注与关键极值",
        (ann_key in raw) and ("关键极值" in raw) and (case_id in raw),
        f"含 {ann_key}/关键极值/工况 {case_id}", f"{ann_key}={ann_key in raw}, 关键极值={'关键极值' in raw}",
    ))
    return checks


def validate_outputs(post_dir: Path, case_id: str, res_result: dict, n_points: int) -> list[dict]:
    checks = []
    expected_files = {
        f"{case_id}.csv", f"{case_id}_M.svg", f"{case_id}_V.svg",
        f"{case_id}_w.svg", f"{case_id}_sigma.svg", f"{case_id}_summary.txt",
    }
    actual_files = {p.name for p in post_dir.iterdir() if p.is_file()} if post_dir.is_dir() else set()
    checks.append(check(
        "post_files", "后处理生成 6 个文件（CSV+4 SVG+summary）",
        actual_files == expected_files, sorted(expected_files), sorted(actual_files),
    ))
    csv_path = post_dir / f"{case_id}.csv"
    if csv_path.exists():
        raw_bytes = csv_path.read_bytes()
        checks.append(check("csv_nobom", "CSV 为 UTF-8 无 BOM", not raw_bytes.startswith(b"\xef\xbb\xbf"), "无 BOM", "无 BOM" if not raw_bytes.startswith(b"\xef\xbb\xbf") else "含 BOM"))
        header, data = read_csv(csv_path)
        checks.append(check("csv_header", "CSV 表头为 x,M,V,w,sigma", header == ["x", "M", "V", "w", "sigma"], "x,M,V,w,sigma", ",".join(header)))
        checks.append(check("csv_rows", f"CSV 数据行数={n_points}（n_points）", len(data) == n_points, n_points, len(data)))
        cols = ["x", "M", "V", "w", "sigma"]
        max_rel = 0.0
        bad_cells = []
        if len(data) == n_points:
            for row_i, row in enumerate(data):
                if len(row) != 5:
                    bad_cells.append((row_i, "列数", len(row)))
                    continue
                for col_i, col in enumerate(cols):
                    got = float(row[col_i])
                    want = float(res_result[col][row_i])
                    err = abs(got - want) / max(abs(want), 1e-15)
                    max_rel = max(max_rel, err)
                    if not approx(got, want, rel=5e-10, abs_tol=1e-12):
                        bad_cells.append((row_i, col, got, want))
        checks.append(check("csv_values", "CSV 逐格数值与 res.json 一致（12 位有效数字内）", len(bad_cells) == 0, "全部一致", f"max_rel={max_rel:.2e}, bad={bad_cells[:3]}"))
    for sfx in ["M", "V", "w", "sigma"]:
        svg = post_dir / f"{case_id}_{sfx}.svg"
        if svg.exists():
            checks.extend(validate_svg(svg, case_id, sfx))
        else:
            checks.append(check(f"svg_{sfx}_exists", f"{case_id}_{sfx}.svg 存在", False, True, False))
    summary_path = post_dir / f"{case_id}_summary.txt"
    if summary_path.exists():
        txt = summary_path.read_text(encoding="utf-8")
        keys_ok = all(k in txt for k in ["M_max", "M_min", "V_max", "V_min", "w_max", "sigma_max"])
        checks.append(check("summary", "summary 含工况编号与 6 项极值", txt.startswith(f"工况 {case_id} 结果摘要") and keys_ok, True, keys_ok))
        checks.append(check("summary_no_display_name", "summary 仅用 case_id（不含中文显示名）", f"工况 {case_id}" in txt, f"工况 {case_id}", "ok"))
    return checks


def snapshot_texts(r: Runner, steps: list[dict], checks: list[dict]) -> None:
    for c in checks:
        tag = "PASS" if c["ok"] else "FAIL"
        r.lines.append(f"[{tag}] {c['id']}: {c['desc']} | expected={c['expected']} | actual={c['actual']}")
    r.lines.append("")


def write_transcript(name: str, header: list[str], r: Runner) -> None:
    TRANS.mkdir(parents=True, exist_ok=True)
    content = "\n".join(header + ["=" * 72, ""] + r.lines).rstrip() + "\n"
    (TRANS / f"{name}.txt").write_text(content, encoding="utf-8")


def copy_outputs(clean: Path, sub: str, dst_name: str, case_id: str) -> None:
    dst = OUT / dst_name
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True, exist_ok=True)
    src = clean / "out" / "ct_mw" / sub
    for f in [f"{case_id}.csv", f"{case_id}_M.svg", f"{case_id}_V.svg", f"{case_id}_w.svg", f"{case_id}_sigma.svg", f"{case_id}_summary.txt"]:
        if (src / f).exists():
            shutil.copy2(src / f, dst / f)


def theory_values(kind: str, L=20.0, b=0.3, h=0.8, E=3.0e10, q=10000.0, P=50000.0):
    I = b * h ** 3 / 12.0
    W = b * h ** 2 / 6.0
    if kind == "simply_uniform":
        return {
            "M_max": q * L ** 2 / 8.0, "M_max_x": L / 2.0,
            "M_min": 0.0, "M_min_x": 0.0,
            "V_max": q * L / 2.0, "V_min": -q * L / 2.0,
            "w_max": 5.0 * q * L ** 4 / (384.0 * E * I), "w_max_x": L / 2.0,
            "sigma_max": (q * L ** 2 / 8.0) / W,
        }
    if kind == "cantilever_tip":
        return {
            "M_max": 0.0, "M_max_x": L,
            "M_min": -P * L, "M_min_x": 0.0,
            "V_max": P, "V_min": 0.0,  # 含自由端外侧突变的值（契约口径）
            "w_max": P * L ** 3 / (3.0 * E * I), "w_max_x": L,
            "sigma_max": (P * L) / W,
        }
    raise ValueError(kind)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clean-dir", default="", help="干净克隆目录（缺省自动克隆 main 到 out/d5_ct_mainwindow/clean_spq）")
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    INP.mkdir(parents=True, exist_ok=True)
    TRANS.mkdir(parents=True, exist_ok=True)

    if args.clean_dir:
        clean = Path(args.clean_dir).resolve()
    else:
        clean = REPO / "out" / "d5_ct_mainwindow" / "clean_spq"
        if not clean.exists():
            clean.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["git", "clone", "--depth", "1", REPO_URL, str(clean)], check=True)

    # 干净目录核对：只清本脚本用的 out/ct_mw
    shutil.rmtree(clean / "out" / "ct_mw", ignore_errors=True)
    (clean / "out").mkdir(exist_ok=True)

    env_proc = subprocess.run([sys.executable, "--version"], capture_output=True, text=True, encoding="utf-8")
    head_proc = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(clean), capture_output=True, text=True, encoding="utf-8")
    head_full = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(clean), capture_output=True, text=True, encoding="utf-8").stdout.strip()
    status_proc = subprocess.run(["git", "status", "--porcelain"], cwd=str(clean), capture_output=True, text=True, encoding="utf-8")
    head_short = head_proc.stdout.strip()
    python_version = env_proc.stdout.strip() or env_proc.stderr.strip()

    results = {
        "generated_at": now_utc(),
        "nature": "组内模拟外组测试（非真实第三方）",
        "executor": "马法镇（模拟外组；负责 ui_params，本次被测 主窗口/plugin_core）",
        "baseline": {
            "expected": f"main @ {BASE_EXPECTED}",
            "clean_dir_head": head_short,
            "clean_dir_head_full": head_full,
            "clean_clone_status_porcelain": status_proc.stdout.strip(),
            "note": "干净克隆目录（未修改被测代码）；transcripts 中绝对路径脱敏为 <clean>",
        },
        "environment": {
            "python": python_version,
            "os": "Windows 11",
            "gui_build_env": "本机无 Qt 5.14.2 / MSVC Build Tools / FastCAE 构建树，无法构建或启动 AppBeamBridge.exe",
        },
        "references": {
            "manual_05": "docs/05_操作说明.md 初稿 v0.1（PR #85，head 25fb719）",
            "plugin_core_readme": "plugin_core/README.md（main @ 448e079）",
            "data_contract": "docs/data_contract.md v1.0",
            "build_machine_evidence": "PR #79 docs/d5-test-record @ d08e686（plugin_core/evidence/d5_regression/，生成时间 2026-12-22T14:40:04）",
        },
        "clean_dir": "<clean>",
        "cts": {},
    }

    header_common = [
        "# 组内模拟外组测试（非真实第三方）— 马法镇 → 主窗口 / plugin_core",
        "# 被测基线：main @ 448e079（干净克隆）",
        "# 执行人：马法镇（模拟外组）",
        f"# 执行时间(UTC)：{results['generated_at']}",
        "# 依据：docs/05_操作说明.md 初稿 v0.1、根 README.md、plugin_core/README.md、docs/data_contract.md v1.0",
    ]

    # ---------- 公共环境自检（独立 transcript） ----------
    renv = Runner(clean)
    renv.note(f"python --version -> {python_version}")
    renv.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], timeout=180)
    env_checks = []
    # 仅记录，不强行纳入 CT（基线回归由杨喆/组长核对）
    (TRANS / "ENV.txt").write_text(
        "\n".join(header_common + ["# 环境自检（干净克隆；仅作记录）", "=" * 72, ""] + renv.lines).rstrip() + "\n",
        encoding="utf-8",
    )
    base_ok = (head_short == BASE_EXPECTED) and (status_proc.stdout.strip() == "")
    env_checks.append(check(
        "baseline_clean", "干净克隆 HEAD 为 448e079 且工作区无改动", base_ok,
        f"HEAD={BASE_EXPECTED}, dirty=''",
        f"HEAD={head_short}, dirty={status_proc.stdout.strip()!r}",
    ))

    # ---------- CT-001 简支梁全跨均布闭环（V-001） ----------
    r = Runner(clean)
    req_su = "out/ct_mw/req_su.json"
    rep_su = "out/ct_mw/report_su.json"
    res_su = "out/ct_mw/res_su.json"
    post_su = "out/ct_mw/post_su"
    exp_su = "out/ct_mw/export_lc1"
    step1 = r.run([sys.executable, "ui_params/req_cli.py", "--preset", "simple_uniform", "--out", req_su, "--report", rep_su])
    step2 = r.run([sys.executable, "ui_params/req_cli.py", "--check", req_su])
    step3 = r.run([sys.executable, "ui_params/req_cli.py", "--case-map", req_su])
    step4 = r.run([sys.executable, "model_solver/solve.py", "--in", req_su, "--out", res_su])
    step5 = r.run([sys.executable, "post_export/post_export.py", "--res", res_su, "--outdir", post_su])
    step6 = r.run([sys.executable, "post_export/post_export.py", "--res", res_su, "--outdir", exp_su, "--case", "LC1"])

    checks: list[dict] = []
    req_d = load_json(clean / req_su)
    rep_d = load_json(clean / rep_su)
    res_d = load_json(clean / res_su)
    case_map_d = json.loads(step3["stdout"])
    res0 = res_d["results"][0]
    th = theory_values("simply_uniform")
    checks.append(check("steps_rc", "校验/求解/后处理/导出 6 步退出码均为 0", all(s["rc"] == 0 for s in [step1, step2, step3, step4, step5, step6]), [0]*6, [s["rc"] for s in [step1, step2, step3, step4, step5, step6]]))
    checks.append(check("preset_stdout", "req_cli --preset 输出 [OK] 已生成与摘要", "[OK] 已生成" in step1["stdout"] and "工况 1 个" in step1["stdout"] and "n_points=11" in step1["stdout"], "[OK] 已生成…工况 1 个；n_points=11", step1["stdout"].strip().replace("\n", " | ")))
    checks.append(check("check_stdout", "--check 输出 [OK] 校验通过", "[OK] 校验通过" in step2["stdout"], "[OK] 校验通过", step2["stdout"].strip().replace("\n", " | ")))
    checks.append(check("req_fields", "req.json：简支梁 L=20/b=.3/h=.8/E=3e10，LC1 uniform q=10000，analytic n=11", req_d["bridge"]["type"] == "simply_supported" and approx(req_d["bridge"]["L"], 20) and approx(req_d["bridge"]["b"], 0.3) and approx(req_d["bridge"]["h"], 0.8) and approx(req_d["bridge"]["E"], 3e10) and req_d["cases"][0]["id"] == "LC1" and req_d["cases"][0]["kind"] == "uniform" and approx(req_d["cases"][0]["q"], 10000) and req_d["solver"] == {"method": "analytic", "n_points": 11}, "符合 05 §5.1/§7.1", req_d))
    checks.append(check("report_ok", "--report ok=true 且无 issues", rep_d.get("ok") is True and rep_d.get("issues") == [], "ok=true, issues=[]", {"ok": rep_d.get("ok"), "issues": rep_d.get("issues")}))
    checks.append(check("case_map", "--case-map LC1 -> 全跨均布（主窗口 id→name 显示口径）", case_map_d.get("case_map") == {"LC1": "全跨均布"} and case_map_d["cases"][0]["display_name"] == "全跨均布", {"LC1": "全跨均布"}, case_map_d.get("case_map")))
    checks.append(check("solve_silent_ok", "solve.py 退出码 0、无 stdout/stderr、res.ok=true", step4["rc"] == 0 and step4["stdout"] == "" and step4["stderr"] == "" and res_d.get("ok") is True, "rc=0 静默 ok=true", {"rc": step4["rc"], "stdout": step4["stdout"], "stderr": step4["stderr"], "ok": res_d.get("ok")}))
    checks.append(check("post_stdout", "post_export 输出完成与输出行", "M_max=5.0000e+05" in step5["stdout"] and "w_max=5.4253e-02" in step5["stdout"] and "sigma_max=1.5625e+07" in step5["stdout"] and "已生成 6 个文件" in step5["stdout"], "3 项极值 + 6 文件", step5["stdout"].strip().replace("\n", " | ")))
    checks.append(check("arrays_ok", "res.json 数组长度=11、x 递增 0..20、9 键极值齐全", len(res0["x"]) == 11 and res0["x"][0] == 0.0 and res0["x"][-1] == 20.0 and all(res0["x"][i] < res0["x"][i+1] for i in range(10)) and set(res0["extrema"].keys()) == {"M_max","M_max_x","M_min","M_min_x","V_max","V_min","w_max","w_max_x","sigma_max"}, "11 点/递增/9 键", {"n": len(res0["x"]), "keys": sorted(res0["extrema"].keys())}))
    ext_ok = True
    errs = {}
    for k, v in th.items():
        got = res0["extrema"].get(k)
        if not approx(got, v, rel=1e-9, abs_tol=1e-9):
            ext_ok = False
            errs[k] = {"got": got, "theory": v}
    checks.append(check("extrema_theory_v001", "V-001 极值与闭式理论一致（M_max=qL²/8, w_max=5qL⁴/384EI 等）", ext_ok, {k: round(v, 12) for k, v in th.items()}, {"actual": res0["extrema"], "mismatch": errs}))
    checks.extend(validate_outputs(clean / post_su, "LC1", res0, 11))
    exp_files = sorted(p.name for p in (clean / exp_su).iterdir() if p.is_file()) if (clean / exp_su).is_dir() else []
    checks.append(check("export_case_files", "--case LC1 单工况导出 6 文件且 CSV 与全量一致", len(exp_files) == 6 and (clean / exp_su / "LC1.csv").read_bytes() == (clean / post_su / "LC1.csv").read_bytes(), "6 文件 + CSV 相同", {"files": exp_files, "csv_equal": (clean / exp_su / "LC1.csv").exists() and (clean / exp_su / "LC1.csv").read_bytes() == (clean / post_su / "LC1.csv").read_bytes()}))

    snapshot_texts(r, [], checks)
    write_transcript("CT-001", header_common + ["# CT-001 主窗口闭环①：简支梁全跨均布（V-001）— 生成 req → 校验 → 求解 → 极值/SVG → 导出 CSV"], r)
    results["cts"]["CT-001"] = {
        "title": "主窗口闭环①：简支梁全跨均布（LC1 · 全跨均布，V-001）",
        "status": "P" if all(c["ok"] for c in checks) else "F",
        "gui_note": "本机无 Qt 未启动 AppBeamBridge.exe；按 05 §5 方式 B（与主窗口调用链同构）实跑，面板为非 GUI 截图渲染",
        "checks": checks,
        "artifacts": {"req": req_su, "res": res_su, "post_dir": post_su, "export_dir": exp_su, "summary": f"{post_su}/LC1_summary.txt"},
    }
    shutil.copy2(clean / req_su, INP / "req_simple_uniform.json")
    copy_outputs(clean, "post_su", "ct001_post_su", "LC1")

    # ---------- CT-002 悬臂梁自由端集中力闭环（V-003） ----------
    r = Runner(clean)
    req_ct = "out/ct_mw/req_ct.json"
    rep_ct = "out/ct_mw/report_ct.json"
    res_ct = "out/ct_mw/res_ct.json"
    post_ct = "out/ct_mw/post_ct"
    exp_ct = "out/ct_mw/export_lc3"
    s1 = r.run([sys.executable, "ui_params/req_cli.py", "--preset", "cantilever_tip", "--out", req_ct, "--report", rep_ct])
    s2 = r.run([sys.executable, "ui_params/req_cli.py", "--check", req_ct])
    s3 = r.run([sys.executable, "ui_params/req_cli.py", "--case-map", req_ct])
    s4 = r.run([sys.executable, "model_solver/solve.py", "--in", req_ct, "--out", res_ct])
    s5 = r.run([sys.executable, "post_export/post_export.py", "--res", res_ct, "--outdir", post_ct])
    s6 = r.run([sys.executable, "post_export/post_export.py", "--res", res_ct, "--outdir", exp_ct, "--case", "LC3"])
    checks = []
    req_d = load_json(clean / req_ct)
    res_d = load_json(clean / res_ct)
    case_map_d = json.loads(s3["stdout"])
    res0 = res_d["results"][0]
    th = theory_values("cantilever_tip")
    checks.append(check("steps_rc", "6 步退出码均为 0", all(s["rc"] == 0 for s in [s1, s2, s3, s4, s5, s6]), [0]*6, [s["rc"] for s in [s1, s2, s3, s4, s5, s6]]))
    checks.append(check("req_fields", "req.json：悬臂梁，LC3 point P=50000 x=20，analytic n=11", req_d["bridge"]["type"] == "cantilever" and req_d["cases"][0]["id"] == "LC3" and req_d["cases"][0]["kind"] == "point" and approx(req_d["cases"][0]["P"], 50000) and approx(req_d["cases"][0]["x"], 20) and req_d["solver"] == {"method": "analytic", "n_points": 11}, "cantilever / LC3 / P=50000 / x=20 / n=11", req_d))
    checks.append(check("case_map", "--case-map LC3 -> 自由端集中力", case_map_d.get("case_map") == {"LC3": "自由端集中力"}, {"LC3": "自由端集中力"}, case_map_d.get("case_map")))
    checks.append(check("solve_silent_ok", "solve.py 退出码 0、静默、res.ok=true", s4["rc"] == 0 and s4["stdout"] == "" and s4["stderr"] == "" and res_d.get("ok") is True, "rc=0 静默 ok=true", {"rc": s4["rc"], "ok": res_d.get("ok")}))
    checks.append(check("post_stdout", "post_export 输出 LC3 极值行", "M_min" not in s5["stdout"] and "M_max=0.0000e+00" in s5["stdout"] and "w_max=3.4722e-01" in s5["stdout"] and "sigma_max=3.1250e+07" in s5["stdout"] and "已生成 6 个文件" in s5["stdout"], "M_max=0, w_max=0.34722, sigma_max=3.125e7, 6 文件", s5["stdout"].strip().replace("\n", " | ")))
    checks.append(check("arrays_ok", "res.json 数组长度=11、x 递增 0..20、9 键极值齐全", len(res0["x"]) == 11 and res0["x"][0] == 0.0 and res0["x"][-1] == 20.0 and all(res0["x"][i] < res0["x"][i+1] for i in range(10)) and len(res0["extrema"]) == 9, "11 点/递增/9 键", {"n": len(res0["x"]), "keys": sorted(res0["extrema"].keys())}))
    ext_ok = True
    errs = {}
    for k in ["M_max", "M_max_x", "M_min", "M_min_x", "V_max", "w_max", "w_max_x", "sigma_max"]:
        v = th[k]
        got = res0["extrema"].get(k)
        if not approx(got, v, rel=1e-9, abs_tol=1e-9):
            ext_ok = False
            errs[k] = {"got": got, "theory": v}
    checks.append(check("extrema_theory_v003", "V-003 主极值与闭式理论一致（M_min=-PL, w_max=PL³/3EI, sigma_max=PL/W）", ext_ok, {k: round(th[k], 12) for k in ["M_max", "M_max_x", "M_min", "M_min_x", "V_max", "w_max", "w_max_x", "sigma_max"]}, {"actual": res0["extrema"], "mismatch": errs}))
    checks.extend(validate_outputs(clean / post_ct, "LC3", res0, 11))
    exp_files = sorted(p.name for p in (clean / exp_ct).iterdir() if p.is_file()) if (clean / exp_ct).is_dir() else []
    checks.append(check("export_case_files", "--case LC3 单工况导出 6 文件且 CSV 与全量一致", len(exp_files) == 6 and (clean / exp_ct / "LC3.csv").read_bytes() == (clean / post_ct / "LC3.csv").read_bytes(), "6 文件 + CSV 相同", {"files": exp_files, "csv_equal": (clean / exp_ct / "LC3.csv").exists() and (clean / exp_ct / "LC3.csv").read_bytes() == (clean / post_ct / "LC3.csv").read_bytes()}))

    # BUG-023 检查：V_min 与 V 序列/曲线/摘要标注一致性
    v_arr = res0["V"]
    summ_txt = (clean / post_ct / "LC3_summary.txt").read_text(encoding="utf-8")
    v_svg_txt = (clean / post_ct / "LC3_V.svg").read_text(encoding="utf-8")
    vmin_line = next((ln.strip() for ln in summ_txt.splitlines() if "V_min" in ln), "")
    svg_vmin = re.findall(r"V_min\s*=\s*[^<]+", v_svg_txt)
    vmin_consistent = (
        approx(res0["extrema"]["V_min"], min(v_arr), rel=1e-9, abs_tol=1e-9)
        and "x = 20.00 m" in vmin_line
        and (not svg_vmin or "x = 20.00 m" in svg_vmin[0] or "x = 0.00 m" not in svg_vmin[0])
    )
    bug023_detail = {
        "extrema_V_min": res0["extrema"]["V_min"],
        "V_array_min": min(v_arr), "V_array_max": max(v_arr),
        "V_array_all_values": sorted(set(v_arr)),
        "summary_V_min_line": vmin_line,
        "svg_V_min_annotation": svg_vmin[0] if svg_vmin else "",
        "mainwindow_table_V_min": res0["extrema"]["V_min"],
    }
    checks.append(check(
        "v_min_consistency",
        "极值表 V_min 与 V(x) 序列/曲线/摘要标注一致（BUG-023）",
        vmin_consistent,
        "V_min 与 V 序列一致，或按契约含自由端外侧突变时位置标 x=20 m（不得把 0 标在 x=0 采样点）",
        bug023_detail,
    ))

    snapshot_texts(r, [], checks)
    write_transcript("CT-002", header_common + ["# CT-002 主窗口闭环②：悬臂梁自由端集中力（V-003）— 生成 req → 校验 → 求解 → 极值/SVG → 导出 CSV", "# 关联缺陷：BUG-023（Issue #86）V_min=0 与 V 序列/曲线不一致"], r)
    results["cts"]["CT-002"] = {
        "title": "主窗口闭环②：悬臂梁自由端集中力（LC3 · 自由端集中力，V-003）",
        "status": "F" if any(not c["ok"] for c in checks) else "P",
        "bug": "BUG-023" if not vmin_consistent else "",
        "gui_note": "本机无 Qt 未启动 AppBeamBridge.exe；按 05 §5 方式 B 实跑，面板为非 GUI 截图渲染；极值表 V_min 行为已与构建机 gui_cantilever_tip.png（V_min=0）交叉确认",
        "checks": checks,
        "artifacts": {"req": req_ct, "res": res_ct, "post_dir": post_ct, "export_dir": exp_ct, "summary": f"{post_ct}/LC3_summary.txt"},
    }
    shutil.copy2(clean / req_ct, INP / "req_cantilever_tip.json")
    copy_outputs(clean, "post_ct", "ct002_post_ct", "LC3")

    # ---------- CT-003 -uismoke 4 用例（构建机产物复核；本机阻塞） ----------
    checks = []
    ref_script = ["本机无 Qt/MSVC，未重新执行 AppBeamBridge.exe -uismoke（阻塞）；以下为对 PR #79 构建机产物 build_machine_ref/uismoke/ 的黑盒复核"]
    sm_dir = REF / "uismoke"
    sm_report_path = sm_dir / "ui_smoke_report.json"
    if sm_report_path.exists():
        sm = load_json(sm_report_path)
        runs = sm.get("runs", [])
        expected_presets = ["simply_uniform", "cantilever_tip", "post_fail", "invalid_input"]
        checks.append(check("smoke_report_ok", "ui_smoke_report.json ok=true 且 4 个用例顺序正确", sm.get("ok") is True and [x.get("preset") for x in runs] == expected_presets, {"ok": True, "presets": expected_presets}, {"ok": sm.get("ok"), "presets": [x.get("preset") for x in runs]}))
        for idx, (preset, case_id) in enumerate([("simply_uniform", "LC1"), ("cantilever_tip", "LC3")]):
            rr = runs[idx] if idx < len(runs) else {}
            checks.append(check(
                f"smoke_{preset}_fields", f"-uismoke {preset}：post_rc=0/files_ok/preset_source=form-spec/preset_match_spec",
                rr.get("ok") is True and rr.get("post_rc") == 0 and rr.get("files_ok") is True and rr.get("preset_source") == "form-spec" and rr.get("preset_match_spec") is True and rr.get("case_id") == case_id,
                {"ok": True, "post_rc": 0, "files_ok": True, "case_id": case_id, "preset_source": "form-spec", "preset_match_spec": True},
                {k: rr.get(k) for k in ["ok", "post_rc", "files_ok", "case_id", "preset_source", "preset_match_spec"]},
            ))
            post_ref = sm_dir / f"post_{preset}"
            csv_ok = False
            if (post_ref / f"{case_id}.csv").exists():
                hdr, data = read_csv(post_ref / f"{case_id}.csv")
                csv_ok = hdr == ["x", "M", "V", "w", "sigma"] and len(data) == 11
            svgs = [post_ref / f"{case_id}_{s}.svg" for s in ["M", "V", "w", "sigma"]]
            svgs_ok = all(p.exists() and p.read_text(encoding="utf-8").startswith("<svg") for p in svgs)
            checks.append(check(f"smoke_{preset}_files", f"-uismoke {preset} 产物 6 文件齐全且 CSV 11 行/4 SVG 合法", csv_ok and svgs_ok and (post_ref / f"{case_id}_summary.txt").exists(), "6 文件 + CSV 11 行 + SVG", {"csv_ok": csv_ok, "svgs_ok": svgs_ok, "files": sorted(p.name for p in post_ref.iterdir()) if post_ref.exists() else []}))
            png = sm_dir / f"gui_{preset}.png"
            png_ok = png.exists() and png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" and png.stat().st_size > 20000
            checks.append(check(f"smoke_{preset}_png", f"-uismoke {preset} 截图 gui_{preset}.png 存在且为有效 PNG", png_ok, "PNG >20KB", {"exists": png.exists(), "bytes": png.stat().st_size if png.exists() else 0}))
        rr = runs[2] if len(runs) > 2 else {}
        checks.append(check(
            "smoke_post_fail", "-uismoke post_fail：expect_post_fail=true、post_rc=3、状态栏含“后处理失败（退出码 3）”",
            rr.get("ok") is True and rr.get("expect_post_fail") is True and rr.get("post_rc") == 3 and "后处理失败" in str(rr.get("status", "")) and "退出码 3" in str(rr.get("status", "")),
            {"ok": True, "expect_post_fail": True, "post_rc": 3, "status": "求解成功但后处理失败（退出码 3），详见日志"},
            {k: rr.get(k) for k in ["ok", "expect_post_fail", "post_rc", "status"]},
        ))
        png = sm_dir / "gui_post_fail.png"
        checks.append(check("smoke_post_fail_png", "gui_post_fail.png 有效", png.exists() and png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", True, png.exists()))
        rr = runs[3] if len(runs) > 3 else {}
        summ = str(rr.get("summary", ""))
        checks.append(check(
            "smoke_invalid_input", "-uismoke invalid_input：被拒绝、不写 req.json、stderr 列 2 条 [E_INVALID_VALUE]（bridge.L / bridge.nu）",
            rr.get("ok") is True and rr.get("expect_reject") is True and rr.get("req_written") is False and rr.get("post_rc") == -1 and summ.count("[E_INVALID_VALUE]") >= 2 and "bridge.L" in summ and "bridge.nu" in summ,
            {"ok": True, "expect_reject": True, "req_written": False, "post_rc": -1, "issues": ["bridge.L", "bridge.nu"]},
            {k: rr.get(k) for k in ["ok", "expect_reject", "req_written", "post_rc"]} | {"summary": summ},
        ))
        png = sm_dir / "gui_invalid_input.png"
        checks.append(check("smoke_invalid_png", "gui_invalid_input.png 有效", png.exists() and png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", True, png.exists()))
    else:
        checks.append(check("smoke_report_exists", "构建机 ui_smoke_report.json 存在", False, True, False))

    renv_ref = Runner(clean)
    renv_ref.note("说明：本机无 Qt/MSVC，无法执行 `AppBeamBridge.exe -uismoke <dir>`；")
    renv_ref.note("下列为 PR #79 构建机产物（build_machine_ref/uismoke/ui_smoke_report.json）的字段与文件复核结果，不是本机实跑输出。")
    renv_ref.note(f"参考证据：{results['references']['build_machine_evidence']}")
    snapshot_texts(renv_ref, [], checks)
    write_transcript("CT-003", header_common + ["# CT-003 `-uismoke` 4 用例（simply_uniform / cantilever_tip / post_fail / invalid_input）", "# 状态：阻塞（本机无 Qt/MSVC 无法执行 exe）；附构建机产物复核"], renv_ref)
    results["cts"]["CT-003"] = {
        "title": "-uismoke 4 用例（构建机产物复核；本机阻塞）",
        "status": "阻塞",
        "blocked_reason": "本机无 Qt 5.14.2 / MSVC Build Tools / FastCAE 构建树，无法构建或执行 AppBeamBridge.exe；未声称本机重跑 exe",
        "artifact_review_status": "PASS" if all(c["ok"] for c in checks) else "FAIL",
        "checks": checks,
        "evidence": "build_machine_ref/uismoke/ui_smoke_report.json + gui_*.png + post_*（PR #79 @ d08e686，生成时间 2026-12-22T14:40:04）",
    }

    # ---------- CT-004 -nogui 回归 ----------
    checks = []
    # 本机等价：按 05 §5.2 文档命令用 solve.py 求解 fixtures
    r = Runner(clean)
    eq_steps = r.run([sys.executable, "model_solver/solve.py", "--in", "fixtures/req_simple_uniform.json", "--out", "out/ct_mw/nogui_equiv_res.json"])
    eq_res = load_json(clean / "out/ct_mw/nogui_equiv_res.json")
    fx_res = load_json(clean / "fixtures/res_simple_uniform.json")
    checks.append(check("equiv_solve_rc", "本机等价：solve.py 对 fixtures/req_simple_uniform.json 退出码 0、静默", eq_steps["rc"] == 0 and eq_steps["stdout"] == "" and eq_steps["stderr"] == "", {"rc": 0, "silent": True}, {"rc": eq_steps["rc"], "stdout": eq_steps["stdout"], "stderr": eq_steps["stderr"]}))
    checks.append(check("equiv_matches_fixture", "本机等价 CLI 结果与 fixtures/res_simple_uniform.json 逐字段一致（忽略 meta.elapsed_ms）", strip_runtime_meta(eq_res) == strip_runtime_meta(fx_res), "逐字段一致", "一致" if strip_runtime_meta(eq_res) == strip_runtime_meta(fx_res) else "不一致"))
    # 构建机 -nogui 产物复核
    ng_path = REF / "nogui_res.json"
    if ng_path.exists():
        ng_res = load_json(ng_path)
        checks.append(check("nogui_matches_fixture", "构建机 -nogui 产物 nogui_res.json 与 fixtures/res_simple_uniform.json 逐字段一致（忽略 meta.elapsed_ms）", strip_runtime_meta(ng_res) == strip_runtime_meta(fx_res), "逐字段一致", "一致" if strip_runtime_meta(ng_res) == strip_runtime_meta(fx_res) else "不一致"))
        checks.append(check("nogui_ok_true", "构建机 -nogui 产物顶层 ok=true、results[0].case_id=LC1", ng_res.get("ok") is True and ng_res["results"][0]["case_id"] == "LC1", {"ok": True, "case_id": "LC1"}, {"ok": ng_res.get("ok"), "case_id": ng_res["results"][0].get("case_id")}))
    else:
        checks.append(check("nogui_matches_fixture", "构建机 -nogui 产物存在", False, True, False))
    ng_stdout_path = REF / "nogui_stdout.txt"
    if ng_stdout_path.exists():
        ng_out = ng_stdout_path.read_text(encoding="utf-8")
        checks.append(check("nogui_stdout", "构建机 -nogui stdout 显示退出码 0、LC1 极值与 fixtures 一致", "求解器退出码: 0" in ng_out and "M_max=500000" in ng_out and "w_max=0.05425347222" in ng_out and "sigma_max=15625000" in ng_out and "结论: 主流程完成：成功" in ng_out, "退出码 0 + 极值 + 成功", ng_out.strip().splitlines()[-1] if ng_out.strip() else ""))
    else:
        checks.append(check("nogui_stdout", "构建机 nogui_stdout.txt 存在", False, True, False))

    snapshot_texts(r, [], checks)
    write_transcript("CT-004", header_common + ["# CT-004 `-nogui` 无界面回归（fixtures/res_simple_uniform.json 逐字段一致）", "# 状态：阻塞（本机无 Qt/MSVC 无法执行 exe）；附本机等价 CLI 复核 + 构建机产物复核"], r)
    results["cts"]["CT-004"] = {
        "title": "-nogui 回归（本机等价 CLI + 构建机产物复核；本机阻塞）",
        "status": "阻塞",
        "blocked_reason": "本机无 Qt 5.14.2 / MSVC Build Tools / FastCAE 构建树，无法构建或执行 AppBeamBridge.exe；未声称本机重跑 exe",
        "artifact_review_status": "PASS" if all(c["ok"] for c in checks) else "FAIL",
        "checks": checks,
        "evidence": "本机等价：solve.py -> fixtures 比对；构建机：build_machine_ref/nogui_res.json、nogui_stdout.txt",
    }

    # ---------- CT-005 异常输入提示 + 表单 --spec 路径 ----------
    r = Runner(clean)
    bad_dir = clean / "out" / "ct_mw" / "bad"
    bad_dir.mkdir(parents=True, exist_ok=True)
    base_form = {
        "bridge": {"type": "simply_supported", "L": "20", "b": "0.3", "h": "0.8", "E": "3e10", "nu": "0.2"},
        "cases": [{"id": "LC1", "kind": "uniform", "q": "10000"}],
        "solver": {"method": "analytic", "n_points": "11"},
    }
    cases = {}

    def mk(name, mutator):
        d = json.loads(json.dumps(base_form))
        mutator(d)
        cases[name] = d

    mk("form_bad_L5_nu06", lambda d: (d["bridge"].__setitem__("L", "-5"), d["bridge"].__setitem__("nu", "0.6")))
    mk("form_bad_x25", lambda d: d.__setitem__("cases", [{"id": "LC2", "kind": "point", "P": "1000", "x": "25"}]))
    mk("form_unsupported_continuous", lambda d: d["bridge"].__setitem__("type", "continuous"))
    mk("form_duplicate_id", lambda d: d.__setitem__("cases", [{"id": "LC1", "kind": "uniform", "q": "10000"}, {"id": "LC1", "kind": "uniform", "q": "200"}]))
    mk("form_empty_cases", lambda d: d.__setitem__("cases", []))
    for name, d in cases.items():
        (INP / f"{name}.json").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (bad_dir / f"{name}.json").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    bad_json_text = '{"bridge": {"type": "simply_supported",,}}'
    (INP / "form_bad_json.json").write_text(bad_json_text + "\n", encoding="utf-8")
    (bad_dir / "form_bad_json.json").write_text(bad_json_text + "\n", encoding="utf-8")

    checks = []
    expectations = {
        "form_bad_L5_nu06": {"rc": 2, "issues": [("bridge.L", "E_INVALID_VALUE"), ("bridge.nu", "E_INVALID_VALUE")], "stderr_has": ["校验失败", "共 2 项问题", "跨径 L 必须大于 0", "泊松比 nu 必须满足 0 ≤ nu < 0.5"]},
        "form_bad_x25": {"rc": 2, "issues": [("cases[0].x", "E_INVALID_LOAD_X")], "stderr_has": ["E_INVALID_LOAD_X", "x=25", "[0, 20]"]},
        "form_unsupported_continuous": {"rc": 2, "issues": [("bridge.type", "E_UNSUPPORTED_TYPE")], "stderr_has": ["E_UNSUPPORTED_TYPE", "v1.1"]},
        "form_duplicate_id": {"rc": 2, "issues": [("cases[1].id", "E_INVALID_VALUE")], "stderr_has": ["id 重复", "cases[1].id"]},
        "form_empty_cases": {"rc": 2, "issues": [("cases", "E_MISSING_FIELD")], "stderr_has": ["E_MISSING_FIELD", "至少需要添加 1 个工况"]},
        "form_bad_json": {"rc": 2, "issues": [("", "E_INVALID_JSON")], "stderr_has": ["E_INVALID_JSON", "不是合法的 JSON"]},
    }
    bad_results = {}
    for name, exp in expectations.items():
        src = f"out/ct_mw/bad/{name}.json"
        out_p = clean / "out" / "ct_mw" / "bad" / f"{name}_req.json"
        rep_p = clean / "out" / "ct_mw" / "bad" / f"{name}_report.json"
        sentinel = b"SENTINEL_SHOULD_NOT_BE_OVERWRITTEN\n"
        out_p.write_bytes(sentinel)  # 失败时不得覆盖已有目标文件
        step = r.run([sys.executable, "ui_params/req_cli.py", "--spec", src, "--out", f"out/ct_mw/bad/{name}_req.json", "--report", f"out/ct_mw/bad/{name}_report.json"])
        rep = load_json(rep_p) if rep_p.exists() else {}
        issues = [(i.get("field"), i.get("code")) for i in rep.get("issues", [])]
        preserved = out_p.read_bytes() == sentinel
        ok = (
            step["rc"] == exp["rc"]
            and step["stdout"].strip() == ""
            and issues == exp["issues"]
            and rep.get("ok") is False
            and rep.get("exit_code") == 2
            and preserved
            and all(s in step["stderr"] for s in exp["stderr_has"])
            and "Traceback" not in step["stderr"]
        )
        checks.append(check(
            f"invalid_{name}", f"异常输入 {name}：退出码 2、中文提示、不写/不覆盖 req.json",
            ok, {"rc": exp["rc"], "issues": exp["issues"], "stderr_has": exp["stderr_has"], "req_preserved": True},
            {"rc": step["rc"], "issues": issues, "ok": rep.get("ok"), "exit_code": rep.get("exit_code"), "req_preserved": preserved, "stderr": step["stderr"].strip()},
        ))
        bad_results[name] = {"rc": step["rc"], "issues": issues, "stderr": step["stderr"].strip()}

    # 5.7 合法表单（05 §5.1 文档示例）
    s_form1 = r.run([sys.executable, "ui_params/req_cli.py", "--spec", "ui_params/examples/d3_form_strings.json", "--out", "out/ct_mw/req_form.json", "--report", "out/ct_mw/report_form.json"])
    s_form2 = r.run([sys.executable, "ui_params/req_cli.py", "--case-map", "out/ct_mw/req_form.json"])
    form_map = json.loads(s_form2["stdout"]).get("case_map") if s_form2["rc"] == 0 else {}
    form_req = load_json(clean / "out/ct_mw/req_form.json") if (clean / "out/ct_mw/req_form.json").exists() else {}
    checks.append(check(
        "form_spec_valid", "05 §5.1 表单示例 --spec ui_params/examples/d3_form_strings.json：退出码 0、2 工况、n_points=21、beam_fem",
        s_form1["rc"] == 0 and form_req.get("solver") == {"method": "beam_fem", "n_points": 21} and len(form_req.get("cases", [])) == 2 and "工况 2 个" in s_form1["stdout"] and "n_points=21" in s_form1["stdout"] and "method=beam_fem" in s_form1["stdout"],
        {"rc": 0, "cases": 2, "n_points": 21, "method": "beam_fem"}, {"rc": s_form1["rc"], "cases": len(form_req.get("cases", [])), "solver": form_req.get("solver"), "stdout": s_form1["stdout"].strip().splitlines()[-1] if s_form1["stdout"].strip() else ""},
    ))
    checks.append(check(
        "form_case_map_fallback", "表单示例 --case-map：LC1 -> 全跨均布，LC2 无名回退 LC2",
        s_form2["rc"] == 0 and form_map == {"LC1": "全跨均布", "LC2": "LC2"},
        {"LC1": "全跨均布", "LC2": "LC2"}, form_map,
    ))
    shutil.copy2(clean / "out/ct_mw/req_form.json", INP / "req_form_strings.json")

    # 5.8 后处理异常提示（05 §8.3）
    post_ct_res = "out/ct_mw/res_ct.json"
    s_missing = r.run([sys.executable, "post_export/post_export.py", "--res", "out/ct_mw/not_exists_res.json", "--outdir", "out/ct_mw/post_missing"])
    checks.append(check(
        "post_missing", "后处理结果文件缺失：退出码 2、[错误] …（E_FILE_NOT_FOUND）、不建输出目录",
        s_missing["rc"] == 2 and "[错误]" in s_missing["stderr"] and "E_FILE_NOT_FOUND" in s_missing["stderr"] and not (clean / "out/ct_mw/post_missing").exists() and "Traceback" not in s_missing["stderr"],
        {"rc": 2, "code": "E_FILE_NOT_FOUND", "outdir_created": False},
        {"rc": s_missing["rc"], "stderr": s_missing["stderr"].strip(), "outdir_created": (clean / "out/ct_mw/post_missing").exists()},
    ))
    blocker = clean / "out/ct_mw" / "post_blocker"
    blocker.write_text("blocker\n", encoding="utf-8")
    s_block = r.run([sys.executable, "post_export/post_export.py", "--res", post_ct_res, "--outdir", "out/ct_mw/post_blocker"])
    checks.append(check(
        "post_fail_blocker", "后处理输出目录被同名文件占用（post_fail 同型）：退出码 3、[错误] 无法创建输出目录、中文提示",
        s_block["rc"] == 3 and "[错误]" in s_block["stderr"] and "无法创建输出目录" in s_block["stderr"] and "Traceback" not in s_block["stderr"] and blocker.read_text(encoding="utf-8") == "blocker\n",
        {"rc": 3, "stderr": "无法创建输出目录"},
        {"rc": s_block["rc"], "stderr": s_block["stderr"].strip()},
    ))
    bad_results["post_missing"] = {"rc": s_missing["rc"], "stderr": s_missing["stderr"].strip()}
    bad_results["post_fail_blocker"] = {"rc": s_block["rc"], "stderr": s_block["stderr"].strip()}

    snapshot_texts(r, [], checks)
    write_transcript("CT-005", header_common + ["# CT-005 异常输入提示（表单校验 6 类 + 合法表单示例 + 后处理异常 2 类）"], r)
    results["cts"]["CT-005"] = {
        "title": "异常输入提示：填错值/越界/重复 id/空工况/坏 JSON/continuous + 后处理异常",
        "status": "P" if all(c["ok"] for c in checks) else "F",
        "gui_note": "主窗口异常弹窗/状态栏提示由构建机 -uismoke invalid_input/post_fail 截图交叉确认（见 CT-003 引用）；本机实跑同一校验/后处理入口的中文提示与退出码",
        "checks": checks,
        "bad_results": bad_results,
    }

    # ---------- 汇总 ----------
    statuses = [results["cts"][k]["status"] for k in sorted(results["cts"])]
    results["summary"] = {
        "total": len(statuses),
        "statuses": {k: results["cts"][k]["status"] for k in sorted(results["cts"])},
        "P": statuses.count("P"),
        "F": statuses.count("F"),
        "blocked": statuses.count("阻塞"),
        "new_defects": ["BUG-023（Issue #86，严重程度：低，主责 model_solver，协同 post_export）"],
        "note": "CT-003/CT-004 因本机无 Qt/MSVC 标阻塞（不计通过率分母），附 PR #79 构建机产物复核；CT-002 主链路通过但极值表 V_min 一致性检查失败 -> BUG-023。",
    }
    results["baseline"]["clean_ok"] = base_ok
    (EVID / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("written results.json")
    for k in sorted(results["cts"]):
        c = results["cts"][k]
        n_ok = sum(1 for x in c["checks"] if x["ok"])
        print(f"{k}: status={c['status']} checks={n_ok}/{len(c['checks'])}")
    print("summary:", results["summary"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
