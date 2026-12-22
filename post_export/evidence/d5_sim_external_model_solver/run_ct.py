# -*- coding: utf-8 -*-
"""D5 模拟外组测试（王嘉程 → model_solver CLI，CT-006~CT-010）可复跑脚本。

身份与依据：以“模拟外组”（组内模拟外组测试，非真实第三方）身份，按 `model_solver/README.md`、
`docs/data_contract.md`、`docs/05_操作说明.md`、`solve.py --help` 与 CLI 中文提示判定期望；
不读 `model_solver/` 源码、不询问作者。

用法（任意目录均可，脚本按自身位置定位仓库根目录）：
    python post_export/evidence/d5_sim_external_model_solver/run_ct.py

产出（重建，全部可复跑）：
    <本目录>/inputs/      构造的 req.json 输入
    <本目录>/outputs/     关键输出 res.json（>100KB 的只存摘要 <tag>.summary.json）
    <本目录>/transcripts/ 每次调用的命令/退出码/stdout/stderr
    <本目录>/ct_results.json  结构化结果（summary + checks 逐项）
    out/d5_sim_ms/        工作目录（重跑前清空）
"""
import copy, io, json, os, shutil, subprocess, sys, time

ENV = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
EV = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(EV)))  # d5_sim_external_model_solver -> evidence -> post_export -> 仓库根目录
INP = os.path.join(EV, "inputs")
OUTS = os.path.join(EV, "outputs")
TR = os.path.join(EV, "transcripts")
WORK = os.path.join(ROOT, "out", "d5_sim_ms")
IN_REL = "post_export/evidence/d5_sim_external_model_solver/inputs"
OUT_REL = "out/d5_sim_ms/out"

for d in (WORK, INP, OUTS, TR):
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
os.makedirs(os.path.join(WORK, "out"), exist_ok=True)   # solve.py 不自动建 --out 父目录（README DC-12），测试工作目录预先建好

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
LINES = []
def P(*a):
    s = " ".join(str(x) for x in a)
    LINES.append(s)
    print(s, flush=True)

# ---------------------------------------------------------------- 基础数据与公式
L, B, H, E = 20.0, 0.3, 0.8, 3e10
I = B * H ** 3 / 12.0
W = B * H ** 2 / 6.0
EI = E * I
Q = 10000.0
P_MID = 100000.0
P_TIP = 50000.0
TOL = 1e-12 * max(L, 1.0)          # README §4.2：L=20 时为 2e-11 m
FX_U = json.load(io.open(os.path.join(ROOT, "fixtures", "req_simple_uniform.json"), encoding="utf-8"))
FX_M = json.load(io.open(os.path.join(ROOT, "fixtures", "req_simple_midpoint.json"), encoding="utf-8"))
FX_RU = json.load(io.open(os.path.join(ROOT, "fixtures", "res_simple_uniform.json"), encoding="utf-8"))
FX_RM = json.load(io.open(os.path.join(ROOT, "fixtures", "res_simple_midpoint.json"), encoding="utf-8"))

M_MAX_U, W_MAX_U = Q * L * L / 8.0, 5 * Q * L ** 4 / (384 * EI)
SIG_U, V_U = M_MAX_U / W, Q * L / 2.0
M_MAX_M, W_MAX_M = P_MID * L / 4.0, P_MID * L ** 3 / (48 * EI)
SIG_M = M_MAX_M / W
M_MIN_C, W_MAX_C, SIG_C = -P_TIP * L, P_TIP * L ** 3 / (3 * EI), P_TIP * L / W

def bridge(btype="simply_supported", **kw):
    b = {"type": btype, "L": L, "b": B, "h": H, "E": E, "nu": 0.2}
    b.update(kw)
    return b

def req(cases, solver="__absent__", meta="__absent__", btype="simply_supported", **bkw):
    r = {"schema_version": "1.0", "project": "SPQ-2026-G08 梁桥受力分析", "bridge": bridge(btype, **bkw), "cases": cases}
    if solver != "__absent__":
        r["solver"] = solver
    if meta != "__absent__":
        r["meta"] = meta
    return r

def point(cid="LC1", P=P_MID, x=10.0, **extra):
    c = {"id": cid, "kind": "point", "P": P, "x": x}
    c.update(extra)
    return c

def uniform(cid="LC1", q=Q, **extra):
    c = {"id": cid, "kind": "uniform", "q": q}
    c.update(extra)
    return c

def write_input(name, obj):
    path = os.path.join(INP, name + ".json")
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    return IN_REL + "/" + name + ".json"

def write_raw(name, text):
    path = os.path.join(INP, name + ".json")
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return IN_REL + "/" + name + ".json"

