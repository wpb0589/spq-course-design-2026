# plugin_core/evidence/b2/ — B2 原生界面迁移验证（2026-12-23，构建机）

- `uismoke/`：`-uismoke out/ui_smoke_b2` 的产物（`ui_smoke_report.json` `ok=true`，4/4；`gui_*.png` 为**顶层原生窗口**截图：FastCAE Ribbon 工作台 + 左侧“梁桥受力分析”停靠面板 + `FITKPlotWindow` 曲线 + 极值表 + 日志区 + 底部 Log/Python 面板）。
- `-nogui -in fixtures/req_simple_uniform.json` 与 `fixtures/res_simple_uniform.json` 逐字段一致（忽略 `meta.elapsed_ms`）。
- 运行环境：`plugin_core/run_AppBeamBridge.bat`（外部 Python + FastCAE 第三方 DLL 的 `PATH`，内嵌 Python37 的 `PYTHONHOME`，业务子进程剔除 `PYTHONHOME`）。
- 详细改动与构建步骤见 `plugin_core/README.md` 第 8 节、`plugin_core/fastcae_patch/README.md`。
