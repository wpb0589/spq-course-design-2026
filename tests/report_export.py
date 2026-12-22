# -*- coding: utf-8 -*-
"""测试执行汇总与质量指标导出脚本（杨喆 / 测试与质量度量）。

用途：一次运行完成三件事，并把结果写成 JSON + Markdown，直接作为
03 软件测试报告 / 04 软件质量改进报告（V1.0→V2.0 指标对比）的取数来源：
  1. 执行 tests/ 下全部自动化用例，统计通过/失败/错误/预期失败与逐用例耗时；
  2. 用独立 oracle（tests/oracle.py）核对 V-001~V-003 在 analytic 与 beam_fem
     两种求解方法下的相对误差，并读取 FEM 的 meta.error / meta.convergence；
  3. 调用 batch_runner 统计批量工况的墙钟耗时（可 --repeat 取平均）。

只依赖标准库，不启动 FastCAE 界面。

用法：
    python tests/report_export.py                       # 默认写 tests/evidence/test_report.json 与 .md
    python tests/report_export.py --repeat 3            # 批量耗时每批重复 3 次取平均
    python tests/report_export.py --no-batch            # 跳过耗时统计（只跑用例与理论解核对）
    python tests/report_export.py --all-suites          # 另实跑 ui_params / post_export 套件，给出全量回归口径
    python tests/report_export.py --label V1.0          # 可选：手工覆盖版本标签；默认自动取 git tag/提交
"""
from __future__ import annotations

import argparse
import io
import json
import platform
import re
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SOLVE = ROOT / "model_solver" / "solve.py"
sys.path.insert(0, str(HERE))
import batch_runner as B  # noqa: E402  同目录批量耗时脚本
import oracle as O  # noqa: E402  独立理论解 oracle

# 用例类 → 任务书测试类型（用于分类覆盖统计）
CATEGORY = {
    "TestFixtures": "接口与集成",
    "TestCli": "接口与集成",
    "TestReportExport": "接口与集成",
    "TestTheory": "数值正确性",
    "TestBeamFem": "数值正确性",
    "TestBoundaryValues": "边界值",
    "TestExceptions": "异常",
}
# 任务书硬指标：功能 5 / 接口与集成 2 / 边界值 2 / 异常 3 / 数值正确性 3（另加回归）
REQUIRED_MIN = {"接口与集成": 2, "边界值": 2, "异常": 3, "数值正确性": 3}

# 模块套件（全量回归时由 --all-suites 一并实跑统计；不在 tests/ 套件内）
OTHER_SUITES = (
    ("ui_params", ["-m", "unittest", "discover", "-s", "ui_params/tests"]),
    ("post_export", ["-m", "unittest", "discover", "-s", "post_export/tests", "-t", "."]),
)


