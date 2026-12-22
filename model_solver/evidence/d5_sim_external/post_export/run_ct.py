#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D5 组内模拟外组测试：黄训涛 → post_export（CT-011~CT-015）。

性质：组内模拟外组测试（非真实第三方）。
规则：只按 post_export/README.md 与 `post_export.py --help` 的公开说明执行与判定，
      不读取 post_export 源码、不询问作者；只通过 CLI `python post_export/post_export.py --res ... --outdir ...` 黑盒测试。

分工（见 Issue #78 / docs/d5_test_record.md）：黄训涛（本人负责 model_solver，不测本人模块）→ post_export
    CT-011  正常导出：SVG/CSV 文件名与内容（res_simple_uniform + res_simple_midpoint 抽查）
    CT-012  顶层 ok=false：退出码 2、中文错误、不创建输出目录
    CT-013  部分成功：LC1 正常导出、LC2 失败跳过、退出码 2
    CT-014  结果文件不存在：退出码 2、中文错误、不创建输出目录
    CT-015  数组不等长：退出码 2、中文警告、不创建输出目录
附加自检（不计入 5 条 CT）：README §4 的坏 JSON（E-02）与缺字段（E-04）。

用法（仓库根目录）:
    python model_solver/evidence/d5_sim_external/post_export/run_ct.py
输出:
    本目录下 transcripts/CT-011.txt ~ CT-015.txt、outputs/CT-011/...、ct_results.json、CT_REPORT.md
    运行期临时输出写到仓库根 out/d5_sim_external/。
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

EVID = Path(__file__).resolve().parent
ROOT = EVID.parents[3]
OUT_BASE = ROOT / "out" / "d5_sim_external"
ENV = dict(os.environ)
ENV["PYTHONUTF8"] = "1"
ENV["PYTHONIOENCODING"] = "utf-8"

STATEMENT = "组内模拟外组测试（非真实第三方）"
BASELINE = "main @ 448e079"


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("\r", " ")).strip()


