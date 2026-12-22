# D3 后处理集成验证证据（R-002）

日期：2026-12-22　分支：`feat/d3-post-integration`　负责人：王嘉程

本目录保存 D3 后处理稳定调用与异常路径的实测证据：`transcripts/` 是从真实命令行进程重定向得到的原始 stdout/stderr 文本；PNG 证据图由这些原始文本与真实产出文件渲染生成。

## 1. 稳定调用（两个 fixtures）

命令：`python post_export/post_export.py --res <res.json> --outdir <dir>`

| 证据 | 内容 |
|---|---|
| `stability_report.md` / `stability_report.json` | 两个 fixture 各运行两遍的退出码、文件清单、大小与 SHA-256，全部字节级一致 |
| `stability_hash_compare.png` | 上述哈希比对表截图 |
| `normal_uniform_LC1_plots.png` | `fixtures/res_simple_uniform.json` 生成的 4 张 SVG（LC1） |
| `normal_midpoint_LC2_plots.png` | `fixtures/res_simple_midpoint.json` 生成的 4 张 SVG（LC2） |
| `transcripts/normal_uniform.txt` / `normal_midpoint.txt` | 真实命令、退出码 0、stdout 与 6 个输出文件清单 |

每个成功工况固定产出 6 个文件：`<case_id>.csv`、`<case_id>_M.svg`、`<case_id>_V.svg`、`<case_id>_w.svg`、`<case_id>_sigma.svg`、`<case_id>_summary.txt`。完整约定见 `post_export/README.md` 第 3.1 节。

## 2. 异常路径（中文提示、不崩溃、不产出非法文件）

| 编号 | 场景 | 退出码 | 产出目录 | 证据截图 | 原始输出 |
|---|---|---|---:|---|---|
| E-01 | 结果文件缺失 | 2 | 未创建，无任何文件 | `error_E01_missing_file.png` | `transcripts/E01_missing_file.txt` |
| E-02 | JSON 文件损坏（截断） | 2 | 未创建，无任何文件 | `error_E02_bad_json.png` | `transcripts/E02_bad_json.txt` |
| E-03a | 顶层 `ok=false` | 2 | 未创建，无任何文件 | `error_E03a_ok_false.png` | `transcripts/E03a_ok_false.txt` |
| E-03b | 数组长度不一致 | 2 | 未创建，无任何文件 | `error_E03b_array_length_mismatch.png` | `transcripts/E03b_array_length_mismatch.txt` |
| E-03c | 单工况失败（部分成功） | 2 | 仅 LC1 的 6 个合法文件，无 LC2 文件 | `error_E03c_partial_success.png` | `transcripts/E03c_partial_success.txt` |
| E-04 | 缺少字段 `sigma`（补充） | 2 | 未创建，无任何文件 | — | `transcripts/E04_missing_field.txt` |

核查结论：

- 全部异常场景退出码为 `2`，stderr 为中文可读提示，无 Python Traceback、无未捕获异常；
- 整份结果失败（E-01/E-02/E-03a/E-03b/E-04）时不创建输出目录、不写出任何 CSV/SVG/摘要；
- 部分成功（E-03c）时只导出成功工况 LC1 的 6 个文件，内容与正常 fixture 输出逐字节一致（摘要“来源文件”行除外，因输入路径不同），失败工况 LC2 不产生任何文件。

## 3. 自动化回归

- `python -m unittest discover -s post_export/tests -t .` → 38 个用例全部通过（D3 时为 31 个：含 `TestD3StabilityConvention` 两个 fixture 文件名/SVG 约定 + 重复运行字节级一致；D4 评审整改新增 7 个输入边界用例后为 38 个，见 `post_export/README.md` §3.3）。
- `python post_export/run_error_cases.py` → 异常用例演示全部通过。
- `python -m unittest discover -s tests` → 仓库基线测试全部通过。

## 4. 复现命令

```bat
:: 稳定调用（两遍比对哈希）
python post_export/post_export.py --res fixtures/res_simple_uniform.json --outdir out/d3_r002/normal/uniform_run1
python post_export/post_export.py --res fixtures/res_simple_uniform.json --outdir out/d3_r002/normal/uniform_run2
python post_export/post_export.py --res fixtures/res_simple_midpoint.json --outdir out/d3_r002/normal/midpoint_run1
python post_export/post_export.py --res fixtures/res_simple_midpoint.json --outdir out/d3_r002/normal/midpoint_run2

:: 异常路径
python post_export/post_export.py --res post_export/testcases/not_exists_res.json --outdir out/d3_r002/errors/E01_missing_file/out
python post_export/post_export.py --res post_export/testcases/bad_json.json --outdir out/d3_r002/errors/E02_bad_json/out
python post_export/post_export.py --res post_export/testcases/ok_false.json --outdir out/d3_r002/errors/E03a_ok_false/out
python post_export/post_export.py --res post_export/testcases/array_length_mismatch.json --outdir out/d3_r002/errors/E03b_array_length_mismatch/out
python post_export/post_export.py --res post_export/testcases/case_failed.json --outdir out/d3_r002/errors/E03c_partial_success/out
```