# ---------------------------------------------------------------- 执行与记录
TRANSCRIPTS = []
def run_solve(tag, in_rel, out_name=None, vtk=False, raw_args=None):
    out_rel = OUT_REL + "/" + (out_name or tag) + ".json"
    if raw_args is not None:
        args = ["model_solver/solve.py"] + raw_args
    else:
        args = ["model_solver/solve.py", "--in", in_rel, "--out", out_rel]
        if vtk:
            args += ["--vtk", OUT_REL + "/" + (out_name or tag) + ".vtk"]
    cmd = ["python"] + args
    t0 = time.time()
    p = subprocess.run(cmd, cwd=ROOT, env=ENV, capture_output=True, timeout=300)
    dt = time.time() - t0
    out = p.stdout.decode("utf-8", "replace")
    err = p.stderr.decode("utf-8", "replace")
    with io.open(os.path.join(TR, tag + ".txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("$ " + " ".join(cmd) + "\n[exit code] %d\n[elapsed] %.2fs\n----- stdout -----\n%s" % (p.returncode, dt, out))
        if err:
            f.write("----- stderr -----\n" + err)
    res = None
    out_abs = os.path.join(ROOT, out_rel)
    if os.path.exists(out_abs):
        try:
            res = json.load(io.open(out_abs, encoding="utf-8"))
        except Exception:
            res = None
        size = os.path.getsize(out_abs)
        if size <= 100 * 1024:
            shutil.copyfile(out_abs, os.path.join(OUTS, (out_name or tag) + ".json"))
            saved = "outputs/" + (out_name or tag) + ".json"
        else:
            sm = {"note": "res.json 超过 100KB，仅存摘要", "size_bytes": size}
            if res:
                sm["ok"] = res.get("ok")
                sm["error"] = res.get("error")
                sm["results"] = [{"case_id": r.get("case_id"), "ok": r.get("ok"), "n_points": len(r.get("x", [])),
                                  "extrema": r.get("extrema")} for r in res.get("results", [])]
            with io.open(os.path.join(OUTS, (out_name or tag) + ".summary.json"), "w", encoding="utf-8", newline="\n") as f:
                json.dump(sm, f, ensure_ascii=False, indent=1)
            saved = "outputs/" + (out_name or tag) + ".summary.json"
        os.remove(out_abs)
    else:
        saved = None
    rec = {"tag": tag, "cmd": " ".join(cmd), "rc": p.returncode, "stdout": out, "stderr": err, "elapsed_s": round(dt, 2),
           "res": res, "res_path": out_rel, "saved": saved, "vtk": (OUT_REL + "/" + (out_name or tag) + ".vtk") if vtk else None}
    TRANSCRIPTS.append(rec)
    return rec

CHECKS = []
def chk(ct, cid, name, ok, expect, actual, rec=None, evidence=None):
    cmd = rec["cmd"] if rec else ""
    chk_d = {"ct": ct, "id": cid, "name": name, "ok": bool(ok), "expect": expect, "actual": actual,
             "cmd": cmd, "rc": (rec["rc"] if rec else None),
             "transcript": ("transcripts/" + rec["tag"] + ".txt") if rec else "",
             "output": (rec["saved"] if rec else None) or evidence}
    CHECKS.append(chk_d)
    if not ok:
        P("  [FAIL]", cid, name, "| expect:", expect, "| actual:", actual)

def rel(a, b):
    return abs(a - b) / max(abs(b), 1e-300)

def close(a, b, r=1e-9, absol=1e-12):
    return abs(a - b) <= max(absol, r * max(abs(a), abs(b)))

def strip_elapsed(obj):
    if isinstance(obj, dict):
        return {k: strip_elapsed(v) for k, v in obj.items() if k != "elapsed_ms"}
    if isinstance(obj, list):
        return [strip_elapsed(v) for v in obj]
    return obj

def r0(rec):
    return rec["res"]["results"][0] if rec["res"] and rec["res"].get("results") else None

def top_err(rec):
    r = rec["res"] or {}
    return r.get("ok"), (r.get("error") or {}).get("code"), (r.get("error") or {}).get("message", ""), r.get("results")

def case_err(rec, i=0):
    rr = rec["res"]["results"][i]
    e = rr.get("error") or {}
    return rr.get("ok"), e.get("code"), e.get("message", ""), rr.get("case_id")

def max_abs(arr):
    return max(abs(v) for v in arr) if arr else 0.0

def meta_n(rec):
    rr = r0(rec)
    return None if rr is None else rr["meta"].get("n_points")

# ================================================================ CT-006
E1 = "README §3（analytic 输出与 fixtures/res_*.json 完全一致，仅 elapsed_ms 不同）；契约 §4 命令行入口"
rec = run_solve("ct006_fixture_uniform", "fixtures/req_simple_uniform.json")
rec_u = rec
ok = rec["rc"] == 0 and rec["res"] is not None and strip_elapsed(rec["res"]) == strip_elapsed(FX_RU)
chk("CT-006", "CT-006-01", "fixtures/req_simple_uniform.json → 退出码 0，res.json 与 fixtures/res_simple_uniform.json 逐字段一致（忽略 meta.elapsed_ms）",
    ok, "rc=0 且 deep-equal", "rc=%d, equal=%s" % (rec["rc"], rec["res"] is not None and strip_elapsed(rec["res"]) == strip_elapsed(FX_RU)), rec, E1)

rec = run_solve("ct006_fixture_midpoint", "fixtures/req_simple_midpoint.json")
ok = rec["rc"] == 0 and rec["res"] is not None and strip_elapsed(rec["res"]) == strip_elapsed(FX_RM)
chk("CT-006", "CT-006-02", "fixtures/req_simple_midpoint.json → 退出码 0，res.json 与 fixtures/res_simple_midpoint.json 逐字段一致（忽略 elapsed_ms）",
    ok, "rc=0 且 deep-equal", "rc=%d, equal=%s" % (rec["rc"], rec["res"] is not None and strip_elapsed(rec["res"]) == strip_elapsed(FX_RM)), rec, E1)

r = rec_u["res"]; rr = r["results"][0]; m = rr["meta"]
struct_ok = (r.get("schema_version") == "1.0" and r.get("ok") is True and r.get("bridge") == FX_U["bridge"]
             and list(r.keys()) == ["schema_version", "ok", "bridge", "results", "meta"]
             and r.get("meta", {}).get("generated_by") == "model_solver/solve.py" and r.get("meta", {}).get("contract_version") == "1.0"
             and rr.get("case_id") == "LC1" and rr.get("ok") is True
             and all(k in rr for k in ("x", "M", "V", "w", "sigma", "extrema", "meta"))
             and m.get("solver") == "analytic-stub-v0" and m.get("n_points") == 11 and m.get("warnings") == []
             and all(len(rr) == 11 for rr in [rr[k] for k in ("x", "M", "V", "w", "sigma")])
             and all(rr["x"][i] < rr["x"][i + 1] for i in range(10))
             and sorted(rr["extrema"].keys()) == sorted(["M_max", "M_max_x", "M_min", "M_min_x", "V_max", "V_min", "w_max", "w_max_x", "sigma_max"]))
chk("CT-006", "CT-006-03", "res.json 结构与契约/README 一致（顶层键、bridge 回显、meta.generated_by/contract_version、results[].meta.solver=analytic-stub-v0 等）",
    struct_ok, "契约 §3 约定 + README §3 表（meta.solver=analytic-stub-v0）",
    "keys=%s solver=%s n=%s" % (list(r.keys()), m.get("solver"), m.get("n_points")), rec_u, "契约 §3；README §3 方法表")

rec = run_solve("ct006_fixture_vtk", "fixtures/req_simple_uniform.json", vtk=True)
vtk_abs = os.path.join(ROOT, rec["vtk"])
vtxt = io.open(vtk_abs, encoding="utf-8").read() if os.path.exists(vtk_abs) else ""
vlines = vtxt.splitlines()
vok = (rec["rc"] == 0 and vtxt.startswith("# vtk DataFile Version 3.0") and "ASCII" in vlines
       and "DATASET UNSTRUCTURED_GRID" in vlines and "POINTS 11 float" in vlines)
chk("CT-006", "CT-006-04", "--vtk 生成 ASCII legacy VTK（文件头/ASCII/UNSTRUCTURED_GRID/POINTS 11 float），退出码 0",
    vok, "rc=0 且 VTK 头含协议行、点数=11", "rc=%d lines=%d head=%s" % (rec["rc"], len(vlines), vlines[:2]), rec, "README §3 用法；05 操作说明 §5.2")

sp_req = copy.deepcopy(FX_U); sp_req.pop("meta", None)
in_rel = write_input("ct006_space_cn_req", sp_req)
os.makedirs(os.path.join(WORK, "out", "请 求 目录"), exist_ok=True)
out_rel = "out/d5_sim_ms/out/请 求 目录/ct006_space_cn_res.json"
p = subprocess.run(["python", "model_solver/solve.py", "--in", in_rel, "--out", out_rel], cwd=ROOT, env=ENV, capture_output=True)
sp_res = json.load(io.open(os.path.join(ROOT, out_rel), encoding="utf-8")) if os.path.exists(os.path.join(ROOT, out_rel)) else None
with io.open(os.path.join(TR, "ct006_space_cn.txt"), "w", encoding="utf-8", newline="\n") as f:
    f.write("$ python model_solver/solve.py --in %s --out %s\n[exit code] %d\n----- stdout -----\n%s" % (in_rel, out_rel, p.returncode, p.stdout.decode("utf-8", "replace")))
sok = p.returncode == 0 and sp_res is not None and strip_elapsed(sp_res) == strip_elapsed(FX_RU)
rec_sp = {"tag": "ct006_space_cn", "cmd": "python model_solver/solve.py --in %s --out %s" % (in_rel, out_rel), "rc": p.returncode, "saved": None}
chk("CT-006", "CT-006-05", "目录/文件名含空格与中文（README DC-07）→ 退出码 0、正常写出 res.json 且与基线一致",
    sok, "rc=0 且结果与 fixture 一致", "rc=%d equal=%s" % (p.returncode, sp_res is not None and strip_elapsed(sp_res) == strip_elapsed(FX_RU)), rec_sp, "README §6 DC-07")

p = subprocess.run(["python", "model_solver/solve.py", "--help"], cwd=ROOT, env=ENV, capture_output=True)
h = p.stdout.decode("utf-8", "replace")
with io.open(os.path.join(TR, "ct006_help.txt"), "w", encoding="utf-8", newline="\n") as f:
    f.write("$ python model_solver/solve.py --help\n[exit code] %d\n----- stdout -----\n%s" % (p.returncode, h))
chk("CT-006", "CT-006-06", "solve.py --help 退出码 0，列出 --in/--out/--vtk（与契约 §4 命令行一致）",
    p.returncode == 0 and all(k in h for k in ("--in", "--out", "--vtk")), "rc=0 且含 --in/--out/--vtk", "rc=%d" % p.returncode,
    {"tag": "ct006_help", "cmd": "python model_solver/solve.py --help", "rc": p.returncode, "saved": None}, "契约 §4；model_solver/README §3")

p = subprocess.run(["python", "model_solver/solve.py"], cwd=ROOT, env=ENV, capture_output=True)
err = p.stderr.decode("utf-8", "replace")
with io.open(os.path.join(TR, "ct006_noargs.txt"), "w", encoding="utf-8", newline="\n") as f:
    f.write("$ python model_solver/solve.py\n[exit code] %d\n----- stderr -----\n%s" % (p.returncode, err))
chk("CT-006", "CT-006-07", "缺少必填参数（无 --in/--out）→ argparse 退出码 2 并打印 usage 提示",
    p.returncode == 2 and "usage:" in err and "--in" in err, "rc=2 且 stderr 含 usage/--in", "rc=%d" % p.returncode,
    {"tag": "ct006_noargs", "cmd": "python model_solver/solve.py", "rc": p.returncode, "saved": None}, "--help 标注 required")

# ================================================================ CT-007
fem_v001 = req([uniform("LC1", Q)], solver={"method": "beam_fem", "n_points": 101})
in_rel = write_input("ct007_fem_v001", fem_v001)
rec = run_solve("ct007_fem_v001", in_rel)
rr = r0(rec); m = rr["meta"] if rr else {}
fem = m.get("fem", {})
ok = (rec["rc"] == 0 and m.get("solver") == "beam-fem-eb2-v1" and m.get("n_points") == 101
      and fem.get("element") == "EB2-Hermite" and fem.get("n_elements") == 32 and fem.get("n_nodes") == 33 and fem.get("n_dofs") == 66
      and len(rr["x"]) == 101 and rr.get("ok") is True and "extrema" in rr)
chk("CT-007", "CT-007-01", "beam_fem V-001（q=10000, n_points=101）→ 退出码 0；meta.solver=beam-fem-eb2-v1；fem 网格 32 单元/33 节点/66 自由度；数组长 101",
    ok, "rc=0; solver=beam-fem-eb2-v1; EB2-Hermite/32/33/66", "rc=%d solver=%s fem=%s n=%d" % (rec["rc"], m.get("solver"), {k: fem.get(k) for k in ("element", "n_elements", "n_nodes", "n_dofs")}, len(rr["x"]) if rr else -1), rec, "README §3 方法表、§4.3/§4.5")

EXP_ERR_KEYS = ["reference", "grid", "max_abs_err_w", "rel_err_w", "max_abs_err_M", "rel_err_M", "max_abs_err_V", "rel_err_V",
                "max_abs_err_sigma", "rel_err_sigma", "abs_err_w_max", "rel_err_w_max", "abs_err_M_max", "rel_err_M_max",
                "abs_err_M_min", "abs_err_V_extrema", "rel_err_V_extrema", "abs_err_sigma_max", "rel_err_sigma_max",
                "abs_err_M_max_x", "abs_err_w_max_x"]
er = m.get("error", {})
conv = m.get("convergence", [])
ok = (er.get("reference") == "analytic" and er.get("grid") == "n_points" and all(k in er for k in EXP_ERR_KEYS)
      and len(conv) == 6 and [c.get("n_elements") for c in conv] == [2, 4, 8, 16, 32, 64]
      and all(("rel_err_w" in c and "h_max" in c and "n_nodes" in c) for c in conv))
chk("CT-007", "CT-007-02", "beam_fem meta.error 21 个误差字段齐全（reference=analytic, grid=n_points）、convergence 6 行（2/4/8/16/32/64 单元）",
    ok, "README §4.5 示例字段齐全", "err_keys=%d convergence=%s missing=%s" % (len(er), [c.get("n_elements") for c in conv], [k for k in EXP_ERR_KEYS if k not in er]), rec, "README §4.5")

ex = rr["extrema"]
bound_ok = (er["rel_err_V"] <= 6e-12 and er["rel_err_M"] <= 6e-12 and er["rel_err_sigma"] <= 6e-12
            and er["rel_err_M_max"] <= 6e-12 and er["rel_err_sigma_max"] <= 6e-12 and er["rel_err_V_extrema"] <= 6e-12
            and er["rel_err_w_max"] <= 6e-12
            and 1.85e-7 <= er["rel_err_w"] <= 1.95e-7)          # README §5：rel_err_w=1.901e-7，不受上界约束
ext_ok = (close(ex["M_max"], M_MAX_U, 6e-12) and close(ex["w_max"], W_MAX_U, 6e-12) and close(ex["sigma_max"], SIG_U, 6e-12)
          and close(ex["V_max"], V_U, 6e-12) and close(ex["V_min"], -V_U, 6e-12) and abs(ex["M_min"]) <= 1e-6)
chk("CT-007", "CT-007-03", "V-001 FEM 误差满足 README §5 上界（点态/极值相对误差 ≤ 6e-12；rel_err_w≈1.901e-7），极值对理论式 qL²/8、5qL⁴/(384EI)、qL/2",
    bound_ok and ext_ok, "rel_err_{M,V,sigma,M_max,sigma_max,V_extrema,w_max} ≤ 6e-12；rel_err_w≈1.901e-7；极值相对误差 ≤ 6e-12",
    "rel_err_w=%.4g rel_err_M=%.3g rel_err_V=%.3g rel_err_sigma=%.3g rel_err_M_max=%.3g rel_err_sigma_max=%.3g rel_err_V_extrema=%.3g rel_err_w_max=%.3g | ext_ok=%s" % (
        er["rel_err_w"], er["rel_err_M"], er["rel_err_V"], er["rel_err_sigma"], er["rel_err_M_max"], er["rel_err_sigma_max"], er["rel_err_V_extrema"], er["rel_err_w_max"], ext_ok), rec, "README §5 表")

exp_conv = [0.01250, 7.813e-4, 4.883e-5, 3.042e-6, 1.901e-7, 1.188e-8]
conv_ok = all(abs(c["rel_err_w"] - v) <= 0.02 * v for c, v in zip(conv, exp_conv))
h_ok = all(close(c["h_max"], h, 1e-9) for c, h in zip(conv, [10, 5, 2.5, 1.25, 0.625, 0.3125]))
orders = [(-(conv[i + 1]["rel_err_w"] / conv[i]["rel_err_w"])) for i in range(len(conv) - 1)]
import math
ps = [math.log(conv[i]["rel_err_w"] / conv[i + 1]["rel_err_w"], 2) for i in range(len(conv) - 1)]
order_ok = all(3.9 <= p <= 4.1 for p in ps)
chk("CT-007", "CT-007-04", "V-001 单元加密收敛表与 README §5 一致（rel_err_w 6 行、h_max 10~0.3125、误差阶 p≈4.00）",
    conv_ok and h_ok and order_ok, "README §5 收敛表：1.250e-2 / 7.813e-4 / 4.883e-5 / 3.042e-6 / 1.901e-7 / 1.188e-8，p=4.00",
    "rel_err_w=%s p=%s" % (["%.3e" % c["rel_err_w"] for c in conv], ["%.2f" % p for p in ps]), rec, "README §5 收敛表")

fem_v002 = copy.deepcopy(FX_M); fem_v002["solver"] = {"method": "beam_fem", "n_points": 101}
rec = run_solve("ct007_fem_v002", write_input("ct007_fem_v002", fem_v002))
rr = r0(rec); er = rr["meta"]["error"]; ex = rr["extrema"]
b2 = (er["rel_err_w"] <= 8e-12 and 3.0e-12 <= er["rel_err_w"] <= 3.6e-12 and er["rel_err_V"] <= 8e-12 and er["rel_err_V_extrema"] <= 8e-12
      and er["rel_err_M"] <= 8e-12 and er["rel_err_sigma"] <= 8e-12 and er["rel_err_M_max"] <= 8e-12 and er["rel_err_sigma_max"] <= 8e-12)
e2 = (close(ex["M_max"], M_MAX_M, 8e-12) and close(ex["w_max"], W_MAX_M, 8e-12) and close(ex["sigma_max"], SIG_M, 8e-12)
      and close(ex["V_max"], P_MID / 2, 8e-12) and close(ex["V_min"], -P_MID / 2, 8e-12) and abs(ex["M_min"]) <= 1e-6)
chk("CT-007", "CT-007-05", "V-002 FEM（跨中集中力 P=100kN，101 点）→ 退出码 0；rel_err_w≈3.31e-12、内力/应力/极值 ≤ 8e-12；极值对 PL/4、PL³/(48EI)",
    rec["rc"] == 0 and rr["meta"].get("solver") == "beam-fem-eb2-v1" and b2 and e2,
    "rel_err_w≈3.313e-12；rel_err_{M,V,sigma,...} ≤ 8e-12；extrema 对理论 ≤ 8e-12",
    "rc=%d rel_err_w=%.4g rel_err_V=%.4g rel_err_V_extrema=%.4g rel_err_M_max=%.3g rel_err_sigma_max=%.3g ext_ok=%s" % (
        rec["rc"], er["rel_err_w"], er["rel_err_V"], er["rel_err_V_extrema"], er["rel_err_M_max"], er["rel_err_sigma_max"], e2), rec, "README §5 表（V-002 行）、DC-05")

fem_v003 = req([point("LC3", P_TIP, 20.0)], solver={"method": "beam_fem", "n_points": 101}, btype="cantilever")
rec = run_solve("ct007_fem_v003", write_input("ct007_fem_v003", fem_v003))
rr = r0(rec); er = rr["meta"]["error"]; ex = rr["extrema"]
b3 = (er["rel_err_w"] <= 6e-11 and er["rel_err_w"] <= 3.0e-11 and er["rel_err_V"] <= 6e-11 and er["rel_err_V_extrema"] <= 6e-11
      and er["rel_err_M"] <= 6e-11 and er["rel_err_sigma"] <= 6e-11 and er["rel_err_sigma_max"] <= 3.0e-11
      and 2.0e-11 <= er["rel_err_w"] <= 2.6e-11 and 2.7e-11 <= er["rel_err_sigma_max"] <= 3.2e-11)
e3 = (close(ex["M_min"], M_MIN_C, 6e-11) and close(ex["w_max"], W_MAX_C, 6e-11) and close(ex["sigma_max"], SIG_C, 6e-11)
      and close(ex["V_max"], P_TIP, 6e-11) and abs(ex["M_max"]) <= 1e-6 and abs(ex["V_min"]) <= 1e-6)
chk("CT-007", "CT-007-06", "V-003 FEM（悬臂自由端集中力 P=50kN，101 点）→ 退出码 0；rel_err_w≈2.35e-11、rel_err_sigma_max≈2.95e-11；非零理论极值 ≤ 6e-11、零值项绝对误差 ≤ 1e-6",
    rec["rc"] == 0 and rr["meta"].get("solver") == "beam-fem-eb2-v1" and b3 and e3,
    "rel_err_w≈2.351e-11; rel_err_sigma_max≈2.95e-11; rel_err_V ≤ 6e-11; |M_max|,|V_min| ≤ 1e-6",
    "rc=%d rel_err_w=%.4g rel_err_sigma_max=%.4g rel_err_V=%.4g rel_err_V_extrema=%.4g M_max=%.3g V_min=%.3g ext_ok=%s" % (
        rec["rc"], er["rel_err_w"], er["rel_err_sigma_max"], er["rel_err_V"], er["rel_err_V_extrema"], ex["M_max"], ex["V_min"], e3), rec, "README §5 表（V-003 行）、DC-06")

ana_v003 = req([point("LC3", P_TIP, 20.0)], solver={"method": "analytic", "n_points": 101}, btype="cantilever")
rec = run_solve("ct007_analytic_v003", write_input("ct007_analytic_v003", ana_v003))
rr = r0(rec); ex = rr["extrema"]
a3 = (close(ex["M_min"], -P_TIP * L, 1e-12) and abs(ex["M_min_x"]) <= 1e-12 and close(ex["w_max"], W_MAX_C, 1e-9)
      and close(ex["w_max_x"], L, 1e-9) and close(ex["sigma_max"], SIG_C, 1e-9) and close(ex["V_max"], P_TIP, 1e-12)
      and ex["V_min"] == 0.0 and ex["M_max"] == 0.0)
chk("CT-007", "CT-007-07", "V-003 analytic（README DC-03）：M_min=-PL=-1.0e6 @0、w_max=PL³/(3EI)=0.347222 @20、sigma_max=PL/W=31.25 MPa、V_max=P、V_min=0、M_max=0",
    rec["rc"] == 0 and a3, "README DC-03 期望值", "rc=%d extrema=%s" % (rec["rc"], {k: (round(v, 9) if isinstance(v, float) else v) for k, v in ex.items()}), rec, "README §6 DC-03")

p = subprocess.run(["python", "model_solver/verify_convergence.py", "--out", "out/d5_sim_ms/out/verification_report.json"], cwd=ROOT, env=ENV, capture_output=True)
o = p.stdout.decode("utf-8", "replace")
with io.open(os.path.join(TR, "ct007_verify_convergence.txt"), "w", encoding="utf-8", newline="\n") as f:
    f.write("$ python model_solver/verify_convergence.py --out out/d5_sim_ms/out/verification_report.json\n[exit code] %d\n----- stdout -----\n%s" % (p.returncode, o[:3000]))
newp = os.path.join(ROOT, "out/d5_sim_ms/out/verification_report.json")
same = os.path.exists(newp) and io.open(newp, "rb").read() == io.open(os.path.join(ROOT, "model_solver/verification_report.json"), "rb").read()
chk("CT-007", "CT-007-08", "verify_convergence.py --out … 退出码 0，生成报告与 model_solver/verification_report.json 逐字节一致（README §5“重跑须逐字段一致”）",
    p.returncode == 0 and same, "rc=0 且报告一致", "rc=%d identical=%s" % (p.returncode, same),
    {"tag": "ct007_verify_convergence", "cmd": "python model_solver/verify_convergence.py --out out/d5_sim_ms/out/verification_report.json", "rc": p.returncode, "saved": None}, "README §5")

fem5 = req([uniform("LC1", Q)], solver={"method": "beam_fem", "n_points": 5})
rec = run_solve("ct007_fem_n5", write_input("ct007_fem_n5", fem5))
rr = r0(rec); ex = rr["extrema"] if rr else {}
ok = (rec["rc"] == 0 and len(rr["x"]) == 5 and rr["meta"].get("n_points") == 5
      and close(ex["M_max"], M_MAX_U, 6e-12) and close(ex["w_max"], W_MAX_U, 6e-12))
chk("CT-007", "CT-007-09", "beam_fem + n_points=5 → 退出码 0；采样数组长 5；精确极值与 101 点一致（M_max=qL²/8、w_max=5qL⁴/(384EI)，误差 ≤ 6e-12）",
    ok, "len(x)=5；M_max/w_max 相对理论 ≤ 6e-12", "rc=%d n=%d M_max=%.6g w_max=%.9g" % (rec["rc"], len(rr["x"]) if rr else -1, ex.get("M_max", 0), ex.get("w_max", 0)), rec, "README §3 n_points、§4.4 极值精确求取")

# ================================================================ CT-008
valid_n = [5, 6, 11, 101, 10001]
for n in valid_n:
    r = req([uniform("LC1", Q)], solver={"method": "analytic", "n_points": n})
    rec = run_solve("ct008_n%d" % n, write_input("ct008_n%d" % n, r))
    rr = r0(rec); x = rr["x"] if rr else []
    ok = (rec["rc"] == 0 and len(x) == n and rr["meta"].get("n_points") == n and x[0] == 0.0 and close(x[-1], L, 1e-12)
          and all(close(len(rr[k]), n, 0) for k in ("M", "V", "w", "sigma"))
          and all(close(x[i], L * i / (n - 1), 1e-12, 1e-12) for i in (1, n // 2, n - 2))
          and all(rr["x"][i] < rr["x"][i + 1] for i in range(0, n - 1, max(1, (n - 1) // 50)))
          and all(close(rr["M"][i], Q * x[i] * (L - x[i]) / 2.0, 1e-9) for i in range(0, n, max(1, n // 20)))
          and close(rr["extrema"]["M_max"], M_MAX_U, 1e-12) and close(rr["extrema"]["w_max"], W_MAX_U, 1e-12))
    chk("CT-008", "CT-008-n%d" % n, "n_points=%d（合法）→ 退出码 0；len(x)=%d、x 等距含 0/L（步长 L/(n-1)）；M(x)=q·x(L−x)/2 抽样一致；极值不变" % (n, n),
        ok, "rc=0; len=%d; x[0]=0, x[-1]=20, 等距；M_max=5e5, w_max=5.425e-2" % n,
        "rc=%d len=%d dx=%.6g M_max=%s" % (rec["rc"], len(x), (x[1] - x[0]) if len(x) > 1 else -1, rr["extrema"]["M_max"] if rr else None), rec,
        "README §3（5~10001，[0,L] 等距含端点）；契约 §2 solver.n_points")

def n_of(rec):
    rr = r0(rec)
    return len(rr["x"]) if rr else None

cases = [("solver 省略", req([uniform("LC1", Q)])),
         ("solver: null", req([uniform("LC1", Q)], solver=None)),
         ("solver.method=beam_fem 但省略 n_points", req([uniform("LC1", Q)], solver={"method": "beam_fem"})),
         ("solver.n_points=101 显式", req([uniform("LC1", Q)], solver={"method": "analytic", "n_points": 101}))]
for i, (desc, r) in enumerate(cases, 1):
    rec = run_solve("ct008_default_%d" % i, write_input("ct008_default_%d" % i, r))
    rr = r0(rec)
    ok = (rec["rc"] == 0 and n_of(rec) == 101 and rr["meta"].get("n_points") == 101
          and (i != 3 or rr["meta"].get("solver") == "beam-fem-eb2-v1")
          and (i != 1 or rr["meta"].get("solver") == "analytic-stub-v0"))
    chk("CT-008", "CT-008-default-%d" % i, "%s → 退出码 0；n_points 缺省取 101（契约缺省 101）" % desc,
        ok, "rc=0; len(x)=101; meta.n_points=101", "rc=%d n=%s solver=%s" % (rec["rc"], n_of(rec), rr["meta"].get("solver") if rr else None), rec, "契约 §2（n_points 缺省 101）；README §3")

for i, n in enumerate([4, 10002, 0, -5, 3.5, "101", True, None, 11.0], 1):
    r = req([uniform("LC1", Q)], solver={"method": "analytic", "n_points": n})
    rec = run_solve("ct008_bad_%d" % i, write_input("ct008_bad_%d" % i, r))
    okv, code, msg, results = top_err(rec)
    ok = rec["rc"] == 2 and okv is False and code == "E_INVALID_VALUE" and results == [] and ("n_points" in msg or "点数" in msg or "采样" in msg)
    chk("CT-008", "CT-008-bad-%d" % i, "n_points=%r（非法）→ 退出码 2、顶层 ok=false、error.code=E_INVALID_VALUE、results=[]" % (n,),
        ok, "rc=2; top E_INVALID_VALUE; results=[]", "rc=%d ok=%s code=%s msg=%s results=%s" % (rec["rc"], okv, code, msg[:60], results), rec, "契约 §2（integer 5~10001）；README §3；STRICT_CHECK_DIFF §2.3（11.0/true/\"11\" 拒绝）")

r = req([uniform("LC1", Q)], solver={"method": "analytic", "n_points": 5})
rec = run_solve("ct008_n5_values", write_input("ct008_n5_values", r))
rr = r0(rec)
exp_x = [0.0, 5.0, 10.0, 15.0, 20.0]
exp_M = [Q * xi * (L - xi) / 2.0 for xi in exp_x]
exp_V = [Q * (L / 2 - xi) for xi in exp_x]
exp_w = [Q * xi * (L ** 3 - 2 * L * xi ** 2 + xi ** 3) / (24 * EI) for xi in exp_x]
ok = (rec["rc"] == 0 and all(close(a, b, 1e-9) for a, b in zip(rr["x"], exp_x)) and all(close(a, b, 1e-9) for a, b in zip(rr["M"], exp_M))
      and all(close(a, b, 1e-9) for a, b in zip(rr["V"], exp_V)) and all(close(a, b, 1e-9) for a, b in zip(rr["w"], exp_w))
      and all(close(a / W, b, 1e-9) for a, b in zip(rr["M"], rr["sigma"])))
chk("CT-008", "CT-008-n5-values", "n_points=5 采样点解析值逐点核对：x=[0,5,10,15,20]，M、V、w、σ=M/W 与闭式解一致（相对 1e-9）",
    ok, "5 点×4 量与闭式解一致", "x=%s M=%s" % (rr["x"], [round(v, 3) for v in rr["M"]]), rec, "契约 §1 理论校核基准（V-001）")

r = req([uniform("LC1", Q)], solver={"method": "analytic", "n_points": 10001})
rec = run_solve("ct008_n10001_grid", write_input("ct008_n10001_grid", r))
rr = r0(rec); x = rr["x"]
ok = (rec["rc"] == 0 and len(x) == 10001 and close(x[1] - x[0], 0.002, 1e-9) and close(x[-1] - x[-2], 0.002, 1e-9)
      and close(x[-1], 20.0, 1e-12) and rec["elapsed_s"] <= 10.0)
chk("CT-008", "CT-008-n10001-grid", "n_points=10001（上限）→ 退出码 0；步长 0.002、末点 20；用时 ≤ 10 s（实测 %.2f s）" % rec["elapsed_s"],
    ok, "len=10001; dx=0.002; 用时 ≤ 10s", "len=%d dx=%.6g elapsed=%.2fs" % (len(x), x[1] - x[0], rec["elapsed_s"]), rec, "README §3（上限 10001）")

# ================================================================ CT-009
def zeros_ok(rr):
    return all(max_abs(rr[k]) <= 1e-15 for k in ("M", "V", "w", "sigma")) and all(abs(v) <= 1e-15 for v in rr["extrema"].values())

for tag, btype, x, desc in [("ct009_sp_x0", "simply_supported", 0.0, "简支 x=0（左支座）"),
                            ("ct009_sp_xL", "simply_supported", 20.0, "简支 x=L（右支座）"),
                            ("ct009_sp_tol_in", "simply_supported", 1e-11, "简支 x=1e-11（≤ 容差 2e-11）"),
                            ("ct009_sp_tol_eq", "simply_supported", 2e-11, "简支 x=2e-11（= 容差，不超过）"),
                            ("ct009_cv_x0", "cantilever", 0.0, "悬臂 x=0（固端）"),
                            ("ct009_cv_tol_in", "cantilever", 1e-11, "悬臂 x=1e-11（距固端 ≤ 容差）")]:
    r = req([point("LC1", P_MID if btype == "simply_supported" else P_TIP, x)], solver={"method": "analytic", "n_points": 11}, btype=btype)
    rec = run_solve(tag, write_input(tag, r))
    rr = r0(rec)
    ok = rec["rc"] == 0 and rr and rr["ok"] is True and zeros_ok(rr) and len(rr["x"]) == 11
    chk("CT-009", tag.upper().replace("CT009_", "CT-009-"), "%s → 退出码 0，按“荷载直接作用于支座/端节点”处理：M/V/w/σ 全 0、extrema 全 0" % desc,
        ok, "rc=0; 数组与 extrema 全 0", "rc=%d ok=%s max|M|=%.3g max|V|=%.3g max|w|=%.3g" % (rec["rc"], rr and rr["ok"], max_abs(rr["M"]) if rr else -1, max_abs(rr["V"]) if rr else -1, max_abs(rr["w"]) if rr else -1), rec, "README §4.2（support_tol=2e-11；支座/端节点按零内力零变形）；§3（x=0 简支/悬臂约定）")

# 刚超出容差：简支 x=2.1e-11（README §4.2 示例）
def sp_point_analytic(x, name, P=P_MID, n=11):
    r = req([point("LC1", P, x)], solver={"method": "analytic", "n_points": n})
    return run_solve(name, write_input(name, r))
rec = sp_point_analytic(2.1e-11, "ct009_sp_just_out"); rr = r0(rec); ex = rr["extrema"] if rr else {}
x = 2.1e-11; b_arm = L - x
exp_Mmax = P_MID * x * b_arm / L; exp_R1 = P_MID * b_arm / L; exp_R2 = P_MID * x / L
ok = (rec["rc"] == 0 and ex and rel(ex["M_max"], exp_Mmax) <= 1e-6 and rel(ex["V_max"], exp_R1) <= 1e-9
      and rel(ex["V_min"], -exp_R2) <= 1e-9 and ex["w_max"] >= 0 and ex["w_max"] <= 1e-9 and ex["M_max_x"] <= 2.1e-11 + 1e-12)
chk("CT-009", "CT-009-sp-just-out", "简支 x=2.1e-11（刚超出容差 2e-11）→ 退出码 0，按偏心荷载计算：M_max≈P·x(L−x)/L=2.1e-6 N·m、V_max≈P(L−x)/L、V_min≈−P·x/L（相对 1e-6/1e-9）",
    ok, "rc=0; M_max=2.1e-6; V_max≈1e5; V_min≈-1.05e-7; w_max∈[0,1e-9]", "rc=%d M_max=%.4g V_max=%.12g V_min=%.4g w_max=%.3g" % (rec["rc"], ex["M_max"], ex["V_max"], ex["V_min"], ex["w_max"]), rec, "README §4.2（超出容差保持原值按偏心荷载；示例 x=2.1e-11）")

fem_o = req([point("LC1", P_MID, 2.1e-11)], solver={"method": "beam_fem", "n_points": 11})
rec = run_solve("ct009_sp_just_out_fem", write_input("ct009_sp_just_out_fem", fem_o)); rr = r0(rec); er = rr["meta"]["error"]; exf = rr["extrema"]
ok = (rec["rc"] == 0 and abs(exf["M_max"] - exp_Mmax) <= 1e-9 and abs(exf["w_max"] - 0.0) <= 1e-9
      and er["max_abs_err_M"] <= 1e-9 and er["rel_err_M"] <= 1e-3 and abs(exf["V_max"] - exp_R1) <= 1e-3)
chk("CT-009", "CT-009-sp-just-out-fem", "简支 x=2.1e-11 + beam_fem → 退出码 0；FEM 与解析极值绝对差 ≤ 1e-9，meta.error.max_abs_err_M ≤ 1e-9（README §4.2 所述极小 x 的归一尺度放大不误判为错误）",
    ok, "rc=0; |ΔM_max| ≤ 1e-9; max_abs_err_M ≤ 1e-9; rel_err_M ≤ 1e-3",
    "rc=%d M_max_fem=%.4g rel_err_M=%.3g max_abs_err_M=%.3g" % (rec["rc"], exf["M_max"], er["rel_err_M"], er["max_abs_err_M"]), rec, "README §4.2 注（2.1e-11 示例、meta.error 归一说明）")

x = 1e-9
rec = sp_point_analytic(x, "ct009_sp_x1e9"); rr = r0(rec); ex = rr["extrema"]
exp_Mmax = P_MID * x * (L - x) / L; exp_R1 = P_MID * (L - x) / L; exp_R2 = P_MID * x / L
ok = (rec["rc"] == 0 and rel(ex["M_max"], exp_Mmax) <= 1e-6 and rel(ex["V_max"], exp_R1) <= 1e-9
      and rel(ex["V_min"], -exp_R2) <= 1e-9 and abs(ex["M_min"]) <= 1e-12 and ex["w_max"] > 0 and ex["w_max"] < 1e-9)
chk("CT-009", "CT-009-sp-x1e-9", "简支 x=1e-9（明显超出容差）→ 退出码 0；M_max≈1.0e-4 N·m、V_max≈99999.999995 N、V_min≈−5e-6 N（相对 1e-6/1e-9），w_max>0",
    ok, "rc=0; M_max≈1e-4; V_max≈1e5; V_min≈-5e-6; w_max∈(0,1e-9)", "rc=%d M_max=%.6g V_max=%.12g V_min=%.4g w_max=%.3g" % (rec["rc"], ex["M_max"], ex["V_max"], ex["V_min"], ex["w_max"]), rec, "契约 §1 理论式；README §4.2")

x = 1e-9
r9 = req([point("LC1", P_MID, x)], solver={"method": "beam_fem", "n_points": 11})
rec = run_solve("ct009_sp_x1e9_fem", write_input("ct009_sp_x1e9_fem", r9)); rr = r0(rec); er = rr["meta"]["error"]; exf = rr["extrema"]
ok = (rec["rc"] == 0 and abs(exf["M_max"] - exp_Mmax) <= 1e-9 and abs(exf["V_max"] - exp_R1) <= 1e-3 and er["max_abs_err_M"] <= 1e-9 and er["rel_err_M"] <= 1e-3)
chk("CT-009", "CT-009-sp-x1e9-fem", "简支 x=1e-9 + beam_fem → 退出码 0；FEM 与解析 M_max 绝对差 ≤ 1e-9、max_abs_err_M ≤ 1e-9、rel_err_M ≤ 1e-3",
    ok, "rc=0; |ΔM_max| ≤ 1e-9", "rc=%d M_max_fem=%.6g num_M=%.6g rel_err_M=%.3g" % (rec["rc"], exf["M_max"], exp_Mmax, er["rel_err_M"]), rec, "README §4.2/§4.4")

# 悬臂：自由端容差归位（x = L - 1e-11 与 x = L 应等价）
rec_tip = run_solve("ct009_cv_tip_ref", write_input("ct009_cv_tip_ref", req([point("LC3", P_TIP, 20.0)], solver={"method": "analytic", "n_points": 11}, btype="cantilever")))
rec_near = run_solve("ct009_cv_near_tip", write_input("ct009_cv_near_tip", req([point("LC3", P_TIP, L - 1e-11)], solver={"method": "analytic", "n_points": 11}, btype="cantilever")))
a = r0(rec_tip); b = r0(rec_near)
ok = (rec_near["rc"] == 0 and all(close(u, v, 1e-9) for u, v in zip(a["x"], b["x"])) and close(b["extrema"]["M_min"], -P_TIP * L, 1e-9)
      and close(b["extrema"]["w_max"], W_MAX_C, 1e-9) and close(b["extrema"]["sigma_max"], SIG_C, 1e-9) and abs(b["extrema"]["V_min"]) <= 1e-9 and close(b["extrema"]["V_max"], P_TIP, 1e-9)
      and all(close(u, v, 1e-7) for u, v in zip(a["V"], b["V"])))
chk("CT-009", "CT-009-cv-near-tip", "悬臂 x=L−1e-11（落在 [L−tol, L]）→ 退出码 0，归位自由端按端部集中力计算，与 x=L 的 V-003 结果一致（M_min=−1e6、w_max=0.347222、σ_max=31.25 MPa、V_max=50 kN、V_min=0）",
    ok, "rc=0；与 x=L 结果一致（相对 1e-9）", "rc=%d M_min=%.9g w_max=%.9g V_max=%.9g V_min=%.3g" % (rec_near["rc"], b["extrema"]["M_min"], b["extrema"]["w_max"], b["extrema"]["V_max"], b["extrema"]["V_min"]), rec_near, "README §4.2（L-tol ≤ x ≤ L 归位自由端）")

fem_nt = req([point("LC3", P_TIP, L - 1e-11)], solver={"method": "beam_fem", "n_points": 11}, btype="cantilever")
rec = run_solve("ct009_cv_near_tip_fem", write_input("ct009_cv_near_tip_fem", fem_nt)); rr = r0(rec); fem = rr["meta"]["fem"]; er = rr["meta"]["error"]
ok = (rec["rc"] == 0 and fem.get("load_node_x") == 20.0 and abs(er["rel_err_w"] - 2.3510793312e-11) <= 0.05e-11 and abs(rr["extrema"]["M_min"] - (-1e6)) <= 1e-3)
chk("CT-009", "CT-009-cv-near-tip-fem", "悬臂 x=L−1e-11 + beam_fem → 退出码 0；meta.fem.load_node_x=20.0、rel_err_w≈2.351e-11（无病态小单元），与 x=L 的 FEM 一致",
    ok, "rc=0; load_node_x=20.0; rel_err_w≈2.351e-11", "rc=%d load_node_x=%s rel_err_w=%.4g" % (rec["rc"], fem.get("load_node_x"), er.get("rel_err_w", 0)), rec, "README §4.2/§4.5")

# 悬臂：刚超出固端容差 x=2.1e-11 → 偏心荷载，M_min=-P·x=-1.05e-6
rec = run_solve("ct009_cv_just_out", write_input("ct009_cv_just_out", req([point("LC3", P_TIP, 2.1e-11)], solver={"method": "analytic", "n_points": 11}, btype="cantilever")))
rr = r0(rec); ex = rr["extrema"] if rr else {}
ok = (rec["rc"] == 0 and close(ex["M_min"], -P_TIP * 2.1e-11, 1e-6, 1e-12) and close(ex["V_max"], P_TIP, 1e-9) and abs(ex["V_min"]) <= 1e-12 and ex["w_max"] >= 0 and ex["w_max"] <= 1e-12)
chk("CT-009", "CT-009-cv-just-out", "悬臂 x=2.1e-11（刚超出固端容差）→ 退出码 0，按偏心荷载：M_min=−P·x=−1.05e-6 N·m、V_max=P、V_min=0、w_max≈0",
    ok, "rc=0; M_min=-1.05e-6; V_max=50000; V_min=0", "rc=%d M_min=%.4g V_max=%.6g V_min=%.3g w_max=%.3g" % (rec["rc"], ex.get("M_min", 0), ex.get("V_max", 0), ex.get("V_min", 0), ex.get("w_max", 0)), rec, "README §4.2（超出容差按偏心荷载）")

# 越界 x 非法：工况级 E_INVALID_LOAD_X
for i, (btype, x) in enumerate([("simply_supported", -1.0), ("simply_supported", 25.0), ("simply_supported", 20.0000001),
                                ("cantilever", -0.5), ("cantilever", 25.0)], 1):
    tag = "ct009_bad_x_%d" % i
    r = req([point("LC1", P_MID if btype == "simply_supported" else P_TIP, x)], solver={"method": "analytic", "n_points": 11}, btype=btype)
    rec = run_solve(tag, write_input(tag, r))
    okv, code, msg, cid = case_err(rec)
    ok = (rec["rc"] == 2 and rec["res"]["ok"] is False and len(rec["res"]["results"]) == 1 and okv is False
          and code == "E_INVALID_LOAD_X" and cid == "LC1" and ("x=" in msg or "位置" in msg) and "范围" in msg)
    chk("CT-009", "CT-009-bad-x-%d" % i, "%s x=%g（越界）→ 退出码 2；工况级 ok=false、error.code=E_INVALID_LOAD_X（中文提示含位置/范围）" % ("简支" if btype == "simply_supported" else "悬臂", x),
        ok, "rc=2; case ok=false; E_INVALID_LOAD_X", "rc=%d ok=%s code=%s msg=%s" % (rec["rc"], okv, code, msg[:70]), rec, "契约 §2（0 ≤ x ≤ L）、§3（错误码 E_INVALID_LOAD_X）；README §3")

r = req([point("LC1", P_MID, "abc")], solver={"method": "analytic", "n_points": 11})
rec = run_solve("ct009_bad_x_str", write_input("ct009_bad_x_str", r))
okv, code, msg, cid = case_err(rec)
chk("CT-009", "CT-009-bad-x-str", "简支 x=\"abc\"（非数值）→ 退出码 2；工况级 ok=false、E_INVALID_LOAD_X（与 STRICT_CHECK_DIFF §2.1 #10 记录的 solve 侧口径一致）",
    rec["rc"] == 2 and okv is False and code == "E_INVALID_LOAD_X", "rc=2; case E_INVALID_LOAD_X", "rc=%d ok=%s code=%s msg=%s" % (rec["rc"], okv, code, msg[:70]), rec, "STRICT_CHECK_DIFF §2.1 #10；契约 §2（x number）")

# ================================================================ CT-010
def top_err_check(ct, cid, name, rec, code, msg_kw=None, expect_txt=None, basis=""):
    okv, c, msg, results = top_err(rec)
    ok = rec["rc"] == 2 and okv is False and c == code and results == [] and rec["res"] is not None and rec["res"].get("schema_version") == "1.0"
    if msg_kw:
        ok = ok and any(k in msg for k in ([msg_kw] if isinstance(msg_kw, str) else msg_kw))
    chk(ct, cid, name, ok, expect_txt or ("rc=2; 顶层 ok=false; error.code=%s; results=[]" % code),
        "rc=%d ok=%s code=%s msg=%s results=%s" % (rec["rc"], okv, c, msg[:70], results), rec, basis)

# 10-01 请求文件缺失
rec = run_solve("ct010_missing_input", IN_REL + "/not_exists_req.json")
top_err_check("CT-010", "CT-010-01", "请求文件缺失 → 退出码 2；仍写出 res.json：顶层 ok=false、error.code=E_INVALID_JSON、message 含“无法读取请求文件”、results=[]",
              rec, "E_INVALID_JSON", "无法读取", "rc=2; top E_INVALID_JSON; message 含“无法读取”", "README §6 DC-11；契约 §3（整份请求无法解析 → 顶层 ok=false, results=[]）")

# 10-02 坏 JSON
rec = run_solve("ct010_bad_json", write_raw("ct010_bad_json", '{\n  "schema_version": "1.0",\n  "bridge": {"type": "simply_supported",\n'))
top_err_check("CT-010", "CT-010-02", "JSON 语法损坏（截断）→ 退出码 2；顶层 ok=false、E_INVALID_JSON、results=[]（消息含解析位置）",
              rec, "E_INVALID_JSON", None, "rc=2; top E_INVALID_JSON; results=[]", "README §6 DC-08；契约 §3")

# 10-03 空文件
rec = run_solve("ct010_empty_file", write_raw("ct010_empty_file", ""))
top_err_check("CT-010", "CT-010-03", "空请求文件 → 退出码 2；顶层 ok=false、E_INVALID_JSON、results=[]",
              rec, "E_INVALID_JSON", None, "rc=2; top E_INVALID_JSON; results=[]", "契约 §3（E_INVALID_JSON）；README §3")

# 10-04 根非对象
for i, (nm, obj) in enumerate([("array", []), ("string", "x"), ("number", 5)], 1):
    rec = run_solve("ct010_root_%s" % nm, write_input("ct010_root_%s" % nm, obj))
    top_err_check("CT-010", "CT-010-04-%d" % i, "请求顶层为 %s（非 JSON 对象）→ 退出码 2；顶层 ok=false、E_INVALID_JSON、results=[]、消息含“顶层/对象”" % nm,
                  rec, "E_INVALID_JSON", ["顶层", "对象"], "rc=2; top E_INVALID_JSON; message 含顶层/对象", "契约 §2/§3；STRICT_CHECK_DIFF §2.3（两侧口径一致：ui_params --check 同码 E_INVALID_JSON）")

# 10-05/06 缺字段 / 结构错
r = req([uniform("LC1", Q)]); r.pop("bridge")
rec = run_solve("ct010_no_bridge", write_input("ct010_no_bridge", r))
top_err_check("CT-010", "CT-010-05", "缺少 bridge 对象 → 退出码 2；顶层 ok=false、E_MISSING_FIELD、results=[]、消息含 bridge",
              rec, "E_MISSING_FIELD", "bridge", "rc=2; top E_MISSING_FIELD; message 含 bridge", "契约 §3（bridge 缺失等全局错误）；STRICT_CHECK_DIFF §2.1")

r = req([uniform("LC1", Q)]); r.pop("cases")
rec = run_solve("ct010_no_cases", write_input("ct010_no_cases", r))
top_err_check("CT-010", "CT-010-06", "缺少 cases → 退出码 2；顶层 ok=false、E_MISSING_FIELD、results=[]、消息含 cases",
              rec, "E_MISSING_FIELD", "cases", "rc=2; top E_MISSING_FIELD; message 含 cases", "契约 §2（cases 必填至少 1 项）")

for i, (nm, obj, kw) in enumerate([("empty", [], "非空"), ("object", {}, "非空")], 1):
    rec = run_solve("ct010_cases_%s" % nm, write_input("ct010_cases_%s" % nm, req(obj)))
    top_err_check("CT-010", "CT-010-07-%d" % i, "cases 为 %s → 退出码 2；顶层 ok=false、E_MISSING_FIELD、results=[]（消息含“非空数组”）" % ("空数组 []" if nm == "empty" else "对象 {}"),
                  rec, "E_MISSING_FIELD", kw, "rc=2; top E_MISSING_FIELD; message 含非空数组", "契约 §2（cases array 至少 1 项）；STRICT_CHECK_DIFF §2.1 #6（cases 非数组 solve 报 E_MISSING_FIELD）")

# 10-08 continuous
rec = run_solve("ct010_continuous", write_input("ct010_continuous", req([uniform("LC1", Q)], btype="continuous")))
top_err_check("CT-010", "CT-010-08", "bridge.type=continuous → 退出码 2；顶层 ok=false、E_UNSUPPORTED_TYPE、results=[]、消息注明 v1.1 预留与可用桥型",
              rec, "E_UNSUPPORTED_TYPE", ["v1.1", "continuous"], "rc=2; top E_UNSUPPORTED_TYPE; message 含 v1.1/continuous", "契约 §2（continuous → E_UNSUPPORTED_TYPE）；README §3/§8；DC-09")

# 10-09 top-level 值非法
for i, (nm, kw, field) in enumerate([("L0", {"L": 0}, "bridge.L"), ("E0", {"E": 0}, "bridge.E"), ("nu05", {"nu": 0.5}, "bridge.nu"),
                                     ("nu_neg", {"nu": -0.1}, "bridge.nu"), ("E_str", {"E": "3e10"}, "bridge.E"), ("type_absent", None, "bridge.type"),
                                     ("type_unknown", {"type": "abc"}, "bridge.type")], 1):
    r = req([uniform("LC1", Q)])
    if kw is None:
        r["bridge"].pop("type")
    else:
        r["bridge"].update(kw)
    rec = run_solve("ct010_topval_%d" % i, write_input("ct010_topval_%d" % i, r))
    okv, code, msg, results = top_err(rec)
    ok = rec["rc"] == 2 and okv is False and code == "E_INVALID_VALUE" and results == [] and field.split(".")[-1] in msg
    chk("CT-010", "CT-010-09-%d" % i, "%s 值非法/缺失 → 退出码 2；顶层 ok=false、E_INVALID_VALUE、results=[]、消息指向字段" % field,
        ok, "rc=2; top E_INVALID_VALUE; results=[]; message 含字段名",
        "rc=%d ok=%s code=%s msg=%s" % (rec["rc"], okv, code, msg[:70]), rec, "契约 §2 字段约束；STRICT_CHECK_DIFF §2.1 #2 / §2.3")

# 10-10 solver 非对象 4 种（README §3 明确）
for i, val in enumerate([[], "", 0, False], 1):
    rec = run_solve("ct010_solver_nonobj_%d" % i, write_input("ct010_solver_nonobj_%d" % i, req([uniform("LC1", Q)], solver=val)))
    top_err_check("CT-010", "CT-010-10-%d" % i, "solver=%r（非对象）→ 退出码 2；顶层 ok=false、E_INVALID_VALUE、results=[]" % (val,),
                  rec, "E_INVALID_VALUE", "solver", "rc=2; top E_INVALID_VALUE; results=[]", "README §3（solver 非对象 []/\"\"/0/false 返回顶层 E_INVALID_VALUE）；旧 R-006")

# 10-11 meta 非对象 4 种（README §3 明确）
for i, val in enumerate(["x", [], 5, True], 1):
    rec = run_solve("ct010_meta_nonobj_%d" % i, write_input("ct010_meta_nonobj_%d" % i, req([uniform("LC1", Q)], meta=val)))
    top_err_check("CT-010", "CT-010-11-%d" % i, "meta=%r（非对象）→ 退出码 2；顶层 ok=false、E_INVALID_VALUE、results=[]" % (val,),
                  rec, "E_INVALID_VALUE", "meta", "rc=2; top E_INVALID_VALUE; results=[]", "README §3（meta 非对象返回顶层 E_INVALID_VALUE）；旧 BUG-004/R-006")

# 10-12 solver.method 未知
rec = run_solve("ct010_bad_method", write_input("ct010_bad_method", req([uniform("LC1", Q)], solver={"method": "fem"})))
top_err_check("CT-010", "CT-010-12", "solver.method=\"fem\"（未知方法）→ 退出码 2；顶层 ok=false、E_INVALID_VALUE、results=[]、消息含 method",
              rec, "E_INVALID_VALUE", "method", "rc=2; top E_INVALID_VALUE", "README §3 方法表；STRICT_CHECK_DIFF §2.3（未知值拒绝 E_INVALID_VALUE）")

# 10-13 工况级非法
case_bads = [
    ("q0", req([uniform("LC1", 0)]), "均布 q=0", "E_INVALID_VALUE"),
    ("q_neg", req([uniform("LC1", -1)]), "均布 q=-1", "E_INVALID_VALUE"),
    ("q_missing", req([{"id": "LC1", "kind": "uniform"}]), "uniform 缺 q", "E_INVALID_VALUE"),
    ("P0", req([point("LC1", 0, 10)]), "集中力 P=0", "E_INVALID_VALUE"),
    ("P_neg", req([point("LC1", -100, 10)]), "集中力 P=-100", "E_INVALID_VALUE"),
    ("P_missing", req([{"id": "LC1", "kind": "point", "x": 10}]), "point 缺 P", "E_INVALID_VALUE"),
    ("x_missing", req([{"id": "LC1", "kind": "point", "P": 1000}]), "point 缺 x", "E_INVALID_LOAD_X"),
    ("kind_unknown", req([{"id": "LC1", "kind": "weird", "q": 10000}]), "kind=weird", "E_INVALID_VALUE"),
]
for i, (nm, r, desc, exp_code) in enumerate(case_bads, 1):
    rec = run_solve("ct010_casebad_%d_%s" % (i, nm), write_input("ct010_casebad_%d_%s" % (i, nm), r))
    okv, code, msg, cid = case_err(rec)
    ok = rec["rc"] == 2 and rec["res"]["ok"] is False and len(rec["res"]["results"]) == 1 and okv is False and code == exp_code
    chk("CT-010", "CT-010-13-%d" % i, "%s → 退出码 2；工况级 ok=false、error.code=%s、case_id 保留" % (desc, exp_code),
        ok, "rc=2; case ok=false; code=%s" % exp_code, "rc=%d ok=%s code=%s cid=%s msg=%s" % (rec["rc"], okv, code, cid, msg[:60]), rec,
        "契约 §2 字段约束、§3（单工况出错 ok=false 其余继续）；STRICT_CHECK_DIFF §2.1 #3/#4/#8/#9（缺字段 solve 侧码）")

rec = run_solve("ct010_case_int", write_input("ct010_case_int", req([1])))
okv, code, msg, cid = case_err(rec)
chk("CT-010", "CT-010-13-9", "cases=[1]（单工况非对象）→ 退出码 2；工况级 ok=false、E_INVALID_JSON（与 STRICT_CHECK_DIFF §2.1 #7 记录一致）",
    rec["rc"] == 2 and rec["res"]["ok"] is False and okv is False and code == "E_INVALID_JSON", "rc=2; case E_INVALID_JSON",
    "rc=%d ok=%s code=%s cid=%s msg=%s" % (rec["rc"], okv, code, cid, msg[:50]), rec, "STRICT_CHECK_DIFF §2.1 #7")

# 10-14 部分工况失败
r = req([uniform("LC1", Q), point("LC2", P_MID, 25.0)], solver={"method": "analytic", "n_points": 11})
rec = run_solve("ct010_partial_fail", write_input("ct010_partial_fail", r))
r0_, r1_ = rec["res"]["results"]
ok1 = (rec["rc"] == 2 and rec["res"]["ok"] is False and len(rec["res"]["results"]) == 2 and r0_["ok"] is True
       and r1_["ok"] is False and r1_["case_id"] == "LC2" and (r1_.get("error") or {}).get("code") == "E_INVALID_LOAD_X"
       and len(r0_["x"]) == 11 and len(r1_) == 3)
ok2 = close(r0_["extrema"]["M_max"], M_MAX_U, 1e-12) and strip_elapsed(r0_) == strip_elapsed(FX_RU["results"][0])
chk("CT-010", "CT-010-14", "多工况部分失败（LC1 合法 + LC2 x=25>L）→ 退出码 2；res.ok=false、results 2 条：LC1 ok=true 且与单工况结果一致、LC2 ok=false + E_INVALID_LOAD_X（仅 case_id/ok/error 三键）",
    ok1 and ok2, "rc=2; LC1 成功且同基线; LC2 失败 E_INVALID_LOAD_X", "rc=%d res.ok=%s n=%d LC1.ok=%s LC2.code=%s LC1_equal=%s" % (
        rec["rc"], rec["res"]["ok"], len(rec["res"]["results"]), r0_["ok"], (r1_.get("error") or {}).get("code"), ok2), rec, "契约 §3（单工况出错其余继续，有失败则退出码 2）；README §6 DC-10")

# 10-15 重复 id
r = req([uniform("LC1", Q), point("LC1", P_MID, 10.0)], solver={"method": "analytic", "n_points": 11})
rec = run_solve("ct010_dup_id", write_input("ct010_dup_id", r))
r0_, r1_ = rec["res"]["results"]; e1 = r1_.get("error") or {}
ok = (rec["rc"] == 2 and rec["res"]["ok"] is False and len(rec["res"]["results"]) == 2 and r0_["ok"] is True
      and r1_["ok"] is False and r1_["case_id"] == "LC1" and e1.get("code") == "E_INVALID_VALUE" and ("重复" in e1.get("message", "") or "id" in e1.get("message", "").lower()))
chk("CT-010", "CT-010-15", "重复工况 id（两个 LC1，均合法）→ 退出码 2；首条 LC1 正常、第二条 LC1 ok=false + E_INVALID_VALUE（消息含 id/重复）",
    ok, "rc=2; 第 2 条 E_INVALID_VALUE", "rc=%d ok0=%s ok1=%s code1=%s msg1=%s" % (rec["rc"], r0_["ok"], r1_["ok"], e1.get("code"), e1.get("message", "")[:50]), rec, "契约 §2（id 文件内唯一）、§3（单工况失败）；README B12 备注")

# 10-16 非 ASCII id
r = req([uniform("LC1", Q), uniform("工况1", Q)], solver={"method": "analytic", "n_points": 11})
rec = run_solve("ct010_nonascii_id", write_input("ct010_nonascii_id", r))
r0_, r1_ = rec["res"]["results"]; e1 = r1_.get("error") or {}
ok = (rec["rc"] == 2 and rec["res"]["ok"] is False and r0_["ok"] is True and r1_["ok"] is False and e1.get("code") == "E_INVALID_VALUE" and "ASCII" in e1.get("message", ""))
chk("CT-010", "CT-010-16", "非 ASCII 工况 id（\"工况1\"）→ 退出码 2；LC1 正常、\"工况1\" ok=false + E_INVALID_VALUE（消息含 ASCII，README §3 入口校验）",
    ok, "rc=2; 第 2 条 E_INVALID_VALUE 含 ASCII", "rc=%d ok0=%s ok1=%s code1=%s msg1=%s" % (rec["rc"], r0_["ok"], r1_["ok"], e1.get("code"), e1.get("message", "")[:60]), rec, "README §3（cases[].id 仅 ASCII）；旧 BUG-003")

# 10-17 输出目录不存在（README DC-12 / 已知观察 O-01）
out_missing = "out/d5_sim_ms/no_such_dir/res.json"
p = subprocess.run(["python", "model_solver/solve.py", "--in", "fixtures/req_simple_uniform.json", "--out", out_missing], cwd=ROOT, env=ENV, capture_output=True)
err = p.stderr.decode("utf-8", "replace"); out = p.stdout.decode("utf-8", "replace")
with io.open(os.path.join(TR, "ct010_missing_outdir.txt"), "w", encoding="utf-8", newline="\n") as f:
    f.write("$ python model_solver/solve.py --in fixtures/req_simple_uniform.json --out %s\n[exit code] %d\n----- stdout -----\n%s----- stderr -----\n%s" % (out_missing, p.returncode, out, err))
ok = p.returncode == 3 and not os.path.exists(os.path.join(ROOT, out_missing)) and "[solve.py] 运行异常" in err
chk("CT-010", "CT-010-17", "输出目录不存在 → 退出码 3、不产生半成品 res.json、stderr 含 `[solve.py] 运行异常`（README DC-12；英文异常后缀为已知观察 O-01，不重复登记）",
    ok, "rc=3; 无 res.json; stderr 含 [solve.py] 运行异常", "rc=%d exists=%s stderr=%s" % (p.returncode, os.path.exists(os.path.join(ROOT, out_missing)), err.strip()[:110]),
    {"tag": "ct010_missing_outdir", "cmd": "python model_solver/solve.py --in fixtures/req_simple_uniform.json --out " + out_missing, "rc": p.returncode, "saved": None}, "README §6 DC-12；杨喆 D5 观察 O-01；05 操作说明 §8.1")

# 10-18 --in 指向目录（OSError 路径）
p = subprocess.run(["python", "model_solver/solve.py", "--in", "out/d5_sim_ms", "--out", "out/d5_sim_ms/out/ct010_dir_in.json"], cwd=ROOT, env=ENV, capture_output=True)
err = p.stderr.decode("utf-8", "replace")
res = json.load(io.open(os.path.join(ROOT, "out/d5_sim_ms/out/ct010_dir_in.json"), encoding="utf-8")) if os.path.exists(os.path.join(ROOT, "out/d5_sim_ms/out/ct010_dir_in.json")) else None
with io.open(os.path.join(TR, "ct010_in_is_dir.txt"), "w", encoding="utf-8", newline="\n") as f:
    f.write("$ python model_solver/solve.py --in out/d5_sim_ms --out out/d5_sim_ms/out/ct010_dir_in.json\n[exit code] %d\n----- stdout -----\n%s----- stderr -----\n%s" % (p.returncode, p.stdout.decode("utf-8", "replace"), err))
ok = p.returncode == 2 and res is not None and res.get("ok") is False and (res.get("error") or {}).get("code") == "E_INVALID_JSON" and res.get("results") == [] and "无法读取" in (res.get("error") or {}).get("message", "")
chk("CT-010", "CT-010-18", "--in 指向目录（无法读取）→ 退出码 2；顶层 ok=false、E_INVALID_JSON、message 含“无法读取请求文件”、results=[]",
    ok, "rc=2; top E_INVALID_JSON; message 含无法读取", "rc=%d code=%s msg=%s" % (p.returncode, (res or {}).get("error", {}).get("code") if res else None, ((res or {}).get("error", {}) or {}).get("message", "")[:70] if res else ""),
    {"tag": "ct010_in_is_dir", "cmd": "python model_solver/solve.py --in out/d5_sim_ms --out out/d5_sim_ms/out/ct010_dir_in.json", "rc": p.returncode, "saved": None}, "契约 §3（整份请求无法解析）；README DC-11 同路径（OSError → E_INVALID_JSON）")

# 10-19 含额外顶层字段的合法请求（宽松忽略未定义字段）
r = req([uniform("LC1", Q)]); r["extra_field"] = {"a": 1}
rec = run_solve("ct010_extra_field", write_input("ct010_extra_field", r))
ok = rec["rc"] == 0 and rec["res"]["ok"] is True and rec["res"]["results"][0]["ok"] is True
chk("CT-010", "CT-010-19", "合法请求加未知顶层字段 extra_field → 退出码 0（未定义字段被忽略，不报错）；结果正常",
    ok, "rc=0; ok=true", "rc=%d ok=%s" % (rec["rc"], rec["res"] and rec["res"]["ok"]), rec, "契约（只约束已知字段；未规定拒绝未知字段）")

# ================================================================ 汇总输出
total = len(CHECKS); passed = sum(1 for c in CHECKS if c["ok"])
by_ct = {}
for c in CHECKS:
    g = by_ct.setdefault(c["ct"], [0, 0]); g[1] += 1; g[0] += 1 if c["ok"] else 0
P("==== CT-006~CT-010 checks: %d/%d passed ====" % (passed, total))
for k in sorted(by_ct):
    P("  %s: %d/%d" % (k, by_ct[k][0], by_ct[k][1]))

p_git = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True)
p_v10 = subprocess.run(["git", "rev-parse", "--short", "v1.0^{commit}"], cwd=ROOT, capture_output=True, text=True)
summary = {"role": "王嘉程（模拟外组，组内模拟外组测试，非真实第三方）", "target": "model_solver CLI (solve.py)", "ct_range": "CT-006~CT-010",
           "date": "2026-12-22", "python": sys.version.split()[0], "head": p_git.stdout.strip(), "v10": p_v10.stdout.strip(),
           "basis": ["model_solver/README.md", "docs/data_contract.md", "docs/05_操作说明.md", "solve.py --help", "CLI 中文提示", "ui_params/STRICT_CHECK_DIFF.md（已知差异对照）"],
           "checks_passed": passed, "checks_total": total, "passed_rate": round(100.0 * passed / total, 1),
           "by_ct": {k: {"passed": v[0], "total": v[1]} for k, v in sorted(by_ct.items())},
           "fails": [c["id"] for c in CHECKS if not c["ok"]],
           "new_bugs": 0 if passed == total else None,
           "observations": [], "transcripts": len(TRANSCRIPTS)}
with io.open(os.path.join(EV, "ct_results.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump({"summary": summary, "checks": CHECKS}, f, ensure_ascii=False, indent=2)
with io.open(os.path.join(TR, "_run_log.txt"), "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(LINES) + "\n")
P("saved ct_results.json; transcripts=%d; outputs=%d; inputs=%d" % (len(TRANSCRIPTS), len(os.listdir(OUTS)), len(os.listdir(INP))))
