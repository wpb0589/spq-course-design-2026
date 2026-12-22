#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""D5 模拟外组测试：按杨喆发布的 CT 表 v8 复跑其中涉及 ui_params 的 4 条用例（CT-020/024/025/026）。

在全新浅克隆 v1.0 @ 3eaffff（仓库根目录）上执行；只用公开文档、--help、--form-spec 与中文提示。
用法：python run_ct_v8_align.py [v1.0 克隆目录]
"""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path("out/d5/v1_wpb").resolve()
LOGS = HERE / "transcripts"
OUTS = HERE / "outputs"
LOGS.mkdir(parents=True, exist_ok=True)
OUTS.mkdir(parents=True, exist_ok=True)
PY = sys.executable


def run(tag, args, redirect_stdout=None):
    cmd = [PY] + args
    if redirect_stdout is not None:
        with open(redirect_stdout, "wb") as fh:
            p = subprocess.run(cmd, cwd=str(REPO), stdout=fh, stderr=subprocess.PIPE, timeout=120)
        err = p.stderr.decode("utf-8", errors="replace")
        out = (Path(redirect_stdout).read_bytes().decode("utf-8", errors="replace"))
        p_rc = p.returncode
    else:
        p = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        p_rc = p.returncode
        out = ((p.stdout or "") + (p.stderr or "")).strip()
        err = p.stderr or ""
    (LOGS / (tag + ".txt")).write_text(
        "执行时间: %s\n$ python %s\n[exit %d]\n%s\n" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), " ".join(args), p_rc, out),
        encoding="utf-8")
    return p_rc, out


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


results = []


def add(ct, name, ok, expect, actual, evidence):
    results.append({"ct": ct, "name": name, "verdict": "PASS" if ok else "FAIL",
                    "expected": expect, "actual": actual, "evidence": evidence})


# CT-020 preset combo → req.json → --check
rel_req = "out/ct020_req.json"
rc1, out1 = run("v8_CT-020_preset_combo", ["ui_params/req_cli.py", "--preset", "combo", "--out", rel_req])
rc2, out2 = run("v8_CT-020_check", ["ui_params/req_cli.py", "--check", rel_req])
req = load_json(REPO / rel_req) if (REPO / rel_req).exists() else {}
ids = [c.get("id") for c in req.get("cases", [])]
ok = rc1 == 0 and rc2 == 0 and ids == ["LC1", "LC2", "LC3", "LC4"]
add("v8-CT-020", "参数/工况→req.json（CLI，--preset combo）", ok,
    "两条命令均退出码 0；生成 req.json 含 LC1~LC4 共 4 工况", "rc=[%d, %d]；cases=%s" % (rc1, rc2, ids),
    "transcripts/v8_CT-020_preset_combo.txt, transcripts/v8_CT-020_check.txt, outputs/ct020_req.json")

# CT-024 invalid_multi_errors
rel_bad = "out/ct024_req.json"
if (REPO / rel_bad).exists():
    (REPO / rel_bad).unlink()
rc, out = run("v8_CT-024_invalid_multi", ["ui_params/req_cli.py", "--spec", "ui_params/examples/invalid_multi_errors.json", "--out", rel_bad])
codes = []
for line in out.splitlines():
    if "[E_" in line:
        codes.append(line.split("[", 1)[1].split("]", 1)[0])
exists = (REPO / rel_bad).exists()
ok = rc == 2 and len(codes) == 6 and ("E_INVALID_VALUE" in codes) and ("E_INVALID_LOAD_X" in codes) and not exists
add("v8-CT-024", "非法表单拦截（examples/invalid_multi_errors.json）", ok,
    "退出码 2；中文逐项错误 6 条（含 E_INVALID_VALUE/E_INVALID_LOAD_X）；out/ct024_req.json 未生成",
    "rc=%d；issues=%d；codes=%s；req_exists=%s" % (rc, len(codes), codes, exists),
    "transcripts/v8_CT-024_invalid_multi.txt")

# CT-025 --form-spec (must -X utf8)
fs_path = OUTS / "ct025_form_spec.json"
rc, out = run("v8_CT-025_form_spec", ["-X", "utf8", "ui_params/req_cli.py", "--form-spec"], redirect_stdout=str(fs_path))
try:
    fs = json.loads(fs_path.read_text(encoding="utf-8"))
    utf8_ok = True
except Exception as e:
    fs, utf8_ok = {}, False
lim = fs.get("solver_limits", {})
nlim = fs.get("numeric_limits", {})
ok = (rc == 0 and utf8_ok and len(fs.get("bridge_types", [])) == 3 and len(fs.get("bridge_fields", [])) == 5
      and len(fs.get("case_kinds", [])) == 2 and len(fs.get("solver_methods", [])) == 2
      and lim.get("n_points_min") == 5 and lim.get("n_points_max") == 10001 and lim.get("n_points_default") == 101
      and nlim.get("id_min_len") == 1 and nlim.get("id_max_len") == 16 and nlim.get("nu_min") == 0.0 and nlim.get("nu_max_exclusive") == 0.5)
add("v8-CT-025", "--form-spec 机器可读表单元数据（-X utf8 重定向）", ok,
    "退出码 0；stdout 为合法 UTF-8 JSON；bridge_types=3、bridge_fields=5、case_kinds=2、solver_methods=2、solver_limits 5~10001 默认 101、numeric_limits id 1~16、0≤nu<0.5",
    "rc=%d；utf8_json=%s；bytes=%d；bridge_types=%d、bridge_fields=%d、case_kinds=%d、solver_methods=%d；solver_limits=%s；numeric_limits=%s" % (
        rc, utf8_ok, fs_path.stat().st_size, len(fs.get("bridge_types", [])), len(fs.get("bridge_fields", [])),
        len(fs.get("case_kinds", [])), len(fs.get("solver_methods", [])), lim, nlim),
    "transcripts/v8_CT-025_form_spec.txt, outputs/ct025_form_spec.json")

# CT-026 d3_form_strings + --report + --case-map
rel_req26 = "out/ct026_req.json"
rel_rep26 = "out/ct026_report.json"
for f in (rel_req26, rel_rep26):
    if (REPO / f).exists():
        (REPO / f).unlink()
rc1, out1 = run("v8_CT-026_spec_report", ["ui_params/req_cli.py", "--spec", "ui_params/examples/d3_form_strings.json",
                                          "--out", rel_req26, "--report", rel_rep26])
rc2, out2 = run("v8_CT-026_case_map", ["ui_params/req_cli.py", "--case-map", rel_req26])
rep = load_json(REPO / rel_rep26) if (REPO / rel_rep26).exists() else {}
cm = {}
for line in out2.splitlines():
    pass
# --case-map 的 stdout 为 JSON；从输出中提取
try:
    start = out2.index("{")
    cm = json.loads(out2[start:]).get("case_map", {})
except Exception:
    cm = {}
ok = (rc1 == 0 and rc2 == 0 and rep.get("ok") is True and rep.get("issues") == []
      and all(k in rep for k in ("ok", "issues", "summary", "cases", "case_map"))
      and cm.get("LC1") == "全跨均布" and cm.get("LC2") == "LC2")
add("v8-CT-026", "表单 raw JSON→req.json + 结构化 report + 显示名映射", ok,
    "两条命令均退出码 0；report ok=true、issues=[]、含 ok/issues/summary/cases/case_map；case_map LC1→全跨均布、LC2→LC2",
    "rc=[%d, %d]；report.ok=%s；issues=%s；keys=%s；case_map=%s" % (rc1, rc2, rep.get("ok"), rep.get("issues"), sorted(rep.keys()), cm),
    "transcripts/v8_CT-026_spec_report.txt, transcripts/v8_CT-026_case_map.txt, outputs/ct026_req.json, outputs/ct026_report.json")

summary = {
    "executor": "王鹏博（组长，模拟外组身份；组内模拟外组测试，非真实第三方）",
    "version": "v1.0 @ 3eaffff（全新浅克隆）",
    "clone_dir": str(REPO),
    "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "source_table": "tests/cross_test_checklist.md v8（杨喆发布）中 ui_params 相关 CT-020/024/025/026",
    "results": results,
    "total": len(results),
    "passed": sum(1 for x in results if x["verdict"] == "PASS"),
}
(HERE / "v8_align_results.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print("total=%d passed=%d" % (summary["total"], summary["passed"]))
for x in results:
    print(x["ct"], x["verdict"], "|", x["actual"])
