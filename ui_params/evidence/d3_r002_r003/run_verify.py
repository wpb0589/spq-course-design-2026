# -*- coding: utf-8 -*-
"""R-002 / R-003 D3 收尾核验脚本（马法镇）。

用与 ``plugin_core/app/BeamBridgeMainWindow.cpp`` 主窗口完全相同的路线 A 命令链，
对 4 个正常组合（简支/悬臂 × uniform/point）与 2 个异常输入（负数、x > L）做真实执行，
并核对 ``fixtures/`` 与理论解；同时核对 R-003 的 ``req.json`` id→name 映射口径。

说明：本机没有 Qt 5.14.2 / FastCAE 构建树，无法启动 ``AppBeamBridge.exe`` GUI；
本脚本执行的是主窗口 ``runFlow`` 的同一命令链（BeamReqBuilder.toRawJson → req_cli --spec
→ model_solver/solve.py → post_export/post_export.py），输出用于 R-002 / R-003
的数据与调用口径证据，不冒充 GUI 截图。

用法（仓库根目录）:
    python ui_params/evidence/d3_r002_r003/run_verify.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

EVID = Path(__file__).resolve().parent
REPO = EVID.parents[2]
OUT = REPO / "out" / "d3_mainwindow_cases"

ENV = dict(os.environ)
ENV["PYTHONIOENCODING"] = "utf-8"
ENV["PYTHONUTF8"] = "1"

BRIDGE_SIMPLE = {
    "type": "simply_supported",
    "L": "20",
    "b": "0.3",
    "h": "0.8",
    "E": "3e10",
    "nu": "0.2",
}
BRIDGE_CANTILEVER = {**BRIDGE_SIMPLE, "type": "cantilever"}

# 主窗口默认：analytic + n_points 101（BeamBridgeMainWindow 初始化 _nPointsEdit="101"）
DEFAULT_METHOD = "analytic"
DEFAULT_NPOINTS = "101"


def to_raw_form(bridge: dict, cases: list[dict], method: str = DEFAULT_METHOD,
                n_points: str = DEFAULT_NPOINTS) -> dict:
    """复刻 BeamReqBuilder::toRawJson：数值均以字符串提交，省略空 nu / 空 name。"""
    b = {
        "type": bridge["type"],
        "L": str(bridge["L"]).strip(),
        "b": str(bridge["b"]).strip(),
        "h": str(bridge["h"]).strip(),
        "E": str(bridge["E"]).strip(),
    }
    nu = str(bridge.get("nu", "")).strip()
    if nu:
        b["nu"] = nu

    out_cases = []
    for c in cases:
        obj = {"id": str(c["id"]).strip()}
        name = str(c.get("name", "")).strip()
        if name:
            obj["name"] = name
        obj["kind"] = c["kind"]
        if c["kind"] == "point":
            obj["P"] = str(c["P"]).strip()
            obj["x"] = str(c["x"]).strip()
        else:
            obj["q"] = str(c["q"]).strip()
        out_cases.append(obj)

    return {
        "bridge": b,
        "cases": out_cases,
        "solver": {"method": method, "n_points": str(n_points).strip()},
    }


def run_cmd(args: list[str], display_cmd: str | None = None) -> dict:
    proc = subprocess.run(
        [sys.executable, *args],
        cwd=str(REPO),
        env=ENV,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    shown = display_cmd or "python " + " ".join(args)
    repo_abs = str(REPO)
    repo_abs_win = repo_abs.replace("/", "\\")
    stdout = proc.stdout.replace(repo_abs, "<repo>").replace(repo_abs_win, "<repo>")
    stderr = proc.stderr.replace(repo_abs, "<repo>").replace(repo_abs_win, "<repo>")
    return {
        "command": shown,
        "exit_code": proc.returncode,
        "stdout": stdout.strip(),
        "stderr": stderr.strip(),
    }


def rel(path: Path) -> str:
    return path.resolve().relative_to(REPO.resolve()).as_posix()


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


REPO_STR = str(REPO)
REPO_STR_SLASH = REPO_STR.replace("\\", "/")
REPO_STR_BSLASH = REPO_STR.replace("/", "\\")


def scrub(obj):
    """把证据 JSON 中的本机绝对仓库路径替换为 <repo>，避免泄露本机路径。"""
    if isinstance(obj, str):
        return (
            obj.replace(REPO_STR, "<repo>")
            .replace(REPO_STR_SLASH, "<repo>")
            .replace(REPO_STR_BSLASH, "<repo>")
        )
    if isinstance(obj, list):
        return [scrub(x) for x in obj]
    if isinstance(obj, dict):
        return {k: scrub(v) for k, v in obj.items()}
    return obj


def theory_extrema(bridge: dict, case: dict) -> tuple[dict, dict]:
    """按材料力学闭式解计算极值（与 model_solver/solve.py analytic 公式独立）。"""
    L = float(bridge["L"])
    b = float(bridge["b"])
    h = float(bridge["h"])
    E = float(bridge["E"])
    I = b * h ** 3 / 12.0
    W = b * h ** 2 / 6.0
    EI = E * I

    if bridge["type"] == "simply_supported" and case["kind"] == "uniform":
        q = float(case["q"])
        M_max = q * L * L / 8.0
        exp = {
            "M_max": M_max, "M_max_x": L / 2.0,
            "M_min": 0.0, "M_min_x": 0.0,
            "V_max": q * L / 2.0, "V_min": -q * L / 2.0,
            "w_max": 5.0 * q * L ** 4 / (384.0 * EI), "w_max_x": L / 2.0,
            "sigma_max": M_max / W,
        }
        formulas = {
            "M_max": "qL²/8", "V_max": "qL/2", "V_min": "-qL/2",
            "w_max": "5qL⁴/(384EI)", "sigma_max": "M_max/W，W=bh²/6",
        }
        return exp, formulas

    if bridge["type"] == "simply_supported" and case["kind"] == "point":
        P = float(case["P"])
        a = float(case["x"])
        assert abs(a - L / 2.0) < 1e-12, "本脚本仅对跨中集中力做理论核对"
        exp = {
            "M_max": P * L / 4.0, "M_max_x": L / 2.0,
            "M_min": 0.0, "M_min_x": 0.0,
            "V_max": P / 2.0, "V_min": -P / 2.0,
            "w_max": P * L ** 3 / (48.0 * EI), "w_max_x": L / 2.0,
            "sigma_max": (P * L / 4.0) / W,
        }
        formulas = {
            "M_max": "PL/4", "V_max": "P/2", "V_min": "-P/2",
            "w_max": "PL³/(48EI)", "sigma_max": "M_max/W",
        }
        return exp, formulas

    if bridge["type"] == "cantilever" and case["kind"] == "point":
        P = float(case["P"])
        a = float(case["x"])
        assert abs(a - L) < 1e-12, "本脚本仅对自由端集中力做理论核对"
        exp = {
            "M_max": 0.0, "M_max_x": L,
            "M_min": -P * L, "M_min_x": 0.0,
            "V_max": P, "V_min": 0.0,
            "w_max": P * L ** 3 / (3.0 * EI), "w_max_x": L,
            "sigma_max": (P * L) / W,
        }
        formulas = {
            "M_min": "-PL", "V_max": "P",
            "w_max": "PL³/(3EI)", "sigma_max": "|M_min|/W",
        }
        return exp, formulas

    if bridge["type"] == "cantilever" and case["kind"] == "uniform":
        q = float(case["q"])
        exp = {
            "M_max": 0.0, "M_max_x": L,
            "M_min": -q * L * L / 2.0, "M_min_x": 0.0,
            "V_max": q * L, "V_min": 0.0,
            "w_max": q * L ** 4 / (8.0 * EI), "w_max_x": L,
            "sigma_max": (q * L * L / 2.0) / W,
        }
        formulas = {
            "M_min": "-qL²/2", "V_max": "qL",
            "w_max": "qL⁴/(8EI)", "sigma_max": "|M_min|/W",
        }
        return exp, formulas

    raise ValueError(f"未定义的组合: {bridge['type']} / {case['kind']}")


def compare_extrema(res_ext: dict, exp: dict) -> dict:
    out = {}
    ok_all = True
    for key, exp_val in exp.items():
        got = float(res_ext[key])
        abs_err = abs(got - exp_val)
        rel_err = abs_err / abs(exp_val) if exp_val != 0 else abs_err
        ok = rel_err <= 1e-9
        ok_all = ok_all and ok
        out[key] = {
            "res": got,
            "theory": exp_val,
            "abs_err": abs_err,
            "rel_err": rel_err,
            "ok": ok,
        }
    return {"items": out, "ok": ok_all}


def compare_json(actual, expected, path: str = "$") -> list[dict]:
    """逐字段比较，只忽略 meta.elapsed_ms（与 d3_interface_conventions 一致）。"""
    diffs: list[dict] = []
    if path.endswith(".elapsed_ms"):
        return diffs
    if isinstance(actual, dict) and isinstance(expected, dict):
        for key in sorted(set(actual) | set(expected)):
            if key == "elapsed_ms":
                continue
            if key not in actual:
                diffs.append({"path": f"{path}.{key}", "reason": "actual 缺少字段"})
            elif key not in expected:
                diffs.append({"path": f"{path}.{key}", "reason": "actual 多出字段"})
            else:
                diffs.extend(compare_json(actual[key], expected[key], f"{path}.{key}"))
        return diffs
    if isinstance(actual, list) and isinstance(expected, list):
        if len(actual) != len(expected):
            diffs.append({"path": path, "reason": f"数组长度 {len(actual)} != {len(expected)}"})
            return diffs
        for idx, (a, e) in enumerate(zip(actual, expected)):
            diffs.extend(compare_json(a, e, f"{path}[{idx}]"))
        return diffs
    if isinstance(actual, bool) or isinstance(expected, bool):
        if actual != expected:
            diffs.append({"path": path, "reason": f"{actual!r} != {expected!r}"})
        return diffs
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        if not math.isclose(float(actual), float(expected), rel_tol=1e-12, abs_tol=1e-12):
            diffs.append({"path": path, "reason": f"{actual!r} != {expected!r}"})
        return diffs
    if actual != expected:
        diffs.append({"path": path, "reason": f"{actual!r} != {expected!r}"})
    return diffs


NORMAL_CASES = [
    {
        "key": "N1_simply_uniform_LC1",
        "title": "正常① 简支梁 + 全跨均布 q（LC1 · 全跨均布，V-001）",
        "short": "简支 + 均布 q",
        "bridge": BRIDGE_SIMPLE,
        "cases": [{"id": "LC1", "name": "全跨均布", "kind": "uniform", "q": "10000"}],
        "fixture_req": "fixtures/req_simple_uniform.json",
        "fixture_res": "fixtures/res_simple_uniform.json",
        "theory_name": "V-001",
    },
    {
        "key": "N2_simply_point_LC2",
        "title": "正常② 简支梁 + 跨中集中力 P（LC2 · 跨中集中力，V-002）",
        "short": "简支 + 跨中集中力 P",
        "bridge": BRIDGE_SIMPLE,
        "cases": [{"id": "LC2", "name": "跨中集中力", "kind": "point", "P": "100000", "x": "10"}],
        "fixture_req": "fixtures/req_simple_midpoint.json",
        "fixture_res": "fixtures/res_simple_midpoint.json",
        "theory_name": "V-002",
    },
    {
        "key": "N3_cantilever_point_LC3",
        "title": "正常③ 悬臂梁 + 自由端集中力 P（LC3 · 自由端集中力，V-003）",
        "short": "悬臂 + 自由端集中力 P",
        "bridge": BRIDGE_CANTILEVER,
        "cases": [{"id": "LC3", "name": "自由端集中力", "kind": "point", "P": "50000", "x": "20"}],
        "fixture_req": None,
        "fixture_res": None,
        "theory_name": "V-003",
    },
    {
        "key": "N4_cantilever_uniform_LC4",
        "title": "正常④ 悬臂梁 + 全跨均布 q（LC4 · 悬臂全跨均布）",
        "short": "悬臂 + 全跨均布 q",
        "bridge": BRIDGE_CANTILEVER,
        "cases": [{"id": "LC4", "name": "悬臂全跨均布", "kind": "uniform", "q": "10000"}],
        "fixture_req": None,
        "fixture_res": None,
        "theory_name": "悬臂均布闭式解",
    },
]

ABNORMAL_CASES = [
    {
        "key": "E1_negative_q",
        "title": "异常① 负数：简支梁均布 q = -5000 N/m（LC1）",
        "bridge": BRIDGE_SIMPLE,
        "cases": [{"id": "LC1", "name": "负均布荷载", "kind": "uniform", "q": "-5000"}],
        "expect_field": "cases[0].q",
        "expect_code": "E_INVALID_VALUE",
    },
    {
        "key": "E2_x_gt_L",
        "title": "异常② x > L：简支梁集中力 P=50 kN @ x=25 m > L=20 m（LC2）",
        "bridge": BRIDGE_SIMPLE,
        "cases": [{"id": "LC2", "name": "跨外集中力", "kind": "point", "P": "50000", "x": "25"}],
        "expect_field": "cases[0].x",
        "expect_code": "E_INVALID_LOAD_X",
    },
]


def mainwindow_display(req: dict) -> list[dict]:
    """复刻 BeamBridgeMainWindow::caseName / populateResultArea 的显示口径。"""
    rows = []
    for case in req.get("cases", []):
        cid = str(case.get("id", ""))
        # QJsonObject::value("name").toString() 缺省/null 得到空串；主窗口不再做 strip
        name = case.get("name") if isinstance(case.get("name"), str) else ""
        rows.append({
            "id": cid,
            "name": name,
            "header": f"{cid} · {name}" if name else cid,
            "name_row": name if name else cid,
            "dropdown": f"{cid} · {name}" if name else cid,
        })
    return rows


def run_normal(spec: dict, n_points: str, run_dir: Path, transcript: list[str]) -> dict:
    rel_dir = rel(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)

    raw_form = to_raw_form(spec["bridge"], spec["cases"], DEFAULT_METHOD, n_points)
    form_path = run_dir / "ui_form.json"
    write_json(form_path, raw_form)

    req_path = run_dir / "req.json"
    report_path = run_dir / "req_report.json"
    res_path = run_dir / "res.json"
    post_dir = run_dir / "post"

    steps = []
    step_spec = run_cmd([
        "ui_params/req_cli.py", "--spec", rel(form_path),
        "--out", rel(req_path), "--report", rel(report_path),
    ])
    steps.append({"name": "req_cli --spec", **step_spec})

    # 同时保存 ui_form.json 副本到证据目录（表单输入很小）
    forms_dir = EVID / "forms"
    forms_dir.mkdir(parents=True, exist_ok=True)
    write_json(forms_dir / f"{spec['key']}_{'np' + n_points}.ui_form.json", raw_form)

    req = json.loads(req_path.read_text(encoding="utf-8")) if req_path.exists() else None
    report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else None

    step_solve = run_cmd([
        "model_solver/solve.py", "--in", rel(req_path), "--out", rel(res_path),
    ])
    steps.append({"name": "solve.py", **step_solve})
    res = json.loads(res_path.read_text(encoding="utf-8")) if res_path.exists() else None

    step_post = run_cmd([
        "post_export/post_export.py", "--res", rel(res_path), "--outdir", rel(post_dir),
    ])
    steps.append({"name": "post_export.py", **step_post})

    step_map = run_cmd(["ui_params/req_cli.py", "--case-map", rel(req_path)])
    steps.append({"name": "req_cli --case-map", **step_map})
    case_map_payload = None
    if step_map["exit_code"] == 0 and step_map["stdout"]:
        try:
            case_map_payload = json.loads(step_map["stdout"])
        except json.JSONDecodeError:
            case_map_payload = None

    # ---------------- 校验结果 ----------------
    result_rec = res["results"][0] if res and res.get("results") else {}
    ext = result_rec.get("extrema", {})
    case_def = spec["cases"][0]
    exp_ext, formulas = theory_extrema(spec["bridge"], case_def)
    theory_chk = compare_extrema(ext, exp_ext)

    fixture_check = None
    if spec.get("fixture_res"):
        fixture_res = json.loads((REPO / spec["fixture_res"]).read_text(encoding="utf-8"))
        fixture_req = json.loads((REPO / spec["fixture_req"]).read_text(encoding="utf-8"))
        fixture_check = {"fixture_res": spec["fixture_res"], "note": ""}
        if n_points == "11":
            diffs = compare_json(res, fixture_res)
            req_diffs = []
            for section in ("bridge", "cases", "solver"):
                req_diffs.extend(compare_json(req.get(section), fixture_req.get(section), f"$.{section}"))
            fixture_check.update({
                "res_diffs": diffs,
                "res_equal_ignoring_elapsed_ms": len(diffs) == 0,
                "req_diffs": req_diffs,
                "req_equal_fields": len(req_diffs) == 0,
            })
        else:
            # 主窗口默认 101 点时：极值应与 fixture 相同（采样点更多）
            f_ext = fixture_res["results"][0]["extrema"]
            ext_diffs = []
            for k, v in f_ext.items():
                if not math.isclose(float(ext.get(k, float("nan"))), float(v), rel_tol=1e-12, abs_tol=1e-12):
                    ext_diffs.append({"key": k, "actual": ext.get(k), "fixture": v})
            fixture_check.update({
                "extrema_vs_fixture_diffs": ext_diffs,
                "extrema_equal_to_fixture": len(ext_diffs) == 0,
                "note": "n_points=101 时数组长度与 fixture(11 点) 不同，仅核对 9 项极值；s=11 点对齐另行验证",
            })

    # ---------------- 后处理产物检查 ----------------
    post_files = sorted(p.name for p in post_dir.glob("*")) if post_dir.exists() else []
    cid = case_def["id"]
    expected_files = [f"{cid}.csv", f"{cid}_M.svg", f"{cid}_V.svg", f"{cid}_w.svg",
                      f"{cid}_sigma.svg", f"{cid}_summary.txt"]
    files_present = {name: (post_dir / name).exists() for name in expected_files}

    csv_check = {}
    csv_path = post_dir / f"{cid}.csv"
    if csv_path.exists():
        with open(csv_path, "r", encoding="utf-8-sig", newline="") as fp:
            rows = list(csv.reader(fp))
        csv_check = {
            "header": rows[0] if rows else [],
            "data_rows": len(rows) - 1,
            "header_ok": rows[0] == ["x", "M", "V", "w", "sigma"] if rows else False,
            "rows_match_n_points": (len(rows) - 1) == int(result_rec.get("meta", {}).get("n_points", -1)),
        }

    svg_check = {}
    for suffix in ("M", "V", "w", "sigma"):
        p = post_dir / f"{cid}_{suffix}.svg"
        if not p.exists():
            svg_check[suffix] = {"exists": False}
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        try:
            root = ET.fromstring(text)
            tag_ok = root.tag.endswith("svg")
            w_attr = root.attrib.get("width")
            h_attr = root.attrib.get("height")
        except ET.ParseError:
            tag_ok, w_attr, h_attr = False, None, None
        svg_check[suffix] = {
            "exists": True,
            "valid_xml": tag_ok,
            "size": f"{w_attr}x{h_attr}",
            "has_script": "<script" in text.lower(),
            "has_image": "<image" in text.lower(),
            "bytes": p.stat().st_size,
        }

    summary_path = post_dir / f"{cid}_summary.txt"
    summary_text = summary_path.read_text(encoding="utf-8", errors="replace") if summary_path.exists() else ""
    display_rows = mainwindow_display(req)
    shown = display_rows[0]
    case_map = (case_map_payload or {}).get("case_map", {})
    mapping_ok = case_map.get(cid) == shown["name_row"]

    # 结果区极值 9 键
    ext_keys = ["M_max", "M_max_x", "M_min", "M_min_x", "V_max", "V_min",
                "w_max", "w_max_x", "sigma_max"]
    ext_keys_ok = all(k in ext for k in ext_keys)

    rec = {
        "key": spec["key"],
        "title": spec["title"],
        "short": spec["short"],
        "theory_name": spec["theory_name"],
        "n_points": int(n_points),
        "input_form": raw_form,
        "form_path": rel(form_path),
        "steps": steps,
        "req": {
            "schema_version": req.get("schema_version"),
            "project": req.get("project"),
            "bridge": req.get("bridge"),
            "cases": req.get("cases"),
            "solver": req.get("solver"),
            "normalized_ok": (
                req.get("schema_version") == "1.0"
                and isinstance(req.get("solver", {}).get("n_points"), int)
                and not isinstance(req.get("solver", {}).get("n_points"), bool)
            ),
        },
        "report": report,
        "res": {
            "ok": res.get("ok") if res else None,
            "case_id": result_rec.get("case_id"),
            "ok_case": result_rec.get("ok"),
            "solver": result_rec.get("meta", {}).get("solver"),
            "n_points": result_rec.get("meta", {}).get("n_points"),
            "extrema": ext,
            "extrema_keys_ok": ext_keys_ok,
        },
        "theory": {
            "expected": exp_ext,
            "formulas": formulas,
            "check": theory_chk,
            "max_rel_err": max(v["rel_err"] for v in theory_chk["items"].values()),
        },
        "fixture_check": fixture_check,
        "post": {
            "dir": rel(post_dir),
            "files": post_files,
            "expected_present": files_present,
            "all_present": all(files_present.values()),
            "csv": csv_check,
            "svg": svg_check,
            "summary_text": summary_text,
            "files_use_only_case_id": all(n.startswith(cid) for n in expected_files),
            "any_file_contains_name": any(case_def.get("name", "") in n for n in post_files),
            "summary_contains_name": bool(case_def.get("name") and case_def["name"] in summary_text),
        },
        "display": {
            "mainwindow": shown,
            "case_map": case_map,
            "case_map_entries": (case_map_payload or {}).get("cases"),
            "match": mapping_ok,
            "status_text_expected": f"成功（{result_rec.get('meta', {}).get('solver')}）",
        },
    }
    all_ok = (
        all(s["exit_code"] == 0 for s in steps)
        and rec["req"]["normalized_ok"]
        and rec["res"]["ok"] is True
        and ext_keys_ok
        and theory_chk["ok"]
        and rec["post"]["all_present"]
        and csv_check.get("header_ok", False)
        and all(v.get("valid_xml") and not v.get("has_script") and not v.get("has_image")
                for v in svg_check.values())
        and mapping_ok
        and not rec["post"]["any_file_contains_name"]
        and not rec["post"]["summary_contains_name"]
    )
    rec["all_ok"] = all_ok

    # ---------------- transcript ----------------
    if transcript is not None:
        transcript.append(f"# R-002 主窗口链路算例：{spec['title']}")
        transcript.append("# 口径：与 AppBeamBridge 主窗口 runFlow 相同的路线 A 命令链")
        transcript.append("#   BeamReqBuilder::toRawJson → ui_params/req_cli.py --spec → model_solver/solve.py → post_export/post_export.py")
        transcript.append(f"# n_points={n_points}（主窗口默认 101；11 为 fixture 采样点对齐）")
        transcript.append("# 说明：本机无 Qt/FastCAE 构建树，未启动 GUI；命令与主窗口一致")
        transcript.append("")
        transcript.append(f"[1] 主窗口表单序列化 → {rel(form_path)}（BeamReqBuilder::toRawJson 同构）")
        transcript.append(json.dumps(raw_form, ensure_ascii=False, indent=2))
        transcript.append("")
        for idx, s in enumerate(steps, 2):
            transcript.append(f"[{idx}] $ {s['command']}")
            transcript.append(f"exit={s['exit_code']}")
            transcript.append("stdout:")
            transcript.append(s["stdout"] or "（空）")
            transcript.append("stderr:")
            transcript.append(s["stderr"] or "（空）")
            transcript.append("")
        transcript.append("[核对] 极值 res.json vs 理论值")
        for k, item in theory_chk["items"].items():
            transcript.append(
                f"  {k:10s} res={item['res']:.12g}  theory={item['theory']:.12g}  rel_err={item['rel_err']:.3e}  {'OK' if item['ok'] else 'FAIL'}"
            )
        transcript.append(f"  理论公式: {json.dumps(formulas, ensure_ascii=False)}")
        transcript.append(f"  9 键齐全: {ext_keys_ok}；res.ok: {rec['res']['ok']}；meta.solver: {rec['res']['solver']}；n_points={result_rec.get('meta', {}).get('n_points')}")
        if fixture_check and n_points == "11":
            transcript.append(f"[fixture] {spec['fixture_res']} 逐字段比对（忽略 meta.elapsed_ms）: diffs={len(fixture_check['res_diffs'])}")
        transcript.append(f"[后处理] 文件={post_files}")
        transcript.append(f"  CSV 表头={csv_check.get('header')} 行数={csv_check.get('data_rows')}；SVG 4 张均合法={all(v.get('valid_xml') for v in svg_check.values())}")
        transcript.append(f"  文件仅用 case_id={rec['post']['files_use_only_case_id']}；含中文名文件/摘要={rec['post']['any_file_contains_name']}/{rec['post']['summary_contains_name']}")
        transcript.append(f"[R-003 显示] 主窗口表头/下拉={shown['header']!r}，工况名称行={shown['name_row']!r}；--case-map display_name={case_map.get(cid)!r}；一致={mapping_ok}")
        transcript.append(f"[结论] all_ok={all_ok}")
        transcript.append("")

    return rec


def run_abnormal(spec: dict, run_dir: Path, transcript: list[str]) -> dict:
    rel_dir = rel(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    raw_form = to_raw_form(spec["bridge"], spec["cases"], DEFAULT_METHOD, DEFAULT_NPOINTS)
    form_path = run_dir / "ui_form.json"
    write_json(form_path, raw_form)

    forms_dir = EVID / "forms"
    forms_dir.mkdir(parents=True, exist_ok=True)
    write_json(forms_dir / f"{spec['key']}.ui_form.json", raw_form)

    req_path = run_dir / "req.json"
    report_path = run_dir / "req_report.json"
    if req_path.exists():
        req_path.unlink()

    step = run_cmd([
        "ui_params/req_cli.py", "--spec", rel(form_path),
        "--out", rel(req_path), "--report", rel(report_path),
    ])
    req_written = req_path.exists()
    report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else None

    # 已有 req.json 不得被覆盖
    sentinel_content = '{"sentinel": "must-remain-unchanged", "reason": "R-002 no-overwrite check"}\n'
    req_path.write_text(sentinel_content, encoding="utf-8")
    sha_before = hashlib.sha256(req_path.read_bytes()).hexdigest()
    step_sentinel = run_cmd([
        "ui_params/req_cli.py", "--spec", rel(form_path), "--out", rel(req_path),
    ])
    sha_after = hashlib.sha256(req_path.read_bytes()).hexdigest()
    sentinel_unchanged = sha_before == sha_after

    issues = (report or {}).get("issues", [])
    issue_match = (
        len(issues) == 1
        and issues[0].get("field") == spec["expect_field"]
        and issues[0].get("code") == spec["expect_code"]
    )
    stderr_lines = [ln for ln in step["stderr"].splitlines() if ln.strip()]
    header_line = stderr_lines[0] if stderr_lines else ""
    detail_line = stderr_lines[1].strip() if len(stderr_lines) > 1 else ""
    message_ok = (
        f"（共 1 项问题）" in header_line
        and f"[{spec['expect_code']}]" in detail_line
        and spec["expect_field"] in detail_line
    )
    rec = {
        "key": spec["key"],
        "title": spec["title"],
        "input_form": raw_form,
        "expect_field": spec["expect_field"],
        "expect_code": spec["expect_code"],
        "step": step,
        "req_written_fresh": req_written,
        "report": report,
        "issue_match": issue_match,
        "stderr_header": header_line,
        "stderr_item": detail_line,
        "message_ok": message_ok,
        "sentinel_check": {
            "command": step_sentinel["command"],
            "exit_code": step_sentinel["exit_code"],
            "stdout": step_sentinel["stdout"],
            "stderr": step_sentinel["stderr"],
            "sha256_before": sha_before,
            "sha256_after": sha_after,
            "unchanged": sentinel_unchanged,
        },
        "mainwindow_expected": {
            "log": step["stderr"],
            "status_bar": "输入校验失败（退出码 2），未生成 req.json",
            "dialog_title": "输入校验失败",
            "solves_or_posts": False,
        },
        "all_ok": (
            step["exit_code"] == 2
            and not req_written
            and report is not None
            and report.get("ok") is False
            and report.get("exit_code") == 2
            and report.get("req_path") is None
            and report.get("cases") == []
            and report.get("case_map") == {}
            and issue_match
            and message_ok
            and step_sentinel["exit_code"] == 2
            and sentinel_unchanged
        ),
    }

    if transcript is not None:
        transcript.append(f"# R-002 主窗口链路异常算例：{spec['title']}")
        transcript.append("# 口径：与主窗口 runFlow 相同的路线 A 命令链（req_cli.py --spec 校验失败即终止，不进入 solve/post）")
        transcript.append("# 说明：本机无 Qt/FastCAE 构建树，未启动 GUI；主窗口预期日志/状态栏取自 BeamBridgeMainWindow.cpp runFlow")
        transcript.append("")
        transcript.append(f"[1] 主窗口表单序列化 → {rel(form_path)}")
        transcript.append(json.dumps(raw_form, ensure_ascii=False, indent=2))
        transcript.append("")
        transcript.append(f"[2] $ {step['command']}")
        transcript.append(f"exit={step['exit_code']}")
        transcript.append("stdout:")
        transcript.append(step["stdout"] or "（空）")
        transcript.append("stderr:")
        transcript.append(step["stderr"] or "（空）")
        transcript.append(f"req.json 是否生成: {req_written}（预期 False）")
        transcript.append("")
        transcript.append("[3] 已有 req.json 不覆盖检查：先写入哨兵文件再以同一 --spec 重跑")
        transcript.append(f"$ {step_sentinel['command']}")
        transcript.append(f"exit={step_sentinel['exit_code']}；哨兵文件未变={sentinel_unchanged}（sha256 一致）")
        transcript.append("")
        transcript.append("[报告 req_report.json]")
        transcript.append(json.dumps({k: report.get(k) for k in ("ok", "exit_code", "req_path", "issues", "cases", "case_map")}, ensure_ascii=False, indent=2))
        transcript.append("")
        transcript.append("[主窗口预期行为（BeamBridgeMainWindow::runFlow 源码口径）]")
        transcript.append(f"  日志区显示 stderr 问题清单（首行：{header_line}）")
        transcript.append("  状态栏：输入校验失败（退出码 2），未生成 req.json")
        transcript.append("  不进入第 2 步 solve.py 与第 3 步 post_export.py；不切到结果页")
        transcript.append(f"[结论] all_ok={rec['all_ok']}")
        transcript.append("")

    return rec


def run_mapping_checks(run_root: Path) -> dict:
    """R-003：主窗口 id→name 口径与 --case-map 一致性（含边界输入）。"""
    checks = []

    def one(key: str, desc: str, name_value, include_name: bool = True,
            manual_req_name: str | None = None) -> dict:
        d = run_root / f"mapping_{key}"
        d.mkdir(parents=True, exist_ok=True)
        case = {"id": "LC9", "kind": "uniform", "q": "10000"}
        if include_name:
            case["name"] = name_value
        raw = to_raw_form(BRIDGE_SIMPLE, [case], DEFAULT_METHOD, DEFAULT_NPOINTS)
        form = d / "ui_form.json"
        write_json(form, raw)
        req_path = d / "req.json"
        report_path = d / "req_report.json"
        step = run_cmd(["ui_params/req_cli.py", "--spec", rel(form), "--out", rel(req_path),
                        "--report", rel(report_path)])
        req = json.loads(req_path.read_text(encoding="utf-8"))
        map_step = run_cmd(["ui_params/req_cli.py", "--case-map", rel(req_path)])
        payload = json.loads(map_step["stdout"])
        shown = mainwindow_display(req)[0]
        rec = {
            "key": key,
            "desc": desc,
            "input_name": name_value if include_name else "（字段缺省）",
            "req_case": req["cases"][0],
            "req_has_name": "name" in req["cases"][0],
            "req_name": req["cases"][0].get("name"),
            "mainwindow_header": shown["header"],
            "mainwindow_name_row": shown["name_row"],
            "case_map_display_name": payload["case_map"].get("LC9"),
            "spec_exit": step["exit_code"],
            "match": shown["name_row"] == payload["case_map"].get("LC9") and shown["header"] == (
                f"LC9 · {payload['case_map'].get('LC9')}" if payload["case_map"].get("LC9") != "LC9" else "LC9"
            ),
        }
        checks.append(rec)
        return rec

    one("M1", "名称首尾空格：--spec 规范化 strip 后主窗口与 --case-map 一致", "  跨中集中力  ")
    one("M2", "名称全空白：--spec 省略 name，主窗口回退 id 与 --case-map 一致", "   ")
    one("M3", "name 字段缺省：主窗口回退 id 与 --case-map 一致", None, include_name=False)

    # 非阻塞观察：手工构造 req.json 且 name 未 strip 时，主窗口 caseName 不做 strip，而 --case-map 会 strip
    d = run_root / "mapping_M4_manual_untrimmed"
    d.mkdir(parents=True, exist_ok=True)
    manual_req = {
        "schema_version": "1.0",
        "project": "SPQ-2026-G08 梁桥受力分析",
        "bridge": {"type": "simply_supported", "L": 20.0, "b": 0.3, "h": 0.8, "E": 3e10, "nu": 0.2},
        "cases": [{"id": "LC9", "name": " 跨中集中力 ", "kind": "uniform", "q": 10000.0}],
        "solver": {"method": "analytic", "n_points": 101},
        "meta": {"author": "manual-probe"},
    }
    mreq_path = d / "req_manual.json"
    write_json(mreq_path, manual_req)
    map_step = run_cmd(["ui_params/req_cli.py", "--case-map", rel(mreq_path)])
    payload = json.loads(map_step["stdout"])
    shown = mainwindow_display(manual_req)[0]
    manual_note = {
        "key": "M4_manual_untrimmed_req",
        "desc": "观察项（非 --spec 链路）：手工 req.json 的 name 带首尾空格",
        "req_name": manual_req["cases"][0]["name"],
        "mainwindow_header": shown["header"],
        "mainwindow_name_row": shown["name_row"],
        "case_map_exit": map_step["exit_code"],
        "case_map_display_name": payload["case_map"].get("LC9"),
        "match": shown["name_row"] == payload["case_map"].get("LC9"),
        "scope": "主窗口自产 req.json 均经 --spec 规范化，name 已 strip/空白省略，此差异仅出现在手工改写 req.json 的场景；记为可选加固（C++ caseName 可加 trimmed()），不阻塞 R-003。",
    }

    return {"checks": checks, "manual_untrimmed_observation": manual_note,
            "all_ok": all(c["match"] for c in checks)}


def main() -> int:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)
    transcripts_dir = EVID / "transcripts"
    if transcripts_dir.exists():
        shutil.rmtree(transcripts_dir)
    transcripts_dir.mkdir(parents=True, exist_ok=True)

    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(REPO), capture_output=True, text=True)
    head_sha = head.stdout.strip()
    branch = subprocess.run(["git", "branch", "--show-current"], cwd=str(REPO), capture_output=True, text=True).stdout.strip()

    normal_records = []
    fixture_checks = []
    sampling_checks = []

    for spec in NORMAL_CASES:
        transcript: list[str] = []
        rec = run_normal(spec, DEFAULT_NPOINTS, OUT / spec["key"] / "default101", transcript)
        normal_records.append(rec)

        # 采样点对齐（n=11）与 fixture 比对 / 采样不变性
        t2: list[str] = []
        rec11 = run_normal(spec, "11", OUT / spec["key"] / "fixture_np11", t2)
        sampling_checks.append({
            "key": spec["key"],
            "extrema_equal_101_vs_11": all(
                math.isclose(float(rec["res"]["extrema"][k]), float(rec11["res"]["extrema"][k]),
                             rel_tol=1e-12, abs_tol=1e-12)
                for k in rec["res"]["extrema"]
            ),
            "fit_ok_101": rec["all_ok"],
            "fit_ok_11": rec11["all_ok"],
        })
        if rec["fixture_check"] and rec11["fixture_check"]:
            fixture_checks.append({
                "key": spec["key"],
                "fixture_res": rec["fixture_check"]["fixture_res"],
                "n_points_101_extrema_equal_fixture": rec["fixture_check"].get("extrema_equal_to_fixture"),
                "n_points_11_res_diffs": rec11["fixture_check"].get("res_diffs"),
                "n_points_11_res_equal_ignoring_elapsed_ms": rec11["fixture_check"].get("res_equal_ignoring_elapsed_ms"),
                "n_points_11_req_diffs": rec11["fixture_check"].get("req_diffs"),
                "n_points_11_req_equal_fields": rec11["fixture_check"].get("req_equal_fields"),
            })
            # 将 fixture 行追加到主 transcript 末尾
            transcript.append("[补充] fixture 采样点对齐（同一链路 n_points=11）")
            transcript.append(f"  {spec['fixture_res']} 逐字段比对（仅忽略 meta.elapsed_ms）：diffs={len(rec11['fixture_check']['res_diffs'])}；相等={rec11['fixture_check']['res_equal_ignoring_elapsed_ms']}")
            transcript.append(f"  req 关键字段（bridge/cases/solver）对 {spec['fixture_req']}：diffs={len(rec11['fixture_check']['req_diffs'])}；相等={rec11['fixture_check']['req_equal_fields']}")

        (transcripts_dir / f"{spec['key']}.txt").write_text("\n".join(transcript) + "\n", encoding="utf-8")

    abnormal_records = []
    for spec in ABNORMAL_CASES:
        transcript = []
        rec = run_abnormal(spec, OUT / spec["key"], transcript)
        abnormal_records.append(rec)
        (transcripts_dir / f"{spec['key']}.txt").write_text("\n".join(transcript) + "\n", encoding="utf-8")

    mapping = run_mapping_checks(OUT)

    # 映射核对 transcript
    mlines = [
        "# R-003 主窗口 id→name 映射口径核对（ui_params --case-map ↔ BeamBridgeMainWindow::caseName / populateResultArea）",
        "# 说明：本机无 Qt/FastCAE 构建树，未启动 GUI；主窗口显示口径按 BeamBridgeMainWindow.cpp 源码复刻（caseName L648 / populateResultArea L667）",
        "",
        "| 场景 | 输入 name | req.json cases[0] | 主窗口表头/下拉 | 主窗口名称行 | --case-map display_name | 一致 |",
        "|---|---|---|---|---|---|---|",
    ]
    for c in mapping["checks"]:
        mlines.append(
            f"| {c['key']} {c['desc']} | {c['input_name']!r} | {json.dumps(c['req_case'], ensure_ascii=False)} | "
            f"{c['mainwindow_header']!r} | {c['mainwindow_name_row']!r} | {c['case_map_display_name']!r} | {c['match']} |"
        )
    obs = mapping["manual_untrimmed_observation"]
    mlines += [
        "",
        f"观察项（非主窗口自产链路）：{obs['desc']}",
        f"  req name={obs['req_name']!r}；主窗口名称行={obs['mainwindow_name_row']!r}；--case-map={obs['case_map_display_name']!r}；一致={obs['match']}",
        f"  scope: {obs['scope']}",
        "",
        "[结论] --spec 产生的 req.json（名称已 strip、空白省略）下，主窗口显示与 --case-map 的 display_name 完全一致；post_export 输出文件名/摘要只用 case_id。",
    ]
    (transcripts_dir / "R003_mapping_check.txt").write_text("\n".join(mlines) + "\n", encoding="utf-8")

    all_ok = (
        all(r["all_ok"] for r in normal_records)
        and all(r["all_ok"] for r in abnormal_records)
        and mapping["all_ok"]
        and all(f["n_points_11_res_equal_ignoring_elapsed_ms"] and f["n_points_11_req_equal_fields"]
                and f["n_points_101_extrema_equal_fixture"] for f in fixture_checks)
        and all(s["extrema_equal_101_vs_11"] for s in sampling_checks)
    )

    payload = {
        "schema_version": "1.0",
        "task": "D3 收尾：R-002 主窗口算例核验（2 正常 + 2 异常，四组合矩阵）与 R-003 id→name 显示口径确认",
        "owner": "马法镇",
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "branch": branch,
        "head": head_sha,
        "base": "main @ b90a980（含 PR #25 主窗口路线 A、PR #24 集成接口、PR #36 后处理侧 R-003 核验、PR #37 --spec 冻结）",
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "gui_available": False,
            "gui_note": "本机无 Qt 5.14.2 / FastCAE 构建树 / AppBeamBridge.exe；本文件为与主窗口相同的路线 A 命令链实跑结果（非 GUI 截图）；主窗口 GUI 目视以王鹏博 -uismoke / 实机截图为准。",
            "chain": [
                "BeamReqBuilder::toRawJson（数值字符串、省略空 nu/name）",
                "python ui_params/req_cli.py --spec <ui_form.json> --out <req.json> [--report <report.json>]",
                "python model_solver/solve.py --in <req.json> --out <res.json>",
                "python post_export/post_export.py --res <res.json> --outdir <post_dir>",
                "python ui_params/req_cli.py --case-map <req.json>",
            ],
            "mainwindow_defaults": {"method": DEFAULT_METHOD, "n_points": DEFAULT_NPOINTS},
        },
        "normal_cases": normal_records,
        "fixture_checks": fixture_checks,
        "sampling_checks": sampling_checks,
        "abnormal_cases": abnormal_records,
        "r003_mapping": mapping,
        "summary": {
            "normal_count": len(normal_records),
            "abnormal_count": len(abnormal_records),
            "normal_all_ok": all(r["all_ok"] for r in normal_records),
            "abnormal_all_ok": all(r["all_ok"] for r in abnormal_records),
            "fixture_checks_ok": all(
                f["n_points_11_res_equal_ignoring_elapsed_ms"] and f["n_points_11_req_equal_fields"]
                and f["n_points_101_extrema_equal_fixture"] for f in fixture_checks
            ),
            "sampling_checks_ok": all(s["extrema_equal_101_vs_11"] for s in sampling_checks),
            "r003_mapping_ok": mapping["all_ok"],
            "all_ok": all_ok,
        },
    }
    write_json(EVID / "verify_results.json", scrub(payload))
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))
    for r in normal_records:
        print(f"{r['key']}: all_ok={r['all_ok']} max_rel_err={r['theory']['max_rel_err']:.3e} "
              f"display={r['display']['mainwindow']['header']!r} map={r['display']['case_map']}")
    for r in abnormal_records:
        print(f"{r['key']}: all_ok={r['all_ok']} code={r['expect_code']} field={r['expect_field']} "
              f"stderr={r['stderr_item']!r}")
    print("fixture_checks:", json.dumps(fixture_checks, ensure_ascii=False))
    print("sampling_checks:", json.dumps(sampling_checks, ensure_ascii=False))
    print("mapping_ok:", mapping["all_ok"], "manual_obs_match:", obs["match"])
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
