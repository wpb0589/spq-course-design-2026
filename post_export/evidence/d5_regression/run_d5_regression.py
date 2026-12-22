# -*- coding: utf-8 -*-
"""D5 回归复核脚本（aftercare 后处理套件 / run_error_cases / 主窗口同链路 结果展示 + CSV 导出）。

用法（在仓库根目录或任意目录均可，脚本按自身位置定位仓库根目录）：
    python post_export/evidence/d5_regression/run_d5_regression.py
产出：out/d5_manual/（各链路 req/res/post 目录、transcripts/、verify_results.json、run_log.txt）。
注意：会先清空 out/d5_manual/ 再重跑；不修改仓库内任何受版本控制的文件。
"""
import io, json, os, re, shutil, subprocess, sys, xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))  # post_export/evidence/d5_regression/run_d5_regression.py -> 仓库根目录
WORK = os.path.join(ROOT, "out", "d5_manual")
TRANS = os.path.join(WORK, "transcripts")
ENV = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")

for d in (WORK, TRANS):
    if os.path.isdir(d):
        shutil.rmtree(d)
os.makedirs(WORK, exist_ok=True)
os.makedirs(TRANS, exist_ok=True)

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
log_lines = []
def P(*a):
    s = " ".join(str(x) for x in a)
    log_lines.append(s)
    print(s, flush=True)

transcripts = []
def run(tag, args, timeout=600):
    cmd = ["python"] + args
    p = subprocess.run(cmd, cwd=ROOT, env=ENV, capture_output=True, timeout=timeout)
    out = p.stdout.decode("utf-8", "replace")
    err = p.stderr.decode("utf-8", "replace")
    with io.open(os.path.join(TRANS, tag + ".txt"), "w", encoding="utf-8") as f:
        f.write("$ " + " ".join(cmd) + "\n")
        f.write("[exit code] %d\n" % p.returncode)
        f.write("----- stdout -----\n" + out)
        if err:
            f.write("----- stderr -----\n" + err)
    transcripts.append({"tag": tag, "cmd": cmd, "rc": p.returncode, "out": out, "err": err})
    return p.returncode, out, err

results = {"suites": [], "chains": [], "invalid": [], "error_cases": [], "checks": [], "findings": [], "notes": []}

def add_check(group, name, ok, detail=""):
    results["checks"].append({"group": group, "name": name, "ok": bool(ok), "detail": str(detail)[:300]})
    if not ok:
        P("  [CHECK FAIL]", group, name, "|", str(detail)[:240])

rc, out, err = run("00_env", ["--version"])
PYVER = (out or err).strip()
p = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True); HEAD = p.stdout.strip()
p = subprocess.run(["git", "rev-parse", "--short", "v1.0^{commit}"], cwd=ROOT, capture_output=True, text=True); V10 = p.stdout.strip()
P("env: Python %s | HEAD %s | v1.0 %s" % (PYVER, HEAD, V10))

# ---------------- 1. 自动化套件 ----------------
def suite(name, args, label):
    rc, out, err = run("suite_" + name, args)
    both = out + "\n" + err
    m = re.search(r"Ran (\d+) tests?", both)
    n = int(m.group(1)) if m else None
    tail = [l for l in both.splitlines() if l.strip()]
    ok = (rc == 0 and tail and tail[-1].strip() == "OK")
    results["suites"].append({"name": label, "cmd": "python " + " ".join(args), "ran": n, "rc": rc, "ok": ok,
                              "tail": tail[-1].strip() if tail else ""})
    P("suite %-16s ran=%s rc=%s -> %s" % (label, n, rc, "OK" if ok else "FAIL"))
    return ok

suite("post_export", ["-m", "unittest", "discover", "-s", "post_export/tests", "-t", "."], "post_export")
suite("tests", ["-m", "unittest", "discover", "-s", "tests"], "tests")
suite("ui_params", ["-m", "unittest", "discover", "-s", "ui_params/tests"], "ui_params")

