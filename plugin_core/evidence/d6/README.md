# D6 / v2.0 改进项验证证据（`plugin_core` 主窗口异常提示完善）

- 改进项：D6/v2.0 改进项 IMP-01~IMP-04（契约错误码 → 中文处理建议、Python 环境预检、后处理失败定位提示、错误提示工具函数提取），见 PR 与 Issue #93。
- 构建机：`D:\FastCAE\build_AppBeamBridge`（`plugin_core\deploy_to_fastcae.bat` + `build_AppBeamBridge.bat`，MSVC v143 / Qt 5.14.2）。

| 文件 | 内容 |
|---|---|
| `build_output.txt` | 重新编译输出：`FITKCore`、`FITKAppFramework`、`AppBeamBridge` 均成功，`windeployqt` 部署完成 |
| `uismoke/ui_smoke_report.json` | `AppBeamBridge.exe -uismoke out/d6/uismoke`：退出码 0、`ok=true`、4/4 用例通过；`post_fail`、`invalid_input` 的 `hint_shown=true` |
| `uismoke/gui_*.png` | 四个用例窗口截图（`simply_uniform` / `cantilever_tip` / `post_fail` / `invalid_input`） |
| `nogui_res.json`、`nogui_stdout.txt` | `-nogui -in fixtures/req_simple_uniform.json`：退出码 0，结果与 `fixtures/res_simple_uniform.json` 逐字段一致（忽略 `meta.elapsed_ms`） |
| `nopython/ui_smoke_report.json`、`nopython/gui_simply_uniform.png` | 构造 `PATH` 无 Python 场景（IMP-02）：窗口状态栏显示“未找到 Python 解释器，请检查 PATH”，`-uismoke` 各用例 `ok=false`（退出码 1），证明预检生效且未以英文 `QProcess` 错误暴露 |
