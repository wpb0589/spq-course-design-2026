# -*- coding: utf-8 -*-
"""D3 界面集成支持：表单元数据、结构化校验报告与工况 id→显示名映射。

供 FastCAE 主窗口（`plugin_core/AppBeamBridge` 的 Qt 表单）通过外部进程调用，
避免在 C++ 重写 `ui_params` 的字段约束与校验规则（Issue #6 路线 A、R-002）：

- ``form_spec_payload()``：对应 ``req_cli.py --form-spec``，Qt 端据此生成控件、
  标签、默认值与选项；
- ``build_report()``：对应 ``req_cli.py --spec/--preset/--check ... --report <path>``
  写出的机器可读报告，失败时也写出（字段路径 + 错误码 + 中文提示）；
- ``case_entries()`` / ``case_map()``：对应 ``req_cli.py --case-map <req.json>``，
  由 ``req.json`` 生成 ``id → 显示名`` 映射（R-003：``res.json`` 不回传 cases[].name）。
"""
from __future__ import annotations

import copy
from typing import Mapping, Sequence

from . import form_spec, presets
from .validator import SCHEMA_VERSION, Issue

REPORT_SCHEMA_VERSION = "1.0"

EXIT_CODES = {
    "0": "成功",
    "2": "输入校验失败或 JSON 无法解析（不写出 req.json）",
    "3": "写出文件或其他运行期 I/O 失败",
}


def case_entries(req: Mapping | None) -> list[dict]:
    """按 req.json 的 cases 顺序生成工况展示条目。

    ``res.json`` 不回传 cases[].name，展示时由调用方用本函数（或 ``--case-map``）
    按 id 映射：有 name 用 name，缺省/空白回退为 id，保证界面不出现空白项。
    """
    if not isinstance(req, Mapping):
        return []
    cases = req.get("cases")
    if not isinstance(cases, Sequence) or isinstance(cases, (str, bytes)):
        return []
    entries: list[dict] = []
    for case in cases:
        if not isinstance(case, Mapping):
            continue
        cid = case.get("id")
        if not isinstance(cid, str) or not cid:
            continue
        raw_name = case.get("name")
        name = raw_name.strip() if isinstance(raw_name, str) else ""
        kind = case.get("kind")
        entries.append({
            "id": cid,
            "name": name,
            "display_name": name or cid,
            "kind": kind if isinstance(kind, str) else "",
        })
    # 可选荷载组合（线性叠加）：与 res.json 中追加的 COMB* 结果列对应，供界面显示名称
    combos = req.get("combinations")
    if isinstance(combos, Sequence) and not isinstance(combos, (str, bytes)):
        for combo in combos:
            if not isinstance(combo, Mapping):
                continue
            cid = combo.get("id")
            if not isinstance(cid, str) or not cid:
                continue
            raw_name = combo.get("name")
            name = raw_name.strip() if isinstance(raw_name, str) else ""
            terms = combo.get("terms")
            parts: list[str] = []
            if isinstance(terms, Sequence) and not isinstance(terms, (str, bytes)):
                for term in terms:
                    if not isinstance(term, Mapping):
                        continue
                    ref = term.get("case")
                    factor = term.get("factor", 1.0)
                    if isinstance(ref, str) and isinstance(factor, (int, float)) and not isinstance(factor, bool):
                        parts.append("{}×{:g}".format(ref, float(factor)))
            entries.append({
                "id": cid,
                "name": name,
                "display_name": name or ("组合 {}（{}）".format(cid, " + ".join(parts)) if parts else "组合 " + cid),
                "kind": "combination",
            })
    return entries


def case_map(req: Mapping | None) -> dict[str, str]:
    """返回 ``{case_id: 显示名}``（无 name 时回退为 case_id）。"""
    return {entry["id"]: entry["display_name"] for entry in case_entries(req)}


def build_report(
    *,
    mode: str,
    source: str,
    ok: bool,
    exit_code: int,
    issues: Sequence[Issue] = (),
    req: Mapping | None = None,
    req_path: str | None = None,
    summary: str | None = None,
) -> dict:
    """构建 ``--report`` 写出的机器可读结果（schema_version 1.0）。

    mode: ``"export"``（--preset / --spec）或 ``"check"``（--check）。
    ok=False 时 req_path/summary 为 null，issues 给出全部字段路径、错误码与中文原因；
    case_map / cases 仅在成功且能构建出 req 时非空。
    """
    entries = case_entries(req) if (ok and isinstance(req, Mapping)) else []
    return {
        "schema_version": REPORT_SCHEMA_VERSION,
        "module": "ui_params",
        "mode": mode,
        "source": source,
        "ok": bool(ok),
        "exit_code": int(exit_code),
        "req_path": req_path if ok else None,
        "summary": summary if ok else None,
        "issues": [issue.as_dict() for issue in issues],
        "cases": entries,
        "case_map": {entry["id"]: entry["display_name"] for entry in entries},
    }


def form_spec_payload() -> dict:
    """表单字段/选项/默认值/约束的机器可读描述（``req_cli.py --form-spec``）。"""
    example = presets.preset_raw(presets.DEFAULT_PRESET)
    return {
        "schema_version": SCHEMA_VERSION,
        "module": "ui_params",
        "contract": "docs/data_contract.md v1.0",
        "note": "字段与选项的单一来源；主窗口据此生成 Qt 表单，校验规则只在 ui_params/validator.py 维护。",
        "bridge_types": copy.deepcopy(form_spec.BRIDGE_TYPES),
        "bridge_fields": copy.deepcopy(form_spec.BRIDGE_FIELDS),
        "case_kinds": copy.deepcopy(form_spec.CASE_KINDS),
        "case_fields": copy.deepcopy(form_spec.CASE_FIELDS),
        "solver_methods": copy.deepcopy(form_spec.SOLVER_METHODS),
        "solver_limits": copy.deepcopy(form_spec.SOLVER_LIMITS),
        "numeric_limits": copy.deepcopy(form_spec.NUMERIC_LIMITS),
        "presets": {
            name: {
                "title": item["title"],
                "description": item["description"],
                "raw": copy.deepcopy(item["raw"]),
            }
            for name, item in presets.PRESETS.items()
        },
        "default_preset": presets.DEFAULT_PRESET,
        "raw_form": {
            "description": (
                "表单原始 JSON（--spec 输入）与 presets[*].raw 同构：bridge{L,b,h,E,nu,type} + "
                "cases[{id,name,kind,q|P,x}] + solver{method,n_points}；数值可传数字或数字字符串，"
                "schema_version/project/meta/solver 可省略。"
            ),
            "example": copy.deepcopy(example),
        },
        "cli": {
            "form_spec": "python ui_params/req_cli.py --form-spec",
            "validate_export": (
                "python ui_params/req_cli.py --spec <ui_form.json> --out <req.json> --report <report.json>"
            ),
            "check_req": "python ui_params/req_cli.py --check <req.json> --report <report.json>",
            "case_map": "python ui_params/req_cli.py --case-map <req.json>",
            "exit_codes": dict(EXIT_CODES),
            "stderr_issue_format": "[校验失败] <说明>（共 N 项问题）：\\n  1. [E_CODE] <field>：<中文原因>",
        },
        "report": {
            "schema_version": REPORT_SCHEMA_VERSION,
            "fields": [
                "mode", "source", "ok", "exit_code", "req_path", "summary",
                "issues[{field,code,message}]",
                "cases[{id,name,display_name,kind}]",
                "case_map{case_id:display_name}",
            ],
            "note": "校验失败时同样写出报告（exit_code=2，issues 列出全部问题，req.json 不生成/不覆盖）。",
        },
    }
