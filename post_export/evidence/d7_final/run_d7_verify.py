#!/usr/bin/env python3
"""D7 终验：05 操作说明 / README 命令一致性核对 + 逐条实跑。

用法（任意目录）：
    python post_export/evidence/d7_final/run_d7_verify.py

核验内容：
  1. 命令一致性：README.md 与 docs/05_操作说明.md 的 10 条关键命令逐字一致
     （求解、收敛验证、后处理、三套测试、combo 预设、Web 表单、batch_runner、report_export）
  2. 快速开始（README）：solve fixtures -> out/res.json；post_export fixture -> out/post_export
  3. 三套测试：tests 61 / ui_params 72 / post_export 42 = 175/175
  4. 命令行全链路（README 常用命令）：req_cli --preset combo --out out/req.json -> --check
     -> --case-map -> solve.py -> post_export.py（24 文件）-> --case LC2（6 文件、CSV 一致）
  5. 辅助入口：--help / --list-presets / --form-spec；param_ui.py --port 8765（HTTP 200）；
     run_error_cases.py 6/6；verify_convergence.py（与仓库报告逐字节一致）；
     batch_runner.py（4/4 批次）；report_export.py（全量 175 条）
  6. 异常用例 E-01~E-04 直调（6 项）：退出码 2、中文提示、无 Traceback、不产出非法文件

产出：out/d7_final/（链式输出，已 gitignore）；本目录 verify_results.json 与 transcripts/（可复跑）。
不修改受版本控制的文件（除本目录 verify_results.json / transcripts/）。
"""
import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

EV = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(EV)))
WORK_REL = "out/d7_final"
WORK = os.path.join(ROOT, WORK_REL)
TR = os.path.join(EV, "transcripts")
ENV = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")

checks = []


def add(group, name, ok, detail=""):
    checks.append({"group": group, "name": name, "ok": bool(ok), "detail": str(detail)[:700]})
    print("  [%s] %s %s | %s" % ("PASS" if ok else "FAIL", group, name, str(detail)[:150]))
    return bool(ok)


def run(tag, args, timeout=300):
    cmd = [sys.executable] + list(args)
    p = subprocess.run(cmd, cwd=ROOT, env=ENV, capture_output=True, timeout=timeout)
    out = p.stdout.decode("utf-8", "replace")
    err = p.stderr.decode("utf-8", "replace")
    os.makedirs(TR, exist_ok=True)
    with io.open(os.path.join(TR, tag + ".txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("$ python " + " ".join(args) + "\n[exit code] %d\n----- stdout -----\n%s" % (p.returncode, out))
        if err:
            f.write("----- stderr -----\n" + err)
    return p.returncode, out, err


def approx(a, b):
    return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))


def check_svg(path):
    raw = io.open(path, encoding="utf-8").read()
    root = ET.fromstring(raw)
    ok = root.tag.endswith("svg") and root.attrib.get("width") == "960" and root.attrib.get("height") == "540" \
        and root.attrib.get("viewBox") == "0 0 960 540"
    low = raw.lower()
    return ok and ("<script" not in low) and ("href=" not in low) and ("<image" not in low)


