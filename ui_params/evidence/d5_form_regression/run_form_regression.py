#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D5 集中测试：主窗口表单的功能 / 边界 / 异常回归（马法镇 / ui_params）。

方法（与主窗口真实链路一致）
------------------------------
主窗口 ``BeamReqBuilder::toRawJson`` 把 Qt 表单序列化为 raw form JSON（数值以字符串提交、
首尾空白 trim、空 ``nu`` / 空 ``name`` 省略、不写 ``schema_version``/``project``/``meta``），
再调 ``python ui_params/req_cli.py --spec <raw> --out <req.json>`` 校验并导出。
本脚本按同一规则把表单数据转成 raw JSON，逐条调用冻结的 ``--spec`` 接口并核对：
退出码、结构化报告 ``--report``、stderr 中文提示、``req.json`` 是否生成/是否保持不被覆盖；
合法用例另跑 ``--check``（严格口径）与（代表用例）``model_solver/solve.py`` 确认全链路。

本机无 Qt / MSVC 构建环境，不启动 FastCAE 主窗口进程；GUI 视觉与 ``-uismoke`` 以构建机证据为准。
纯标准库，可重复执行：

    python ui_params/evidence/d5_form_regression/run_form_regression.py
"""
from __future__ import annotations

import copy
import datetime as _dt
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REQ_CLI = ROOT / "ui_params" / "req_cli.py"
SOLVE = ROOT / "model_solver" / "solve.py"
RUN_DIR = ROOT / "out" / "d5_form_regression" / "run"

DEFAULT_PROJECT = "SPQ-2026-G08 梁桥受力分析"
DEFAULT_META = {"author": "马法镇", "note": "ui_params 参数/工况界面生成"}
SENTINEL = '{"_sentinel": "must-not-be-overwritten"}\n'


def form_base():
    """主窗口启动默认表单（简支梁全跨均布，L=20、b=0.3、h=0.8、E=30 GPa、nu=0.2 留空）。"""
    return {
        "bridgeType": "simply_supported",
        "L": "20",
        "b": "0.3",
        "h": "0.8",
        "E": "30000000000",
        "nu": "",
        "method": "analytic",
        "nPoints": "101",
        "cases": [
            {"id": "LC1", "name": "", "kind": "uniform", "q": "10000", "P": "", "x": ""},
        ],
    }


def with_form(**updates):
    form = form_base()
    for key, value in updates.items():
        if key == "cases":
            form["cases"] = copy.deepcopy(value)
        else:
            form[key] = value
    return form


def case(cid, kind="uniform", **fields):
    base = {"id": cid, "name": "", "kind": kind, "q": "", "P": "", "x": ""}
    base.update(fields)
    return base


def to_raw(form):
    """复刻 plugin_core/app/BeamReqBuilder.cpp::toRawJson 的序列化规则。"""
    bridge = {
        "type": form["bridgeType"],
        "L": form["L"].strip(),
        "b": form["b"].strip(),
        "h": form["h"].strip(),
        "E": form["E"].strip(),
    }
    nu = form["nu"].strip()
    if nu:
        bridge["nu"] = nu

    cases = []
    for c in form["cases"]:
        obj = {"id": c["id"].strip()}
        name = c["name"].strip()
        if name:
            obj["name"] = name
        obj["kind"] = c["kind"]
        if c["kind"] == "point":
            obj["P"] = c["P"].strip()
            obj["x"] = c["x"].strip()
        else:
            obj["q"] = c["q"].strip()
        cases.append(obj)

    return {
        "bridge": bridge,
        "cases": cases,
        "solver": {"method": form["method"], "n_points": form["nPoints"].strip()},
    }


def build_cases():
    cs = []
    add = cs.append

    # ---------------- 功能（合法表单输入） ----------------
    add(dict(
        id="F-01", group="功能", title="默认简支均布（主窗口初始表单 / simple_uniform 预设）",
        form=form_base(), expect_rc=0, expect_issues=[],
        expect={"bridge.type": "simply_supported", "bridge.L": 20.0, "bridge.b": 0.3,
                "bridge.h": 0.8, "bridge.E": 30000000000.0,
                "cases.0.id": "LC1", "cases.0.kind": "uniform", "cases.0.q": 10000.0,
                "solver.method": "analytic", "solver.n_points": 101},
        absent=["bridge.nu", "cases.0.name", "cases.1"], e2e_solve=True,
    ))
    add(dict(
        id="F-02", group="功能", title="悬臂自由端集中力（cantilever_tip 预设）",
        form=with_form(bridgeType="cantilever", cases=[
            case("LC3", "point", name="自由端集中力", P="50000", x="20"),
        ]),
        expect_rc=0, expect_issues=[],
        expect={"bridge.type": "cantilever", "cases.0.kind": "point",
                "cases.0.P": 50000.0, "cases.0.x": 20.0, "cases.0.name": "自由端集中力"},
        absent=["bridge.nu"], e2e_solve=True,
    ))
    add(dict(
        id="F-03", group="功能", title="多工况混合（uniform + point）且名称首尾空格自动 trim",
        form=with_form(cases=[
            case("LC1", "uniform", name=" 全跨均布 ", q="10000"),
            case("LC2", "point", name=" 跨中集中力 ", P="100000", x="10"),
        ]),
        expect_rc=0, expect_issues=[],
        expect={"cases.0.name": "全跨均布", "cases.1.name": "跨中集中力",
                "cases.0.kind": "uniform", "cases.1.kind": "point", "cases.1.x": 10.0},
        e2e_solve=True,
    ))
    add(dict(
        id="F-04", group="功能", title="求解方法 beam_fem 可选",
        form=with_form(method="beam_fem"), expect_rc=0, expect_issues=[],
        expect={"solver.method": "beam_fem", "solver.n_points": 101},
    ))
    add(dict(
        id="F-05", group="功能", title="n_points 下界 5 接受并规范化为 int",
        form=with_form(nPoints="5"), expect_rc=0, expect_issues=[],
        expect={"solver.n_points": 5},
    ))
    add(dict(
        id="F-06", group="功能", title="n_points 上界 10001 接受并规范化为 int",
        form=with_form(nPoints="10001"), expect_rc=0, expect_issues=[],
        expect={"solver.n_points": 10001},
    ))
    add(dict(
        id="F-07", group="功能", title="n_points 留空 → 默认 101；采样点数输入框空值不报错",
        form=with_form(nPoints=""), expect_rc=0, expect_issues=[],
        expect={"solver.n_points": 101, "solver.method": "analytic"},
    ))
    add(dict(
        id="F-08", group="功能", title="nu=0 与 x=0（合法下界）均通过",
        form=with_form(nu="0", cases=[case("LC2", "point", P="1000", x="0")]),
        expect_rc=0, expect_issues=[],
        expect={"bridge.nu": 0.0, "cases.0.x": 0.0},
    ))
    add(dict(
        id="F-09", group="功能", title="x=L=20（支座处）与科学计数法输入 E=3e10 通过",
        form=with_form(E="3e10", cases=[case("LC2", "point", P="1000", x="20")]),
        expect_rc=0, expect_issues=[],
        expect={"bridge.E": 30000000000.0, "cases.0.x": 20.0},
    ))
    add(dict(
        id="F-10", group="功能", title="工况 id 1 位与 16 位边界均通过",
        form=with_form(cases=[
            case("A", "uniform", q="1"),
            case("LC12345678901234", "point", P="1", x="20"),
        ]),
        expect_rc=0, expect_issues=[],
        expect={"cases.0.id": "A", "cases.1.id": "LC12345678901234"},
    ))
    add(dict(
        id="F-11", group="功能", title="nu=0.499999（上界内侧）通过",
        form=with_form(nu="0.499999"), expect_rc=0, expect_issues=[],
        expect={"bridge.nu": 0.499999},
    ))
    add(dict(
        id="F-12", group="功能", title="切换 kind=point 后残留的 q 不写入 req.json（仅取 P/x）",
        form=with_form(cases=[case("LC2", "point", q="999", P="1000", x="10")]),
        expect_rc=0, expect_issues=[],
        expect={"cases.0.kind": "point", "cases.0.P": 1000.0, "cases.0.x": 10.0},
        absent=["cases.0.q"],
    ))
    add(dict(
        id="F-13", group="功能", title="4 工况组合（2 uniform + 2 point，名称保留）",
        form=with_form(cases=[
            case("LC1", "uniform", name="全跨均布", q="10000"),
            case("LC2", "point", name="跨中集中力", P="100000", x="10"),
            case("LC3", "uniform", name="全跨均布2", q="5000"),
            case("LC4", "point", name="端部集中力", P="50000", x="20"),
        ]),
        expect_rc=0, expect_issues=[],
        expect={"cases.3.id": "LC4", "cases.3.name": "端部集中力", "cases.2.q": 5000.0},
        extra_len=("cases", 4),
    ))

    # ---------------- 边界 ----------------
    def fail(cid, title, **form_kw):
        return dict(id=cid, group="边界", title=title, form=with_form(**form_kw),
                    expect_rc=2, expect_issues=None)  # 由各用例指定

    # 逐条明确预期，避免模板掩盖字段/错误码
    boundary = [
        ("B-01", "L=0 拒绝", dict(L="0"), [("bridge.L", "E_INVALID_VALUE")]),
        ("B-02", "L=-0.001 负数拒绝", dict(L="-0.001"), [("bridge.L", "E_INVALID_VALUE")]),
        ("B-03", "b=0 拒绝", dict(b="0"), [("bridge.b", "E_INVALID_VALUE")]),
        ("B-04", "h=-0.1 负数拒绝", dict(h="-0.1"), [("bridge.h", "E_INVALID_VALUE")]),
        ("B-05", "E=0 拒绝", dict(E="0"), [("bridge.E", "E_INVALID_VALUE")]),
        ("B-06", "nu=0.5 拒绝（上界不含）", dict(nu="0.5"), [("bridge.nu", "E_INVALID_VALUE")]),
        ("B-07", "nu=-0.0001 拒绝", dict(nu="-0.0001"), [("bridge.nu", "E_INVALID_VALUE")]),
        ("B-08", "q=0 拒绝", dict(cases=[case("LC1", "uniform", q="0")]),
         [("cases[0].q", "E_INVALID_VALUE")]),
        ("B-09", "q=-5000 负数拒绝", dict(cases=[case("LC1", "uniform", q="-5000")]),
         [("cases[0].q", "E_INVALID_VALUE")]),
        ("B-10", "P=0 拒绝", dict(cases=[case("LC2", "point", P="0", x="10")]),
         [("cases[0].P", "E_INVALID_VALUE")]),
        ("B-11", "P=-100 负数拒绝", dict(cases=[case("LC2", "point", P="-100", x="10")]),
         [("cases[0].P", "E_INVALID_VALUE")]),
        ("B-12", "x=-0.001 越界拒绝 E_INVALID_LOAD_X",
         dict(cases=[case("LC2", "point", P="1000", x="-0.001")]),
         [("cases[0].x", "E_INVALID_LOAD_X")]),
        ("B-13", "x=20.001 超过 L=20 拒绝 E_INVALID_LOAD_X",
         dict(cases=[case("LC2", "point", P="1000", x="20.001")]),
         [("cases[0].x", "E_INVALID_LOAD_X")]),
        ("B-14", "x=25 > L=20 拒绝 E_INVALID_LOAD_X",
         dict(cases=[case("LC2", "point", P="1000", x="25")]),
         [("cases[0].x", "E_INVALID_LOAD_X")]),
        ("B-15", "n_points=4 低于下界拒绝", dict(nPoints="4"),
         [("solver.n_points", "E_INVALID_VALUE")]),
        ("B-16", "n_points=10002 超过上界拒绝", dict(nPoints="10002"),
         [("solver.n_points", "E_INVALID_VALUE")]),
        ("B-17", "id 17 位超长拒绝", dict(cases=[case("LC123456789012345", "uniform", q="100")]),
         [("cases[0].id", "E_INVALID_VALUE")]),
        ("B-18", "id 为空拒绝（E_MISSING_FIELD）", dict(cases=[case("", "uniform", q="100")]),
         [("cases[0].id", "E_MISSING_FIELD")]),
        ("B-19", "L 全空白视为未填写（E_MISSING_FIELD）", dict(L="   "),
         [("bridge.L", "E_MISSING_FIELD")]),
        ("B-20", "q 为空视为未填写（E_MISSING_FIELD）", dict(cases=[case("LC1", "uniform", q="")]),
         [("cases[0].q", "E_MISSING_FIELD")]),
    ]
    for cid, title, kw, issues in boundary:
        add(dict(id=cid, group="边界", title=title, form=with_form(**kw),
                 expect_rc=2, expect_issues=issues))
    add(dict(
        id="B-21", group="边界", title="q=1e-9 极小正值接受",
        form=with_form(cases=[case("LC1", "uniform", q="1e-9")]),
        expect_rc=0, expect_issues=[], expect={"cases.0.q": 1e-9},
    ))

    # ---------------- 异常 ----------------
    add(dict(id="E-01", group="异常", title="填错值 L=abc 拒绝",
             form=with_form(L="abc"), expect_rc=2,
             expect_issues=[("bridge.L", "E_INVALID_VALUE")], msg_contains=["数值"]))
    add(dict(id="E-02", group="异常", title="填错值 L=1e309（溢出非有限数）拒绝",
             form=with_form(L="1e309"), expect_rc=2,
             expect_issues=[("bridge.L", "E_INVALID_VALUE")], msg_contains=["有限数值"]))
    add(dict(id="E-03", group="异常", title="填错值 q=nan 拒绝",
             form=with_form(cases=[case("LC1", "uniform", q="nan")]), expect_rc=2,
             expect_issues=[("cases[0].q", "E_INVALID_VALUE")]))
    add(dict(id="E-04", group="异常", title="n_points=abc 拒绝",
             form=with_form(nPoints="abc"), expect_rc=2,
             expect_issues=[("solver.n_points", "E_INVALID_VALUE")]))
    add(dict(id="E-05", group="异常", title="n_points=11.5 非整数拒绝",
             form=with_form(nPoints="11.5"), expect_rc=2,
             expect_issues=[("solver.n_points", "E_INVALID_VALUE")]))
    add(dict(id="E-06", group="异常", title="求解方法 fdm 非法拒绝",
             form=with_form(method="fdm"), expect_rc=2,
             expect_issues=[("solver.method", "E_INVALID_VALUE")]))
    add(dict(id="E-07", group="异常", title="桥型 truss 非法拒绝",
             form=with_form(bridgeType="truss"), expect_rc=2,
             expect_issues=[("bridge.type", "E_INVALID_VALUE")]))
    add(dict(id="E-08", group="异常", title="桥型 continuous 连续梁不支持（E_UNSUPPORTED_TYPE）",
             form=with_form(bridgeType="continuous"), expect_rc=2,
             expect_issues=[("bridge.type", "E_UNSUPPORTED_TYPE")], msg_contains=["v1.1"]))
    add(dict(id="E-09", group="异常", title="荷载类型 distributed 非法拒绝",
             form=with_form(cases=[case("LC1", "distributed", q="100")]), expect_rc=2,
             expect_issues=[("cases[0].kind", "E_INVALID_VALUE")]))
    add(dict(id="E-10", group="异常", title="工况全部删除（cases=[]）拒绝",
             form=with_form(cases=[]), expect_rc=2,
             expect_issues=[("cases", "E_MISSING_FIELD")]))
    add(dict(id="E-11", group="异常", title="重复工况 id（LC1, LC2, LC1）定位到第 3 条",
             form=with_form(cases=[
                 case("LC1", "uniform", q="100"),
                 case("LC2", "uniform", q="200"),
                 case("LC1", "uniform", q="300"),
             ]),
             expect_rc=2, expect_issues=[("cases[2].id", "E_INVALID_VALUE")],
             msg_contains=["重复"]))
    add(dict(id="E-12", group="异常", title="工况 id 含空格（LC 1）拒绝",
             form=with_form(cases=[case("LC 1", "uniform", q="100")]), expect_rc=2,
             expect_issues=[("cases[0].id", "E_INVALID_VALUE")]))
    add(dict(id="E-13", group="异常", title="工况 id 含中文（梁1）拒绝",
             form=with_form(cases=[case("梁1", "uniform", q="100")]), expect_rc=2,
             expect_issues=[("cases[0].id", "E_INVALID_VALUE")]))
    add(dict(id="E-14", group="异常", title="point 缺集中力 P 拒绝",
             form=with_form(cases=[case("LC2", "point", P="", x="10")]), expect_rc=2,
             expect_issues=[("cases[0].P", "E_MISSING_FIELD")]))
    add(dict(id="E-15", group="异常", title="point 缺作用位置 x 拒绝",
             form=with_form(cases=[case("LC2", "point", P="1000", x="")]), expect_rc=2,
             expect_issues=[("cases[0].x", "E_MISSING_FIELD")]))
    add(dict(id="E-16", group="异常", title="point 位置 x=abc 非法拒绝（E_INVALID_VALUE 而非 LOAD_X）",
             form=with_form(cases=[case("LC2", "point", P="1000", x="abc")]), expect_rc=2,
             expect_issues=[("cases[0].x", "E_INVALID_VALUE")]))
    add(dict(id="E-17", group="异常", title="一次收集全部问题（L<0、nu=0.6、q<0、n_points=3）",
             form=with_form(L="-5", nu="0.6", nPoints="3",
                            cases=[case("LC1", "uniform", q="-1")]),
             expect_rc=2,
             expect_issues=[("bridge.L", "E_INVALID_VALUE"), ("bridge.nu", "E_INVALID_VALUE"),
                            ("cases[0].q", "E_INVALID_VALUE"), ("solver.n_points", "E_INVALID_VALUE")],
             msg_contains=["共 4 项问题"]))
    add(dict(id="E-18", group="异常", title="重复 id 与 x 越界同时存在时一次列出两项",
             form=with_form(cases=[
                 case("LC1", "uniform", q="100"),
                 case("LC1", "point", P="1000", x="25"),
             ]),
             expect_rc=2,
             expect_issues=[("cases[1].id", "E_INVALID_VALUE"), ("cases[1].x", "E_INVALID_LOAD_X")],
             msg_contains=["共 2 项问题"]))
    add(dict(id="E-19", group="异常", title="主窗口 -uismoke invalid_input 同型（L=-5、nu=0.6）拒绝且不写 req.json",
             form=with_form(L="-5", nu="0.6"), expect_rc=2,
             expect_issues=[("bridge.L", "E_INVALID_VALUE"), ("bridge.nu", "E_INVALID_VALUE")],
             msg_contains=["共 2 项问题"]))

    # ---------------- 接口健壮性（主窗口 --spec 输入文件异常） ----------------
    add(dict(id="D-01", group="接口健壮性", title="raw JSON 语法错误 → E_INVALID_JSON、退出码 2、无 traceback",
             raw_text='{"bridge": {"type": "simply_supported",,}}', expect_rc=2,
             expect_issues=[("", "E_INVALID_JSON")]))
    add(dict(id="D-02", group="接口健壮性", title="raw JSON 非 UTF-8（GBK 字节）→ E_INVALID_JSON、无 traceback",
             raw_bytes='{"bridge": {"type": "简支"}}'.encode("gbk"), expect_rc=2,
             expect_issues=[("", "E_INVALID_JSON")]))
    add(dict(id="D-03", group="接口健壮性", title="raw 文件缺失 → E_INVALID_JSON、无 traceback",
             missing_file=True, expect_rc=2, expect_issues=[("", "E_INVALID_JSON")]))
    add(dict(id="D-04", group="接口健壮性", title="raw 中工况 id 尾部换行（D4-01 回归）仍拒绝",
             raw_obj_override=("cases.0.id", "LC1\n"), expect_rc=2,
             expect_issues=[("cases[0].id", "E_INVALID_VALUE")]))
    add(dict(id="D-05", group="接口健壮性", title="raw 顶层非对象（[]）→ E_INVALID_JSON",
             raw_text="[]", expect_rc=2, expect_issues=[("", "E_INVALID_JSON")]))
    add(dict(id="D-06", group="接口健壮性", title="raw 空文件 → E_INVALID_JSON",
             raw_text="", expect_rc=2, expect_issues=[("", "E_INVALID_JSON")]))

    return cs


def get_path(obj, path):
    cur = obj
    for part in path.split("."):
        if isinstance(cur, list):
            idx = int(part)
            if idx >= len(cur):
                return ("__MISSING__",)
            cur = cur[idx]
        elif isinstance(cur, dict):
            if part not in cur:
                return ("__MISSING__",)
            cur = cur[part]
        else:
            return ("__MISSING__",)
    return cur


def set_path(obj, path, value):
    parts = path.split(".")
    cur = obj
    for part in parts[:-1]:
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    last = parts[-1]
    if isinstance(cur, list):
        cur[int(last)] = value
    else:
        cur[last] = value


def run_proc(args, cwd):
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return subprocess.run(args, cwd=str(cwd), capture_output=True, env=env)


def decode_bytes(data: bytes) -> str:
    return data.decode("utf-8", errors="replace")


def git_info():
    info = {"commit": "", "branch": "", "dirty": None}
    try:
        info["commit"] = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=str(ROOT),
            capture_output=True, text=True, encoding="utf-8").stdout.strip()
        info["branch"] = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=str(ROOT),
            capture_output=True, text=True, encoding="utf-8").stdout.strip()
        status = subprocess.run(
            ["git", "status", "--porcelain", "--", ".", ":(exclude)ui_params/evidence/d5_form_regression", ":(exclude)*.miora"],
            cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8").stdout.strip()
        info["dirty"] = bool(status)
    except Exception as exc:  # pragma: no cover
        info["error"] = str(exc)
    return info


def run_case(spec):
    cdir = RUN_DIR / spec["id"]
    if cdir.exists():
        shutil.rmtree(cdir)
    cdir.mkdir(parents=True)
    raw_path = cdir / "raw.json"
    req_path = cdir / "req.json"
    rep_path = cdir / "report.json"

    recorded = {"id": spec["id"], "group": spec["group"], "title": spec["title"]}
    checks = []
    errors = []

    # 输入构造（表单 → raw JSON；或直接给定 raw 文件内容）
    if spec.get("missing_file"):
        input_desc = "(raw 文件不存在)"
    elif "raw_bytes" in spec:
        raw_path.write_bytes(spec["raw_bytes"])
        input_desc = "(非 UTF-8 字节)"
    elif "raw_text" in spec:
        raw_path.write_text(spec["raw_text"], encoding="utf-8")
        input_desc = spec["raw_text"]
    else:
        raw = to_raw(spec["form"]) if "form" in spec else None
        if spec.get("raw_obj_override"):
            path, value = spec["raw_obj_override"]
            raw = to_raw(form_base())
            set_path(raw, path, value)
        if raw is not None:
            raw_path.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
            input_desc = raw
            recorded["input"] = raw
        else:  # pragma: no cover
            raise ValueError(spec["id"])

    # 预置哨兵 req.json：验证合法覆盖、非法时绝不覆盖
    req_path.write_bytes(SENTINEL.encode("utf-8"))

    rel = lambda path: os.path.relpath(path, ROOT).replace("\\", "/")
    cmd = [sys.executable, "ui_params/req_cli.py", "--spec", rel(raw_path),
           "--out", rel(req_path), "--report", rel(rep_path)]
    cp = run_proc(cmd, ROOT)
    rc = cp.returncode
    stdout = decode_bytes(cp.stdout)
    stderr = decode_bytes(cp.stderr)

    report = None
    if rep_path.exists():
        try:
            report = json.loads(rep_path.read_text(encoding="utf-8"))
        except Exception as exc:  # pragma: no cover
            errors.append(f"report 不是合法 JSON: {exc}")

    def check(cond, msg):
        if cond:
            checks.append(msg)
        else:
            errors.append(msg)

    check(rc == spec["expect_rc"], f"退出码 {rc} == 期望 {spec['expect_rc']}")
    check("Traceback" not in stderr, "stderr 无 Python traceback")
    check(report is not None, "写出 --report JSON")
    if report is not None:
        exp_ok = spec["expect_rc"] == 0
        check(report.get("ok") is exp_ok, f"report.ok == {exp_ok}")
        check(report.get("exit_code") == rc, f"report.exit_code == {rc}")
        exp_issues = spec.get("expect_issues", [])
        actual_issues = [(i.get("field"), i.get("code")) for i in report.get("issues", [])]
        check(actual_issues == exp_issues, f"issues {actual_issues} == 期望 {exp_issues}")
        for issue in report.get("issues", []):
            check(isinstance(issue.get("message"), str) and bool(issue.get("message")),
                  "issue.message 非空中文提示")

    req_bytes = req_path.read_bytes()
    if spec["expect_rc"] == 0:
        check(req_bytes.decode("utf-8", errors="replace") != SENTINEL, "req.json 已生成并覆盖哨兵")
        try:
            req = json.loads(req_bytes.decode("utf-8"))
        except Exception as exc:
            req = None
            errors.append(f"req.json 不是合法 JSON: {exc}")
        if req is not None:
            check(list(req.keys()) == ["schema_version", "project", "bridge", "cases", "solver", "meta"],
                  "req 顶层字段集合与顺序符合契约")
            check(req.get("schema_version") == "1.0", "schema_version == 1.0")
            check(req.get("project") == DEFAULT_PROJECT, "project 默认值")
            check(req.get("meta") == DEFAULT_META, "meta 默认值")
            for path, expected in spec.get("expect", {}).items():
                actual = get_path(req, path)
                check(actual == expected, f"{path}={actual!r} == {expected!r}")
            for path in spec.get("absent", []):
                check(get_path(req, path) == ("__MISSING__",), f"{path} 已省略")
            if spec.get("extra_len"):
                path, expected_len = spec["extra_len"]
                check(len(get_path(req, path)) == expected_len, f"{path} 长度 {expected_len}")
            # 合法用例额外用 --check 严格口径复核
            chk = run_proc([sys.executable, "ui_params/req_cli.py", "--check", rel(req_path)], ROOT)
            check(chk.returncode == 0, "--check 严格口径通过")
            if spec.get("e2e_solve"):
                res_path = cdir / "res.json"
                sol = run_proc([sys.executable, "model_solver/solve.py", "--in", rel(req_path),
                                "--out", rel(res_path)], ROOT)
                check(sol.returncode == 0 and res_path.exists(), "solve.py 全链路退出码 0")
                if res_path.exists():
                    res = json.loads(res_path.read_text(encoding="utf-8"))
                    check(res.get("ok") is True, "solve.py res.ok=true")
    else:
        check(req_bytes.decode("utf-8", errors="replace") == SENTINEL, "失败时 req.json 未被覆盖（哨兵保持）")
        check("[校验失败]" in stderr or "[E_INVALID_JSON]" in stderr, "stderr 含统一失败前缀")
        for field, code in spec.get("expect_issues", []):
            check(f"[{code}]" in stderr, f"stderr 含错误码 [{code}]")
        for needle in spec.get("msg_contains", []):
            check(needle in stderr, f"stderr 含文案 {needle!r}")

    ok = not errors
    recorded.update({
        "input": input_desc,
        "expected": {"rc": spec["expect_rc"], "issues": spec.get("expect_issues", [])},
        "actual": {"rc": rc, "report_ok": report.get("ok") if report else None,
                   "issues": [(i.get("field"), i.get("code")) for i in report.get("issues", [])] if report else None,
                   "stdout": stdout.strip()[:500], "stderr": stderr.strip()[:2000]},
        "checks_passed": len(checks), "errors": errors, "pass": ok,
    })
    return recorded


def write_report(results):
    lines = []
    lines.append("# D5 集中测试 · 主窗口表单功能 / 边界 / 异常回归记录（ui_params）\n")
    lines.append(f"- 生成时间：{results['generated_at']}（UTC）")
    lines.append(f"- 被测基线：`{results['baseline'].get('branch')}` @ `{results['baseline'].get('commit')}`"
                 f"（dirty={results['baseline'].get('dirty')}）")
    lines.append(f"- 环境：Python {results['python']}，{results['os']}；仅标准库")
    lines.append(f"- 结论：**{results['passed']}/{results['total']} 通过**（功能 {results['groups']['功能']['passed']}/{results['groups']['功能']['total']}，"
                 f"边界 {results['groups']['边界']['passed']}/{results['groups']['边界']['total']}，"
                 f"异常 {results['groups']['异常']['passed']}/{results['groups']['异常']['total']}，"
                 f"接口健壮性 {results['groups']['接口健壮性']['passed']}/{results['groups']['接口健壮性']['total']}），新缺陷 0。\n")
    lines.append("## 1. 方法与口径\n")
    lines.append("- 主窗口（`plugin_core/app/BeamBridgeMainWindow.cpp`）表单不自行校验，`BeamReqBuilder::toRawJson` 将 Qt 表单按“数值字符串 + 首尾 trim + 空 nu/name 省略”序列化为 raw form JSON，再调 `python ui_params/req_cli.py --spec <raw> --out <req.json>`（冻结接口）；本回归按同一转换与同一命令逐条实跑，脚本复刻规则见 `run_form_regression.py::to_raw`。")
    lines.append("- 每条用例预置哨兵 `req.json`：合法输入须生成/覆盖并满足字段断言 + `--check` 严格复核（功能代表用例另跑 `solve.py` 全链路）；非法输入须退出码 2、`--report` 列出全部 `(field, code)`、stderr 含统一前缀与错误码、且哨兵文件原样保留（不生成/不覆盖）。")
    lines.append("- 本机无 Qt 5.14.2 / MSVC 构建环境，未启动 `AppBeamBridge.exe`；GUI 视觉与 `-uismoke` 4/4 以构建机证据为准（见 `plugin_core/README.md` §3.2/§5 与 Issue #78 §6）。\n")
    lines.append("## 2. 用例结果\n")
    lines.append("| 编号 | 分组 | 场景 | 期望 | 实际 | 结果 |")
    lines.append("|---|---|---|---|---|---|")
    for c in results["cases"]:
        exp = f"rc={c['expected']['rc']}" + ("" if not c["expected"]["issues"] else " " + ",".join(f"{f}:{k}" for f, k in c["expected"]["issues"]))
        act = f"rc={c['actual']['rc']}" + ("" if not c["actual"]["issues"] else " " + ",".join(f"{f}:{k}" for f, k in c["actual"]["issues"]))
        lines.append(f"| {c['id']} | {c['group']} | {c['title']} | {exp} | {act} | {'PASS' if c['pass'] else 'FAIL'} |")
    lines.append("")
    failed = [c for c in results["cases"] if not c["pass"]]
    if failed:
        lines.append("## 3. 失败详情\n")
        for c in failed:
            lines.append(f"### {c['id']} {c['title']}\n")
            lines.append(f"- 输入：`{json.dumps(c['input'], ensure_ascii=False) if not isinstance(c['input'], str) else c['input']}`")
            lines.append(f"- 期望：`{json.dumps(c['expected'], ensure_ascii=False)}`")
            lines.append(f"- 实际：`{json.dumps(c['actual'], ensure_ascii=False)}`")
            lines.append(f"- 未通过断言：")
            for e in c["errors"]:
                lines.append(f"  - {e}")
            lines.append("")
    else:
        lines.append("## 3. 失败详情\n\n无（全部断言通过）。\n")
    lines.append("## 4. 复跑与证据\n")
    lines.append("```bat\npython ui_params/evidence/d5_form_regression/run_form_regression.py\n```\n")
    lines.append("- 完整输入/输出与逐条断言：`ui_params/evidence/d5_form_regression/results.json`")
    lines.append("- 代表性错误输出摘录：`ui_params/evidence/d5_form_regression/transcripts/`")
    lines.append("- 回归脚本：`ui_params/evidence/d5_form_regression/run_form_regression.py`\n")
    lines.append("> 说明：本记录为 D5 集中测试的主窗口表单同链路回归证据（模拟外组黑盒口径：以表单可见规则与中文提示判定期望），不含 UI 截图像素级核对。\n")
    (HERE / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    if RUN_DIR.exists():
        shutil.rmtree(RUN_DIR)
    RUN_DIR.mkdir(parents=True)
    specs = build_cases()
    results_cases = [run_case(s) for s in specs]

    groups = {}
    for c in results_cases:
        g = groups.setdefault(c["group"], {"total": 0, "passed": 0})
        g["total"] += 1
        if c["pass"]:
            g["passed"] += 1

    results = {
        "generated_at": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        "baseline": git_info(),
        "python": platform.python_version(),
        "os": f"{platform.system()} {platform.release()}",
        "method": "main-window-equivalent raw form JSON -> req_cli.py --spec (frozen interface)",
        "total": len(results_cases),
        "passed": sum(1 for c in results_cases if c["pass"]),
        "groups": groups,
        "cases": results_cases,
    }
    (HERE / "results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 代表性 transcript（便于人工核对中文提示）
    tdir = HERE / "transcripts"
    if tdir.exists():
        shutil.rmtree(tdir)
    tdir.mkdir()
    picks = ["F-01", "F-02", "E-08", "E-11", "E-17", "E-19", "D-01", "D-04"]
    for c in results_cases:
        if c["id"] in picks:
            body = [
                f"# {c['id']} {c['title']}",
                f"exit_code={c['actual']['rc']}",
                "--- input (raw form JSON) ---",
                json.dumps(c["input"], ensure_ascii=False, indent=2) if not isinstance(c["input"], str) else str(c["input"]),
                "--- stderr ---",
                c["actual"]["stderr"],
                "--- stdout ---",
                c["actual"]["stdout"],
                f"pass={c['pass']}",
                "",
            ]
            (tdir / f"{c['id']}.txt").write_text("\n".join(body), encoding="utf-8")

    write_report(results)
    print(f"{results['passed']}/{results['total']} passed")
    for g, stat in groups.items():
        print(f"  {g}: {stat['passed']}/{stat['total']}")
    failed = [c for c in results_cases if not c["pass"]]
    for c in failed:
        print("FAIL", c["id"], c["errors"])
    return 0 if results["passed"] == results["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