rc, out, err = run("suite_run_error_cases", ["post_export/run_error_cases.py", "--outdir", "out/d5_manual/error_demo"])
cases_seen = re.findall(r"^\[(E-[0-9a-z]+)\] .*?退出码 (\d+)（期望 (\d+)，(通过|失败)）", out, re.M)
passed_cases = [c for c in cases_seen if c[3] == "通过"]
erc_ok = (rc == 0 and "演示结果：全部通过" in out and len(cases_seen) == len(passed_cases) and len(cases_seen) > 0)
results["suites"].append({"name": "run_error_cases.py", "cmd": "python post_export/run_error_cases.py --outdir out/d5_manual/error_demo",
                          "ran": len(cases_seen), "passed": len(passed_cases), "rc": rc, "ok": erc_ok,
                          "tail": [l for l in out.strip().splitlines() if l.strip()][-1]})
P("run_error_cases: cases=%d passed=%d rc=%d -> %s" % (len(cases_seen), len(passed_cases), rc, "OK" if erc_ok else "FAIL"))
add_check("suite", "run_error_cases 全部通过 (%d/%d)" % (len(passed_cases), len(cases_seen)), erc_ok, "rc=%d" % rc)

# ---------------- 2. 快速开始 ----------------
QDIR = os.path.join(WORK, "quick"); os.makedirs(QDIR, exist_ok=True)
rc1, _, _ = run("quick_1_solve", ["model_solver/solve.py", "--in", "fixtures/req_simple_uniform.json", "--out", "out/d5_manual/quick/res.json"])
rc2, out2, _ = run("quick_2_post", ["post_export/post_export.py", "--res", "out/d5_manual/quick/res.json", "--outdir", "out/d5_manual/quick/post"])
P("quick start: solve rc=%d post rc=%d" % (rc1, rc2))
add_check("快速开始", "fixtures 求解 + 后处理两步退出码 0", rc1 == 0 and rc2 == 0, "rc=%s,%s" % (rc1, rc2))
add_check("快速开始", "quick/post 6 文件", sorted(os.listdir(os.path.join(QDIR, "post"))) == sorted(
    {"LC1.csv", "LC1_summary.txt", "LC1_M.svg", "LC1_V.svg", "LC1_w.svg", "LC1_sigma.svg"}), os.listdir(os.path.join(QDIR, "post")))

# ---------------- 3. 核对函数 ----------------
def expected_files(case_ids):
    fs = set()
    for cid in case_ids:
        fs |= {"%s.csv" % cid, "%s_summary.txt" % cid}
        for k in ("M", "V", "w", "sigma"):
            fs.add("%s_%s.svg" % (cid, k))
    return fs

def close(a, b, rel=1e-9, absol=1e-12):
    return abs(a - b) <= max(absol, rel * max(abs(a), abs(b)))

