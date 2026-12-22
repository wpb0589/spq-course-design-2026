#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""D5 模拟外组测试：杨喆发布的 CT 表 v8 中王鹏博段 CT-001~CT-007 的真实执行留痕。

在全新浅克隆 v1.0 @ 3eaffff（仓库根目录）上执行；只用 solve.py 与产物，不调用 plugin_core。
用法：python run_ct001_007.py [v1.0 克隆目录]
"""
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path("out/d5/v1_wpb").resolve()
LOGS = HERE / "logs"
INPUTS = HERE / "inputs"
LOGS.mkdir(parents=True, exist_ok=True)
INPUTS.mkdir(parents=True, exist_ok=True)


def run(tag, args):
    p = subprocess.run([sys.executable] + args, cwd=str(REPO), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=120)
    out = ((p.stdout or "") + (p.stderr or "")).strip()
    (LOGS / (tag + ".txt")).write_text(
        "执行时间: %s\n$ python %s\n[exit %d]\n%s\n" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                                       " ".join(args), p.returncode, out),
        encoding="utf-8")
    return p.returncode, out


def load_res(rel):
    try:
        return json.loads((REPO / rel).read_text(encoding="utf-8"))
    except Exception:
        return {}


def write_input(name, obj):
    path = INPUTS / name
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    rel = "out/" + name
    (REPO / rel).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return rel


base = json.loads((REPO / "fixtures/req_simple_uniform.json").read_text(encoding="utf-8"))
mid = json.loads((REPO / "fixtures/req_simple_midpoint.json").read_text(encoding="utf-8"))
results = []


def check(ct, tag, rc, out, cond, expect, detail):
    verdict = "PASS" if cond else "FAIL"
    results.append({"ct": ct, "tag": tag, "rc": rc, "verdict": verdict, "expected": expect, "actual": detail,
                    "log": "logs/%s.txt" % tag})


# CT-001 V-001 简支均布
rc, out = run("CT-001", ["model_solver/solve.py", "--in", "fixtures/req_simple_uniform.json", "--out", "out/ct001.json"])
r = load_res("out/ct001.json")
ext = (r.get("results") or [{}])[0].get("extrema", {}) if r.get("results") else {}
ok = rc == 0 and r.get("ok") is True and abs(ext.get("M_max", 0) - 500000.0) < 1e-3 and abs(ext.get("w_max", 0) - 0.054253472222) < 1e-9
check("CT-001", "CT-001", rc, out, ok, "退出码 0；ok=true，M_max=500000.0，w_max=0.054253472222",
      "rc=%d ok=%s M_max=%s w_max=%s" % (rc, r.get("ok"), ext.get("M_max"), ext.get("w_max")))

# CT-002 V-002 简支跨中集中力
rc, out = run("CT-002", ["model_solver/solve.py", "--in", "fixtures/req_simple_midpoint.json", "--out", "out/ct002.json"])
r = load_res("out/ct002.json")
ext = (r.get("results") or [{}])[0].get("extrema", {}) if r.get("results") else {}
ok = rc == 0 and r.get("ok") is True and abs(ext.get("M_max", 0) - 500000.0) < 1e-3 and abs(ext.get("w_max", 0) - 0.043402777778) < 1e-9
check("CT-002", "CT-002", rc, out, ok, "退出码 0；ok=true，M_max=500000.0，w_max=0.043402777778",
      "rc=%d ok=%s M_max=%s w_max=%s" % (rc, r.get("ok"), ext.get("M_max"), ext.get("w_max")))

# CT-003 V-003 悬臂自由端集中力
c3 = json.loads(json.dumps(mid))
c3["bridge"]["type"] = "cantilever"
c3["cases"][0]["id"] = "LC3"
c3["cases"][0]["P"] = 50000.0
c3["cases"][0]["x"] = 20.0
rel3 = write_input("ct003_cantilever.json", c3)
rc, out = run("CT-003", ["model_solver/solve.py", "--in", rel3, "--out", "out/ct003.json"])
r = load_res("out/ct003.json")
ext = (r.get("results") or [{}])[0].get("extrema", {}) if r.get("results") else {}
ok = rc == 0 and r.get("ok") is True and abs(ext.get("M_min", 0) + 1000000.0) < 1e-3 and abs(ext.get("w_max", 0) - 0.347222222222) < 1e-9
check("CT-003", "CT-003", rc, out, ok, "退出码 0；ok=true，M_min=-1000000.0，w_max=0.347222222222",
      "rc=%d ok=%s M_min=%s w_max=%s" % (rc, r.get("ok"), ext.get("M_min"), ext.get("w_max")))

# CT-004 L/b/h/E <= 0
c4_details = []
ok4 = True
for fld, val in (("L", 0), ("b", 0), ("h", 0), ("E", 0)):
    c = json.loads(json.dumps(base))
    c["bridge"][fld] = val
    rel = write_input("ct004_%s0.json" % fld, c)
    rc, out = run("CT-004_%s" % fld, ["model_solver/solve.py", "--in", rel, "--out", "out/ct004_%s.json" % fld])
    r = load_res("out/ct004_%s.json" % fld)
    err = r.get("error") or {}
    code = err.get("code") if isinstance(err, dict) else None
    ok4 = ok4 and rc == 2 and code == "E_INVALID_VALUE"
    c4_details.append("%s=0:rc=%d,%s" % (fld, rc, code))
check("CT-004", "CT-004", 2 if ok4 else 1, "", ok4, "L/b/h/E=0 四组均退出码 2、顶层 E_INVALID_VALUE", "; ".join(c4_details))

# CT-005 nu 边界
c5_details = []
ok5 = True
for nu in (-0.1, 0.5, 0.9):
    c = json.loads(json.dumps(base))
    c["bridge"]["nu"] = nu
    rel = write_input("ct005_nu_%s.json" % str(nu).replace("-", "neg").replace(".", "p"), c)
    rc, out = run("CT-005_nu_%s" % str(nu).replace("-", "neg").replace(".", "p"),
                  ["model_solver/solve.py", "--in", rel, "--out", "out/ct005_nu.json"])
    r = load_res("out/ct005_nu.json")
    err = r.get("error") or {}
    code = err.get("code") if isinstance(err, dict) else None
    ok5 = ok5 and rc == 2 and code == "E_INVALID_VALUE"
    c5_details.append("nu=%s:rc=%d,%s" % (nu, rc, code))
c = json.loads(json.dumps(base))
c["bridge"].pop("nu", None)
rel = write_input("ct005_no_nu.json", c)
rc, out = run("CT-005_no_nu", ["model_solver/solve.py", "--in", rel, "--out", "out/ct005_no_nu.json"])
r = load_res("out/ct005_no_nu.json")
ok5 = ok5 and rc == 0 and r.get("ok") is True
c5_details.append("nu省略:rc=%d,ok=%s" % (rc, r.get("ok")))
check("CT-005", "CT-005", 2 if ok5 else 1, "", ok5, "nu=-0.1/0.5/0.9 均退出码 2、E_INVALID_VALUE；nu 省略退出码 0、ok=true", "; ".join(c5_details))

# CT-006 q<=0 / P<=0 / x<0 / x>L
c6_details = []
ok6 = True
c = json.loads(json.dumps(base))
c["cases"][0]["q"] = 0
rel = write_input("ct006_q0.json", c)
rc, out = run("CT-006_q0", ["model_solver/solve.py", "--in", rel, "--out", "out/ct006_q0.json"])
r = load_res("out/ct006_q0.json")
res0 = (r.get("results") or [{}])[0]
err = (res0.get("error") or {}) if isinstance(res0, dict) else {}
ok6 = ok6 and rc == 2 and err.get("code") == "E_INVALID_VALUE"
c6_details.append("q=0:rc=%d,case_code=%s" % (rc, err.get("code")))

c = json.loads(json.dumps(mid))
c["cases"][0]["P"] = 0
rel = write_input("ct006_P0.json", c)
rc, out = run("CT-006_P0", ["model_solver/solve.py", "--in", rel, "--out", "out/ct006_P0.json"])
r = load_res("out/ct006_P0.json")
res0 = (r.get("results") or [{}])[0]
err = (res0.get("error") or {}) if isinstance(res0, dict) else {}
ok6 = ok6 and rc == 2 and err.get("code") == "E_INVALID_VALUE"
c6_details.append("P=0:rc=%d,case_code=%s" % (rc, err.get("code")))

for tag, xv in (("xneg", -1), ("xover", 25)):
    c = json.loads(json.dumps(mid))
    c["cases"][0]["x"] = xv
    rel = write_input("ct006_%s.json" % tag, c)
    rc, out = run("CT-006_%s" % tag, ["model_solver/solve.py", "--in", rel, "--out", "out/ct006_%s.json" % tag])
    r = load_res("out/ct006_%s.json" % tag)
    res0 = (r.get("results") or [{}])[0]
    err = (res0.get("error") or {}) if isinstance(res0, dict) else {}
    ok6 = ok6 and rc == 2 and err.get("code") == "E_INVALID_LOAD_X"
    c6_details.append("x=%s:rc=%d,case_code=%s" % (xv, rc, err.get("code")))
check("CT-006", "CT-006", 2 if ok6 else 1, "", ok6, "q=0、P=0 退出码 2 工况级 E_INVALID_VALUE；x=-1、x=25 退出码 2 工况级 E_INVALID_LOAD_X", "; ".join(c6_details))

# CT-007 n_points 边界
c7_details = []
ok7 = True
for n in (4, 10002):
    c = json.loads(json.dumps(base))
    c["solver"]["n_points"] = n
    rel = write_input("ct007_np%d.json" % n, c)
    rc, out = run("CT-007_np%d" % n, ["model_solver/solve.py", "--in", rel, "--out", "out/ct007_np%d.json" % n])
    r = load_res("out/ct007_np%d.json" % n)
    err = r.get("error") or {}
    code = err.get("code") if isinstance(err, dict) else None
    ok7 = ok7 and rc == 2 and code == "E_INVALID_VALUE"
    c7_details.append("n_points=%d:rc=%d,%s" % (n, rc, code))
check("CT-007", "CT-007", 2 if ok7 else 1, "", ok7, "n_points=4、10002 均退出码 2、E_INVALID_VALUE", "; ".join(c7_details))

summary = {
    "executor": "王鹏博（组长，模拟外组身份；组内模拟外组测试，非真实第三方）",
    "version": "v1.0 @ 3eaffff（全新浅克隆）",
    "clone_dir": str(REPO),
    "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "python": sys.version.split()[0],
    "results": results,
    "total": len(results),
    "passed": sum(1 for x in results if x["verdict"] == "PASS"),
}
(HERE / "ct001_007_results.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print("total=%d passed=%d" % (summary["total"], summary["passed"]))
for x in results:
    print(x["ct"], x["verdict"], "|", x["actual"])
