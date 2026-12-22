# D5 最终 main 复核证据（`main @ 7f64cbb`；首轮 `6347679`）

- 用途：D5 第 ④⑤ 步组长核对——PR #85/#83/#81/#82/#87/#88 合入后，在最终 `main @ 7f64cbb` 独立工作树（`out/d5/verify_main`）复跑全量回归、求解器验证、主窗口冒烟/无界面回归与各角色证据脚本。
- 说明：`448e079..7f64cbb` 仅新增文档、证据目录与验证脚本（`model_solver/verify_d5_numeric.py`），**未改被测业务代码**。`suites.log` 为首轮 `6347679` 结果，`suites_7f64cbb.log` 为 PR #88 合入后最终 `7f64cbb` 复跑结果（一致）。

| 文件 | 内容 |
|---|---|
| `suites_7f64cbb.log` | 最终 `7f64cbb`：`tests` 60/60、`ui_params` 66/66、`post_export` 38/38 = 164/164 OK；`verify_regression.py` 5/5；`verify_driver_call.py` 12/12 |
| `suites.log` | 首轮 `6347679`：同上 164/164、5/5、12/12 |
| `ui_smoke_report.json`、`uismoke/gui_*.png` | `AppBeamBridge.exe -uismoke` 退出码 0、`ok=true`，4/4 用例（`post_rc=0,0,3,-1`） |
| `nogui_res.json`、`nogui_stdout.txt` | `AppBeamBridge.exe -nogui` 退出码 0，与 `fixtures/res_simple_uniform.json` 逐字段一致（忽略 `meta.elapsed_ms`） |
| `evidence_rerun.log` | 各角色证据脚本复跑：表单回归 59/59；CT-001~005（P 2 / F 1 / 阻塞 2：34/34、31/32、11/11、5/5、10/10）；数值验证 116/116；post_export 链路 93/93；post_export CT-011~015 5/5 P |

- 构建机：Qt 5.14.2 + VS2022 Build Tools + FastCAE 源码树（`D:\FastCAE\FastCAECodeBase`），`AppBeamBridge.exe` 由 `D:\FastCAE\build_AppBeamBridge\build.bat` 构建（构建于 2026-12-22 11:42，对应 `main @ 448e079` 的 `plugin_core` 源码，`448e079..6347679` 未改 `plugin_core` 源码）。
- 复跑：`cd <repo> && mkdir out && AppBeamBridge.exe -uismoke out/uis`、`AppBeamBridge.exe -nogui -in fixtures/req_simple_uniform.json -out out/uis/nogui_res.json`。
