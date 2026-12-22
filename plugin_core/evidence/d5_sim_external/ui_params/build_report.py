#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""汇总 ui_params 模拟外组测试结果（CT-016~CT-020 + 与杨喆 v8 CT 表对齐复核）为 CT_REPORT.md。"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
d = json.loads((HERE / "ct_results.json").read_text(encoding="utf-8"))
a = json.loads((HERE / "v8_align_results.json").read_text(encoding="utf-8"))

L = []
L.append("# D5 模拟外组测试报告 —— ui_params（组长复核 CT-016~CT-020）\n")
L.append("- 测试人：王鹏博（组长，以**模拟外组**身份执行；**组内模拟外组测试，非真实第三方**）")
L.append("- 被测版本：`main` @ `448e079`（D5 主线基线；`v1.0` @ `3eaffff` 之后的 D4 整改已合入）；对齐复核在全新浅克隆 `v1.0` @ `3eaffff` 上执行")
L.append("- 执行时间：%s（CT-016~CT-020 主表）；%s（v8 对齐复核）" % (d["generated_at"], a["generated_at"]))
L.append("- 依据：`ui_params/README.md`、`python ui_params/req_cli.py --help`、`python ui_params/param_ui.py --help`、`--form-spec` 输出与 CLI/Web 中文提示（不读 `ui_params/` 源码、不询问作者）")
L.append("- 证据目录：`plugin_core/evidence/d5_sim_external/ui_params/`（本报告、`ct_results.json`、`v8_align_results.json`、`run_ct.py`、`run_ct_v8_align.py`、`inputs/`、`outputs/`、`transcripts/`）")
L.append("- 结果：主表 **%d 项检查，通过 %d，失败 %d**（CT-016 %d/%d、CT-017 %d/%d、CT-018 %d/%d、CT-019 %d/%d、CT-020 %d/%d）；v8 对齐复核 **%d/%d 通过**；合计 **%d/%d**" % (
    d["total_checks"], d["passed"], d["failed"],
    d["by_ct"]["CT-016"]["PASS"], d["by_ct"]["CT-016"]["PASS"] + d["by_ct"]["CT-016"]["FAIL"],
    d["by_ct"]["CT-017"]["PASS"], d["by_ct"]["CT-017"]["PASS"] + d["by_ct"]["CT-017"]["FAIL"],
    d["by_ct"]["CT-018"]["PASS"], d["by_ct"]["CT-018"]["PASS"] + d["by_ct"]["CT-018"]["FAIL"],
    d["by_ct"]["CT-019"]["PASS"], d["by_ct"]["CT-019"]["PASS"] + d["by_ct"]["CT-019"]["FAIL"],
    d["by_ct"]["CT-020"]["PASS"], d["by_ct"]["CT-020"]["PASS"] + d["by_ct"]["CT-020"]["FAIL"],
    a["passed"], a["total"], d["passed"] + a["passed"], d["total_checks"] + a["total"]))
L.append("- 新发现缺陷：**0**（未登记 BUG-023 及以后编号）")
L.append("- 编号口径：本表 CT-016~CT-020 为 14:45 群发令的**模块分工口径**（组长测 ui_params）。杨喆 14:40 发布的清单 v8（PR #81）使用 CT-001~CT-027 的**不测本人模块交叉口径**，其中 ui_params 用例为 CT-020/024/025/026（黄训涛执行）。两表编号段重叠、含义不同：D5 交叉测试主表以 v8 的 CT-001~CT-027 为准；本表引用时记作 **L-CT-016~L-CT-020**（L=组长复核），与 v8 的映射见下表。")
L.append("- 复跑方式：仓库根目录 `python plugin_core/evidence/d5_sim_external/ui_params/run_ct.py`（主表，main）与 `python plugin_core/evidence/d5_sim_external/ui_params/run_ct_v8_align.py <v1.0 克隆目录>`（对齐复核）\n")

