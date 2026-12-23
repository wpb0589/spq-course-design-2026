# 模型导入冒烟回归证据（-modelsmoke，2026-12-23）

- 命令（构建机，工作目录 = 仓库根）：
  `AppBeamBridge.exe -workdir <repo> -modelsmoke out/model_smoke_b2`
- 结果：`model_import_smoke_report.json` 中 `ok=true`，3 个步骤全部通过：
  1. `model_file`：导入 `fixtures/models/cantilever_beam.model.json`，`bridge_type=cantilever`、`L=20`、`b=0.35`、`h=0.6`、`E=30000000000`、`nu=0.2`，保留当前工况 `LC1`，`view_ok=true`（FastCAE 原生 3D 视图绘制梁体）；截图 `gui_model_import.png`。
  2. `req_json`：导入 `fixtures/req_simple_midpoint.json`，几何 + 工况 `LC2`（point，P=100000，x=10）+ 求解选项（analytic，n_points=11）全部回填，`view_ok=true`；截图 `gui_model_import_req.png`。
  3. `invalid_model`：导入 `type=continuous` 的非法模型文件被拒绝，日志给出中文原因“不支持的桥型”，当前表单不被覆盖。
- 说明：模型文件格式与 req.json 的解析在 `plugin_core/operators/BeamReqBuilder.cpp`（`fromModelJson` / `loadModelFile`），界面入口为 Ribbon“梁桥分析 → 导入模型”与面板“导入模型…”按钮（操作器 `actionBeamImportModel`）。