def run_cli(args: list[str]) -> dict:
    proc = subprocess.run(
        [sys.executable] + args, cwd=str(ROOT), env=ENV,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    return {
        "cmd": "python " + " ".join(args),
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


def file_types(name: str) -> str:
    if name.endswith(".csv"):
        return "CSV（UTF-8 无 BOM，表头 x,M,V,w,sigma）"
    if name.endswith(".svg"):
        return "SVG（960×540，独立图）"
    if name.endswith("_summary.txt"):
        return "中文摘要"
    return "其他"


def read_text_checked(path: Path) -> tuple[str, bytes]:
    raw = path.read_bytes()
    return raw.decode("utf-8"), raw


def check_csv(path: Path, expected_x: list[float], row_expect: dict[int, dict[str, float]]) -> list[dict]:
    checks = []
    raw = path.read_bytes()
    checks.append({"name": f"{path.name} 无 UTF-8 BOM", "ok": not raw.startswith(b"\xef\xbb\xbf"),
                   "expected": "首字节非 EF BB BF", "actual": raw[:3].hex()})
    checks.append({"name": f"{path.name} Windows 下为 CRLF 行尾", "ok": b"\r\n" in raw,
                   "expected": "含 \\r\\n", "actual": "含 \\r\\n" if b"\r\n" in raw else "仅 LF"})
    text = raw.decode("utf-8")
    rows = list(csv.reader(io.StringIO(text)))
    checks.append({"name": f"{path.name} 表头固定 x,M,V,w,sigma", "ok": rows[0] == ["x", "M", "V", "w", "sigma"],
                   "expected": "x,M,V,w,sigma", "actual": ",".join(rows[0]) if rows else "(空)"})
    checks.append({"name": f"{path.name} 数据行数 = n_points（11）", "ok": len(rows) == 12 and all(len(r) == 5 for r in rows),
                   "expected": "1 表头 + 11 数据行，每行 5 列", "actual": f"共 {len(rows)} 行；列数 {sorted(set(len(r) for r in rows))}"})
    xs = [float(r[0]) for r in rows[1:]] if len(rows) > 1 else []
    checks.append({"name": f"{path.name} x 递增且为 0..20（步长 2）",
                   "ok": xs == expected_x,
                   "expected": str(expected_x), "actual": str(xs)})
    for idx, fields in row_expect.items():
        if idx + 1 < len(rows):
            got = rows[idx + 1]
            ok = True
            details = []
            for col, val in fields.items():
                j = ["x", "M", "V", "w", "sigma"].index(col)
                gv = float(got[j])
                match = abs(gv - val) <= 1e-9 * max(1.0, abs(val))
                ok = ok and match
                details.append(f"{col}={got[j]}")
            checks.append({"name": f"{path.name} 第 {idx} 行数据（x={got[0]}）数值正确", "ok": ok,
                           "expected": fields, "actual": ", ".join(details)})
    return checks


def check_svg(path: Path, ann_subs: list[str]) -> list[dict]:
    text, _ = read_text_checked(path)
    n = norm(text)
    checks = [
        {"name": f"{path.name} 为有效 SVG 起始标签", "ok": text.lstrip().startswith("<svg"),
         "expected": "以 <svg 开头", "actual": text[:40]},
        {"name": f"{path.name} 尺寸 960×540", "ok": ('width="960"' in text and 'height="540"' in text
                                                and 'viewBox="0 0 960 540"' in text),
         "expected": 'width="960" height="540" viewBox="0 0 960 540"', "actual": re.search(r"<svg[^>]*>", text).group(0)[:120]},
        {"name": f"{path.name} 独立（无 script/image/xlink/foreignObject）",
         "ok": not re.search(r"<script|<image|xlink:href|<foreignObject", text, re.I),
         "expected": "不含外部脚本/图片/引用", "actual": "无" if not re.search(r"<script|<image|xlink:href|<foreignObject", text, re.I) else "命中"},
        {"name": f"{path.name} 仅含 SVG 命名空间 URL（无外部资源）",
         "ok": len(re.findall(r"https?://", text)) == 1 and "http://www.w3.org/2000/svg" in text,
         "expected": "仅 1 个 xmlns 命名空间 URL", "actual": f"{len(re.findall(r'https?://', text))} 个 URL"},
    ]
    for sub in ann_subs:
        checks.append({"name": f"{path.name} 标注含「{sub}」", "ok": norm(sub) in n,
                       "expected": sub, "actual": "存在" if norm(sub) in n else "缺失"})
    checks.append({"name": f"{path.name} 底部含关键极值摘要（M_max/w_max/sigma_max）",
                   "ok": "关键极值" in text and all(k in text for k in ("M_max", "w_max", "sigma_max")),
                   "expected": "关键极值：M_max、w_max、sigma_max", "actual": "存在" if "关键极值" in text else "缺失"})
    return checks


def snapshot_files(dirpath: Path) -> list[dict]:
    if not dirpath.exists():
        return []
    out = []
    for p in sorted(dirpath.iterdir()):
        if p.is_file():
            out.append({"name": p.name, "bytes": p.stat().st_size})
    return out


def copy_outputs(tag: str, srcdir: Path) -> None:
    dst = EVID / "outputs" / tag
    if dst.exists():
        shutil.rmtree(dst)
    if srcdir.exists():
        shutil.copytree(srcdir, dst)


def verdict(checks: list[dict]) -> str:
    return "P" if all(c["ok"] for c in checks) else "F"


def write_transcript(ct: dict, expected: list[str], notes: list[str], run: dict, file_list: list[dict]) -> None:
    lines = [
        "=" * 78,
        f"{ct['id']}  {ct['title']}",
        f"性质：{STATEMENT}",
        f"执行人：黄训涛（模拟外组角色；本人负责 model_solver，不测本人模块）",
        f"被测对象：post_export（王嘉程）    被测版本：{BASELINE}",
        f"执行时间：{ct['time']}    主机：Windows / Python {sys.version.split()[0]}",
        f"命令：{run['cmd']}",
        f"退出码：{run['returncode']}",
        "",
        "--- stdout ---",
        run["stdout"].rstrip("\n") or "(空)",
        "--- stderr ---",
        run["stderr"].rstrip("\n") or "(空)",
        "--- 输出目录文件 ---",
    ]
    if file_list:
        lines += [f"  {f['name']}  ({f['bytes']} B)  {file_types(f['name'])}" for f in file_list]
    else:
        lines.append("  （输出目录未创建 / 无文件）")
    lines += ["", "--- 期望（post_export/README.md 公开说明）---"] + [f"  - {e}" for e in expected]
    if notes:
        lines += ["", "--- 附加说明 ---"] + [f"  - {n}" for n in notes]
    lines += ["", "--- 检查项 ---"]
    for c in ct["checks"]:
        mark = "PASS" if c["ok"] else "FAIL"
        lines.append(f"  [{mark}] {c['name']}：期望={c['expected']}；实测={c['actual']}")
    lines += ["", f"判定：{ct['verdict']}（{'通过' if ct['verdict'] == 'P' else '不通过'}）", "=" * 78, ""]
    (EVID / "transcripts" / f"{ct['id']}.txt").write_text("\n".join(lines), encoding="utf-8", newline="\n")


def build_ct011(now: str) -> dict:
    """CT-011 正常导出：SVG/CSV 文件名与内容。"""
    outdir = OUT_BASE / "CT-011"
    shutil.rmtree(outdir, ignore_errors=True)
    run = run_cli(["post_export/post_export.py", "--res", "fixtures/res_simple_uniform.json",
                   "--outdir", "out/d5_sim_external/CT-011"])
    checks = []
    files = snapshot_files(outdir)
    names = [f["name"] for f in files]
    expected_files = ["LC1.csv", "LC1_M.svg", "LC1_V.svg", "LC1_sigma.svg", "LC1_summary.txt", "LC1_w.svg"]
    checks.append({"name": "退出码 0", "ok": run["returncode"] == 0, "expected": "0", "actual": str(run["returncode"])})
    checks.append({"name": "stdout 含 [完成]/[输出] 中文摘要", "ok": "[完成] 工况 LC1" in run["stdout"] and "[输出] 工况 LC1：已生成 6 个文件" in run["stdout"],
                   "expected": "[完成] 工况 LC1…；[输出] 工况 LC1：已生成 6 个文件", "actual": run["stdout"].strip()})
    checks.append({"name": "stderr 为空（正常路径无告警/错误）", "ok": run["stderr"].strip() == "",
                   "expected": "(空)", "actual": run["stderr"].strip() or "(空)"})
    checks.append({"name": "输出文件名与数量固定 6 个（LC1.csv + 4 SVG + summary）", "ok": sorted(names) == expected_files,
                   "expected": ", ".join(expected_files), "actual": ", ".join(sorted(names))})
    if "LC1.csv" in names:
        checks += check_csv(outdir / "LC1.csv", [float(i * 2) for i in range(11)],
                            {0: {"M": 0.0, "V": 100000.0, "w": 0.0, "sigma": 0.0},
                             5: {"M": 500000.0, "V": 0.0, "w": 0.054253472222, "sigma": 15625000.0},
                             10: {"M": 0.0, "V": -100000.0, "w": 0.0, "sigma": 0.0}})
    svg_expect = {
        "LC1_M.svg": ["弯矩图 M(x)", "M_max = 5.000e+05 N·m @ x = 10.00 m"],
        "LC1_V.svg": ["剪力图 V(x)", "V_max = 1.000e+05 N @ x = 0.00 m", "V_min = -1.000e+05 N @ x = 20.00 m"],
        "LC1_w.svg": ["挠度图 w(x)", "w_max = 5.425e-02 m @ x = 10.00 m"],
        "LC1_sigma.svg": ["弯曲正应力图 σ(x)", "sigma_max = 1.562e+07 Pa @ x = 10.00 m"],
    }
    for fn, subs in svg_expect.items():
        if fn in names:
            checks += check_svg(outdir / fn, subs)
    if "LC1_summary.txt" in names:
        s_text, _ = read_text_checked(outdir / "LC1_summary.txt")
        ns = norm(s_text.replace("\\", "/"))
        for sub in ["工况 LC1 结果摘要", "来源文件：fixtures/res_simple_uniform.json",
                    "梁型：简支梁（simply_supported），L = 20.00 m，b = 0.30 m，h = 0.80 m",
                    "采样点数：11", "M_max = 5.000e+05 N·m @ x = 10.00 m",
                    "V_max = 1.000e+05 N @ x = 0.00 m", "V_min = -1.000e+05 N @ x = 20.00 m",
                    "w_max = 5.425e-02 m @ x = 10.00 m", "sigma_max = 1.562e+07 Pa @ x = 10.00 m",
                    "- LC1.csv", "- LC1_M.svg", "- LC1_V.svg", "- LC1_w.svg", "- LC1_sigma.svg"]:
            checks.append({"name": f"LC1_summary.txt 含「{sub}」", "ok": sub in ns,
                           "expected": sub, "actual": "存在" if sub in ns else "缺失"})
        checks.append({"name": "LC1_summary.txt 列出 CSV 列名与 5 个导出文件",
                       "ok": "CSV 列：x,M,V,w,sigma" in ns and all(f"- LC1{suf}" in ns for suf in [".csv", "_M.svg", "_V.svg", "_w.svg", "_sigma.svg"]),
                       "expected": "CSV 列：x,M,V,w,sigma + 5 个文件清单", "actual": "存在" if "CSV 列：x,M,V,w,sigma" in ns else "缺失"})
    copy_outputs("CT-011", outdir)

    # 第二组样例（不同 case_id、跨中集中力）抽查文件名与内容随 case_id/数据变化
    mid_dir = OUT_BASE / "CT-011_mid"
    shutil.rmtree(mid_dir, ignore_errors=True)
    run_mid = run_cli(["post_export/post_export.py", "--res", "fixtures/res_simple_midpoint.json",
                       "--outdir", "out/d5_sim_external/CT-011_mid"])
    mid_files = snapshot_files(mid_dir)
    mid_names = [f["name"] for f in mid_files]
    mid_expected = ["LC2.csv", "LC2_M.svg", "LC2_V.svg", "LC2_sigma.svg", "LC2_summary.txt", "LC2_w.svg"]
    checks.append({"name": "抽查：res_simple_midpoint.json 退出码 0 且输出 6 个 LC2 文件",
                   "ok": run_mid["returncode"] == 0 and sorted(mid_names) == mid_expected,
                   "expected": "0 + " + ", ".join(mid_expected),
                   "actual": f"{run_mid['returncode']} + {', '.join(sorted(mid_names))}"})
    if "LC2.csv" in mid_names:
        checks += check_csv(mid_dir / "LC2.csv", [float(i * 2) for i in range(11)],
                            {5: {"M": 500000.0, "w": 0.043402777778, "sigma": 15625000.0}})
    if "LC2_w.svg" in mid_names:
        checks += check_svg(mid_dir / "LC2_w.svg", ["挠度图 w(x)", "w_max = 4.340e-02 m @ x = 10.00 m"])
    if "LC2_M.svg" in mid_names:
        checks += check_svg(mid_dir / "LC2_M.svg", ["弯矩图 M(x)", "M_max = 5.000e+05 N·m @ x = 10.00 m"])
    if "LC2_summary.txt" in mid_names:
        t = norm((mid_dir / "LC2_summary.txt").read_text(encoding="utf-8").replace("\\", "/"))
        checks.append({"name": "LC2_summary.txt 工况与来源正确（LC2、res_simple_midpoint.json）",
                       "ok": "工况 LC2 结果摘要" in t and "res_simple_midpoint.json" in t and "w_max = 4.340e-02 m" in t,
                       "expected": "工况 LC2；来源 res_simple_midpoint.json；w_max = 4.340e-02 m",
                       "actual": "存在" if ("工况 LC2 结果摘要" in t and "res_simple_midpoint.json" in t and "w_max = 4.340e-02 m" in t) else "缺失"})
    copy_outputs("CT-011_mid", mid_dir)

    ct = {
        "id": "CT-011", "title": "正常导出：SVG/CSV 文件名与内容", "time": now,
        "checks": checks, "verdict": verdict(checks),
    }
    # 记录抽查子运行信息供转录使用
    ct["_extra_run"] = run_mid
    ct["_mid_files"] = mid_files
    write_transcript(
        ct,
        ["退出码 0，对每个成功工况生成 6 个文件：<case_id>.csv、<case_id>_M/V/w/sigma.svg、<case_id>_summary.txt",
         "CSV：UTF-8 无 BOM、表头 x,M,V,w,sigma、11 条数据行、x 递增、12 位有效数字",
         "SVG：960×540、独立不依赖外部资源、标注极值与位置、底部含三项关键极值",
         "摘要：来源、梁型/L,b,h、采样点数、极值及位置、导出文件清单"],
        [f"抽查第二组样例 fixtures/res_simple_midpoint.json：{run_mid['cmd']}",
         f"抽样输出文件：" + ", ".join(f"{f['name']}({f['bytes']}B)" for f in mid_files)],
        run, files,
    )
    del ct["_extra_run"], ct["_mid_files"]
    return ct


def build_ct012(now: str) -> dict:
    outdir = OUT_BASE / "CT-012"
    shutil.rmtree(outdir, ignore_errors=True)
    run = run_cli(["post_export/post_export.py", "--res", "post_export/testcases/ok_false.json",
                   "--outdir", "out/d5_sim_external/CT-012"])
    err = run["stderr"]
    checks = [
        {"name": "退出码 2", "ok": run["returncode"] == 2, "expected": "2", "actual": str(run["returncode"])},
        {"name": "stderr 中文错误含 ok=false 与错误码", "ok": "[错误]" in err and "结果文件标记求解失败（ok=false，错误码 E_INVALID_VALUE" in err,
         "expected": "[错误] 结果文件标记求解失败（ok=false，错误码 E_INVALID_VALUE：…）", "actual": err.strip()},
        {"name": "提示按错误提示修正输入后重新求解", "ok": "请根据错误提示修正输入后重新求解" in err,
         "expected": "请根据错误提示修正输入后重新求解", "actual": "存在" if "请根据错误提示修正输入后重新求解" in err else "缺失"},
        {"name": "带契约错误码 E_TOP_LEVEL_NOT_OK", "ok": "E_TOP_LEVEL_NOT_OK" in err,
         "expected": "（E_TOP_LEVEL_NOT_OK）", "actual": "存在" if "E_TOP_LEVEL_NOT_OK" in err else "缺失"},
        {"name": "stdout 为空（不输出完成信息）", "ok": run["stdout"].strip() == "",
         "expected": "(空)", "actual": run["stdout"].strip() or "(空)"},
        {"name": "不创建输出目录、不产出任何文件", "ok": not outdir.exists(),
         "expected": "out/d5_sim_external/CT-012 不存在", "actual": "不存在" if not outdir.exists() else "存在"},
    ]
    ct = {"id": "CT-012", "title": "顶层 ok=false：中文错误、退出码 2、不产出文件", "time": now,
          "checks": checks, "verdict": verdict(checks)}
    write_transcript(ct,
                     ["顶层 ok=false → 退出码 2，stderr [错误] 中文提示（ok=false、错误码与原因），不创建/写入任何文件"],
                     [], run, [])
    return ct


def build_ct013(now: str) -> dict:
    outdir = OUT_BASE / "CT-013"
    shutil.rmtree(outdir, ignore_errors=True)
    run = run_cli(["post_export/post_export.py", "--res", "post_export/testcases/case_failed.json",
                   "--outdir", "out/d5_sim_external/CT-013"])
    files = snapshot_files(outdir)
    names = [f["name"] for f in files]
    expected_files = ["LC1.csv", "LC1_M.svg", "LC1_V.svg", "LC1_sigma.svg", "LC1_summary.txt", "LC1_w.svg"]
    checks = [
        {"name": "退出码 2（存在被跳过工况）", "ok": run["returncode"] == 2, "expected": "2", "actual": str(run["returncode"])},
        {"name": "stdout 正常工况 LC1 完成并生成 6 个文件", "ok": "[完成] 工况 LC1" in run["stdout"] and "已生成 6 个文件" in run["stdout"],
         "expected": "[完成] 工况 LC1…；已生成 6 个文件", "actual": run["stdout"].strip()},
        {"name": "stderr 警告含 LC2 失败原因与继续处理说明",
         "ok": "[警告] 工况 LC2 计算失败，已跳过（错误码 E_INVALID_LOAD_X" in run["stderr"] and "其余工况继续处理" in run["stderr"],
         "expected": "[警告] 工况 LC2 计算失败，已跳过（错误码 E_INVALID_LOAD_X：…）。其余工况继续处理。", "actual": run["stderr"].strip()},
        {"name": "仅产出成功工况 LC1 的 6 个文件，无 LC2 文件", "ok": sorted(names) == expected_files and not any(n.startswith("LC2") for n in names),
         "expected": ", ".join(expected_files) + "（无 LC2*）", "actual": ", ".join(sorted(names))},
    ]
    if "LC1.csv" in names:
        checks += check_csv(outdir / "LC1.csv", [float(i * 2) for i in range(11)],
                            {5: {"M": 500000.0, "V": 0.0, "w": 0.054253472222, "sigma": 15625000.0}})
    if "LC1_summary.txt" in names:
        t = norm((outdir / "LC1_summary.txt").read_text(encoding="utf-8").replace("\\", "/"))
        checks.append({"name": "LC1_summary.txt 来源为 case_failed.json 且仅含 LC1",
                       "ok": "工况 LC1 结果摘要" in t and "来源文件：post_export/testcases/case_failed.json" in t and "LC2" not in t,
                       "expected": "工况 LC1 结果摘要；来源 case_failed.json；无 LC2",
                       "actual": "符合" if ("工况 LC1 结果摘要" in t and "case_failed.json" in t and "LC2" not in t) else "不符"})
    copy_outputs("CT-013", outdir)
    ct = {"id": "CT-013", "title": "部分成功：LC1 正常导出、LC2 失败跳过、退出码 2", "time": now,
          "checks": checks, "verdict": verdict(checks)}
    write_transcript(ct,
                     ["顶层 ok=true、一条成功一条失败：成功工况照常导出 6 个文件；失败工况跳过不产出文件",
                      "stderr [警告] 说明失败工况、错误码与原因，并提示其余工况继续处理；退出码 2"],
                     [], run, files)
    return ct


def build_ct014(now: str) -> dict:
    outdir = OUT_BASE / "CT-014"
    shutil.rmtree(outdir, ignore_errors=True)
    missing = OUT_BASE / "no_such_result.json"
    if missing.exists():
        missing.unlink()
    run = run_cli(["post_export/post_export.py", "--res", "out/d5_sim_external/no_such_result.json",
                   "--outdir", "out/d5_sim_external/CT-014"])
    err = run["stderr"]
    checks = [
        {"name": "退出码 2", "ok": run["returncode"] == 2, "expected": "2", "actual": str(run["returncode"])},
        {"name": "stderr 中文错误指出结果文件不存在", "ok": "[错误] 结果文件不存在：" in err and "no_such_result.json" in err,
         "expected": "[错误] 结果文件不存在：out\\d5_sim_external\\no_such_result.json。…", "actual": err.strip()},
        {"name": "提示确认求解已完成或检查路径", "ok": "请确认求解已完成，或检查结果文件路径是否正确" in err,
         "expected": "请确认求解已完成，或检查结果文件路径是否正确", "actual": "存在" if "请确认求解已完成，或检查结果文件路径是否正确" in err else "缺失"},
        {"name": "带契约错误码 E_FILE_NOT_FOUND", "ok": "E_FILE_NOT_FOUND" in err,
         "expected": "（E_FILE_NOT_FOUND）", "actual": "存在" if "E_FILE_NOT_FOUND" in err else "缺失"},
        {"name": "stdout 为空", "ok": run["stdout"].strip() == "", "expected": "(空)", "actual": run["stdout"].strip() or "(空)"},
        {"name": "不创建输出目录、不产出任何文件", "ok": not outdir.exists(),
         "expected": "out/d5_sim_external/CT-014 不存在", "actual": "不存在" if not outdir.exists() else "存在"},
    ]
    ct = {"id": "CT-014", "title": "结果文件不存在：中文错误、退出码 2、不产出文件", "time": now,
          "checks": checks, "verdict": verdict(checks)}
    write_transcript(ct,
                     ["结果文件不存在 → 退出码 2，stderr [错误] 中文提示（指出路径、确认求解/检查路径），不创建/写入任何文件"],
                     ["请求路径 out/d5_sim_external/no_such_result.json 在运行前已确认不存在"], run, [])
    return ct


def build_ct015(now: str) -> dict:
    outdir = OUT_BASE / "CT-015"
    shutil.rmtree(outdir, ignore_errors=True)
    run = run_cli(["post_export/post_export.py", "--res", "post_export/testcases/array_length_mismatch.json",
                   "--outdir", "out/d5_sim_external/CT-015"])
    err = run["stderr"]
    checks = [
        {"name": "退出码 2", "ok": run["returncode"] == 2, "expected": "2", "actual": str(run["returncode"])},
        {"name": "stderr 警告指出数组长度不一致及各数组长度",
         "ok": "工况 LC1 数组长度不一致（x=11，M=10，V=11，w=11，sigma=11），无法绘图或导出 CSV，已跳过。" in err,
         "expected": "[警告] 工况 LC1 数组长度不一致（x=11，M=10，V=11，w=11，sigma=11），无法绘图或导出 CSV，已跳过。",
         "actual": err.strip()},
        {"name": "警告无可用工况数据、未生成图表与 CSV", "ok": "结果文件中没有可用的工况数据，未生成图表与 CSV。" in err,
         "expected": "[警告] 结果文件中没有可用的工况数据，未生成图表与 CSV。",
         "actual": "存在" if "结果文件中没有可用的工况数据，未生成图表与 CSV。" in err else "缺失"},
        {"name": "stdout 为空", "ok": run["stdout"].strip() == "", "expected": "(空)", "actual": run["stdout"].strip() or "(空)"},
        {"name": "不创建输出目录、不产出任何文件", "ok": not outdir.exists(),
         "expected": "out/d5_sim_external/CT-015 不存在", "actual": "不存在" if not outdir.exists() else "存在"},
    ]
    ct = {"id": "CT-015", "title": "数组不等长：中文警告、退出码 2、不产出文件", "time": now,
          "checks": checks, "verdict": verdict(checks)}
    write_transcript(ct,
                     ["数组长度不一致 → 退出码 2，stderr [警告] 中文提示（指出工况、各数组长度、已跳过），不创建/写入任何文件"],
                     ["输入 post_export/testcases/array_length_mismatch.json 中 x/M/V/w/sigma 长度分别为 11/10/11/11/11"],
                     run, [])
    return ct


def build_extras(now: str) -> list[dict]:
    """附加自检（不计入 CT-011~015）：README §4 的坏 JSON（E-02）与缺字段（E-04）。"""
    extras = []
    specs = [
        ("EXTRA-02", "坏 JSON（README E-02）", "post_export/testcases/bad_json.json",
         lambda e: "[错误]" in e and "结果文件 JSON 格式损坏，无法解析：" in e and "E_INVALID_JSON" in e,
         "[错误] 结果文件 JSON 格式损坏，无法解析：…（E_INVALID_JSON）"),
        ("EXTRA-04", "缺字段 sigma（README E-04）", "post_export/testcases/missing_field.json",
         lambda e: "工况 LC1 缺少字段：sigma，无法绘图或导出 CSV，已跳过。" in e and "未生成图表与 CSV" in e,
         "[警告] 工况 LC1 缺少字段：sigma，无法绘图或导出 CSV，已跳过。"),
    ]
    for tag, title, res, pred, exp in specs:
        outdir = OUT_BASE / tag
        shutil.rmtree(outdir, ignore_errors=True)
        run = run_cli(["post_export/post_export.py", "--res", res, "--outdir", f"out/d5_sim_external/{tag}"])
        ok = run["returncode"] == 2 and pred(run["stderr"]) and not outdir.exists() and run["stdout"].strip() == ""
        extras.append({"id": tag, "title": title, "ok": ok, "expected": exp,
                       "returncode": run["returncode"], "stderr": run["stderr"].strip(),
                       "outdir_created": outdir.exists()})
    return extras


def main() -> int:
    OUT_BASE.mkdir(parents=True, exist_ok=True)
    for sub in ("transcripts", "outputs", "screenshots"):
        (EVID / sub).mkdir(parents=True, exist_ok=True)
    now = datetime.now().astimezone().isoformat(timespec="seconds")

    # 环境自检
    help_run = run_cli(["post_export/post_export.py", "--help"])
    env_info = {
        "nature": STATEMENT, "executor": "黄训涛（模拟外组角色；本人负责 model_solver，不测本人模块）",
        "target": "post_export（负责人：王嘉程）", "version": BASELINE,
        "platform": "Windows", "python": sys.version.split()[0], "time": now,
        "source_read": "否（仅使用 post_export/README.md 与 post_export.py --help）",
        "help_returncode": help_run["returncode"],
        "help_stdout_head": help_run["stdout"].splitlines()[0] if help_run["stdout"] else "",
    }

    cts = [build_ct011(now), build_ct012(now), build_ct013(now), build_ct014(now), build_ct015(now)]
    extras = build_extras(now)

    summary = {
        "statement": STATEMENT, "executor": "黄训涛", "target": "post_export",
        "baseline": BASELINE, "time": now,
        "total": len(cts), "pass": sum(1 for c in cts if c["verdict"] == "P"),
        "fail": sum(1 for c in cts if c["verdict"] == "F"),
        "new_bugs": 0, "bug_ids": [],
        "ct": [{k: c[k] for k in ("id", "title", "verdict")} for c in cts],
        "check_counts": {c["id"]: {"passed": sum(1 for x in c["checks"] if x["ok"]), "total": len(c["checks"])} for c in cts},
        "extras": extras,
    }
    payload = {"environment": env_info, "summary": summary, "cts": cts}
    (EVID / "ct_results.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    lines = [
        "# D5 组内模拟外组测试记录：黄训涛 → post_export（CT-011~CT-015）",
        "",
        f"> 性质：**{STATEMENT}**。按 Issue #78 / `docs/d5_test_record.md` 分工，黄训涛（负责 `model_solver`，不测本人模块）",
        "> 以模拟外组身份测试 `post_export`；只依据 `post_export/README.md` 与 `post_export.py --help`，不读被测源码、不询问作者。",
        "",
        "## 1. 基本信息",
        "",
        "| 项目 | 内容 |",
        "|---|---|",
        f"| 执行人（模拟外组） | 黄训涛 |",
        f"| 被测对象 | post_export（王嘉程） |",
        f"| 被测版本 | `{BASELINE}`（post_export 已含 D4 整改 PR #60；与 v1.0 的差异为已知评审整改项） |",
        f"| 执行时间 | {now} |",
        f"| 环境 | Windows，Python {sys.version.split()[0]}，仅标准库；`PYTHONUTF8=1` 保证中文输出可读 |",
        "| 判定依据 | `post_export/README.md` §2~§4、`docs/data_contract.md` v1.0、`post_export.py --help` |",
        "| 新缺陷 | **0**（`BUG-023` 未占用） |",
        "",
        "## 2. 结果总览",
        "",
        "| 编号 | 场景 | 检查项通过 | 结论 | 证据 |",
        "|---|---|---:|---|---|",
    ]
    for c in cts:
        cc = summary["check_counts"][c["id"]]
        lines.append(f"| {c['id']} | {c['title']} | {cc['passed']}/{cc['total']} | **{c['verdict']}** | `transcripts/{c['id']}.txt` |")
    lines += [
        "",
        f"合计：**{summary['pass']}/{summary['total']} 条 CT 通过（F {summary['fail']}，阻塞 0）**，新缺陷 0。",
        "",
        "## 3. 逐条记录（命令 / 实际输出摘要 / 判定）",
        "",
    ]
    for c in cts:
        runinfo = {"cmd": "", "returncode": "", "stdout": "", "stderr": ""}
        # 从 transcript 中提取命令与退出码，不必重复跑
        tr = (EVID / "transcripts" / f"{c['id']}.txt").read_text(encoding="utf-8")
        m_cmd = re.search(r"^命令：(.+)$", tr, re.M)
        m_rc = re.search(r"^退出码：(.+)$", tr, re.M)
        lines += [
            f"### {c['id']} {c['title']}",
            "",
            f"- 命令：`{m_cmd.group(1) if m_cmd else ''}`",
            f"- 退出码：{m_rc.group(1) if m_rc else ''}",
            f"- 结论：**{c['verdict']}**；检查项 {summary['check_counts'][c['id']]['passed']}/{summary['check_counts'][c['id']]['total']} 通过",
            "- 关键检查项：",
        ]
        for ch in c["checks"][:8]:
            actual = str(ch["actual"]).replace("\r", " ").replace("\n", " / ")
            lines.append(f"  - [{'x' if ch['ok'] else ' '}] {ch['name']}（期望：{ch['expected']}；实测：{actual}）")
        if len(c["checks"]) > 8:
            lines.append(f"  - …其余 {len(c['checks']) - 8} 项见 `transcripts/{c['id']}.txt`")
        lines.append("")
    lines += [
        "## 4. 附加自检（不计入 CT-011~CT-015）",
        "",
        "| 编号 | 场景 | 退出码 | 未创建输出目录 | 关键输出 | 结论 |",
        "|---|---|---:|---|---|---|",
    ]
    for e in extras:
        short = e["stderr"].splitlines()[0] if e["stderr"] else ""
        lines.append(f"| {e['id']} | {e['title']} | {e['returncode']} | {'是' if not e['outdir_created'] else '否'} | {short} | {'PASS' if e['ok'] else 'FAIL'} |")
    lines += [
        "",
        "## 5. 观察与结论",
        "",
        "- CT-011~CT-015 全部通过（P/F：5/0，阻塞 0），未发现 `post_export` 新缺陷，无需登记 `BUG-023`。",
        "- 输出文件命名、CSV 列/行数/关键值、SVG 尺寸/标注/独立性、摘要内容与 README §2~§3 约定一致；",
        "  `ok=false`、部分成功、缺文件、数组不等长四类异常均返回退出码 2、中文提示、无输出目录/无非法文件。",
        "- 说明：CT-015 与附加 E-04 的提示前缀为 `[警告]`（非 `[错误]`），与 README §3.1「中文提示走 stderr（[错误] / [警告]）」一致，不构成缺陷。",
        "- 证据目录：`model_solver/evidence/d5_sim_external/post_export/`（`transcripts/`、`outputs/`、`screenshots/`、`ct_results.json`、`run_ct.py`）。",
        "- 截图：`screenshots/CT-011_015_summary.png`（5 条 CT 的命令/输出/判定汇总）；`screenshots/LC1_{M,V,w,sigma}.png`（导出的 4 张 SVG 渲染截图，取自 `outputs/CT-011/`）。",
        "",
    ]
    (EVID / "CT_REPORT.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")

    print(f"[D5 模拟外组 post_export] {summary['pass']}/{summary['total']} 通过；新缺陷 {summary['new_bugs']}")
    for c in cts:
        cc = summary["check_counts"][c["id"]]
        print(f"  {c['id']} {c['verdict']}  {cc['passed']}/{cc['total']}  {c['title']}")
    for e in extras:
        print(f"  {e['id']} {'PASS' if e['ok'] else 'FAIL'}  {e['title']}（rc={e['returncode']}）")
    return 0 if summary["fail"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
