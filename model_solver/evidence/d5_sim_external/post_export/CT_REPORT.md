# D5 组内模拟外组测试记录：黄训涛 → post_export（CT-011~CT-015）

> 性质：**组内模拟外组测试（非真实第三方）**。按 Issue #78 / `docs/d5_test_record.md` 分工，黄训涛（负责 `model_solver`，不测本人模块）
> 以模拟外组身份测试 `post_export`；只依据 `post_export/README.md` 与 `post_export.py --help`，不读被测源码、不询问作者。

## 1. 基本信息

| 项目 | 内容 |
|---|---|
| 执行人（模拟外组） | 黄训涛 |
| 被测对象 | post_export（王嘉程） |
| 被测版本 | `main @ 448e079`（post_export 已含 D4 整改 PR #60；与 v1.0 的差异为已知评审整改项） |
| 执行时间 | 2026-12-22T14:55:35+08:00 |
| 环境 | Windows，Python 3.13.14，仅标准库；`PYTHONUTF8=1` 保证中文输出可读 |
| 判定依据 | `post_export/README.md` §2~§4、`docs/data_contract.md` v1.0、`post_export.py --help` |
| 新缺陷 | **0**（`BUG-023` 未占用） |

## 2. 结果总览

| 编号 | 场景 | 检查项通过 | 结论 | 证据 |
|---|---|---:|---|---|
| CT-011 | 正常导出：SVG/CSV 文件名与内容 | 78/78 | **P** | `transcripts/CT-011.txt` |
| CT-012 | 顶层 ok=false：中文错误、退出码 2、不产出文件 | 6/6 | **P** | `transcripts/CT-012.txt` |
| CT-013 | 部分成功：LC1 正常导出、LC2 失败跳过、退出码 2 | 11/11 | **P** | `transcripts/CT-013.txt` |
| CT-014 | 结果文件不存在：中文错误、退出码 2、不产出文件 | 6/6 | **P** | `transcripts/CT-014.txt` |
| CT-015 | 数组不等长：中文警告、退出码 2、不产出文件 | 5/5 | **P** | `transcripts/CT-015.txt` |

合计：**5/5 条 CT 通过（F 0，阻塞 0）**，新缺陷 0。

## 3. 逐条记录（命令 / 实际输出摘要 / 判定）

### CT-011 正常导出：SVG/CSV 文件名与内容

- 命令：`python post_export/post_export.py --res fixtures/res_simple_uniform.json --outdir out/d5_sim_external/CT-011`
- 退出码：0
- 结论：**P**；检查项 78/78 通过
- 关键检查项：
  - [x] 退出码 0（期望：0；实测：0）
  - [x] stdout 含 [完成]/[输出] 中文摘要（期望：[完成] 工况 LC1…；[输出] 工况 LC1：已生成 6 个文件；实测：[完成] 工况 LC1：M_max=5.0000e+05 N·m @ x=10.00 m；w_max=5.4253e-02 m @ x=10.00 m；sigma_max=1.5625e+07 Pa @ x=10.00 m / [输出] 工况 LC1：已生成 6 个文件 -> out\d5_sim_external\CT-011）
  - [x] stderr 为空（正常路径无告警/错误）（期望：(空)；实测：(空)）
  - [x] 输出文件名与数量固定 6 个（LC1.csv + 4 SVG + summary）（期望：LC1.csv, LC1_M.svg, LC1_V.svg, LC1_sigma.svg, LC1_summary.txt, LC1_w.svg；实测：LC1.csv, LC1_M.svg, LC1_V.svg, LC1_sigma.svg, LC1_summary.txt, LC1_w.svg）
  - [x] LC1.csv 无 UTF-8 BOM（期望：首字节非 EF BB BF；实测：782c4d）
  - [x] LC1.csv Windows 下为 CRLF 行尾（期望：含 \r\n；实测：含 \r\n）
  - [x] LC1.csv 表头固定 x,M,V,w,sigma（期望：x,M,V,w,sigma；实测：x,M,V,w,sigma）
  - [x] LC1.csv 数据行数 = n_points（11）（期望：1 表头 + 11 数据行，每行 5 列；实测：共 12 行；列数 [5]）
  - …其余 70 项见 `transcripts/CT-011.txt`