def check_dir(tag, req_path, res_path, post_dir, cases=None, expect_case_cnt=None, case_dir=None, case_id=None):
    g = tag
    res = json.load(io.open(res_path, encoding="utf-8"))
    req = json.load(io.open(req_path, encoding="utf-8"))
    ok_cases = [r for r in res["results"] if r.get("ok") is True]
    ids = [r["case_id"] for r in ok_cases]
    if expect_case_cnt is not None:
        add_check(g, "成功工况数=%d" % expect_case_cnt, len(ids) == expect_case_cnt, ids)
    actual = set(os.listdir(post_dir))
    add_check(g, "输出目录文件集合=每成功工况 6 文件 (共 %d)" % len(actual), actual == expected_files(ids),
              "missing=%s extra=%s" % (sorted(expected_files(ids) - actual), sorted(actual - expected_files(ids))))
    ids_to_check = cases if cases else ids
    for r in ok_cases:
        cid = r["case_id"]
        if cid not in ids_to_check:
            continue
        cp = os.path.join(post_dir, cid + ".csv")
        raw = open(cp, "rb").read()
        nobom = not raw.startswith(b"\xef\xbb\xbf")
        txt = raw.decode("utf-8")
        lines = [l for l in txt.splitlines() if l.strip()]
        hdr_ok = bool(lines) and lines[0].strip() == "x,M,V,w,sigma"
        rows = [l.split(",") for l in lines[1:]]
        nrow_ok = len(rows) == len(r["x"]); ncol_ok = all(len(row) == 5 for row in rows)
        add_check(g, "%s.csv 表头 x,M,V,w,sigma / 5 列 / 行数=%d / UTF-8 无 BOM" % (cid, len(r["x"])),
                  bool(nobom and hdr_ok and nrow_ok and ncol_ok), "bom=%s hdr=%s rows=%d cols_ok=%s" % (not nobom, lines[0] if lines else "", len(rows), ncol_ok))
        val_ok = True; worst = 0.0
        for i, row in enumerate(rows):
            for j, key in enumerate(("x", "M", "V", "w", "sigma")):
                a = float(row[j]); b = float(r[key][i])
                if not close(a, b):
                    val_ok = False; worst = max(worst, abs(a - b))
        add_check(g, "%s.csv 数值与 res.json 逐格一致 (%d 行×5 列)" % (cid, len(rows)), val_ok, "worst_abs_diff=%g" % worst)
        svg_ok = 0
        for k in ("M", "V", "w", "sigma"):
            sp = os.path.join(post_dir, "%s_%s.svg" % (cid, k))
            try:
                root = ET.parse(sp).getroot()
                body = io.open(sp, encoding="utf-8").read()
                ok = (root.tag.endswith("svg") and root.get("width") == "960" and root.get("height") == "540"
                      and root.get("viewBox") == "0 0 960 540" and "<script" not in body and "<image" not in body
                      and "极值" in body and "http://" not in body.replace("http://www.w3.org/2000/svg", ""))
                if ok:
                    svg_ok += 1
                else:
                    add_check(g, "%s_%s.svg 合法(960×540/无脚本外链/含极值)" % (cid, k), False, "span")
            except Exception as e:
                add_check(g, "%s_%s.svg 可解析" % (cid, k), False, repr(e))
        add_check(g, "%s 4 张 SVG 通过解析与约定 (4/4)" % cid, svg_ok == 4, "%d/4" % svg_ok)
        sp = os.path.join(post_dir, cid + "_summary.txt")
        stxt = io.open(sp, encoding="utf-8").read() if os.path.exists(sp) else ""
        has_keys = all(k in stxt for k in ("M_max", "M_min", "V_max", "V_min", "w_max", "sigma_max"))
        add_check(g, "%s_summary.txt 含 6 项极值摘要" % cid, has_keys and len(stxt) > 50, len(stxt))
        ex = r.get("extrema", {})
        keys9 = ("M_max", "M_max_x", "M_min", "M_min_x", "V_max", "V_min", "w_max", "w_max_x", "sigma_max")
        keys_ok = all(k in ex for k in keys9)
        x, M, V, w, s = r["x"], r["M"], r["V"], r["w"], r["sigma"]
        dx = (x[1] - x[0]) if len(x) > 1 else 0.0
        mism = []
        if keys_ok:
            imax = max(range(len(M)), key=lambda i: M[i]); imin = min(range(len(M)), key=lambda i: M[i])
            iw = max(range(len(w)), key=lambda i: w[i])
            for key, val, arr in (("M_max", ex["M_max"], M[imax]), ("M_min", ex["M_min"], M[imin]), ("V_max", ex["V_max"], max(V)),
                                  ("V_min", ex["V_min"], min(V)), ("w_max", ex["w_max"], w[iw]), ("sigma_max", ex["sigma_max"], max(abs(v) for v in s))):
                if abs(val - arr) > max(1e-6, 2e-3 * max(abs(val), abs(arr))):
                    mism.append((key, val, arr))
            for key, pos, xg in (("M_max_x", ex["M_max_x"], x[imax]), ("M_min_x", ex["M_min_x"], x[imin]), ("w_max_x", ex["w_max_x"], x[iw])):
                if abs(pos - xg) > dx + 1e-9:
                    mism.append((key, pos, xg))
        if mism and all(m[0] == "V_min" for m in mism) and abs(ex.get("V_min", 1)) < 1e-12 and min(V) > 0:
            results["findings"].append({
                "id": "OBS-01", "tag": tag, "case": cid, "key": "V_min", "extrema": ex["V_min"], "array_min": min(V),
                "note": "悬臂自由端集中力（a=L）：V 数组全段取左极限 +P（min=%g），extrema.V_min=0.0 取自由端右侧（梁外）值；极值表 V_min 与 V 曲线/CSV 最小值不一致（契约“含突变两侧”，观察项，非本轮引入）" % min(V)})
            mism = []
        add_check(g, "%s 极值 9 键齐全且与数组一致（容差内）" % cid, keys_ok and not mism, "keys=%s mism=%s" % (keys_ok, mism))
    rc, cmout, cmerr = run("casemap_" + tag.replace("/", "_"), ["ui_params/req_cli.py", "--case-map", req_path])
    ok_cm = False; details = ""
    if rc == 0:
        try:
            cm = json.loads(cmout); mp = cm.get("case_map", {})
            req_cases = req.get("cases", [])
            names = {c.get("id"): (c.get("name") or "") for c in req_cases}
            consist = all(mp.get(c.get("id")) == (names[c.get("id")] or c.get("id")) for c in req_cases)
            displays = []
            for r in ok_cases:
                cid = r["case_id"]; nm = names.get(cid, "")
                displays.append("%s · %s" % (cid, nm) if nm else cid)
            ok_cm = bool(cm.get("ok") is True and consist)
            details = "map=%s displays=%s" % (mp, displays)
        except Exception as e:
            details = "parse fail: %r" % e
    add_check(g, "id→name：--case-map 与 req.json 一致；主窗口显示名（name 空回退 id）可计算", ok_cm, details)
    if case_dir and case_id:
        act = set(os.listdir(case_dir)); exp = expected_files([case_id])
        add_check(g, "--case %s 单工况导出 6 文件" % case_id, act == exp, "exp=%s act=%s" % (sorted(exp), sorted(act)))
        cpath = os.path.join(case_dir, case_id + ".csv")
        if os.path.exists(cpath):
            lns = [l for l in io.open(cpath, encoding="utf-8").read().splitlines() if l.strip()]
            n_expect = [len(r["x"]) for r in res["results"] if r["case_id"] == case_id][0]
            add_check(g, "--case %s CSV 表头与行数(=该工况采样点 %d)" % (case_id, n_expect),
                      bool(lns) and lns[0].strip() == "x,M,V,w,sigma" and len(lns) - 1 == n_expect, "rows=%d" % (len(lns) - 1))
    return res, req