L.append("## 1. 与杨喆发布 CT 表（清单 v8，CT-001~CT-027）的映射与对齐复核\n")
L.append("| 组长复核（L-CT） | 内容 | 杨喆 v8 表对应 CT（执行人） | v8 对齐复核结果 |")
L.append("|---|---|---|---|")
L.append("| L-CT-016 | `--spec` 合法输入（字符串数值规范化、最小表单补默认、边界） | CT-026（黄训涛）；CT-020（黄训涛） | v8-CT-026 PASS（`d3_form_strings.json` + `--report` + `--case-map`，LC1→全跨均布、LC2→LC2）；v8-CT-020 PASS（`--preset combo` → LC1~LC4，`--check` 0） |")
L.append("| L-CT-017 | 缺字段（bridge/E/cases/cases=[]/kind/q/P,x） | CT-010（马法镇，solve.py 侧） | 由 v8-CT-024 覆盖同类拦截：`invalid_multi_errors.json` 6 项中文逐项、rc 2、不写文件 PASS |")
L.append("| L-CT-018 | `L/b/h/E≤0`、`nu` 越界、多问题一次列出 | CT-004、CT-005（王鹏博，solve.py 侧） | v8-CT-024 PASS（含 `nu=0.5`、`q=0`、`x=25`、`n_points=3`、`continuous` 等 6 项） |")
L.append("| L-CT-019 | `q/P≤0`、`x` 越界 | CT-006（王鹏博，solve.py 侧） | v8-CT-024 PASS（`E_INVALID_LOAD_X` 与 `E_INVALID_VALUE` 均正确） |")
L.append("| L-CT-020 | 重复 id、非法 id、`--form-spec`、`--case-map`、`continuous`、Web 表单 | CT-008、CT-025、CT-026（马法镇/黄训涛） | v8-CT-025 PASS（`-X utf8 --form-spec` 9188 字节合法 UTF-8 JSON，键与约束齐全）；v8-CT-026 PASS（`case_map` 正确） |")
L.append("")
L.append("v8 对齐复核明细（全新浅克隆 `v1.0` @ `3eaffff`）：\n")
L.append("| v8 CT | 用例 | 期望 | 实际 | 结论 | 证据 |")
L.append("|---|---|---|---|---|---|")
for r in a["results"]:
    L.append("| %s | %s | %s | %s | %s | %s |" % (
        r["ct"], r["name"], r["expected"].replace("|", "\\|"), r["actual"].replace("|", "\\|"), r["verdict"], r["evidence"]))
L.append("")

L.append("## 2. 主表明细（main @ 448e079）\n")
L.append("| CT | 用例 | 输入/命令 | 期望 | 实际 | 结论 | 证据 |")
L.append("|---|---|---|---|---|---|---|")
for r in d["results"]:
    cmd = r["cmd"].replace("|", "\\|")
    inp = r["input"].replace("|", "\\|")
    exp = r["expected"].replace("|", "\\|")
    act = r["actual"].replace("|", "\\|")
    evs = "<br>".join(r["evidence"])
    L.append("| %s | %s | %s<br>`%s` | %s | %s | %s | %s |" % (r["ct"], r["name"], inp, cmd, exp, act, r["verdict"], evs))
L.append("")
L.append("## 3. 观察（非缺陷）\n")
L.append("- Web 表单 `POST /api/validate` 在 `L` 本身非法（如 `L=-5`）时只报 `bridge.L`，不再展开该工况的 `x` 越界检查；当 `L=20` 有效、`x=25>L` 时单独报 `cases[0].x / E_INVALID_LOAD_X`（已实测）。属依赖关系下的合理收敛，不构成缺陷，记录备查。")
L.append("- `--spec` 失败时对已有目标文件不写/不覆盖（主表全部失败用例均以哨兵文件预置并核对内容未变）。")
L.append("- `--form-spec` 元数据中 `continuous` 为 `enabled=false`（v1.1 预留），`--spec` 传 `continuous` 返回 `E_UNSUPPORTED_TYPE`（退出码 2），与 README 一致。")
L.append("- v8 对齐复核中 `--form-spec` 按清单要求使用 `python -X utf8` 重定向，输出 9188 字节合法 UTF-8 JSON；默认 GBK 重定向问题与清单第 3 节说明一致。")
L.append("")
(HERE / "CT_REPORT.md").write_text("\n".join(L), encoding="utf-8")
print("wrote CT_REPORT.md, lines", len(L))
