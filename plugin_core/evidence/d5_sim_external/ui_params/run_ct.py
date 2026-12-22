# -*- coding: utf-8 -*-
"""D5 模拟外组测试 —— 组长（王鹏博）以模拟外组身份测 ui_params，CT-016~CT-020。

规则：只依据 ui_params/README.md、--help、--form-spec 输出与 CLI 中文提示判定期望，
不读源码、不询问作者；真实执行，保留命令/输入/输出/证据路径。
证据目录：plugin_core/evidence/d5_sim_external/ui_params/
用法：在仓库根目录执行 python plugin_core/evidence/d5_sim_external/ui_params/run_ct.py
"""
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

EV = os.path.dirname(os.path.abspath(__file__))
INP = os.path.join(EV, "inputs")
OUT = os.path.join(EV, "outputs")
TR = os.path.join(EV, "transcripts")
for d in (INP, OUT, TR):
    os.makedirs(d, exist_ok=True)

RESULTS = []


def run(args, transcript=None, env_extra=None):
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    if env_extra:
        env.update(env_extra)
    p = subprocess.run([sys.executable, *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=env, timeout=180)
    rec = {"cmd": "python " + " ".join(args), "rc": p.returncode,
           "stdout": p.stdout, "stderr": p.stderr}
    if transcript:
        with open(os.path.join(TR, transcript), "w", encoding="utf-8") as f:
            f.write("$ python " + " ".join(args) + "\n")
            f.write("[exit] %d\n--- stdout ---\n%s\n--- stderr ---\n%s\n" % (p.returncode, p.stdout, p.stderr))
    return rec


def write_input(name, obj):
    path = os.path.join(INP, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    return path


def sentinel(path, content='{"sentinel": true}'):
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return content


def unchanged(path, content):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read() == content
    except OSError:
        return False


def load_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def add_case(ct, name, cmd_desc, input_desc, expected, actual, checks, evidence):
    verdict = "PASS" if all(c[1] for c in checks) else "FAIL"
    RESULTS.append({
        "ct": ct, "name": name, "cmd": cmd_desc, "input": input_desc,
        "expected": expected, "actual": actual, "verdict": verdict,
        "checks": [{"desc": c[0], "ok": bool(c[1])} for c in checks],
        "evidence": evidence,
    })
    print("%s %s | %s" % (verdict, ct, name))
    for c in checks:
        if not c[1]:
            print("   FAILED CHECK:", c[0])


def bridge(**kw):
    b = {"type": "simply_supported", "L": 20.0, "b": 0.3, "h": 0.8, "E": 3e10, "nu": 0.2}
    b.update(kw)
    return b


def spec_ok(rel, out_rel, tr):
    """--spec 成功：rc 0 + 写出合法 req.json + --check 0 + report ok=true。"""
    out_abs = os.path.join(OUT, out_rel)
    rep_abs = os.path.join(OUT, out_rel.replace(".json", "_report.json"))
    for p in (out_abs, rep_abs):
        if os.path.exists(p):
            os.remove(p)
    r = run(["ui_params/req_cli.py", "--spec", rel, "--out", os.path.relpath(out_abs, os.getcwd()).replace("\\", "/"),
             "--report", os.path.relpath(rep_abs, os.getcwd()).replace("\\", "/")], tr)
    chk = run(["ui_params/req_cli.py", "--check", os.path.relpath(out_abs, os.getcwd()).replace("\\", "/")], tr.replace(".txt", "_check.txt"))
    rep = load_json(rep_abs)
    req = load_json(out_abs)
    return r, chk, rep, req, out_abs, rep_abs


def spec_fail(inp_path, out_rel, tr, expected_codes, field_hints=()):
    """--spec 失败：rc 2 + 不写/不覆盖 + 中文问题 + report ok=false。"""
    out_abs = os.path.join(OUT, out_rel)
    rep_abs = os.path.join(OUT, out_rel.replace(".json", "_report.json"))
    sen = sentinel(out_abs)
    if os.path.exists(rep_abs):
        os.remove(rep_abs)
    r = run(["ui_params/req_cli.py", "--spec", os.path.relpath(inp_path, os.getcwd()).replace("\\", "/"),
             "--out", os.path.relpath(out_abs, os.getcwd()).replace("\\", "/"),
             "--report", os.path.relpath(rep_abs, os.getcwd()).replace("\\", "/")], tr)
    rep = load_json(rep_abs)
    codes = [i.get("code") for i in (rep or {}).get("issues", [])] if isinstance(rep, dict) else []
    fields = [i.get("field") for i in (rep or {}).get("issues", [])] if isinstance(rep, dict) else []
    msgs = [i.get("message", "") for i in (rep or {}).get("issues", [])] if isinstance(rep, dict) else []
    actual = "exit=%d；req.json 未改动=%s；issues=%d；codes=%s；fields=%s" % (
        r["rc"], unchanged(out_abs, sen), len(codes), codes, fields)
    checks = [
        ("退出码 2", r["rc"] == 2),
        ("不写/不覆盖 req.json", unchanged(out_abs, sen)),
        ("报告 ok=false 且 issues 非空", isinstance(rep, dict) and rep.get("ok") is False and len(codes) > 0),
        ("错误码属于期望集合 %s" % (expected_codes,), bool(codes) and all(c in expected_codes for c in codes)),
        ("提示为中文且含 [E_ 错误码", ("[E_" in r["stderr"]) and any("\u4e00" <= ch <= "\u9fff" for ch in r["stderr"])),
    ]
    for hint in field_hints:
        checks.append(("issues 含字段 %s" % hint, any(hint == f or hint in str(f) for f in fields)))
    return r, rep, actual, checks, out_abs


# ============================== CT-016 ==============================
r1, c1, rep1, req1, out1, rep1p = spec_ok("ui_params/examples/spec_valid_form.json", "ct016_1_req.json", "ct016_1.txt")
cases1 = (req1 or {}).get("cases", [])
checks = [
    ("--spec 退出码 0", r1["rc"] == 0),
    ("req.json 写出且 --check 退出码 0", c1["rc"] == 0),
    ("report ok=true 且 issues=[]", (rep1 or {}).get("ok") is True and (rep1 or {}).get("issues") == []),
    ("schema_version=1.0 且 bridge 数值化（L=20.0）", (req1 or {}).get("schema_version") == "1.0" and (req1 or {}).get("bridge", {}).get("L") == 20.0),
    ("cases 2 条（LC1 uniform q=10000.0；LC2 point P=100000.0 x=10.0）",
     len(cases1) == 2 and cases1[0].get("id") == "LC1" and cases1[0].get("q") == 10000.0
     and cases1[1].get("id") == "LC2" and cases1[1].get("P") == 100000.0 and cases1[1].get("x") == 10.0),
    ("solver.n_points 规范化为 int 21", isinstance((req1 or {}).get("solver", {}).get("n_points"), int) and req1["solver"]["n_points"] == 21),
]
add_case("CT-016", "① --spec 合法表单（含字符串数值，examples/spec_valid_form.json）",
         "python ui_params/req_cli.py --spec ui_params/examples/spec_valid_form.json --out ... --report ...",
         "spec_valid_form.json：L=\"20\"、E=\"3e10\"、n_points=\"21\"、2 工况",
         "退出码 0；req.json 合法且数值规范化；--check 退出码 0；report ok=true",
         "exit=%d；--check exit=%d；report.ok=%s；cases=%d；n_points=%r" % (
             r1["rc"], c1["rc"], (rep1 or {}).get("ok"), len(cases1), (req1 or {}).get("solver", {}).get("n_points")),
         checks, ["outputs/ct016_1_req.json", "outputs/ct016_1_req_report.json", "transcripts/ct016_1.txt", "transcripts/ct016_1_check.txt"])

# 16-2 最小合法 raw（无 schema_version/solver；悬臂；x=0；nu=0）
minimal = {"bridge": {"type": "cantilever", "L": 10, "b": 0.2, "h": 0.5, "E": 2.5e10, "nu": 0},
           "cases": [{"id": "LC1", "kind": "point", "P": 5000, "x": 0}]}
p16_2 = write_input("ct016_2_minimal.json", minimal)
r2, c2, rep2, req2, out2, _ = spec_ok(os.path.relpath(p16_2, os.getcwd()).replace("\\", "/"), "ct016_2_req.json", "ct016_2.txt")
checks = [
    ("--spec 退出码 0", r2["rc"] == 0),
    ("--check 退出码 0", c2["rc"] == 0),
    ("默认 solver：method=analytic、n_points=101（--form-spec 默认值）",
     (req2 or {}).get("solver", {}).get("method") == "analytic" and (req2 or {}).get("solver", {}).get("n_points") == 101),
    ("schema_version 补全为 1.0", (req2 or {}).get("schema_version") == "1.0"),
    ("nu=0、x=0 边界合法且数值化", (req2 or {}).get("bridge", {}).get("nu") == 0.0 and (req2 or {}).get("cases", [{}])[0].get("x") == 0.0),
]
add_case("CT-016", "② --spec 最小合法表单（省略 schema_version/solver；nu=0、x=0 边界）",
         "python ui_params/req_cli.py --spec inputs/ct016_2_minimal.json --out ... --report ...",
         "仅 bridge（悬臂，nu=0）+ 1 条 point（x=0），无 schema_version/solver",
         "退出码 0；补全 schema_version=1.0、solver 默认 analytic/101；--check 0",
         "exit=%d；--check exit=%d；solver=%s；schema_version=%s" % (r2["rc"], c2["rc"], (req2 or {}).get("solver"), (req2 or {}).get("schema_version")),
         checks, ["inputs/ct016_2_minimal.json", "outputs/ct016_2_req.json", "transcripts/ct016_2.txt"])

# 16-3 边界合法（x=0、x=L、nu=0、n_points=5）
r3, c3, rep3, req3, out3, _ = spec_ok("ui_params/examples/valid_boundary.json", "ct016_3_req.json", "ct016_3.txt")
checks = [
    ("--spec 退出码 0", r3["rc"] == 0),
    ("--check 退出码 0", c3["rc"] == 0),
    ("3 工况保留（x=0、x=L、uniform）", len((req3 or {}).get("cases", [])) == 3),
    ("n_points=5 边界接受", (req3 or {}).get("solver", {}).get("n_points") == 5),
]
add_case("CT-016", "③ --spec 边界合法（examples/valid_boundary.json：x=0、x=L、nu=0、n_points=5）",
         "python ui_params/req_cli.py --spec ui_params/examples/valid_boundary.json --out ... --report ...",
         "valid_boundary.json：x=0、x=10=L、nu=0、n_points=5",
         "退出码 0；--check 0；3 工况与 n_points=5 保留",
         "exit=%d；--check exit=%d；cases=%d；n_points=%r" % (
             r3["rc"], c3["rc"], len((req3 or {}).get("cases", [])), (req3 or {}).get("solver", {}).get("n_points")),
         checks, ["outputs/ct016_3_req.json", "outputs/ct016_3_req_report.json", "transcripts/ct016_3.txt"])

# ============================== CT-017 缺字段 ==============================
missing_cases = [
    ("ct017_1_no_bridge.json", {"cases": [{"id": "LC1", "kind": "uniform", "q": 10000}]},
     "缺 bridge", ["E_MISSING_FIELD"], ["bridge"], "ct017_1.txt"),
    ("ct017_2_no_E.json", {"bridge": {"type": "simply_supported", "L": 20, "b": 0.3, "h": 0.8, "nu": 0.2},
                           "cases": [{"id": "LC1", "kind": "uniform", "q": 10000}]},
     "bridge 缺 E", ["E_MISSING_FIELD"], ["bridge.E"], "ct017_2.txt"),
    ("ct017_3_no_cases.json", {"bridge": bridge()},
     "缺 cases", ["E_MISSING_FIELD"], ["cases"], "ct017_3.txt"),
    ("ct017_4_empty_cases.json", {"bridge": bridge(), "cases": []},
     "cases=[]（空数组）", ["E_MISSING_FIELD", "E_INVALID_VALUE"], ["cases"], "ct017_4.txt"),
    ("ct017_5_case_missing_kind.json", {"bridge": bridge(), "cases": [{"id": "LC1", "q": 10000}]},
     "工况缺 kind", ["E_MISSING_FIELD", "E_INVALID_VALUE"], ["cases[0].kind"], "ct017_5.txt"),
    ("ct017_6_uniform_no_q.json", {"bridge": bridge(), "cases": [{"id": "LC1", "kind": "uniform"}]},
     "uniform 缺 q", ["E_MISSING_FIELD", "E_INVALID_VALUE"], ["cases[0].q"], "ct017_6.txt"),
    ("ct017_7_point_no_P_x.json", {"bridge": bridge(), "cases": [{"id": "LC1", "kind": "point"}]},
     "point 缺 P/x", ["E_MISSING_FIELD", "E_INVALID_VALUE"], ["cases[0].P"], "ct017_7.txt"),
]
for fname, obj, label, codes, hints, tr in missing_cases:
    path = write_input(fname, obj)
    r, rep, actual, checks, out_abs = spec_fail(path, fname.replace(".json", "_req.json"), tr, codes, hints)
    add_case("CT-017", "缺字段：%s（inputs/%s）" % (label, fname),
             "python ui_params/req_cli.py --spec inputs/%s --out ... --report ..." % fname,
             label, "退出码 2；%s；不写/不覆盖 req.json；中文问题 + 报告 ok=false" % "/".join(codes),
             actual, checks,
             ["inputs/%s" % fname, "outputs/%s" % fname.replace(".json", "_req.json"), "outputs/%s" % fname.replace(".json", "_req_report.json"), "transcripts/%s" % tr])

# ============================== CT-018 几何/材料越界 ==============================
geom_cases = [
    ("ct018_1_L0.json", {"bridge": bridge(L=0), "cases": [{"id": "LC1", "kind": "uniform", "q": 10000}]}, "L=0", ["bridge.L"], "ct018_1.txt"),
    ("ct018_2_b_neg.json", {"bridge": bridge(b=-0.3), "cases": [{"id": "LC1", "kind": "uniform", "q": 10000}]}, "b=-0.3", ["bridge.b"], "ct018_2.txt"),
    ("ct018_3_h0.json", {"bridge": bridge(h=0), "cases": [{"id": "LC1", "kind": "uniform", "q": 10000}]}, "h=0", ["bridge.h"], "ct018_3.txt"),
    ("ct018_4_E0.json", {"bridge": bridge(E=0), "cases": [{"id": "LC1", "kind": "uniform", "q": 10000}]}, "E=0", ["bridge.E"], "ct018_4.txt"),
    ("ct018_5_nu_half.json", {"bridge": bridge(nu=0.5), "cases": [{"id": "LC1", "kind": "uniform", "q": 10000}]}, "nu=0.5", ["bridge.nu"], "ct018_5.txt"),
    ("ct018_6_nu_neg.json", {"bridge": bridge(nu=-0.1), "cases": [{"id": "LC1", "kind": "uniform", "q": 10000}]}, "nu=-0.1", ["bridge.nu"], "ct018_6.txt"),
    ("ct018_7_E_text.json", {"bridge": bridge(E="abc"), "cases": [{"id": "LC1", "kind": "uniform", "q": 10000}]}, "E=\"abc\"（非数值）", ["bridge.E"], "ct018_7.txt"),
]
for fname, obj, label, hints, tr in geom_cases:
    path = write_input(fname, obj)
    r, rep, actual, checks, out_abs = spec_fail(path, fname.replace(".json", "_req.json"), tr, ["E_INVALID_VALUE"], hints)
    add_case("CT-018", "几何/材料越界：%s（inputs/%s）" % (label, fname),
             "python ui_params/req_cli.py --spec inputs/%s --out ... --report ..." % fname,
             label, "退出码 2；E_INVALID_VALUE；字段 %s 报中文原因；不写/不覆盖 req.json" % hints[0],
             actual, checks,
             ["inputs/%s" % fname, "outputs/%s" % fname.replace(".json", "_req.json"), "outputs/%s" % fname.replace(".json", "_req_report.json"), "transcripts/%s" % tr])

# 18-8 多问题汇总（examples/spec_invalid_common.json）
r, rep, actual, checks, out_abs = spec_fail("ui_params/examples/spec_invalid_common.json", "ct018_8_req.json",
                                           "ct018_8.txt", ["E_INVALID_VALUE", "E_MISSING_FIELD", "E_UNSUPPORTED_TYPE", "E_INVALID_LOAD_X"])
n_iss = len((rep or {}).get("issues", []))
checks.append(("一次列出多项问题（issues≥5）", n_iss >= 5))
add_case("CT-018", "⑧ 多问题一次列出（examples/spec_invalid_common.json：L=0、b=-0.3、E=0、nu=0.5、q=0、P=-100、x=-1、缺 P/x/id 等）",
         "python ui_params/req_cli.py --spec ui_params/examples/spec_invalid_common.json --out ... --report ...",
         "spec_invalid_common.json（12 项问题样例）",
         "退出码 2；一次列出全部问题（中文 + E_CODE）；不写/不覆盖 req.json",
         actual + "；共 %d 项" % n_iss, checks,
         ["outputs/ct018_8_req.json", "outputs/ct018_8_req_report.json", "transcripts/ct018_8.txt"])

# ============================== CT-019 荷载/位置越界 ==============================
load_cases = [
    ("ct019_1_q0.json", {"bridge": bridge(), "cases": [{"id": "LC1", "kind": "uniform", "q": 0}]}, "q=0", ["E_INVALID_VALUE"], ["cases[0].q"], "ct019_1.txt"),
    ("ct019_2_q_neg.json", {"bridge": bridge(), "cases": [{"id": "LC1", "kind": "uniform", "q": -5000}]}, "q=-5000", ["E_INVALID_VALUE"], ["cases[0].q"], "ct019_2.txt"),
    ("ct019_3_P0.json", {"bridge": bridge(), "cases": [{"id": "LC1", "kind": "point", "P": 0, "x": 10}]}, "P=0", ["E_INVALID_VALUE"], ["cases[0].P"], "ct019_3.txt"),
    ("ct019_4_P_neg.json", {"bridge": bridge(), "cases": [{"id": "LC1", "kind": "point", "P": -100, "x": 10}]}, "P=-100", ["E_INVALID_VALUE"], ["cases[0].P"], "ct019_4.txt"),
    ("ct019_5_x_neg.json", {"bridge": bridge(), "cases": [{"id": "LC1", "kind": "point", "P": 100000, "x": -1}]}, "x=-1", ["E_INVALID_LOAD_X"], ["cases[0].x"], "ct019_5.txt"),
    ("ct019_6_x_over.json", {"bridge": bridge(), "cases": [{"id": "LC1", "kind": "point", "P": 100000, "x": 25}]}, "x=25（L=20）", ["E_INVALID_LOAD_X"], ["cases[0].x"], "ct019_6.txt"),
]
for fname, obj, label, codes, hints, tr in load_cases:
    path = write_input(fname, obj)
    r, rep, actual, checks, out_abs = spec_fail(path, fname.replace(".json", "_req.json"), tr, codes, hints)
    add_case("CT-019", "荷载/位置越界：%s（inputs/%s）" % (label, fname),
             "python ui_params/req_cli.py --spec inputs/%s --out ... --report ..." % fname,
             label, "退出码 2；%s；字段 %s 报中文原因；不写/不覆盖 req.json" % (codes[0], hints[0]),
             actual, checks,
             ["inputs/%s" % fname, "outputs/%s" % fname.replace(".json", "_req.json"), "outputs/%s" % fname.replace(".json", "_req_report.json"), "transcripts/%s" % tr])

# ============================== CT-020 重复 id 与 Web/表单行为 ==============================
# 20-1 重复 id
dup = {"bridge": bridge(), "cases": [{"id": "LC1", "kind": "uniform", "q": 10000},
                                     {"id": "LC1", "kind": "point", "P": 100000, "x": 10}]}
p = write_input("ct020_1_dup_id.json", dup)
r, rep, actual, checks, _ = spec_fail(p, "ct020_1_req.json", "ct020_1.txt", ["E_INVALID_VALUE"], ["cases[1].id"])
add_case("CT-020", "① 重复 id（两条 LC1）",
         "python ui_params/req_cli.py --spec inputs/ct020_1_dup_id.json --out ... --report ...",
         "两条工况 id 均为 LC1", "退出码 2；E_INVALID_VALUE 指向 cases[1].id；不写/不覆盖 req.json",
         actual, checks, ["inputs/ct020_1_dup_id.json", "outputs/ct020_1_req_report.json", "transcripts/ct020_1.txt"])

# 20-2 非法 id：空格、超长、换行
id_cases = [
    ("ct020_2_bad_id_space.json", {"bridge": bridge(), "cases": [{"id": "bad id", "kind": "uniform", "q": 10000}]}, "id=\"bad id\"（含空格）", "ct020_2a.txt"),
    ("ct020_3_bad_id_len.json", {"bridge": bridge(), "cases": [{"id": "A" * 17, "kind": "uniform", "q": 10000}]}, "id 17 位（超 16 位上限）", "ct020_2b.txt"),
    ("ct020_4_bad_id_newline.json", {"bridge": bridge(), "cases": [{"id": "LC1\n", "kind": "uniform", "q": 10000}]}, "id=\"LC1\\n\"（尾部换行）", "ct020_2c.txt"),
]
for fname, obj, label, tr in id_cases:
    p = write_input(fname, obj)
    r, rep, actual, checks, _ = spec_fail(p, fname.replace(".json", "_req.json"), tr, ["E_INVALID_VALUE"], ["cases[0].id"])
    add_case("CT-020", "② 非法 id：%s（inputs/%s）" % (label, fname),
             "python ui_params/req_cli.py --spec inputs/%s --out ... --report ..." % fname,
             label, "退出码 2；E_INVALID_VALUE 指向 cases[0].id；不写/不覆盖 req.json",
             actual, checks,
             ["inputs/%s" % fname, "outputs/%s" % fname.replace(".json", "_req_report.json"), "transcripts/%s" % tr])

# 20-3 --form-spec 元数据
r = run(["ui_params/req_cli.py", "--form-spec"], "ct020_3_form_spec.txt")
fs = None
try:
    fs = json.loads(r["stdout"])
except Exception:
    pass
bt = (fs or {}).get("bridge_types", [])
ck = (fs or {}).get("case_kinds", [])
sm = (fs or {}).get("solver_methods", [])
sl = (fs or {}).get("solver_limits", {})
nl = (fs or {}).get("numeric_limits", {})
checks = [
    ("退出码 0 且 stdout 为合法 JSON", r["rc"] == 0 and fs is not None),
    ("bridge_types 3 项且连续梁 enabled=false", len(bt) == 3 and any(b.get("value") == "continuous" and b.get("enabled") is False for b in bt)),
    ("case_kinds 2 项（uniform/point）", len(ck) == 2 and {c.get("value") for c in ck} == {"uniform", "point"}),
    ("solver_methods 2 项（analytic/beam_fem）", len(sm) == 2 and {s.get("value") for s in sm} == {"analytic", "beam_fem"}),
    ("solver_limits 5~10001 默认 101", sl.get("n_points_min") == 5 and sl.get("n_points_max") == 10001 and sl.get("n_points_default") == 101),
    ("numeric_limits：id 1~16、nu [0, 0.5)", nl.get("id_min_len") == 1 and nl.get("id_max_len") == 16 and nl.get("nu_min") == 0.0 and nl.get("nu_max_exclusive") == 0.5),
]
add_case("CT-020", "③ --form-spec 元数据（键/选项/约束）",
         "python ui_params/req_cli.py --form-spec",
         "无输入", "退出码 0；合法 JSON；bridge_types 3（continuous 置灰）、case_kinds 2、solver_methods 2、limits 5~10001/101、id 1~16、0≤nu<0.5",
         "exit=%d；bridge_types=%d；case_kinds=%d；solver_methods=%d；solver_limits=%s" % (r["rc"], len(bt), len(ck), len(sm), sl),
         checks, ["transcripts/ct020_3_form_spec.txt"])

# 20-4 --case-map（有 name → 显示名；无 name → 回退 id）
r = run(["ui_params/req_cli.py", "--case-map", os.path.relpath(out1, os.getcwd()).replace("\\", "/")], "ct020_4_case_map.txt")
cm = None
try:
    cm = json.loads(r["stdout"])
except Exception:
    pass
c_map = (cm or {}).get("case_map", {})
checks = [
    ("退出码 0 且输出合法 JSON", r["rc"] == 0 and cm is not None),
    ("LC1→全跨均布、LC2→跨中集中力", c_map.get("LC1") == "全跨均布" and c_map.get("LC2") == "跨中集中力"),
]
r2m = run(["ui_params/req_cli.py", "--case-map", os.path.relpath(out2, os.getcwd()).replace("\\", "/")], "ct020_4_case_map_fallback.txt")
cm2 = None
try:
    cm2 = json.loads(r2m["stdout"])
except Exception:
    pass
checks.append(("无 name 工况回退为 id（LC1→LC1）", (cm2 or {}).get("case_map", {}).get("LC1") == "LC1"))
add_case("CT-020", "④ --case-map 显示名映射与无 name 回退",
         "python ui_params/req_cli.py --case-map outputs/ct016_1_req.json（及 ct016_2_req.json）",
         "ct016_1（LC1/LC2 有 name）、ct016_2（LC1 无 name）",
         "退出码 0；LC1→全跨均布、LC2→跨中集中力；无 name 回退 id",
         "exit=%d；case_map=%s；回退=%s" % (r["rc"], c_map, (cm2 or {}).get("case_map")),
         checks, ["transcripts/ct020_4_case_map.txt", "transcripts/ct020_4_case_map_fallback.txt"])

# 20-5 continuous 枚举
cont = {"bridge": bridge(type="continuous"), "cases": [{"id": "LC1", "kind": "uniform", "q": 10000}]}
p = write_input("ct020_5_continuous.json", cont)
r, rep, actual, checks, _ = spec_fail(p, "ct020_5_req.json", "ct020_5.txt", ["E_UNSUPPORTED_TYPE"], ["bridge.type"])
add_case("CT-020", "⑤ 桥型 continuous（v1.1 预留）",
         "python ui_params/req_cli.py --spec inputs/ct020_5_continuous.json --out ... --report ...",
         "bridge.type=continuous", "退出码 2；E_UNSUPPORTED_TYPE；不写/不覆盖 req.json",
         actual, checks, ["inputs/ct020_5_continuous.json", "outputs/ct020_5_req_report.json", "transcripts/ct020_5.txt"])

# 20-6 Web/表单行为（param_ui.py，仅本机 127.0.0.1）
port = 8792
web_out = os.path.join(OUT, "ct020_6_web_export.json")
if os.path.exists(web_out):
    os.remove(web_out)
srv = subprocess.Popen([sys.executable, "ui_params/param_ui.py", "--port", str(port), "--no-browser", "--output", web_out],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
weblog = []


def web_get(path):
    with urllib.request.urlopen("http://127.0.0.1:%d%s" % (port, path), timeout=5) as resp:
        return resp.status, resp.read().decode("utf-8")


def web_post(path, obj):
    data = json.dumps(obj).encode("utf-8")
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=data,
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")


try:
    ready = False
    for _ in range(40):
        try:
            web_get("/api/bootstrap")
            ready = True
            break
        except Exception:
            time.sleep(0.25)
    st_boot, boot_body = web_get("/api/bootstrap")
    st_idx, idx_body = web_get("/")
    valid = {"bridge": {"type": "simply_supported", "L": 20, "b": 0.3, "h": 0.8, "E": 3e10, "nu": 0.2},
             "cases": [{"id": "LC1", "name": "全跨均布", "kind": "uniform", "q": 10000}]}
    bad = {"bridge": {"type": "simply_supported", "L": -5, "b": 0.3, "h": 0.8, "E": 3e10, "nu": 0.5},
           "cases": [{"id": "bad id", "kind": "point", "P": 0, "x": 25}]}
    bad_x = {"bridge": {"type": "simply_supported", "L": 20, "b": 0.3, "h": 0.8, "E": 3e10, "nu": 0.2},
             "cases": [{"id": "LC1", "kind": "point", "P": 100000, "x": 25}]}
    st_v1, v1_body = web_post("/api/validate", valid)
    st_v2, v2_body = web_post("/api/validate", bad)
    st_v3, v3_body = web_post("/api/validate", bad_x)
    st_e1, e1_body = web_post("/api/export", bad)
    exists_after_bad = os.path.exists(web_out)
    st_e2, e2_body = web_post("/api/export", valid)
    exists_after_ok = os.path.exists(web_out)
    web_req = load_json(web_out)
    weblog.append({"GET /api/bootstrap": [st_boot, len(boot_body)], "GET /": [st_idx, len(idx_body), "参数" in idx_body],
                   "POST /api/validate valid": [st_v1, v1_body[:400]], "POST /api/validate bad": [st_v2, v2_body[:900]],
                   "POST /api/validate bad_x": [st_v3, v3_body[:400]],
                   "POST /api/export bad": [st_e1, e1_body[:400]], "POST /api/export valid": [st_e2, e2_body[:400]]})
finally:
    srv.terminate()
    try:
        srv.wait(timeout=5)
    except Exception:
        srv.kill()
with open(os.path.join(TR, "ct020_6_web.json"), "w", encoding="utf-8") as f:
    json.dump(weblog, f, ensure_ascii=False, indent=2)

v1j = json.loads(v1_body) if v1_body.startswith("{") else {}
v2j = json.loads(v2_body) if v2_body.startswith("{") else {}
v3j = json.loads(v3_body) if v3_body.startswith("{") else {}
e1j = json.loads(e1_body) if e1_body.startswith("{") else {}
e2j = json.loads(e2_body) if e2_body.startswith("{") else {}
v2_fields = [i.get("field") for i in v2j.get("issues", [])]
v2_codes = [i.get("code") for i in v2j.get("issues", [])]
v3_codes = [i.get("code") for i in v3j.get("issues", [])]
checks = [
    ("服务启动成功，/api/bootstrap 200 且含 bridge_fields/presets", st_boot == 200 and "bridge_fields" in json.loads(boot_body) and "presets" in json.loads(boot_body)),
    ("GET / 200 且页面含中文表单文案", st_idx == 200 and "参数" in idx_body),
    ("POST /api/validate 合法 → ok=true、issues=[]、req 非空", st_v1 == 200 and v1j.get("ok") is True and v1j.get("issues") == [] and isinstance(v1j.get("req"), dict)),
    ("POST /api/validate 非法 → ok=false、4 项问题（L/nu/id/P）中文", st_v2 == 200 and v2j.get("ok") is False and len(v2j.get("issues", [])) == 4 and set(v2_fields) == {"bridge.L", "bridge.nu", "cases[0].id", "cases[0].P"}),
    ("POST /api/validate 仅 x=25>L（L=20 有效）→ ok=false、E_INVALID_LOAD_X 指向 cases[0].x", st_v3 == 200 and v3j.get("ok") is False and v3_codes == ["E_INVALID_LOAD_X"] and [i.get("field") for i in v3j.get("issues", [])] == ["cases[0].x"]),
    ("POST /api/export 非法 → ok=false 且不写文件", st_e1 == 200 and e1j.get("ok") is False and not exists_after_bad),
    ("POST /api/export 合法 → ok=true、写出 req.json、内容为合法请求（schema_version=1.0）", st_e2 == 200 and e2j.get("ok") is True and exists_after_ok and (web_req or {}).get("schema_version") == "1.0"),
]
add_case("CT-020", "⑥ Web/表单行为（param_ui.py：bootstrap/页面/校验/导出）",
         "python ui_params/param_ui.py --port %d --no-browser；GET /api/bootstrap、GET /、POST /api/validate（合法/非法）、POST /api/export（非法/合法）" % port,
         "合法：简支 L=20 q=10000；非法①：L=-5、nu=0.5、id=\"bad id\"、P=0、x=25（L 无效时 x 检查不展开）；非法②：仅 x=25>L（L=20、P=100000）",
         "bootstrap 200；页面含表单；合法校验 ok=true；非法① 4 项中文逐项；非法② 单独报 E_INVALID_LOAD_X；非法导出不写文件；合法导出写出合法 req.json",
         "bootstrap=%d；index=%d；validate(合法).ok=%s；validate(非法①).ok=%s issues=%d codes=%s；validate(非法② x越界).ok=%s codes=%s；export(非法).ok=%s 文件存在=%s；export(合法).ok=%s 文件存在=%s" % (
             st_boot, st_idx, v1j.get("ok"), v2j.get("ok"), len(v2j.get("issues", [])), v2_codes, v3j.get("ok"), v3_codes, e1j.get("ok"), exists_after_bad, e2j.get("ok"), exists_after_ok),
         checks, ["transcripts/ct020_6_web.json", "outputs/ct020_6_web_export.json"])

# ============================== 汇总输出 ==============================
total = len(RESULTS)
passed = sum(1 for r in RESULTS if r["verdict"] == "PASS")
by_ct = {}
for r in RESULTS:
    d = by_ct.setdefault(r["ct"], {"PASS": 0, "FAIL": 0})
    d[r["verdict"]] += 1
summary = {"module": "ui_params", "tester": "王鹏博（组长，模拟外组）", "ct_range": "CT-016~CT-020",
           "total_checks": total, "passed": passed, "failed": total - passed, "by_ct": by_ct,
           "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "results": RESULTS}
with open(os.path.join(EV, "ct_results.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)
print("TOTAL", total, "PASS", passed, "FAIL", total - passed, by_ct)
sys.exit(0 if passed == total else 1)
