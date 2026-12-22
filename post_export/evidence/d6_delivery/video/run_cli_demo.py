#!/usr/bin/env python3
"""07 汇报视频 CLI 演示脚本（可复跑，产出真实命令输出供录屏/分镜使用）。

用法（任意目录）：
    python post_export/evidence/d6_delivery/video/run_cli_demo.py

流程（对应 07 分镜“表单 → 计算 → 极值/曲线 → 导出”与“异常演示”）：
  ① 表单/请求：ui_params/req_cli.py --preset simple_uniform → req.json / report.json / case-map
  ② 计算：model_solver/solve.py → res.json（打印 extrema）
  ③ 极值/曲线：post_export/post_export.py → 6 文件 + summary 节选 + CSV 前 5 行
  ④ 导出：post_export/post_export.py --case LC1 → 仅 LC1 的 6 文件
  ⑤ 悬臂端部集中力（BUG-023 修复后）：req_cli cantilever_tip → solve → post → LC3 summary V 行
  ⑥ 异常演示：E-01/E-02/E-03a/E-03b/E-03c 中文提示与退出码；run_error_cases.py 汇总

产出：out/d6_video/（req/res/post/错误目录，均被 .gitignore 忽略）；
     transcripts/NN_*.txt（逐步骤命令与原始输出，供视频字幕/剪辑引用）。
"""
import io
import json
import os
import shutil
import subprocess
import sys

VID = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(VID))))
TR = os.path.join(VID, "transcripts")
WORK = os.path.join(ROOT, "out", "d6_video")
ENV = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")


def run(cmd_args, show=True):
    p = subprocess.run([sys.executable] + cmd_args, cwd=ROOT, env=ENV, capture_output=True)
    out = p.stdout.decode("utf-8", "replace")
    err = p.stderr.decode("utf-8", "replace")
    text = "$ python " + " ".join(cmd_args) + "\n[exit code] %d\n" % p.returncode
    if out:
        text += out.rstrip("\n") + "\n"
    if err:
        text += err.rstrip("\n") + "\n"
    if show:
        sys.stdout.write(text)
        sys.stdout.write("\n")
    return p.returncode, out, err, text


