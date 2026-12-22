# build_machine_ref — 构建机 `-uismoke` / `-nogui` 证据引用副本

> **来源**：PR #79 分支 `docs/d5-test-record` @ `d08e686`（`plugin_core/evidence/d5_regression/`），由组长王鹏博在构建机（`D:\FastCAE\...\AppBeamBridge.exe`，Qt 5.14.2）实跑生成，报告时间 `2026-12-22T14:40:04`。
> **性质**：**引用的他人构建机产物**，用于本机（无 Qt/MSVC）无法执行 `AppBeamBridge.exe` 时对 CT-003（`-uismoke`）与 CT-004（`-nogui`）做黑盒复核；**不是本次马法镇模拟外组在本机的执行结果**，不得表述为本次实跑截图/输出。

## 内容

| 路径 | 说明 |
|---|---|
| `ui_smoke_report.json` | `-uismoke` 4 用例报告（`ok=true`；`simply_uniform`/`cantilever_tip`/`post_fail`/`invalid_input`） |
| `uismoke/gui_simply_uniform.png` | GUI 截图：简支全跨均布（`LC1 · 全跨均布`）极值表 + M(x) 曲线 |
| `uismoke/gui_cantilever_tip.png` | GUI 截图：悬臂自由端集中力（`LC3 · 自由端集中力`）极值表（`V_min (N)=0`，见 BUG-023）+ M(x) 曲线 |
| `uismoke/gui_post_fail.png` | GUI 截图：后处理失败状态栏“求解成功但后处理失败（退出码 3），详见日志” |
| `uismoke/gui_invalid_input.png` | GUI 截图：`L=-5`、`nu=0.6` 校验失败日志与状态栏“输入校验失败（退出码 2），未生成 req.json” |
| `uismoke/post_simply_uniform/` | `LC1` 的 CSV、4 SVG、summary |
| `uismoke/post_cantilever_tip/` | `LC3` 的 CSV、4 SVG、summary |
| `uismoke/smoke_req_*.json`、`smoke_res_*.json` | 4 用例的 `req.json` / `res.json` |
| `nogui_res.json`、`nogui_stdout.txt` | `-nogui` 回归输出（与 `fixtures/res_simple_uniform.json` 逐字段一致，忽略 `meta.elapsed_ms`） |

> 文件内保留构建机原始路径（如 `C:/Users/wpb/...`），属原证据字节内容；本机实跑证据 `transcripts/` 已脱敏。复核脚本与逐项结果见上一级 `run_ct.py`、`results.json`、`transcripts/CT-003.txt`、`transcripts/CT-004.txt`。