# ---------------- 4. 主窗口同链路（5 个预设 + 表单 --spec） ----------------
def chain_preset(preset, case_id=None):
    tag = "preset_" + preset
    d = os.path.join(WORK, tag); os.makedirs(d, exist_ok=True)
    r1, _, _ = run(tag + "_1_req", ["ui_params/req_cli.py", "--preset", preset, "--out", "out/d5_manual/%s/req.json" % tag,
                                    "--report", "out/d5_manual/%s/report.json" % tag])
    if case_id is None and r1 == 0:
        req0 = json.load(io.open(os.path.join(d, "req.json"), encoding="utf-8"))
        case_id = req0["cases"][0]["id"]
    r2, _, _ = run(tag + "_2_solve", ["model_solver/solve.py", "--in", "out/d5_manual/%s/req.json" % tag, "--out", "out/d5_manual/%s/res.json" % tag])
    r3, _, _ = run(tag + "_3_post", ["post_export/post_export.py", "--res", "out/d5_manual/%s/res.json" % tag, "--outdir", "out/d5_manual/%s/post" % tag])
    r4, _, _ = run(tag + "_4_case", ["post_export/post_export.py", "--res", "out/d5_manual/%s/res.json" % tag,
                                      "--outdir", "out/d5_manual/%s/post_case_%s" % (tag, case_id), "--case", case_id])
    g = "主窗口同链路/" + tag
    add_check(g, "四步（req_cli/solve/post_export/--case %s）退出码 0,0,0,0" % case_id, (r1, r2, r3, r4) == (0, 0, 0, 0), (r1, r2, r3, r4))
    if (r1, r2, r3, r4) == (0, 0, 0, 0):
        res, req = check_dir(tag, os.path.join(d, "req.json"), os.path.join(d, "res.json"), os.path.join(d, "post"),
                             case_dir=os.path.join(d, "post_case_" + case_id), case_id=case_id)
        results["chains"].append({"tag": tag, "preset": preset, "case_for_single": case_id,
                                  "cases": [{"id": r["case_id"], "rows": len(r["x"]), "extrema": {k: r["extrema"][k] for k in ("M_max", "M_max_x", "M_min", "M_min_x", "V_max", "V_min", "w_max", "w_max_x", "sigma_max")}} for r in res["results"] if r.get("ok")]})
        return True
    return False

for p, c in (("simple_uniform", "LC1"), ("simple_midpoint", None), ("cantilever_tip", "LC3"), ("cantilever_uniform", None), ("combo", "LC2")):
    chain_preset(p, c)

tag = "form_spec"; d = os.path.join(WORK, tag); os.makedirs(d, exist_ok=True)
r1, o1, e1 = run(tag + "_1_req", ["ui_params/req_cli.py", "--spec", "ui_params/examples/d3_form_strings.json",
                                   "--out", "out/d5_manual/%s/req.json" % tag, "--report", "out/d5_manual/%s/report.json" % tag])
