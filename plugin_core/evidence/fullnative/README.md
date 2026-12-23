# plugin_core/evidence/fullnative/ — 全链路原生补齐验证（2026-12-23，构建机）

- `ui_smoke_report.json` / `gui_*.png`：`-uismoke out/ui_smoke_combo -workdir C:\Users\wpb\SPQ-course-design-2026` 的产物，`ok=true`、**6/6** 用例通过（2026-12-23 多工况荷载组合/绘图关键点修复后重跑；`two_cases_refresh` 为 BUG-025 回归；新增第 6 步 `load_combination`：LC1 均布 + LC2 偏置集中力 P=100000 N x=7 m + `COMB1=LC1*1.0 + LC2*1.0`，`case_count=3`、`combo_M_max=910000 N·m @ x=7`、`combo_w_max=0.0925178 m @ x≈9.65`、`lc2_plot_points=3`、`combo_plot_points=3`、`combo_files_ok=true`、`lc2_widget_selected=true`、`combo_header_fit=true`（PR #129 修复荷载组合表表头“名称 name（可选）”与相邻列挤在一起：列 0/1 改 `ResizeToContents`，报告 `combo_col_widths=[need0, need1, w0, w1, w2]` 实测 `[82, 141, 82, 141, 993]`；PR #131/#132 原生结果页数值改工程记数：极值表 `M_max=910000`、`w_max=0.092518`、`sigma_max=2.84375e7`，曲线上标注 `M_max = 910000 N·m @ x = 7.00 m`，不再出现 `9.1e+05` 类 sci）；截图 `gui_combination.png`（组合下拉、3 列极值表、组合曲线）、`gui_lc2_point.png`（LC2 偏置集中力 M 图在 x=7 呈尖角、`M_max` 标记落在顶点））。截图可见：
  - 右侧原生 3D 视图出现**灰蓝梁体 + 各成功工况挠曲线**（由 `BeamViewAdaptor` 经 `FITKViewAdaptorFactory` 创建后绘制到 `FITKGraph3DWindowVTK` 最上层渲染器；`gui_two_cases.png` 中 LC1 红、LC2 蓝，统一缩放）；
  - 曲线页仍由 `FITKPlotWindow` 组件绘制，但窗口改为经 `FITKPlotWindowsInterface::getWidget(0)` 创建；
  - 状态栏“运行成功（退出码 0，耗时 … ms）”、日志与极值表由 `BeamData::dataChanged / logAppended` 信号驱动刷新。
- 流程全部经操作器执行：`BeamBridgeMainWindow` 只负责 `triggerOperator("actionBeamRun|actionBeamValidate|actionBeamPresetSimply|actionBeamPresetCantilever")` → `OperBeamRun::execProfession()` → `BeamReqBuilder` / `BeamJsonIOAdaptor` / `BeamRunController`（`FITKProgramTaskManager::createProgram(1001, "BeamSolverDriver", …)`）/ `BeamViewAdaptor`。
- `-nogui -in fixtures/req_simple_uniform.json -out out/res_b2.json` 与 `fixtures/res_simple_uniform.json` 完全一致（`identical: True`；无组合/无 `plot_points` 时输出逐字段不变）。
- `-modelsmoke out/model_smoke_combo` 3/3（模型文件 / req.json / 非法模型拒绝）。
- 截图 `gui_combination.png`、`gui_lc2_point.png` 对应 `docs/05_操作说明.md` §4.2 的荷载组合与偏置集中力尖角说明。
- 详细改动、对应关系与踩坑记录见 `plugin_core/README.md` 第 9 节、`plugin_core/fastcae_patch/README.md`。
