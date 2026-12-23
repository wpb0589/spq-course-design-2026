#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D7 个人答辩片段：可复跑核对脚本（马法镇 / 202400202028）。

在仓库根目录执行：
    python ui_params/evidence/d7_personal/run_defense_checks.py

只写 `out/d7_personal/`（不入库），并在本目录 `defense/` 写出：
    verify_01_preset_req_report.txt   --preset 生成 req.json / --report（成功）
    verify_02_check.txt               --check 严格复核（合法 req.json）
    verify_03_case_map.txt            --case-map 显示名映射
    verify_04_spec_invalid.txt        --spec 非法输入（examples/spec_invalid_common.json）：退出码 2、逐条问题、不写 req.json
    verify_05_form_spec.txt           --form-spec 表单元数据摘要（字段/约束/预设键）
    verify_06_unittest_ui_params.txt  ui_params 72 项测试
    verify_07_unittest_all.txt        全量三套回归（tests 61 / ui_params 72 / post_export 42 = 175）
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "out" / "d7_personal"
DEF = HERE / "defense"
PY = sys.executable


def norm(text: str) -> str:
    """把本机仓库绝对路径替换为 <repo>，保证转录文件与机器无关。"""
    for variant in {str(ROOT), str(ROOT).replace("\\", "/")}:
        text = text.replace(variant, "<repo>")
    return text


def run(args: list[str], timeout: int = 300) -> tuple[int, str, str]:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    proc = subprocess.run(
        [PY, *args], cwd=ROOT, capture_output=True, timeout=timeout, env=env,
    )
    return (
        proc.returncode,
        norm(proc.stdout.decode("utf-8", errors="replace")),
        norm(proc.stderr.decode("utf-8", errors="replace")),
    )


def write(name: str, text: str) -> None:
    DEF.mkdir(parents=True, exist_ok=True)
    (DEF / name).write_text(text, encoding="utf-8", newline="\n")