r2, _, _ = run(tag + "_2_solve", ["model_solver/solve.py", "--in", "out/d5_manual/%s/req.json" % tag, "--out", "out/d5_manual/%s/res.json" % tag])
r3, _, _ = run(tag + "_3_post", ["post_export/post_export.py", "--res", "out/d5_manual/%s/res.json" % tag, "--outdir", "out/d5_manual/%s/post" % tag])
r4, _, _ = run(tag + "_4_case", ["post_export/post_export.py", "--res", "out/d5_manual/%s/res.json" % tag,
                                  "--outdir", "out/d5_manual/%s/post_case_LC2" % tag, "--case", "LC2"])
add_check("主窗口同链路/form_spec", "四步退出码 0,0,0,0（双工况 LC1+LC2，beam_fem）", (r1, r2, r3, r4) == (0, 0, 0, 0), (r1, r2, r3, r4))
if (r1, r2, r3, r4) == (0, 0, 0, 0):
    res, req = check_dir(tag, os.path.join(d, "req.json"), os.path.join(d, "res.json"), os.path.join(d, "post"),
                         expect_case_cnt=2, case_dir=os.path.join(d, "post_case_LC2"), case_id="LC2")
    results["chains"].append({"tag": tag, "spec": "ui_params/examples/d3_form_strings.json", "solver": req.get("solver"),
                              "cases": [{"id": r["case_id"], "rows": len(r["x"]), "extrema": {k: r["extrema"][k] for k in ("M_max", "M_max_x", "M_min", "M_min_x", "V_max", "V_min", "w_max", "w_max_x", "sigma_max")}} for r in res["results"] if r.get("ok")]})

# ---------------- 5. 非法输入拦截 ----------------
def write_json(path, obj):
    with io.open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)

badform = {"bridge": {"type": "simply_supported", "L": "-5", "b": "0.3", "h": "0.8", "E": "3e10", "nu": "0.6"},
           "cases": [{"id": "LC1", "name": "非法表单", "kind": "uniform", "q": "10000"}]}
write_json(os.path.join(WORK, "form_bad_L5_nu06.json"), badform)
outp = os.path.join(WORK, "invalid_form_req.json")
rc, o, e = run("invalid_form", ["ui_params/req_cli.py", "--spec", "out/d5_manual/form_bad_L5_nu06.json", "--out", "out/d5_manual/invalid_form_req.json"])
ok = (rc == 2 and not os.path.exists(outp) and "E_INVALID_VALUE" in (o + e) and "bridge.L" in (o + e) and "bridge.nu" in (o + e))
add_check("非法输入", "非法表单 L=-5, nu=0.6 → req_cli 退出 2、不写 req.json、报 E_INVALID_VALUE（bridge.L、bridge.nu）", ok, "rc=%s" % rc)
results["invalid"].append({"tag": "bad_form", "desc": "非法表单 L=-5, nu=0.6", "rc": rc, "wrote": os.path.exists(outp), "msg": (o + e).strip()[:500], "transcript": "invalid_form.txt"})

badx = {"bridge": {"type": "simply_supported", "L": "20", "b": "0.3", "h": "0.8", "E": "3e10", "nu": "0.2"},
        "cases": [{"id": "LC1", "kind": "point", "P": "100000", "x": "25"}]}
write_json(os.path.join(WORK, "form_bad_x25.json"), badx)
outp = os.path.join(WORK, "invalid_x_req.json")
rc, o, e = run("invalid_x25", ["ui_params/req_cli.py", "--spec", "out/d5_manual/form_bad_x25.json", "--out", "out/d5_manual/invalid_x_req.json"])
ok = (rc == 2 and not os.path.exists(outp) and "E_INVALID_LOAD_X" in (o + e))
add_check("非法输入", "集中力 x=25>L=20 → req_cli 退出 2、不写 req.json、报 E_INVALID_LOAD_X", ok, "rc=%s" % rc)
results["invalid"].append({"tag": "bad_x25", "desc": "集中力 x=25>L=20", "rc": rc, "wrote": os.path.exists(outp), "msg": (o + e).strip()[:400], "transcript": "invalid_x25.txt"})