def main():
    os.makedirs(EV, exist_ok=True)
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)
    if os.path.isdir(TR):
        for f in os.listdir(TR):
            if f.endswith(".txt"):
                os.remove(os.path.join(TR, f))
    os.makedirs(TR, exist_ok=True)
    # 清理快速开始目标，确保为本轮实跑产物
    for p in (os.path.join(ROOT, "out/res.json"), os.path.join(ROOT, "out/post_export")):
        if os.path.isdir(p):
            shutil.rmtree(p)
        elif os.path.exists(p):
            os.remove(p)

    def git_short(*args):
        r = subprocess.run(["git"] + list(args), cwd=ROOT, capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else ""

    head = git_short("rev-parse", "--short", "HEAD")
    main_baseline = git_short("rev-parse", "--short", "origin/main") or git_short("rev-parse", "--short", "HEAD^2")
    tag_v2 = git_short("rev-parse", "--short", "v2.0^{}")

    # ---------------- 1. 文档命令一致性 ----------------
    print("== 1. README / 05 命令一致性 ==")
    readme = io.open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    doc05 = io.open(os.path.join(ROOT, "docs/05_操作说明.md"), encoding="utf-8").read()
    shared_cmds = [
        "python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json",
        "python post_export/post_export.py --res fixtures/res_simple_uniform.json --outdir out/post_export",
        "python -m unittest discover -s tests",
        "python -m unittest discover -s ui_params/tests",
        "python -m unittest discover -s post_export/tests -t .",
        "python ui_params/req_cli.py --preset combo --out out/req.json",
        "python ui_params/param_ui.py --port 8765",
        "python model_solver/verify_convergence.py --out model_solver/verification_report.json",
        "python tests/batch_runner.py --repeat 3 --out out/batch_stats.json",
        "python tests/report_export.py --label V2.0 --repeat 3 --all-suites",
    ]
    for c in shared_cmds:
        add("docs", "README 与 05 逐字一致：" + c, (c in readme) and (c in doc05),
            "README=%s 05=%s" % (c in readme, c in doc05))
    extra_05 = [
        "python post_export/run_error_cases.py",
        "python post_export/post_export.py --res out/res.json --outdir out/post_export",
    ]
    for c in extra_05:
        add("docs", "05 关键命令存在：" + c, c in doc05, "in_05=%s" % (c in doc05))

    # ---------------- 2. 快速开始 ----------------
    print("== 2. 快速开始（README 命令） ==")
    rc, out, err = run("quick_1_solve", ["model_solver/solve.py", "--in", "fixtures/req_simple_uniform.json", "--out", "out/res.json"])
    res_p = os.path.join(ROOT, "out/res.json")
    res = json.load(io.open(res_p, encoding="utf-8")) if os.path.exists(res_p) else {}
    fix = json.load(io.open(os.path.join(ROOT, "fixtures/res_simple_uniform.json"), encoding="utf-8"))

    def strip_elapsed(d):
        d = json.loads(json.dumps(d))
        for rr in d.get("results", []):
            if isinstance(rr.get("meta"), dict):
                rr["meta"].pop("elapsed_ms", None)
        return d

    add("quick", "solve.py 快速开始退出码 0 且静默", rc == 0 and not out and not err, "rc=%d out=%r err=%r" % (rc, out[:40], err[:60]))
    add("quick", "out/res.json 与 fixture 逐字段一致（忽略 elapsed_ms）", res.get("ok") is True and strip_elapsed(res) == strip_elapsed(fix),
        "ok=%s cases=%d n=%d" % (res.get("ok"), len(res.get("results", [])), len(res.get("results", [{}])[0].get("x", []))))

    rc, out, err = run("quick_2_post", ["post_export/post_export.py", "--res", "fixtures/res_simple_uniform.json", "--outdir", "out/post_export"])
    pdir = os.path.join(ROOT, "out/post_export")
    pfiles = sorted(os.listdir(pdir)) if os.path.isdir(pdir) else []
    expect6 = sorted(["LC1.csv", "LC1_M.svg", "LC1_V.svg", "LC1_w.svg", "LC1_sigma.svg", "LC1_summary.txt"])
    add("quick", "post_export.py 快速开始退出码 0、6 文件齐全", rc == 0 and pfiles == expect6, "rc=%d files=%s" % (rc, pfiles))
    csv_lines = io.open(os.path.join(pdir, "LC1.csv"), encoding="utf-8").read().splitlines() if "LC1.csv" in pfiles else []
    add("quick", "LC1.csv 表头/行数（12 行=表头+11 数据）", bool(csv_lines) and csv_lines[0] == "x,M,V,w,sigma" and len(csv_lines) == 12,
        "header=%s rows=%d" % (csv_lines[0] if csv_lines else None, len(csv_lines)))
    svg_ok = all(os.path.exists(os.path.join(pdir, f)) and check_svg(os.path.join(pdir, f)) for f in ("LC1_M.svg", "LC1_V.svg", "LC1_w.svg", "LC1_sigma.svg"))
    add("quick", "4 张 SVG 合法（960×540 / 无脚本外链）", svg_ok, "checked 4")
    sm = io.open(os.path.join(pdir, "LC1_summary.txt"), encoding="utf-8").read() if "LC1_summary.txt" in pfiles else ""
    add("quick", "summary 含 6 项极值", all(k in sm for k in ("M_max", "M_min", "V_max", "V_min", "w_max", "sigma_max")), "len=%d" % len(sm))

    # ---------------- 3. 三套测试 ----------------
    print("== 3. 三套测试 ==")
    suites = [
        ("tests", ["-m", "unittest", "discover", "-s", "tests"], 61),
        ("ui_params", ["-m", "unittest", "discover", "-s", "ui_params/tests"], 72),
        ("post_export", ["-m", "unittest", "discover", "-s", "post_export/tests", "-t", "."], 42),
    ]
    suite_summary = {}
    for name, args, expect in suites:
        rc, out, err = run("suite_" + name, args)
        txt = out + "\n" + err
        m = re.search(r"Ran (\d+) tests", txt)
        ran = int(m.group(1)) if m else -1
        ok = rc == 0 and ran == expect and txt.rstrip().endswith("OK")
        suite_summary[name] = {"ran": ran, "expect": expect, "rc": rc, "ok": ok}
        add("suites", "%s 套件 %d/%d" % (name, ran, expect), ok, "rc=%d ran=%d" % (rc, ran))

    # ---------------- 4. 命令行全链路（combo） ----------------
    print("== 4. 命令行全链路（README 常用命令） ==")
    rc, out, err = run("chain_1_req", ["ui_params/req_cli.py", "--preset", "combo", "--out", "out/req.json"])
    req_p = os.path.join(ROOT, "out/req.json")
    req = json.load(io.open(req_p, encoding="utf-8")) if os.path.exists(req_p) else {}
    add("chain", "req_cli --preset combo --out out/req.json", rc == 0 and len(req.get("cases", [])) == 4,
        "rc=%d cases=%d" % (rc, len(req.get("cases", []))))
    rc, out, err = run("chain_2_check", ["ui_params/req_cli.py", "--check", "out/req.json"])
    add("chain", "--check 校验通过", rc == 0 and "[OK] 校验通过" in out, "rc=%d first=%s" % (rc, (out.splitlines() or [""])[0][:80]))
    rc, out, err = run("chain_3_casemap", ["ui_params/req_cli.py", "--case-map", "out/req.json"])
    try:
        cm = json.loads(out)
    except Exception:
        cm = {}
    add("chain", "--case-map 输出 4 个显示名", rc == 0 and len(cm.get("case_map", {})) == 4, "map=%s" % cm.get("case_map"))

    os.makedirs(os.path.join(WORK, "chain"), exist_ok=True)
    rc, out, err = run("chain_4_solve", ["model_solver/solve.py", "--in", "out/req.json", "--out", WORK_REL + "/chain/res.json"])
    chain_res_p = os.path.join(WORK, "chain/res.json")
    cres = json.load(io.open(chain_res_p, encoding="utf-8")) if os.path.exists(chain_res_p) else {}
    add("chain", "solve.py combo 4 工况成功", rc == 0 and cres.get("ok") is True and len(cres.get("results", [])) == 4,
        "rc=%d results=%d" % (rc, len(cres.get("results", []))))
    post_rel = WORK_REL + "/chain/post"
    rc, out, err = run("chain_5_post", ["post_export/post_export.py", "--res", WORK_REL + "/chain/res.json", "--outdir", post_rel])
    cpost = os.path.join(ROOT, post_rel)
    cfiles = sorted(os.listdir(cpost)) if os.path.isdir(cpost) else []
    add("chain", "post_export combo 生成 24 文件", rc == 0 and len(cfiles) == 24, "rc=%d files=%d" % (rc, len(cfiles)))
    single_rel = WORK_REL + "/chain/post_lc2"
    rc, out, err = run("chain_6_case", ["post_export/post_export.py", "--res", WORK_REL + "/chain/res.json", "--outdir", single_rel, "--case", "LC2"])
    sdir = os.path.join(ROOT, single_rel)
    sfiles = sorted(os.listdir(sdir)) if os.path.isdir(sdir) else []
    exp_lc2 = sorted(["LC2.csv", "LC2_M.svg", "LC2_V.svg", "LC2_w.svg", "LC2_sigma.svg", "LC2_summary.txt"])
    same_csv = os.path.exists(os.path.join(sdir, "LC2.csv")) and os.path.exists(os.path.join(cpost, "LC2.csv")) and \
        open(os.path.join(sdir, "LC2.csv"), "rb").read() == open(os.path.join(cpost, "LC2.csv"), "rb").read()
    add("chain", "--case LC2 导出 6 文件且 CSV 与全量一致", rc == 0 and sfiles == exp_lc2 and same_csv,
        "rc=%d files=%d same_csv=%s" % (rc, len(sfiles), same_csv))

    # CSV 逐格核对（LC2）
    r2 = [r for r in cres.get("results", []) if r.get("case_id") == "LC2"][0] if len(cres.get("results", [])) >= 2 else {}
    rows = list(csv.reader(io.open(os.path.join(cpost, "LC2.csv"), encoding="utf-8").read().splitlines())) if os.path.exists(os.path.join(cpost, "LC2.csv")) else []
    num_ok = bool(rows) and rows[0] == ["x", "M", "V", "w", "sigma"] and len(rows) - 1 == len(r2.get("x", [])) and all(
        approx(float(row[i]), r2[key][j]) for j, row in enumerate(rows[1:]) for i, key in enumerate(["x", "M", "V", "w", "sigma"]))
    add("chain", "combo LC2 CSV 表头/行数/逐格数值与 res.json 一致", num_ok, "rows=%d n=%d" % (len(rows) - 1, len(r2.get("x", []))))

    # ---------------- 5. 辅助入口 ----------------
    print("== 5. 辅助入口 ==")
    for tag, args, needle in (
        ("aux_solve_help", ["model_solver/solve.py", "--help"], "usage"),
        ("aux_post_help", ["post_export/post_export.py", "--help"], "--res"),
        ("aux_req_help", ["ui_params/req_cli.py", "--help"], "--preset"),
        ("aux_list_presets", ["ui_params/req_cli.py", "--list-presets"], "simple_uniform"),
    ):
        rc, out, err = run(tag, args)
        add("aux", "命令可运行：" + " ".join(args), rc == 0 and needle in out, "rc=%d" % rc)
    rc, out, err = run("aux_form_spec", ["ui_params/req_cli.py", "--form-spec"])
    try:
        fs = json.loads(out)
    except Exception:
        fs = {}
    add("aux", "req_cli --form-spec 输出合法 JSON（含 presets）", rc == 0 and "bridge_types" in fs and "presets" in fs, "rc=%d keys=%s" % (rc, sorted(fs.keys())[:6]))

    # Web form
    web_ok = False
    web_detail = ""
    env = dict(ENV)
    proc = subprocess.Popen([sys.executable, "ui_params/param_ui.py", "--no-browser", "--port", "8765"],
                            cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    page = ""
    status = None
    try:
        for _ in range(30):
            time.sleep(0.4)
            try:
                r = urllib.request.urlopen("http://127.0.0.1:8765/", timeout=2)
                status = r.status
                page = r.read().decode("utf-8", "replace")
                break
            except Exception as ex:
                last = ex
    finally:
        proc.terminate()
        try:
            sout, _ = proc.communicate(timeout=5)
        except Exception:
            proc.kill()
            sout, _ = proc.communicate()
    web_ok = status == 200 and ("梁桥" in page) and ("参数" in page)
    web_detail = "status=%s len=%d" % (status, len(page))
    os.makedirs(TR, exist_ok=True)
    with io.open(os.path.join(TR, "web_param_ui.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("$ python ui_params/param_ui.py --no-browser --port 8765  →  GET http://127.0.0.1:8765/\n")
        f.write("process stdout:\n" + (sout or b"").decode("utf-8", "replace") + "\n")
        f.write("HTTP probe: status=%s page_len=%d contains_梁桥=%s\n" % (status, len(page), "梁桥" in page))
    add("aux", "param_ui.py --port 8765 启动且 GET / → HTTP 200", web_ok, web_detail)

    # verify_convergence（README 常用命令逐字；运行前后备份/恢复受版本控制的同名报告文件）
    vr_repo = os.path.join(ROOT, "model_solver/verification_report.json")
    vr_orig = open(vr_repo, "rb").read() if os.path.exists(vr_repo) else b""
    rc, out, err = run("aux_verify_convergence", ["model_solver/verify_convergence.py", "--out", "model_solver/verification_report.json"])
    vr_new = open(vr_repo, "rb").read() if os.path.exists(vr_repo) else b""
    try:
        vr = json.loads(vr_new.decode("utf-8"))
    except Exception:
        vr = {}
    same_vr = bool(vr_orig) and vr_new == vr_orig
    if vr_orig:
        open(vr_repo, "wb").write(vr_orig)   # 恢复，保持工作树干净
    add("aux", "verify_convergence.py（README 命令）复跑，报告与仓库同名文件逐字节一致", rc == 0 and len(vr) > 0 and same_vr,
        "rc=%d bytes=%d identical=%s keys=%s" % (rc, len(vr_new), same_vr, sorted(vr.keys())[:6]))

    # batch_runner（README 常用命令逐字）
    rc, out, err = run("aux_batch_runner", ["tests/batch_runner.py", "--repeat", "3", "--out", "out/batch_stats.json"])
    bs_p = os.path.join(ROOT, "out/batch_stats.json")
    try:
        bs = json.load(io.open(bs_p, encoding="utf-8"))
    except Exception:
        bs = {}
    bs_sum = bs.get("summary", {})
    add("aux", "batch_runner.py --repeat 3 --out out/batch_stats.json：4/4 批次通过（100.0%）",
        rc == 0 and bs_sum.get("total_batches") == 4 and bs_sum.get("passed_batches") == 4 and "通过率 100.0%" in out,
        "rc=%d batches=%s/%s avg_ms=%s" % (rc, bs_sum.get("passed_batches"), bs_sum.get("total_batches"), bs_sum.get("avg_ms")))

    # report_export（README 常用命令逐字；默认写 tests/evidence/test_report.{json,md}，运行前备份、运行后恢复）
    ev_paths = [os.path.join(ROOT, "tests/evidence/test_report.json"), os.path.join(ROOT, "tests/evidence/test_report.md")]
    ev_orig = {p: (open(p, "rb").read() if os.path.exists(p) else b"") for p in ev_paths}
    rc, out, err = run("aux_report_export", ["tests/report_export.py", "--label", "V2.0", "--repeat", "3", "--all-suites"], timeout=600)
    for p, b in ev_orig.items():
        if b:
            open(p, "wb").write(b)
    ok_rep = (rc == 0 and "已写出" in out and "合计 175 条" in out and "通过率 100.0%" in out
              and "ui_params 72" in out and "post_export 42" in out and "批量耗时：4/4 通过" in out)
    add("aux", "report_export.py --label V2.0 --repeat 3 --all-suites：全量 175 条通过、批量 4/4",
        ok_rep, "rc=%d tail=%s" % (rc, ((out.strip().splitlines() or [""])[-1])[:110]))

    # run_error_cases
    rc, out, err = run("aux_run_error_cases", ["post_export/run_error_cases.py", "--outdir", WORK_REL + "/error_demo"])
    add("aux", "run_error_cases.py 6/6 通过", rc == 0 and "演示结果：全部通过" in out, "rc=%d tail=%s" % (rc, (out.strip().splitlines() or [""])[-1]))

    # ---------------- 6. 异常用例直调 ----------------
    print("== 6. 异常用例直调 E-01~E-04 ==")
    cases = [
        ("E-01", "post_export/testcases/not_exists_res.json", "结果文件不存在", "E_FILE_NOT_FOUND", None),
        ("E-02", "post_export/testcases/bad_json.json", "JSON 格式损坏", "E_INVALID_JSON", None),
        ("E-03a", "post_export/testcases/ok_false.json", "ok=false", "E_TOP_LEVEL_NOT_OK", None),
        ("E-03b", "post_export/testcases/array_length_mismatch.json", "数组长度不一致", None, None),
        ("E-03c", "post_export/testcases/case_failed.json", "已跳过", "E_INVALID_LOAD_X", ["LC1.csv", "LC1_M.svg", "LC1_V.svg", "LC1_w.svg", "LC1_sigma.svg", "LC1_summary.txt"]),
        ("E-04", "post_export/testcases/missing_field.json", "缺少字段：sigma", None, None),
    ]
    for cid, resfile, needle, code, expect_files in cases:
        out_rel = WORK_REL + "/errors/" + cid
        outdir = os.path.join(ROOT, out_rel)
        rc, out, err = run("error_" + cid, ["post_export/post_export.py", "--res", resfile, "--outdir", out_rel])
        msg = err or out
        exists = os.path.isdir(outdir)
        files = sorted(os.listdir(outdir)) if exists else []
        ok = rc == 2 and needle in msg and "Traceback" not in msg and ("[错误]" in msg or "[警告]" in msg)
        if code:
            ok = ok and (code in msg)
        if expect_files:
            ok = ok and files == sorted(expect_files)
        else:
            ok = ok and not exists
        add("errors", "%s %s" % (cid, os.path.basename(resfile)), ok,
            "rc=%d dir=%s files=%d msg=%s" % (rc, exists, len(files), (msg.strip().splitlines() or [""])[0][:120]))

    # ---------------- 汇总 ----------------
    passed = sum(1 for c in checks if c["ok"])
    total = len(checks)
    failed = [c for c in checks if not c["ok"]]
    result = {
        "module": "post_export / docs/05",
        "task": "D7 终验：05 操作说明与 README 命令一致性 + 逐条实跑",
        "baseline_head": head,
        "main_baseline": main_baseline,
        "tag_v2_0": tag_v2,
        "python": sys.version.split()[0],
        "suite_summary": suite_summary,
        "shared_commands": shared_cmds,
        "checks_passed": passed,
        "checks_total": total,
        "fails": failed,
        "transcript_files": len([f for f in os.listdir(TR) if f.endswith(".txt")]),
        "checks": checks,
    }
    with io.open(os.path.join(EV, "verify_results.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("\n==== D7 终验：%d/%d checks passed ====" % (passed, total))
    if failed:
        for c in failed:
            print("  FAIL:", c["group"], c["name"], "|", c["detail"])
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