### CT-012 顶层 ok=false：中文错误、退出码 2、不产出文件

- 命令：`python post_export/post_export.py --res post_export/testcases/ok_false.json --outdir out/d5_sim_external/CT-012`
- 退出码：2
- 结论：**P**；检查项 6/6 通过
- 关键检查项：
  - [x] 退出码 2（期望：2；实测：2）
  - [x] stderr 中文错误含 ok=false 与错误码（期望：[错误] 结果文件标记求解失败（ok=false，错误码 E_INVALID_VALUE：…）；实测：[错误] 结果文件标记求解失败（ok=false，错误码 E_INVALID_VALUE：工况 LC2 的跨中集中力位置 x=25.0 超出梁长范围 [0, 20.0]）。请根据错误提示修正输入后重新求解。（E_TOP_LEVEL_NOT_OK））
  - [x] 提示按错误提示修正输入后重新求解（期望：请根据错误提示修正输入后重新求解；实测：存在）
  - [x] 带契约错误码 E_TOP_LEVEL_NOT_OK（期望：（E_TOP_LEVEL_NOT_OK）；实测：存在）
  - [x] stdout 为空（不输出完成信息）（期望：(空)；实测：(空)）
  - [x] 不创建输出目录、不产出任何文件（期望：out/d5_sim_external/CT-012 不存在；实测：不存在）

### CT-013 部分成功：LC1 正常导出、LC2 失败跳过、退出码 2

- 命令：`python post_export/post_export.py --res post_export/testcases/case_failed.json --outdir out/d5_sim_external/CT-013`
- 退出码：2
- 结论：**P**；检查项 11/11 通过
- 关键检查项：
  - [x] 退出码 2（存在被跳过工况）（期望：2；实测：2）
  - [x] stdout 正常工况 LC1 完成并生成 6 个文件（期望：[完成] 工况 LC1…；已生成 6 个文件；实测：[完成] 工况 LC1：M_max=5.0000e+05 N·m @ x=10.00 m；w_max=5.4253e-02 m @ x=10.00 m；sigma_max=1.5625e+07 Pa @ x=10.00 m / [输出] 工况 LC1：已生成 6 个文件 -> out\d5_sim_external\CT-013）
  - [x] stderr 警告含 LC2 失败原因与继续处理说明（期望：[警告] 工况 LC2 计算失败，已跳过（错误码 E_INVALID_LOAD_X：…）。其余工况继续处理。；实测：[警告] 工况 LC2 计算失败，已跳过（错误码 E_INVALID_LOAD_X：集中力位置 x=25.0 超出梁长范围 [0, 20.0]）。其余工况继续处理。）
  - [x] 仅产出成功工况 LC1 的 6 个文件，无 LC2 文件（期望：LC1.csv, LC1_M.svg, LC1_V.svg, LC1_sigma.svg, LC1_summary.txt, LC1_w.svg（无 LC2*）；实测：LC1.csv, LC1_M.svg, LC1_V.svg, LC1_sigma.svg, LC1_summary.txt, LC1_w.svg）
  - [x] LC1.csv 无 UTF-8 BOM（期望：首字节非 EF BB BF；实测：782c4d）
  - [x] LC1.csv Windows 下为 CRLF 行尾（期望：含 \r\n；实测：含 \r\n）
  - [x] LC1.csv 表头固定 x,M,V,w,sigma（期望：x,M,V,w,sigma；实测：x,M,V,w,sigma）
  - [x] LC1.csv 数据行数 = n_points（11）（期望：1 表头 + 11 数据行，每行 5 列；实测：共 12 行；列数 [5]）
  - …其余 3 项见 `transcripts/CT-013.txt`

### CT-014 结果文件不存在：中文错误、退出码 2、不产出文件

