# post_export D7 终稿验证与答辩截图（05 操作说明 / 个人总结）

- **任务**：D7 收尾——① 完成 05 操作说明（与 README 命令一致并实跑验证）；② 后处理/导出/异常答辩截图与 08 个人工作总结。
- **基线**：`main @ 7ef206b`（2026-12-23，D7 交付基线，含 PR #100~#117；代码基线 `v2.0` tag @ `8311882`），Windows 11 + Python 3.13.14（仅标准库）。
- **结论**：`run_d7_verify.py` → **44/44 通过**；三套测试 **175/175**（`tests` 61 / `ui_params` 72 / `post_export` 42）；`run_error_cases.py` 6/6；README 与 05 的 10 条关键命令逐字一致；`defense/` 8 张答辩截图。

## 1. 核验项（44/44）

| 组 | 内容 | 结果 |
|---|---|---:|
| docs | README 与 05 的 10 条关键命令逐字一致（求解、收敛验证、后处理、三套测试、`combo` 预设、Web 表单、`batch_runner`、`report_export`）+ 05 的 2 条关键命令 | 12 项 |
| quick | `solve.py --in fixtures/req_simple_uniform.json --out out/res.json` 静默、结果与 fixture 逐字段一致；`post_export.py --res fixtures/res_simple_uniform.json --outdir out/post_export` 6 文件、CSV 12 行、4 张 SVG 合法、summary 6 项极值 | 6 项 |
| suites | `tests` 61/61、`ui_params` 72/72、`post_export` 42/42 = **175/175** | 3 项 |
| chain | `req_cli --preset combo --out out/req.json` → `--check` → `--case-map`（4 显示名）→ `solve.py` → `post_export.py`（24 文件）→ `--case LC2`（6 文件、CSV 与全量逐字节一致）→ CSV 逐格核对（101 行） | 7 项 |
| aux | `solve.py --help` / `post_export.py --help` / `req_cli.py --help` / `--list-presets` / `--form-spec`（JSON）；`param_ui.py --port 8765` GET / HTTP 200；`verify_convergence.py`（README 命令复跑，报告逐字节一致）；`batch_runner.py` 4/4 批次；`report_export.py` 全量 175 条；`run_error_cases.py` 6/6 | 10 项 |
| errors | E-01 / E-02 / E-03a / E-03b / E-03c / E-04 直调：退出码 2、中文提示、无 Traceback、不产出非法文件（E-03c 仅 LC1 6 文件） | 6 项 |
| **合计** | | **44/44** |

## 2. 复跑

```bat
python post_export/evidence/d7_final/run_d7_verify.py
:: ==== D7 终验：44/44 checks passed ====
python post_export/evidence/d7_final/render_defense.py
:: 重建 defense/01~08_*.png（需 Microsoft Edge）
```

`run_d7_verify.py` 会重建 `out/d7_final/`、`out/res.json`、`out/post_export/`（均被 `.gitignore` 忽略）与本目录 `verify_results.json`、`transcripts/`；不修改其他受版本控制文件。

## 3. 文件说明

| 路径 | 内容 |
|---|---|
| `run_d7_verify.py` | 05/README 命令一致性 + 快速开始 + 三套测试 + combo 全链路 + 辅助入口 + 异常用例直调 |
| `verify_results.json` | 44 项逐条结果（`baseline_head=7ef206b`、`main_baseline=7ef206b`、`tag_v2_0=8311882`） |
| `transcripts/` | 逐条命令与原始输出（`quick_*`、`suite_*`、`chain_*`、`aux_*`、`error_*`、`web_param_ui`） |
| `render_defense.py` | 答辩截图生成脚本（Edge headless） |
| `defense/` | 8 张 1600×900 答辩截图 + `README.md`（见 `defense/README.md`） |

## 4. 对应交付

- `docs/05_操作说明.md` v0.7（终稿，交付终校）：§2/§5/§9.5 与 README 的 10 条命令逐字一致、§4.2 填参数→生成 req→运行→看极值/曲线→导出 CSV、§9.4 D7 终验 44/44。
- `post_export/evidence/d7_final/defense/`：后处理/导出/异常答辩截图（8 张）。
- 08 个人工作总结：`202400202049_王嘉程.pdf`（提交至组归档，非仓库文件）。