def save(tag, text):
    os.makedirs(TR, exist_ok=True)
    with io.open(os.path.join(TR, tag + ".txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main():
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)
    if os.path.isdir(TR):
        for f in os.listdir(TR):
            if f.endswith(".txt"):
                os.remove(os.path.join(TR, f))

    # ① 表单/请求
    rc, out, err, t = run(["ui_params/req_cli.py", "--preset", "simple_uniform",
                           "--out", "out/d6_video/req.json", "--report", "out/d6_video/report.json"])
    rc2, out2, err2, t2 = run(["ui_params/req_cli.py", "--case-map", "out/d6_video/req.json"])
    save("01_form_req", "[镜头 1] 表单 → 校验/生成 req.json（预设 simple_uniform）\n" + "=" * 60 + "\n" + t + t2)

    # ② 计算
    rc, out, err, t = run(["model_solver/solve.py", "--in", "out/d6_video/req.json", "--out", "out/d6_video/res.json"])
    res = json.load(io.open(os.path.join(ROOT, "out/d6_video/res.json"), encoding="utf-8"))
    r0 = res["results"][0]
    summary = "[镜头 2] 求解（成功时静默；下面为 res.json 关键字段节选）\n" + "=" * 60 + "\n" + t
    summary += "\nres.ok = %s；results[0].case_id = %s；results[0].ok = %s；采样点 = %d\n" % (
        res.get("ok"), r0.get("case_id"), r0.get("ok"), len(r0.get("x", [])))
    summary += "extrema = " + json.dumps(r0.get("extrema"), ensure_ascii=False) + "\n"
    save("02_solve", summary)
    sys.stdout.write(summary + "\n")

    # ③ 极值/曲线 + 导出（全量）
    rc, out, err, t = run(["post_export/post_export.py", "--res", "out/d6_video/res.json", "--outdir", "out/d6_video/post"])
    postdir = os.path.join(ROOT, "out/d6_video/post")
    files = sorted(os.listdir(postdir)) if os.path.isdir(postdir) else []
    sm = io.open(os.path.join(postdir, "LC1_summary.txt"), encoding="utf-8").read() if "LC1_summary.txt" in files else ""
    csv_lines = io.open(os.path.join(postdir, "LC1.csv"), encoding="utf-8").read().splitlines()[:5] if "LC1.csv" in files else []
    sec = "[镜头 3] 极值 / 曲线（post_export 只读 res.json）\n" + "=" * 60 + "\n" + t
    sec += "\n生成文件（%d 个）：%s\n" % (len(files), "、".join(files))
    sec += "\n--- LC1_summary.txt（节选）---\n" + "\n".join(sm.splitlines()[8:15]) + "\n"
    sec += "\n--- LC1.csv（前 5 行）---\n" + "\n".join(csv_lines) + "\n"
    save("03_post_extrema_curves", sec)
    sys.stdout.write(sec + "\n")

    # ④ 导出当前工况（--case）
    rc, out, err, t = run(["post_export/post_export.py", "--res", "out/d6_video/res.json",
                           "--outdir", "out/d6_video/post_case_lc1", "--case", "LC1"])
    cfiles = sorted(os.listdir(os.path.join(ROOT, "out/d6_video/post_case_lc1")))
    sec = "[镜头 4] 导出当前工况 CSV（--case LC1，主窗口“导出当前工况 CSV…”同一调用）\n" + "=" * 60 + "\n" + t
    sec += "\n导出目录文件（%d）：%s\n" % (len(cfiles), "、".join(cfiles))
    save("04_export_case", sec)
    sys.stdout.write(sec + "\n")

    # ⑤ 悬臂端部集中力（BUG-023 修复后）
    rc1, o1, e1, t1 = run(["ui_params/req_cli.py", "--preset", "cantilever_tip", "--out", "out/d6_video/req_cantilever.json"])
    rc2, o2, e2, t2 = run(["model_solver/solve.py", "--in", "out/d6_video/req_cantilever.json", "--out", "out/d6_video/res_cantilever.json"])
    rc3, o3, e3, t3 = run(["post_export/post_export.py", "--res", "out/d6_video/res_cantilever.json", "--outdir", "out/d6_video/post_cantilever"])
    sm3 = io.open(os.path.join(ROOT, "out/d6_video/post_cantilever/LC3_summary.txt"), encoding="utf-8").read()
    sec = "[镜头 5] 悬臂自由端集中力（V-003 / BUG-023 修复后）\n" + "=" * 60 + "\n" + t1 + t2 + t3
    sec += "\n--- LC3_summary.txt 极值节选 ---\n" + "\n".join(l for l in sm3.splitlines() if l.strip().startswith(("M_max", "M_min", "V_max", "V_min", "w_max", "sigma_max"))) + "\n"
    save("05_cantilever_bug023", sec)
    sys.stdout.write(sec + "\n")

    # ⑥ 异常演示
    sec = "[镜头 6] 异常演示（中文提示 + 退出码 2 + 不产出非法文件）\n" + "=" * 60 + "\n"
    cases = [
        ("E-01 结果文件缺失", "post_export/testcases/not_exists_res.json", "out/d6_video/err_e01"),
        ("E-02 JSON 损坏", "post_export/testcases/bad_json.json", "out/d6_video/err_e02"),
        ("E-03a 顶层 ok=false", "post_export/testcases/ok_false.json", "out/d6_video/err_e03a"),
        ("E-03b 数组长度不一致", "post_export/testcases/array_length_mismatch.json", "out/d6_video/err_e03b"),
        ("E-03c 单工况失败（其余继续）", "post_export/testcases/case_failed.json", "out/d6_video/err_e03c"),
    ]
    for label, resfile, outdir in cases:
        rc, out, err, t = run(["post_export/post_export.py", "--res", resfile, "--outdir", outdir], show=False)
        sec += "\n### %s\n" % label + t
    rc, out, err, t = run(["post_export/run_error_cases.py", "--outdir", "out/d6_video/err_demo"], show=False)
    sec += "\n### 一键异常演示（run_error_cases.py）末行\n" + (out.strip().splitlines() or [""])[-1] + "\n"
    save("06_exception_demo", sec)
    sys.stdout.write(sec + "\n")
    print("transcripts written:", len(os.listdir(TR)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