def header(title: str, cmd: list[str]) -> str:
    return f"# {title}\n$ python {' '.join(cmd)}\n"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    DEF.mkdir(parents=True, exist_ok=True)
    req1 = OUT / "req_simple_uniform.json"
    rep1 = OUT / "report_simple_uniform.json"
    if req1.exists():
        req1.unlink()
    if rep1.exists():
        rep1.unlink()
    ok_all = True

    # 1) --preset simple_uniform -> req.json + --report（成功）
    cmd = ["ui_params/req_cli.py", "--preset", "simple_uniform",
           "--out", str(req1.relative_to(ROOT)), "--report", str(rep1.relative_to(ROOT))]
    rc, out, err = run(cmd)
    req_txt = norm(req1.read_text(encoding="utf-8")) if req1.exists() else "(未生成)"
    rep = json.loads(norm(rep1.read_text(encoding="utf-8"))) if rep1.exists() else {}
    text = header("1) --preset simple_uniform 生成 req.json 与 --report（成功）", cmd)
    text += f"退出码: {rc}\n\n[stdout]\n{out.strip()}\n\n[stderr]\n{err.strip() or '(空)'}\n\n"
    text += "[req.json]\n" + req_txt.strip() + "\n\n"
    text += "[report.json 摘要]\n" + json.dumps(
        {k: rep.get(k) for k in ("ok", "source", "exit_code", "issue_count", "issues", "req_path", "report") if k in rep},
        ensure_ascii=False, indent=2) + "\n"
    write("verify_01_preset_req_report.txt", text)
    ok_all &= (rc == 0 and req1.exists() and rep1.exists())

    # 2) --check 严格复核
    cmd = ["ui_params/req_cli.py", "--check", str(req1.relative_to(ROOT))]
    rc, out, err = run(cmd)
    write("verify_02_check.txt", header("2) --check 严格复核合法 req.json", cmd)
          + f"退出码: {rc}\n\n[stdout]\n{out.strip()}\n\n[stderr]\n{err.strip() or '(空)'}\n")
    ok_all &= (rc == 0)

    # 3) --case-map 显示名映射
    cmd = ["ui_params/req_cli.py", "--case-map", str(req1.relative_to(ROOT))]
    rc, out, err = run(cmd)
    write("verify_03_case_map.txt", header("3) --case-map：id -> 显示名（无 name 回退 id）", cmd)
          + f"退出码: {rc}\n\n[stdout]\n{out.strip()}\n\n[stderr]\n{err.strip() or '(空)'}\n")
    ok_all &= (rc == 0)

    # 4) --spec 非法输入：退出码 2、逐条问题、不生成 req.json
    bad_req = OUT / "req_should_not_exist.json"
    if bad_req.exists():
        bad_req.unlink()
    cmd = ["ui_params/req_cli.py", "--spec", "ui_params/examples/spec_invalid_common.json",
           "--out", str(bad_req.relative_to(ROOT)),
           "--report", str((OUT / "report_invalid.json").relative_to(ROOT))]
    rc, out, err = run(cmd)
    text = header("4) --spec 非法输入（examples/spec_invalid_common.json）：一次列出全部问题、不写出 req.json", cmd)
    text += f"退出码: {rc}\nreq.json 是否被创建: {bad_req.exists()}（应为 False）\n\n"
    text += f"[stdout]\n{out.strip() or '(空)'}\n\n[stderr]\n{err.strip()}\n"
    write("verify_04_spec_invalid.txt", text)
    ok_all &= (rc == 2 and not bad_req.exists())

    # 5) --form-spec 表单元数据摘要
    cmd = ["ui_params/req_cli.py", "--form-spec"]
    rc, out, err = run(cmd)
    try:
        fs = json.loads(out)
        summary = {
            "bridge_types": [b["value"] for b in fs.get("bridge_types", [])],
            "bridge_fields": [(b["key"], b.get("default"), b.get("rule")) for b in fs.get("bridge_fields", [])],
            "case_kinds": [k["value"] for k in fs.get("case_kinds", [])],
            "case_field_rules": {k: v.get("rule") for k, v in fs.get("case_fields", {}).items()},
            "solver_methods": [m["value"] for m in fs.get("solver_methods", [])],
            "solver_limits": fs.get("solver_limits"),
            "numeric_limits": fs.get("numeric_limits"),
            "presets": sorted((fs.get("presets") or {}).keys()),
            "exit_codes": (fs.get("cli") or {}).get("exit_codes"),
        }
        summary_txt = json.dumps(summary, ensure_ascii=False, indent=2)
    except Exception as exc:  # noqa: BLE001 - 仅用于转录
        summary_txt = f"（无法解析 --form-spec 输出：{exc}）\n{out[:800]}"
    write("verify_05_form_spec.txt", header("5) --form-spec 表单元数据摘要（字段/约束/预设键）", cmd)
          + f"退出码: {rc}\n\n[摘要]\n{summary_txt}\n\n[stderr]\n{err.strip() or '(空)'}\n")
    ok_all &= (rc == 0)

    # 6) ui_params 72 项
    cmd = ["-m", "unittest", "discover", "-s", "ui_params/tests"]
    rc, out, err = run(cmd)
    tail6 = "\n".join(err.strip().splitlines()[-3:]) if err.strip() else "(空)"
    write("verify_06_unittest_ui_params.txt", header("6) ui_params 模块测试", cmd)
          + f"退出码: {rc}\n\n[stderr 尾部]\n{tail6}\n")
    ok_all &= (rc == 0)

    # 7) 全量三套回归
    parts = []
    for label, args in [
        ("tests", ["-m", "unittest", "discover", "-s", "tests"]),
        ("ui_params", ["-m", "unittest", "discover", "-s", "ui_params/tests"]),
        ("post_export", ["-m", "unittest", "discover", "-s", "post_export/tests", "-t", "."]),
    ]:
        rc, out, err = run(args)
        tail = err.strip().splitlines()[-3:] if err.strip() else ["(空)"]
        parts.append(f"## {label}\n$ python {' '.join(args)}\n退出码: {rc}\n{chr(10).join(tail)}\n")
        ok_all &= (rc == 0)
    write("verify_07_unittest_all.txt", "# 7) 全量三套回归（tests / ui_params / post_export）\n\n" + "\n".join(parts))

    print("OK" if ok_all else "CHECK FAILED")
    for f in sorted(DEF.glob("verify_*.txt")):
        print(" -", f.relative_to(ROOT))
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
