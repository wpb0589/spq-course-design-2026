# plugin_core/evidence/fullnative/ — 全链路原生补齐验证（2026-12-23，构建机）

- `ui_smoke_report.json` / `gui_*.png`：`-uismoke out/ui_smoke_b2 -workdir C:\Users\wpb\SPQ-course-design-2026` 的产物，`ok=true`、4/4 用例通过。截图可见：
  - 右侧原生 3D 视图出现**灰蓝梁体 + 红色挠曲线**（由 `BeamViewAdaptor` 经 `FITKViewAdaptorFactory` 创建后绘制到 `FITKGraph3DWindowVTK` 最上层渲染器）；
  - 曲线页仍由 `FITKPlotWindow` 组件绘制，但窗口改为经 `FITKPlotWindowsInterface::getWidget(0)` 创建；
  - 状态栏“运行成功（退出码 0，耗时 … ms）”、日志与极值表由 `BeamData::dataChanged / logAppended` 信号驱动刷新。
- 流程全部经操作器执行：`BeamBridgeMainWindow` 只负责 `triggerOperator("actionBeamRun|actionBeamValidate|actionBeamPresetSimply|actionBeamPresetCantilever")` → `OperBeamRun::execProfession()` → `BeamReqBuilder` / `BeamJsonIOAdaptor` / `BeamRunController`（`FITKProgramTaskManager::createProgram(1001, "BeamSolverDriver", …)`）/ `BeamViewAdaptor`。
- `-nogui -in fixtures/req_simple_uniform.json -out out/res_b2.json` 与 `fixtures/res_simple_uniform.json` 完全一致（`identical: True`）。
- 详细改动、对应关系与踩坑记录见 `plugin_core/README.md` 第 9 节、`plugin_core/fastcae_patch/README.md`。