# --------------------------------------------------------------------------- #
# 1. 执行自动化用例
# --------------------------------------------------------------------------- #
class RecordingResult(unittest.TextTestResult):
    """记录每条用例的结果与耗时。"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.records = []
        self._t0 = 0.0

    def startTest(self, test):
        super().startTest(test)
        self._t0 = time.perf_counter()

    def _add(self, test, status):
        self.records.append({
            "id": test.id(),
            "class": type(test).__name__,
            "name": test._testMethodName,
            "doc": (test.shortDescription() or "").strip(),
            "status": status,
            "ms": round((time.perf_counter() - self._t0) * 1000.0, 3),
        })

    def addSuccess(self, test):
        super().addSuccess(test)
        self._add(test, "passed")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._add(test, "failed")

    def addError(self, test, err):
        super().addError(test, err)
        self._add(test, "error")

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self._add(test, "skipped")

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self._add(test, "expected_failure")

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self._add(test, "unexpected_success")


def pass_rate(counts, total):
    """通过率口径：仅统计 passed / total；skipped、expected_failure 不计为通过（T4-03）。"""
    return round(counts["passed"] / total, 4) if total else 0.0


def tests_ok(counts):
    """用例套件是否 OK：无失败、无错误、无意外通过（跳过/预期失败不影响 OK 判定）。"""
    return counts["failed"] == 0 and counts["error"] == 0 and counts["unexpected_success"] == 0


def run_tests():
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=str(HERE), top_level_dir=str(HERE))
    buf = io.StringIO()
    runner = unittest.TextTestRunner(stream=buf, verbosity=0, resultclass=RecordingResult)
    t0 = time.perf_counter()
    result = runner.run(suite)
    elapsed = time.perf_counter() - t0

    records = sorted(result.records, key=lambda r: (r["class"], r["name"]))
    counts = {k: 0 for k in ("passed", "failed", "error", "skipped", "expected_failure", "unexpected_success")}
    for r in records:
        counts[r["status"]] += 1
    total = len(records)
    return {
        "total": total,
        "counts": counts,
        "passed_rate": pass_rate(counts, total),
        "passed_rate_basis": "passed / total（skipped、expected_failure 不计为通过）",
        "ok": tests_ok(counts),
        "elapsed_s": round(elapsed, 3),
        "output_tail": buf.getvalue().strip().splitlines()[-3:],
        "records": records,
    }


# --------------------------------------------------------------------------- #
# 2. V-001 ~ V-003 理论解误差核对
# --------------------------------------------------------------------------- #
THEORY_CASES = [
    {
        "id": "V-001", "name": "简支梁全跨均布 q",
        "bridge": {"type": "simply_supported", "L": 20.0, "b": 0.3, "h": 0.8, "E": 3.0e10, "nu": 0.2},
        "case": {"id": "V001", "kind": "uniform", "q": 10000.0},
        "oracle": lambda b: O.simply_uniform_extrema(b["L"], 10000.0, b["E"], b["b"], b["h"]),
    },
    {
        "id": "V-002", "name": "简支梁跨中集中力 P",
        "bridge": {"type": "simply_supported", "L": 20.0, "b": 0.3, "h": 0.8, "E": 3.0e10, "nu": 0.2},
        "case": {"id": "V002", "kind": "point", "P": 100000.0, "x": 10.0},
        "oracle": lambda b: O.simply_point_extrema(b["L"], 100000.0, b["L"] / 2.0, b["E"], b["b"], b["h"]),
    },
    {
        "id": "V-003", "name": "悬臂梁自由端集中力 P",
        "bridge": {"type": "cantilever", "L": 20.0, "b": 0.3, "h": 0.8, "E": 3.0e10, "nu": 0.2},
        "case": {"id": "V003", "kind": "point", "P": 50000.0, "x": 20.0},
        "oracle": lambda b: O.cantilever_point_extrema(b["L"], 50000.0, b["L"], b["E"], b["b"], b["h"]),
    },
]

# 各算例的关键对照量：(报告列名, oracle 键)
THEORY_KEYS = [
    ("M_max", "M_max"), ("M_min", "M_min"), ("w_max", "w_max"),
    ("V_max", "V_max"), ("V_min", "V_min"), ("sigma_max", "sigma_max"),
]


def solve_request(bridge, case, method, n_points=101):
    """把单个工况写成 req.json 调 solve.py，返回 (returncode, result_dict)。"""
    req = {
        "schema_version": "1.0",
        "bridge": bridge,
        "cases": [case],
        "solver": {"method": method, "n_points": n_points},
    }
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        req_path, out_path = tmp / "req.json", tmp / "res.json"
        req_path.write_text(json.dumps(req, ensure_ascii=False), encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(SOLVE), "--in", str(req_path), "--out", str(out_path)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        res = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else None
    return proc.returncode, (res["results"][0] if res and res.get("results") else None)


def quantity_scales(expected: dict) -> dict:
    """各对照量的参考量级，用于判断期望值是否为“零值”（零值只报绝对误差）。"""
    m = max(abs(expected["M_max"]), abs(expected["M_min"]), 1e-30)
    v = max(abs(expected["V_max"]), abs(expected["V_min"]), 1e-30)
    return {
        "M_max": m, "M_min": m, "w_max": abs(expected["w_max"]) or 1e-30,
        "V_max": v, "V_min": v, "sigma_max": abs(expected["sigma_max"]) or 1e-30,
    }


def theory_report():
    rows = []
    for spec in THEORY_CASES:
        bridge = spec["bridge"]
        expected = spec["oracle"](bridge)
        scales = quantity_scales(expected)
        for method in ("analytic", "beam_fem"):
            rc, r = solve_request(bridge, spec["case"], method)
            row = {
                "id": spec["id"], "name": spec["name"], "method": method,
                "returncode": rc, "ok": bool(r and r.get("ok")),
                "solver": (r or {}).get("meta", {}).get("solver"),
                "expected": {k: expected[k] for _, k in THEORY_KEYS},
                "got": {}, "rel_err": {}, "abs_err": {},
            }
            if r and r.get("ok"):
                for col, key in THEORY_KEYS:
                    got, exp = r["extrema"][key], expected[key]
                    row["got"][col] = got
                    row["abs_err"][col] = abs(got - exp)
                    # 期望值为零（如悬臂梁 M_max=0）时相对误差无意义，置 None，报告改列绝对误差
                    row["rel_err"][col] = (
                        abs(got - exp) / abs(exp) if abs(exp) > 1e-9 * scales[col] else None
                    )
                meta = r.get("meta", {})
                if method == "beam_fem":
                    row["fem_error"] = {
                        k: meta.get("error", {}).get(k)
                        for k in ("rel_err_w", "rel_err_M", "rel_err_V", "rel_err_sigma",
                                  "rel_err_w_max", "abs_err_w_max_x")
                    }
                    row["convergence"] = meta.get("convergence", [])
            rows.append(row)
    return rows


# --------------------------------------------------------------------------- #
# 3. 批量工况耗时统计
# --------------------------------------------------------------------------- #
def batch_report(repeat=1):
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for label, req in B.make_reqs(None):
            samples = [B.run_one(req, tmp) for _ in range(max(1, repeat))]
            wall_ms, rc, ok, n_results, err_code = samples[-1]
            times = [s[0] for s in samples]
            rows.append({
                "batch": label,
                "n_cases": len(req.get("cases", [])),
                "n_points": req.get("solver", {}).get("n_points", 101),
                "repeat": max(1, repeat),
                "avg_ms": round(sum(times) / len(times), 3),
                "min_ms": round(min(times), 3),
                "max_ms": round(max(times), 3),
                "returncode": rc, "ok": ok, "n_results": n_results, "error_code": err_code,
            })
    ok_rows = [r for r in rows if r["ok"]]
    avg = [r["avg_ms"] for r in rows]
    summary = {
        "total_batches": len(rows), "passed_batches": len(ok_rows),
        "failed_batches": len(rows) - len(ok_rows),
        "pass_rate": round(len(ok_rows) / len(rows), 4) if rows else 0.0,
        "total_cases": sum(r["n_cases"] for r in rows),
        "avg_ms": round(sum(avg) / len(avg), 3) if avg else 0.0,
        "min_ms": round(min(avg), 3) if avg else 0.0,
        "max_ms": round(max(avg), 3) if avg else 0.0,
    }
    return {"summary": summary, "details": rows}


# --------------------------------------------------------------------------- #
# 4. 环境与版本信息
# --------------------------------------------------------------------------- #
def git_info():
    def _run(*args):
        try:
            p = subprocess.run(["git", *args], cwd=str(ROOT), capture_output=True, text=True, timeout=10)
            return p.stdout.strip() if p.returncode == 0 else ""
        except Exception:  # noqa: BLE001
            return ""
    return {
        "branch": _run("rev-parse", "--abbrev-ref", "HEAD"),
        "commit": _run("rev-parse", "--short", "HEAD"),
        "tag": _run("describe", "--tags", "--exact-match"),
        "dirty": bool(_run("status", "--porcelain", "--untracked-files=no")),
        "describe": _run("describe", "--tags", "--always", "--dirty"),
    }


def default_label(git):
    """版本标签默认值：有精确 tag 用 tag，否则引用实际分支与提交，不写死版本号。"""
    if git.get("tag"):
        base = git["tag"]
    elif git.get("commit"):
        ref = git.get("branch") or ""
        if not ref or ref == "HEAD":
            ref = "detached"
        base = f"{ref}@{git['commit']}"
    else:
        base = "no-git-info"
    return f"{base}-dirty" if git.get("dirty") else base


def git_env_text(git: dict) -> str:
    """环境行用的 git 描述：有精确 tag 时显示 `git <tag> @ <commit>`，否则 `git <branch> @ <commit>`。"""
    if git.get("tag"):
        text = f"git {git['tag']} @ {git.get('commit', '')}"
    else:
        ref = git.get("branch") or "detached"
        if ref == "HEAD":
            ref = "detached"
        text = f"git {ref} @ {git.get('commit', '')}"
    if git.get("dirty"):
        text += "（工作区有未提交改动）"
    return text


def command_text(report):
    """执行命令文本：按本次实际参数（report['args']）渲染；旧报告无 args 时回退默认命令（T4-04）。"""
    base = "python tests/report_export.py"
    parts = []
    for a in report.get("args") or []:
        a = str(a)
        parts.append(a if re.fullmatch(r"[A-Za-z0-9_./:=@+\-]+", a) else '"' + a.replace('"', '\\"') + '"')
    return base + (" " + " ".join(parts) if parts else "")


def label_text(report):
    """版本标签文本：标注是手工 --label 指定还是自动取 git tag/分支。"""
    label = report.get("label", "")
    src = report.get("label_source")
    if src == "manual":
        return f"{label}（手工指定 --label）"
    if src == "auto":
        return f"{label}（自动取 git tag/分支@提交）"
    return str(label)


def suite_output_tail(output, limit=2000):
    """子套件输出尾部（默认最后 2000 字符），失败时写入报告便于定位（R-033）。"""
    text = (output or "").strip()
    return text[-limit:] if len(text) > limit else text


def _run_suite(args, timeout=300):
    """执行一个模块套件子进程，返回 (returncode, 合并输出, 耗时秒)。"""
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            [sys.executable, *args], cwd=str(ROOT), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout,
        )
        rc = proc.returncode
        output = (proc.stderr or "") + (proc.stdout or "")
    except Exception as exc:  # noqa: BLE001 - 子套件执行异常也要如实记录
        rc = -1
        output = str(exc)
    return rc, output, round(time.perf_counter() - t0, 3)


def run_other_suites(retry_on_fail=True):
    """实跑模块套件（ui_params / post_export），返回用例数与结果；供 --all-suites 全量口径说明。

    R-033/BUG-022 整改：rc != 0 时保留输出尾部（output_tail）写入 JSON 并在 Markdown/终端展示，
    默认自动重跑一次并在返回行标注 retried/first_returncode，避免偶发失败无法定位。
    """
    rows = []
    for suite, args in OTHER_SUITES:
        rc, output, elapsed = _run_suite(args)
        first_rc = rc
        retried = False
        if rc != 0 and retry_on_fail:
            retried = True
            rc, output, elapsed2 = _run_suite(args)
            elapsed = round(elapsed + elapsed2, 3)
        m = re.search(r"Ran (\d+) tests?", output)
        row = {
            "suite": suite,
            "total": int(m.group(1)) if m else None,
            "ok": rc == 0,
            "returncode": rc,
            "elapsed_s": elapsed,
            "retried": retried,
        }
        if retried:
            row["first_returncode"] = first_rc
        if rc != 0:
            row["output_tail"] = suite_output_tail(output)
        rows.append(row)
    return rows


# --------------------------------------------------------------------------- #
# 5. Markdown 渲染
# --------------------------------------------------------------------------- #
def render_md(report):
    lines = []
    env, tests, theory = report["environment"], report["tests"], report["theory"]
    lines.append("# 自动化测试执行与质量指标报告")
    lines.append("")
    lines.append(f"- 生成时间：{report['generated_at']}　版本标签：{label_text(report)}")
    lines.append(f"- 环境：Python {env['python']}，{env['platform']}，{git_env_text(env['git'])}")
    lines.append(f"- 执行命令：`{command_text(report)}`（数据来自实际运行，非手工填写）")
    lines.append("")

    c = tests["counts"]
    lines.append("## 1. 测试执行汇总")
    lines.append("")
    lines.append("| 指标 | 数值 |")
    lines.append("|---|---|")
    lines.append(f"| 用例总数 | {tests['total']} |")
    lines.append(f"| 通过 | {c['passed']} |")
    lines.append(f"| 失败 | {c['failed']} |")
    lines.append(f"| 错误 | {c['error']} |")
    lines.append(f"| 跳过 | {c['skipped']} |")
    lines.append(f"| 预期失败 | {c['expected_failure']} |")
    lines.append(f"| 通过率 | {tests['passed_rate'] * 100:.1f}% |")
    lines.append(f"| 用例总耗时 | {tests['elapsed_s']:.2f} s |")
    lines.append("")
    lines.append("> 通过率口径：通过 / 用例总数（`passed / total`，跳过与预期失败不计为通过；见 `tests.passed_rate_basis`）。")
    lines.append("")
    other = report.get("other_suites")
    if other:
        total_n = tests["total"] + sum((r.get("total") or 0) for r in other)
        tests_ok_flag = tests.get("ok")
        if tests_ok_flag is None:
            tests_ok_flag = tests_ok(c)
        lines.append("全量回归（`tests/` 套件 + 模块套件，同机同次执行）：")
        lines.append("")
        lines.append("| 套件 | 用例数 | 结果 | 耗时 s |")
        lines.append("|---|---:|---|---:|")
        lines.append(f"| tests（本报告第 1 节） | {tests['total']} | {'OK' if tests_ok_flag else 'FAIL'} | {tests['elapsed_s']:.2f} |")
        for r in other:
            n = r.get("total")
            res = "OK" if r["ok"] else "FAIL"
            if r.get("retried"):
                res += "（重试 1 次后通过）" if r["ok"] else "（重试 1 次仍失败）"
            lines.append(f"| {r['suite']} | {n if n is not None else '?'} | {res} | {r['elapsed_s']:.2f} |")
        lines.append(f"| 合计 | {total_n} | — | — |")
        lines.append("")
        failed_rows = [r for r in other if r.get("output_tail")]
        for r in failed_rows:
            lines.append(f"**{r['suite']} 失败输出尾部**（returncode={r.get('returncode')}，"
                         f"首轮 returncode={r.get('first_returncode', r.get('returncode'))}，"
                         f"共 {len(r['output_tail'])} 字符，取末尾）：")
            lines.append("")
            lines.append("```text")
            lines.append(r["output_tail"])
            lines.append("```")
            lines.append("")
        lines.append(f"> 口径说明：第 1 节只统计 `tests/` 套件（{tests['total']} 条）；上表为同次 `--all-suites` 实跑的另两套模块套件，全量合计 {total_n} 条。")
    else:
        lines.append("> 口径说明：第 1 节只统计 `tests/` 套件；全量回归另含 `ui_params`、`post_export` 模块套件，"
                     "加 `--all-suites` 可一并实跑统计（V1.0 基线 53 + 60 + 31 = 144 条见 "
                     "`tests/evidence/v1.0_baseline.md` 第 1 节），单独阅读时勿将本表总数当作全量用例数。")
    lines.append("")

    lines.append("## 2. 分类覆盖（对照任务书硬指标）")
    lines.append("")
    by_cat = {}
    for r in tests["records"]:
        by_cat.setdefault(CATEGORY.get(r["class"], "其他"), []).append(r)
    lines.append("| 测试类型 | 任务书要求 | 本套件用例数 | 达标 |")
    lines.append("|---|---:|---:|---|")
    for cat, need in REQUIRED_MIN.items():
        got = len(by_cat.get(cat, []))
        lines.append(f"| {cat} | ≥{need} | {got} | {'是' if got >= need else '否'} |")
    lines.append(f"| 合计 | ≥15 | {tests['total']} | {'是' if tests['total'] >= 15 else '否'} |")
    lines.append("")

    lines.append("## 3. V-001 ~ V-003 理论解误差（对照独立 oracle）")
    lines.append("")
    lines.append("| 算例 | 方法 | 状态 | M_max 误差 | w_max 相对误差 | V_max 相对误差 | sigma_max 相对误差 |")
    lines.append("|---|---|---|---:|---:|---:|---:|")

    def _cell(row, col):
        rel = row["rel_err"].get(col)
        if rel is not None:
            return f"{rel:.2e}"
        return f"{row['abs_err'].get(col, 0.0):.1e}（绝对）"

    for row in theory:
        if row["ok"]:
            lines.append(f"| {row['id']} {row['name']} | {row['method']} | OK | {_cell(row, 'M_max')} | "
                         f"{_cell(row, 'w_max')} | {_cell(row, 'V_max')} | {_cell(row, 'sigma_max')} |")
        else:
            lines.append(f"| {row['id']} {row['name']} | {row['method']} | 失败(rc={row['returncode']}) | - | - | - | - |")
    lines.append("")
    lines.append("> 理论基准：V-001 `M=qL²/8, w=5qL⁴/(384EI)`；V-002 `M=PL/4, w=PL³/(48EI)`；"
                 "V-003 `M=-PL, w=PL³/(3EI)`；`σ=M/W`，`I=bh³/12`，`W=bh²/6`。")
    lines.append("")

    fem_rows = [r for r in theory if r["method"] == "beam_fem" and r["ok"]]
    if fem_rows:
        lines.append("## 4. beam_fem 误差字段与单元加密收敛（摘自 res.json 的 meta）")
        lines.append("")
        lines.append("| 算例 | meta.error.rel_err_w_max | meta.error.rel_err_M | meta.error.abs_err_w_max_x |")
        lines.append("|---|---:|---:|---:|")
        for r in fem_rows:
            fe = r.get("fem_error", {})
            lines.append(f"| {r['id']} | {fe.get('rel_err_w_max', 0):.2e} | {fe.get('rel_err_M', 0):.2e} | "
                         f"{fe.get('abs_err_w_max_x', 0):.2e} |")
        lines.append("")
        conv = next((r["convergence"] for r in fem_rows if r["convergence"]), [])
        if conv:
            lines.append("V-001 单元加密收敛（挠度相对误差，探针网格 401 点）：")
            lines.append("")
            lines.append("| 单元数 | h_max | rel_err_w | 相邻加密误差阶 p |")
            lines.append("|---:|---:|---:|---:|")
            prev = None
            for row in conv:
                order = "-"
                if prev and row["rel_err_w"] > 0 and prev > 0:
                    import math
                    order = f"{math.log(prev / row['rel_err_w'], 2):.2f}"
                lines.append(f"| {row['n_elements']} | {row['h_max']:g} | {row['rel_err_w']:.3e} | {order} |")
                prev = row["rel_err_w"]
            lines.append("")

    if report.get("batch"):
        b = report["batch"]
        s = b["summary"]
        lines.append("## 5. 批量工况耗时统计")
        lines.append("")
        lines.append("| 批次 | 工况数 | n_points | 平均耗时 ms | 退出码 | 结果 |")
        lines.append("|---|---:|---:|---:|---:|---|")
        for r in b["details"]:
            lines.append(f"| {r['batch']} | {r['n_cases']} | {r['n_points']} | {r['avg_ms']:.3f} | "
                         f"{r['returncode']} | {'OK' if r['ok'] else 'FAIL'} |")
        lines.append("")
        lines.append(f"批次通过 {s['passed_batches']}/{s['total_batches']}（{s['pass_rate'] * 100:.1f}%），"
                     f"单批平均 {s['avg_ms']:.3f} ms，范围 {s['min_ms']:.3f}~{s['max_ms']:.3f} ms"
                     f"（每批重复 {b['details'][0]['repeat']} 次取平均）。")
        lines.append("")

    lines.append("## 6. 逐用例执行明细")
    lines.append("")
    lines.append("| 用例类 | 用例方法 | 结果 | 耗时 ms | 说明 |")
    lines.append("|---|---|---|---:|---|")
    status_cn = {"passed": "通过", "failed": "失败", "error": "错误", "skipped": "跳过",
                 "expected_failure": "预期失败", "unexpected_success": "意外通过"}
    for r in tests["records"]:
        doc = r["doc"].replace("|", "\\|")
        lines.append(f"| {r['class']} | {r['name']} | {status_cn.get(r['status'], r['status'])} | "
                     f"{r['ms']:.1f} | {doc} |")
    lines.append("")
    lines.append("## 7. 结论与遗留风险")
    lines.append("")
    lines.append(f"- 自动化用例 {tests['total']} 条，通过率 {tests['passed_rate'] * 100:.1f}%，"
                 f"覆盖接口/集成、边界值、异常、数值正确性（含 analytic 与 beam_fem）。")
    lines.append("- BUG-001（坏 JSON 返回退出码 3 且不写 res.json）已由黄训涛在 feat/beam-solver 修复，"
                 "回归用例 tests.test_contract.TestExceptions.test_bad_json 已由预期失败转为通过。")
    lines.append("- 遗留：continuous（连续梁）为 v1.1 预留，当前按契约返回 E_UNSUPPORTED_TYPE；"
                 "功能测试（界面/后处理）由对应模块用例与组间交叉测试承担。")
    lines.append("")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- #
# 入口
# --------------------------------------------------------------------------- #
def main(argv=None):
    ap = argparse.ArgumentParser(description="自动化测试执行汇总与质量指标导出")
    ap.add_argument("--out", default=str(HERE / "evidence" / "test_report.json"), help="JSON 报告路径")
    ap.add_argument("--md", default=str(HERE / "evidence" / "test_report.md"), help="Markdown 报告路径")
    ap.add_argument("--repeat", type=int, default=1, help="批量耗时每批重复次数")
    ap.add_argument("--no-batch", action="store_true", help="跳过批量耗时统计")
    ap.add_argument("--all-suites", action="store_true",
                    help="另实跑 ui_params / post_export 模块套件并在报告第 1 节给出全量用例口径")
    ap.add_argument("--label", default="", help="版本标签；默认自动取 git tag（无 tag 时用 分支@提交）")
    args = ap.parse_args(argv)

    tests = run_tests()
    theory = theory_report()
    batch = None if args.no_batch else batch_report(args.repeat)
    other = run_other_suites() if args.all_suites else None
    git = git_info()
    raw_args = list(sys.argv[1:] if argv is None else argv)
    label_source = "manual" if args.label.strip() else "auto"
    report = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "label": args.label.strip() or default_label(git),
        "label_source": label_source,
        "args": raw_args,
        "environment": {
            "python": platform.python_version(),
            "platform": f"{platform.system()} {platform.release()}",
            "git": git,
        },
        "tests": tests,
        "theory": theory,
        "batch": batch,
        "other_suites": other,
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    md = Path(args.md)
    md.parent.mkdir(parents=True, exist_ok=True)
    md.write_text(render_md(report), encoding="utf-8")

    c = tests["counts"]
    print(f"用例 {tests['total']} 条：通过 {c['passed']}，失败 {c['failed']}，错误 {c['error']}，"
          f"预期失败 {c['expected_failure']}，通过率 {tests['passed_rate'] * 100:.1f}%，耗时 {tests['elapsed_s']:.2f}s")
    for row in theory:
        if row["ok"]:
            e = row["rel_err"]
            fmt = lambda k: ("n/a" if e[k] is None else f"{e[k]:.2e}")  # noqa: E731
            print(f"  {row['id']} {row['method']:<8} 误差  M={fmt('M_max')}  w={fmt('w_max')}  "
                  f"V={fmt('V_max')}  sigma={fmt('sigma_max')}")
        else:
            print(f"  {row['id']} {row['method']:<8} 失败 rc={row['returncode']}")
    if batch:
        s = batch["summary"]
        print(f"批量耗时：{s['passed_batches']}/{s['total_batches']} 通过，平均 {s['avg_ms']:.3f} ms")
    if other:
        total_n = tests["total"] + sum((r.get("total") or 0) for r in other)
        def _tag(r):
            t = "OK" if r["ok"] else "FAIL"
            if r.get("retried"):
                t += "（重试1次后通过）" if r["ok"] else "（重试1次仍失败）"
            return t
        print("全量回归：" + "、".join(f"{r['suite']} {r.get('total')}（{_tag(r)}）" for r in other)
              + f"；合计 {total_n} 条")
        for r in other:
            if r.get("output_tail"):
                print(f"  [{r['suite']}] 失败输出尾部：\n" + "\n".join("    " + ln for ln in r["output_tail"].splitlines()[-20:]))
    print(f"已写出: {out}")
    print(f"已写出: {md}")
    return 0 if tests_ok(c) else 1


if __name__ == "__main__":
    sys.exit(main())
