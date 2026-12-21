# post_export/testcases — 异常用例集（王嘉程）

供命令行演示、FastCAE 侧对接验证与交叉测试使用。全部用例只读，不修改 `fixtures/`。

| 编号 | 场景 | 文件 / 输入 | 预期行为（中文提示，不崩溃） | 退出码 |
|---|---|---|---|---|
| E-01 | 结果文件缺失 | `testcases/not_exists_res.json`（故意不存在的文件） | `[错误] 结果文件不存在：…。请确认求解已完成，或检查结果文件路径是否正确。（E_FILE_NOT_FOUND）` | 2 |
| E-02 | JSON 损坏（写入被截断） | `bad_json.json` | `[错误] 结果文件 JSON 格式损坏，无法解析：…（第 8 行第 1 列：…）。请重新运行求解，或检查文件是否写入完整。（E_INVALID_JSON）` | 2 |
| E-03a | 顶层 `ok=false`（整份请求失败） | `ok_false.json` | `[错误] 结果文件标记求解失败（ok=false，错误码 E_INVALID_VALUE：…）。请根据错误提示修正输入后重新求解。（E_TOP_LEVEL_NOT_OK）` | 2 |
| E-03b | 数组长度不一致（`M` 少 1 个点） | `array_length_mismatch.json` | `[警告] 工况 LC1 数组长度不一致（x=11，M=10，V=11，w=11，sigma=11），无法绘图或导出 CSV，已跳过。` 不生成任何图表/CSV | 2 |
| E-03c | 单工况 `ok=false`，其余工况正常 | `case_failed.json`（LC1 正常 + LC2 失败） | `[警告] 工况 LC2 计算失败，已跳过（错误码 E_INVALID_LOAD_X：…）。其余工况继续处理。` 同时正常导出 LC1 的 CSV 与 4 张 SVG | 2 |
| E-04 | 缺少字段（缺少 `sigma` 数组） | `missing_field.json` | `[警告] 工况 LC1 缺少字段：sigma，无法绘图或导出 CSV，已跳过。` | 2 |

## 运行方式

```bat
:: 一次演示全部异常用例（推荐，输出中文提示并核对退出码/产出文件）
python post_export/run_error_cases.py

:: 单独运行
python post_export/post_export.py --res post_export/testcases/bad_json.json --outdir out/error_demo
python post_export/post_export.py --res post_export/testcases/ok_false.json --outdir out/error_demo
python post_export/post_export.py --res post_export/testcases/array_length_mismatch.json --outdir out/error_demo
python post_export/post_export.py --res post_export/testcases/case_failed.json --outdir out/error_demo
```

自动化断言见 `post_export/tests/test_post_export.py`（`TestLoadResult`、`TestRunExport`）。`run_error_cases.py` 全部通过时退出码为 0。