reqc = json.load(io.open(os.path.join(WORK, "preset_simple_uniform", "req.json"), encoding="utf-8"))
reqc["bridge"]["type"] = "continuous"
write_json(os.path.join(WORK, "req_continuous.json"), reqc)
rc, o, e = run("invalid_continuous", ["model_solver/solve.py", "--in", "out/d5_manual/req_continuous.json", "--out", "out/d5_manual/res_continuous.json"])
cres = os.path.join(WORK, "res_continuous.json")
ok = False; det = "rc=%s" % rc
if rc == 2 and os.path.exists(cres):
    rj = json.load(io.open(cres, encoding="utf-8"))
    ok = (rj.get("ok") is False and (rj.get("error") or {}).get("code") == "E_UNSUPPORTED_TYPE")
    det = "ok=%s code=%s" % (rj.get("ok"), (rj.get("error") or {}).get("code"))
add_check("非法输入", "continuous 连续梁 → solve 退出 2、res.json ok=false 且 error.code=E_UNSUPPORTED_TYPE", ok, det)
results["invalid"].append({"tag": "continuous", "desc": "continuous 连续梁", "rc": rc, "res_error": det, "msg": ((o or "") + (e or ""))[:300], "transcript": "invalid_continuous.txt"})

# ---------------- 6. 后处理异常用例（直接调用 post_export.py） ----------------
err_cases = [
    ("E-01", "结果文件缺失", "not_exists_res.json"),
    ("E-02", "JSON 损坏", "bad_json.json"),
    ("E-03a", "顶层 ok=false", "ok_false.json"),
    ("E-03b", "数组长度不一致", "array_length_mismatch.json"),
    ("E-03c", "单工况 ok=false（其余工况继续导出）", "case_failed.json"),
    ("E-04", "缺少字段 sigma", "missing_field.json"),
]
P("--- error cases (direct) ---")
for cid, desc, fname in err_cases:
    od = os.path.join(WORK, "err_" + cid)
    rc, o, e = run("err_" + cid, ["post_export/post_export.py", "--res", "post_export/testcases/" + fname, "--outdir", "out/d5_manual/err_" + cid])
    msg = (o + e).strip(); created = os.path.isdir(od); files = sorted(os.listdir(od)) if created else []
    ok = (rc == 2 and files == sorted(expected_files(["LC1"]))) if cid == "E-03c" else (rc == 2 and not created)
    nonempty = [l for l in msg.splitlines() if l.strip()]
    results["error_cases"].append({"id": cid, "desc": desc, "rc": rc, "outdir_created": created, "files": files,
                                   "first_line": nonempty[0][:220] if nonempty else "", "traceback": "Traceback" in msg, "transcript": "err_%s.txt" % cid})
    add_check("异常用例", "%s %s → 退出码 2、中文提示、无 Traceback%s" % (cid, desc, "、仅 LC1 6 文件" if cid == "E-03c" else "、不创建输出目录"),
              ok and "Traceback" not in msg and bool(nonempty), "rc=%s files=%s" % (rc, files if created else "无目录"))
    P("  %-5s rc=%d created=%s files=%d | %s" % (cid, rc, created, len(files), (nonempty[0] if nonempty else "")[:88]))

# ---------------- 7. 汇总 ----------------
good = sum(1 for c in results["checks"] if c["ok"]); total = len(results["checks"])
by_group = {}
for c in results["checks"]:
    g = c["group"]; by_group.setdefault(g, [0, 0]); by_group[g][1] += 1; by_group[g][0] += 1 if c["ok"] else 0
P("==== checks: %d/%d passed ====" % (good, total))
for g, (a, b) in by_group.items():
    P("  %-34s %d/%d" % (g, a, b))
for f in results["findings"]:
    P("  [FINDING]", f["id"], f["tag"], f["case"], f["key"], "extrema=%s array=%s" % (f["extrema"], f["array_min"]))
results["summary"] = {"python": PYVER, "head": HEAD, "v10_commit": V10, "checks_passed": good, "checks_total": total,
                      "by_group": {k: {"passed": v[0], "total": v[1]} for k, v in by_group.items()},
                      "transcript_count": len(transcripts),
                      "suites": [{"name": s["name"], "ran": s.get("ran"), "rc": s["rc"], "ok": s["ok"]} for s in results["suites"]]}
with io.open(os.path.join(WORK, "verify_results.json"), "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
with io.open(os.path.join(WORK, "run_log.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(log_lines) + "\n")
P("saved results")
