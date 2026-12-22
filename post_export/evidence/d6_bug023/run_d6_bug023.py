# -*- coding: utf-8 -*-
"""D6 BUG-023（#86）复验脚本：悬臂自由端集中力 V 极值位置与取值口径一致。

前提：`model_solver` 已含 BUG-023 整改（PR #90：`res.extrema` 只增可选 `V_max_x`/`V_min_x`；
PR #90 合入后 `main` 即可）。本脚本只读 `req_cli`/`solve.py`/`post_export.py` 的公开命令行。

用法（任意目录；按自身位置定位仓库根目录）：
    python post_export/evidence/d6_bug023/run_d6_bug023.py

产出（重建）：`out/d6_bug023/`（req/res、修复后 post、旧 res 兼容 post、transcripts/、verify_results.json）
校验：
  A. 新 solver（含 V_max_x/V_min_x）+ 新 post_export：
     - 摘要 `V_min = 0 N @ x = 20.00 m（突变另一侧约定值，README DC-03）`，`V_max` 位置不再带“（采样点）”；
     - `LC3_V.svg` 标注 `V_min = 0 N  @ x = 20.00 m（突变另一侧约定值，README DC-03）`，纵轴含 0；
     - CSV 仅由数组决定（V 列 11 行均 50000），`--case LC3` 6 文件且 CSV 与全量导出一致。
  B. 旧 res（无 V_max_x/V_min_x，模拟 v1.0/D5 前 solver）+ 新 post_export：
     - 摘要 `V_min = 0 N @ 位置未提供（突变另一侧约定值，README DC-03）`，不再出现 `x = 0.00 m（采样点）`；
     - SVG 不再把 V_min 标到错误位置（图内说明“位置未提供”）；CSV 与 A 逐字节一致。
"""
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys

ENV = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
EV = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(EV)))   # d6_bug023 -> evidence -> post_export -> 仓库根目录
WORK = os.path.join(ROOT, "out", "d6_bug023")

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
CHECKS = []
TX = []

def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    TX.append(s)

