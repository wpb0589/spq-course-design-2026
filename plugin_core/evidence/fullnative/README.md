# plugin_core/evidence/fullnative/ — 全链路原生补齐验证（2026-12-23，构建机）

- `ui_smoke_report.json` / `gui_*.png`：`-uismoke out/ui_smoke_b2 -workdir C:\Users\wpb\SPQ-course-design-2026` 的产物，`ok=true`、**5/5** 用例通过（2026-12-23 BUG-025 修复后重跑；新增第 5 步 `two_cases_refresh`：LC1 单工况 + 追加 LC2 集中力重跑到同一 `res.json`，断言结果页刷新与 3D 双曲线，`first_curves=1` → `view_curves=2`、`lc2_w_max=0.131646 m`）。截图可见：
  - 右侧原生 3D 视图出现**灰蓝梁体 + 各成功工况挠曲线**（由 `BeamViewAdaptor` 经 `FITKViewAdaptorFactory` 创建后绘制到 `FITKGraph3DWindowVTK` 最上层渲染器；`gui_two_cases.png` 中 LC1 红、LC2 蓝，统一缩放）；
  - 曲线页仍由 `FITKPlotWindow` 组件绘制，但窗口改为经 `FITKPlotWindowsInterface::getWidget(0)` 创建；
  - 状态栏“运行成功（退出码 0，耗时 … ms）”、日志与极值表由 `BeamData::dataChanged / logAppended` 信号驱动刷新。
- 流程全部经操作器执行：`BeamBridgeMainWindow` 只负责 `triggerOperator("actionBeamRun|actionBeamValidate|actionBeamPresetSimply|actionBeamPresetCantilever")` → `OperBeamRun::execProfession()` → `BeamReqBuilder` / `BeamJsonIOAdaptor` / `BeamRunController`（`FITKProgramTaskManager::createProgram(1001, "BeamSolverDriver", …)`）/ `BeamViewAdaptor`。
- `-nogui -in fixtures/req_simple_uniform.json -out out/res_b2.json` 与 `fixtures/res_simple_uniform.json` 完全一致（`identical: True`）。
- 详细改动、对应关系与踩坑记录见 `plugin_core/README.md` 第 9 节、`plugin_core/fastcae_patch/README.md`。