- 命令：`python post_export/post_export.py --res out/d5_sim_external/no_such_result.json --outdir out/d5_sim_external/CT-014`
- 退出码：2
- 结论：**P**；检查项 6/6 通过
- 关键检查项：
  - [x] 退出码 2（期望：2；实测：2）
  - [x] stderr 中文错误指出结果文件不存在（期望：[错误] 结果文件不存在：out\d5_sim_external\no_such_result.json。…；实测：[错误] 结果文件不存在：out\d5_sim_external\no_such_result.json。请确认求解已完成，或检查结果文件路径是否正确。（E_FILE_NOT_FOUND））
  - [x] 提示确认求解已完成或检查路径（期望：请确认求解已完成，或检查结果文件路径是否正确；实测：存在）
  - [x] 带契约错误码 E_FILE_NOT_FOUND（期望：（E_FILE_NOT_FOUND）；实测：存在）
  - [x] stdout 为空（期望：(空)；实测：(空)）
  - [x] 不创建输出目录、不产出任何文件（期望：out/d5_sim_external/CT-014 不存在；实测：不存在）

### CT-015 数组不等长：中文警告、退出码 2、不产出文件

- 命令：`python post_export/post_export.py --res post_export/testcases/array_length_mismatch.json --outdir out/d5_sim_external/CT-015`
- 退出码：2
- 结论：**P**；检查项 5/5 通过
- 关键检查项：
  - [x] 退出码 2（期望：2；实测：2）
  - [x] stderr 警告指出数组长度不一致及各数组长度（期望：[警告] 工况 LC1 数组长度不一致（x=11，M=10，V=11，w=11，sigma=11），无法绘图或导出 CSV，已跳过。；实测：[警告] 工况 LC1 数组长度不一致（x=11，M=10，V=11，w=11，sigma=11），无法绘图或导出 CSV，已跳过。 / [警告] 结果文件中没有可用的工况数据，未生成图表与 CSV。）
  - [x] 警告无可用工况数据、未生成图表与 CSV（期望：[警告] 结果文件中没有可用的工况数据，未生成图表与 CSV。；实测：存在）
  - [x] stdout 为空（期望：(空)；实测：(空)）
  - [x] 不创建输出目录、不产出任何文件（期望：out/d5_sim_external/CT-015 不存在；实测：不存在）

## 4. 附加自检（不计入 CT-011~CT-015）

| 编号 | 场景 | 退出码 | 未创建输出目录 | 关键输出 | 结论 |
|---|---|---:|---|---|---|
| EXTRA-02 | 坏 JSON（README E-02） | 2 | 是 | [错误] 结果文件 JSON 格式损坏，无法解析：post_export\testcases\bad_json.json（第 8 行第 1 列：Expecting value）。请重新运行求解，或检查文件是否写入完整。（E_INVALID_JSON） | PASS |
| EXTRA-04 | 缺字段 sigma（README E-04） | 2 | 是 | [警告] 工况 LC1 缺少字段：sigma，无法绘图或导出 CSV，已跳过。 | PASS |

## 5. 观察与结论

- CT-011~CT-015 全部通过（P/F：5/0，阻塞 0），未发现 `post_export` 新缺陷，无需登记 `BUG-023`。
- 输出文件命名、CSV 列/行数/关键值、SVG 尺寸/标注/独立性、摘要内容与 README §2~§3 约定一致；
  `ok=false`、部分成功、缺文件、数组不等长四类异常均返回退出码 2、中文提示、无输出目录/无非法文件。
- 说明：CT-015 与附加 E-04 的提示前缀为 `[警告]`（非 `[错误]`），与 README §3.1「中文提示走 stderr（[错误] / [警告]）」一致，不构成缺陷。
- 证据目录：`model_solver/evidence/d5_sim_external/post_export/`（`transcripts/`、`outputs/`、`screenshots/`、`ct_results.json`、`run_ct.py`）。
- 截图：`screenshots/CT-011_015_summary.png`（5 条 CT 的命令/输出/判定汇总）；`screenshots/LC1_{M,V,w,sigma}.png`（导出的 4 张 SVG 渲染截图，取自 `outputs/CT-011/`）。