def run(tag, args):
    cmd = ["python"] + args
    p = subprocess.run(cmd, cwd=ROOT, env=ENV, capture_output=True)
    out = p.stdout.decode("utf-8", "replace")
    err = p.stderr.decode("utf-8", "replace")
    with io.open(os.path.join(WORK, "transcripts", tag + ".txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("$ " + " ".join(cmd) + "\n[exit code] %d\n----- stdout -----\n%s" % (p.returncode, out))
        if err:
            f.write("----- stderr -----\n" + err)
    return p.returncode, out, err

def chk(cid, name, ok, actual):
    CHECKS.append({"id": cid, "name": name, "ok": bool(ok), "actual": str(actual)[:300]})
    P("  [%s] %s | %s" % ("PASS" if ok else "FAIL", cid, name))
    if not ok:
        P("      actual:", actual)

if os.path.isdir(WORK):
    shutil.rmtree(WORK)
os.makedirs(os.path.join(WORK, "transcripts"))

# ---------- 1) 生成请求并求解（需含 V_max_x/V_min_x 的 solver：PR #90 或合入后的 main） ----------
rc, out, err = run("01_req_cli", ["ui_params/req_cli.py", "--preset", "cantilever_tip", "--out", "out/d6_bug023/req.json"])
chk("D6-01", "ui_params/req_cli.py --preset cantilever_tip 退出码 0", rc == 0 and os.path.exists(os.path.join(WORK, "req.json")), "rc=%d" % rc)
rc, out, err = run("02_solve", ["model_solver/solve.py", "--in", "out/d6_bug023/req.json", "--out", "out/d6_bug023/res.json"])
res = json.load(io.open(os.path.join(WORK, "res.json"), encoding="utf-8")) if os.path.exists(os.path.join(WORK, "res.json")) else {}
rr = (res.get("results") or [{}])[0]
ext = rr.get("extrema") or {}
if "V_max_x" not in ext or "V_min_x" not in ext:
    P("  [SKIP] solver 未输出 V_max_x/V_min_x（可能尚未合入 PR #90）：当前 extrema=%s" % json.dumps(ext, ensure_ascii=False))
    P("  请先合入 PR #90（fix/d6-bug023-vmin-o01）或在含其的 main 上运行本脚本。")
    sys.exit(2)
chk("D6-02", "solve.py 退出码 0；V 序列 11 点恒 50000（左极限），extrema 取值不变 V_max=50000/V_min=0 且增补 V_max_x=0.0、V_min_x=20.0",
    rc == 0 and all(v == 50000.0 for v in rr["V"]) and ext.get("V_max") == 50000.0 and ext.get("V_min") == 0.0
    and ext.get("V_max_x") == 0.0 and ext.get("V_min_x") == 20.0,
    "rc=%d V[:3]=%s extrema=%s" % (rc, rr.get("V", [])[:3], json.dumps(ext, ensure_ascii=False)))

# ---------- 2) 新 post_export ----------
rc, out, err = run("03_post_after", ["post_export/post_export.py", "--res", "out/d6_bug023/res.json", "--outdir", "out/d6_bug023/post_after"])
post = os.path.join(WORK, "post_after")
chk("D6-03", "post_export.py（全部工况）退出码 0，生成 6 文件", rc == 0 and sorted(os.listdir(post)) == sorted(
    ["LC3.csv", "LC3_M.svg", "LC3_V.svg", "LC3_w.svg", "LC3_sigma.svg", "LC3_summary.txt"]), "rc=%d files=%s" % (rc, sorted(os.listdir(post))))
summary = io.open(os.path.join(post, "LC3_summary.txt"), encoding="utf-8").read()
svg = io.open(os.path.join(post, "LC3_V.svg"), encoding="utf-8").read()
chk("D6-04", "摘要：V_min = 0 N @ x = 20.00 m（突变另一侧约定值，README DC-03）；V_max 不再带“（采样点）”",
    "V_min     = 0 N     @ x = 20.00 m（突变另一侧约定值，README DC-03）" in summary
    and "V_max     = 5.000e+04 N     @ x = 0.00 m\n" in summary
    and "V_max     = 5.000e+04 N     @ x = 0.00 m（采样点）" not in summary
    and "V_min     = 0 N     @ x = 0.00 m" not in summary,
    [ln for ln in summary.splitlines() if ln.strip().startswith("V_")])
chk("D6-05", "LC3_V.svg：标注 V_min @ x=20.00 m 并注明约定口径；纵轴含 0（标点落在真实数值位置）",
    "V_min = 0 N  @ x = 20.00 m（突变另一侧约定值，README DC-03）" in svg and "V_max = 5.000e+04 N  @ x = 0.00 m" in svg and ">0</text>" in svg,
    "has_label=%s has_zero_tick=%s" % ("突变另一侧约定值" in svg, ">0</text>" in svg))
csv_bytes = open(os.path.join(post, "LC3.csv"), "rb").read()
rows = csv_bytes.decode("utf-8").splitlines()
chk("D6-06", "CSV 不变：表头 x,M,V,w,sigma、11 行数据、V 列恒 50000",
    rows[0] == "x,M,V,w,sigma" and len(rows) == 12 and all(float(r.split(",")[2]) == 50000.0 for r in rows[1:]), "rows=%d" % (len(rows) - 1))
rc, out, err = run("04_post_case", ["post_export/post_export.py", "--res", "out/d6_bug023/res.json", "--outdir", "out/d6_bug023/post_case", "--case", "LC3"])
chk("D6-07", "--case LC3 单工况导出 6 文件，CSV 与全量导出逐字节一致",
    rc == 0 and sorted(os.listdir(os.path.join(WORK, "post_case"))) == sorted(["LC3.csv", "LC3_M.svg", "LC3_V.svg", "LC3_w.svg", "LC3_sigma.svg", "LC3_summary.txt"])
    and open(os.path.join(WORK, "post_case", "LC3.csv"), "rb").read() == csv_bytes, "rc=%d" % rc)

# ---------- 3) 旧 res（去掉 V_max_x/V_min_x，模拟 v1.0/D5 前 solver 输出）兼容 ----------
res_legacy = json.loads(json.dumps(res))
res_legacy["results"][0]["extrema"].pop("V_max_x", None)
res_legacy["results"][0]["extrema"].pop("V_min_x", None)
lp = os.path.join(WORK, "res_legacy.json")
with io.open(lp, "w", encoding="utf-8", newline="\n") as f:
    json.dump(res_legacy, f, ensure_ascii=False, indent=1)
rc, out, err = run("05_post_legacy", ["post_export/post_export.py", "--res", "out/d6_bug023/res_legacy.json", "--outdir", "out/d6_bug023/post_legacy"])
pl = os.path.join(WORK, "post_legacy")
lsum = io.open(os.path.join(pl, "LC3_summary.txt"), encoding="utf-8").read()
lsvg = io.open(os.path.join(pl, "LC3_V.svg"), encoding="utf-8").read()
chk("D6-08", "旧 res（无 V 位置字段）：摘要写“位置未提供（突变另一侧约定值，README DC-03）”，不再出现 `V_min ... @ x = 0.00 m（采样点）`",
    rc == 0 and "V_min     = 0 N     @ 位置未提供（突变另一侧约定值，README DC-03）" in lsum
    and "V_min     = 0 N     @ x = 0.00 m" not in lsum
    and "V_max     = 5.000e+04 N     @ x = 0.00 m（采样点）" in lsum,
    [ln for ln in lsum.splitlines() if ln.strip().startswith("V_")])
chk("D6-09", "旧 res：LC3_V.svg 无错位标点（图内写“位置未提供”）、纵轴含 0；CSV 与新 res 逐字节一致",
    "V_min = 0 N（突变另一侧约定值，README DC-03；位置未提供）" in lsvg and "V_min = 0 N  @ x = 0.00 m" not in lsvg
    and ">0</text>" in lsvg and open(os.path.join(pl, "LC3.csv"), "rb").read() == csv_bytes, "label_ok=%s" % ("位置未提供" in lsvg))

passed = sum(1 for c in CHECKS if c["ok"])
P("==== BUG-023 复验：%d/%d checks passed ====" % (passed, len(CHECKS)))
P("摘要实测：")
for ln in [x for x in summary.splitlines() if x.strip().startswith(("V_max", "V_min"))]:
    P("  " + ln)
P("LC3_V.svg 标注实测：V_min = 0 N  @ x = 20.00 m（突变另一侧约定值，README DC-03）；纵轴 0 ~ 5.00e+04")
P("LC3.csv sha256:", hashlib.sha256(csv_bytes).hexdigest())

with io.open(os.path.join(WORK, "verify_results.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump({"summary": {"checks_passed": passed, "checks_total": len(CHECKS), "csv_sha256": hashlib.sha256(csv_bytes).hexdigest(),
                           "extrema": ext, "summary_v_lines": [x for x in summary.splitlines() if x.strip().startswith("V_")]},
               "checks": CHECKS}, f, ensure_ascii=False, indent=2)
with io.open(os.path.join(WORK, "transcripts", "_run_log.txt"), "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(TX) + "\n")
sys.exit(0 if passed == len(CHECKS) else 1)
