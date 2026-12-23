# SPQ 2026 课程设计 — 第 08 组 · 梁桥受力分析

工程软件过程质量 2026 课程设计。基于 FastCAE 开源版（OpenFascae 生态版，FITK 架构）二次开发，完成简支/悬臂梁桥的参数化建模、荷载工况、求解计算、结果后处理与数据导出（连续梁为 v1.1 预留）。

- 课程要求：见《工程软件过程与质量课程设计要求.pdf》（群文件）
- 仓库：<https://github.com/wpb0589/spq-course-design-2026>（public；`main` 已启用 `protect-main` 规则集：必须经 PR 合入且至少 1 名**非作者** Approve，禁止删除与强推）
- 当前基线：`v2.0`（annotated tag @ `8311882`，**D6 改进发布版**，2026-12-22）；涵盖 D3 `v1.0`（@ `3eaffff`，144 条）、D4 代码评审②（R-006~R-033 共 28 条 **28/28 已复验关闭**）、D5 集中测试（组内模拟外组互测，非真实第三方；BUG-023 #86 已关闭）与 D6（缺陷 **BUG-001~024 共 24 条、24/24 已关闭（100%）**，高 0 / 中 6 / 低 18；v2.0 改进项见 Issue #93 与 PR #96）。最终全量回归 **175/175**（`tests` 61 / `ui_params` 72 / `post_export` 42）；记录见 `docs/d5_test_record.md` v0.6、`docs/02_软件评审报告.md` v0.18（PR #100 同步最终计数；PR #103 `8bfba8b` 电子签名录入）；`docs/03` v0.6、`docs/04` v0.6 已回填 V2.0 数据（PR #102，`328577d`）；`tests/evidence/test_report.{md,json}` 已在 `v2.0` 上用 `--label V2.0 --repeat 3 --all-suites` 重生成（V1.0 报告另存 `tests/evidence/v1.0_report.{md,json}`）；`docs/05_操作说明.md` v0.6 已合入（PR #97，`30cea93`，D6 交付核验 115/115）；**07 汇报视频按组长决定本次延后、不纳入交付**（`docs/07_汇报视频素材.md` 与 `post_export/evidence/d6_delivery/video/` 素材保留，后续有空再拍）
- D3 界面结论（**D3 阶段的历史决策，后续已被 B2 原生界面取代**）：**走路线 A（原生 Qt 控件闭环）**。`Tools/Win64.zip` 已用 `git lfs pull` 恢复、`FITKPlotWindow` 已补编成功，但 `GUIFrame`/`GUIWidget` 仍依赖已删除的 Radioss 组件不可编译；主窗口用 Qt 原生控件 + `QSvgWidget` 接入 `ui_params` 与 `post_export`，详见 `plugin_core/README.md` 第 6 节；三样接口约定汇总见 `docs/d3_interface_conventions.md`
- **界面路线更新（v2.0 交付之后，组长决定走 B2，已合入 `main`）**：主窗口已迁移到 FastCAE 原生界面 `GUIFrame::GUI::MainWindow`（SARibbon Ribbon 工作台 + 左侧停靠面板 + 3D 视图 + Log/Python 消息面板 + 状态栏），结果曲线改用 FastCAE 原生 `FITKPlotWindow`（`PostExport::FITKPostExportWidget`），“梁桥分析”Ribbon 页提供校验并生成 req.json / 运行主流程 / 两个内置示例；并已按 FastCAE 开发文档“个性化代码四部分 + 适配器”补齐为**全链路原生**：`BeamData : FITKAbstractDataObject`（`GDTOther+1`，`FITKDataFactory`）、`BeamJsonIOAdaptor`（`FITKIOAdaptorFactory`）、`BeamViewAdaptor`（`FITKViewAdaptorFactory`，原生 3D 视图绘制梁体与挠曲线）、`OperBeamRun : FITKActionOperator`（`FITKOperatorRepo` 注册 4 个 `actionBeam*`，面板只做视图）、`BeamSolverDriver`（`FITKProgramDriverFactory` type 1001，经 `FITKProgramTaskManager::createProgram` 创建）、曲线经 `FITKPlotWindowsInterface::getWidget(0)` 创建。构建与启动用 `plugin_core/build_AppBeamBridge_NativeUI.bat` + `plugin_core/run_AppBeamBridge.bat`，框架补丁在 `plugin_core/fastcae_patch/`，改动清单与证据见 `plugin_core/README.md` 第 8、9 节、`plugin_core/evidence/b2/`、`plugin_core/evidence/fullnative/`。合入记录：PR #121（`14f26cc`，B2 原生界面）、PR #122（`8ac6420`，全链路原生补齐）

## 快速开始（任何成员克隆后先跑这两条）

```bat
python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json
python -m unittest discover -s tests
```

第一条按 `docs/data_contract.md` 读请求、写结果（退出码 0 为成功）；第二条应显示 `OK`（61 个用例）。

其他模块测试：

```bat
python -m unittest discover -s ui_params/tests        :: 72 个用例
python -m unittest discover -s post_export/tests -t .  :: 42 个用例
```

## 当前状态（2026-12-23，D7 收尾与交付打包：`v2.0` @ `8311882`，全量 175/175；01 v0.10 定稿、02 v0.20 定稿（电子签名 5/5 确认）、03/04 v0.7 定稿（数字冻结）、05 v0.7 终稿、06 答辩 PPT 初版 16 页、08 个人总结收齐 5/5、交付 zip 解压复跑 175/175；07 汇报视频延后；**B2 原生界面与全链路原生补齐已合入 `main` @ `8ac6420`（PR #121/#122）**）

| 模块 / 事项 | 状态 |
|---|---|
| `model_solver/` 求解器 | 解析解基线 + `beam_fem` 2 节点 Euler-Bernoulli 梁单元有限元内核；V-001~V-003 验证与单元加密收敛报告可复现；工况 id 判重提前到求值前（失败工况亦计入）；仅依赖 Python 标准库，README 已注明 Python ≥ 3.9 与 `python` 在 PATH |
| `ui_params/` 参数/工况与校验 | 校验核心、CLI、本地 Web 表单、D3 集成接口（`--form-spec` 元数据、`--spec --out --report` 结构化校验导出、`--check --report`、`--case-map`）、`--spec` v1.0 冻结口径（解析/读取异常统一 `E_INVALID_JSON` 退出码 2）、D4 整改（PR #62：`fullmatch`、严格口径空白/null、`--report` 退出码 3、常量单源与 `STRICT_CHECK_DIFF.md`）、**D6 健壮性整改 BUG-024（PR #98，`c891b38`）**；`req_cli.py --spec` 供主窗口生成合法 `req.json`；接口说明见 `ui_params/D3_INTEGRATION.md` 与 `ui_params/FORM_ALIGNMENT.md`；**72 项测试**（D6 新增极端输入回归 6 项：极大整数/超长数字串/深层嵌套 → `[E_INVALID_VALUE]`/`[E_INVALID_JSON]` 退出码 2，全角/阿拉伯-印度数字拒绝） |
| `post_export/` 后处理与导出 | 结果读取校验、SVG 曲线与极值标注（D5 收尾 PR #91：V 极值按 `extrema` 位置字段标注，不再把 `V_min=0` 误标到采样点 `x=0.00 m`）、CSV 导出、6 类异常用例、**42 项测试**（D4 整改 PR #60：`ok` 布尔校验、`case_id` 契约校验与路径穿越防护、SVG `aria-label` 转义、`E_WRITE_FAILED` 保留；D5 PR #91 补 BUG-023 回归 4 项）；稳定调用约定与异常路径证据见 `post_export/README.md` §3.1 与 `post_export/evidence/d3_r002/`；`fastcae/` 为 `FITKPlotWindow` 对接源码（B2 已接入主窗口，见 `plugin_core/README.md` 第 8、9 节）；D6 交付核验 115/115 与 `docs/05` v0.6 已合入（PR #97 `30cea93`）；`docs/07` 视频素材保留（07 视频环节延后） |
| `tests/` 测试与度量 | **61 条自动化用例**（覆盖 analytic 与 `beam_fem`，D6 新增 TC-061）、独立 oracle、批量耗时统计、报告导出（环境行 tag、`--all-suites` 全量口径与子套件失败保留 `output_tail`/自动重试、通过率 `passed/total`、`args`/`label_source`）与交叉测试清单 v12 已合入（D4 整改 PR #59、#73）；D5 收尾基线 168/168 与最终基线 **175/175** 证据见 `tests/evidence/d5_*`；V2.0 报告已按 `--label V2.0 --repeat 3 --all-suites` 重生成（`tests/evidence/test_report.{md,json}`，`git v2.0 @ 8311882`，61/72/42=175；V1.0 报告另存 `v1.0_report.{md,json}`，PR #102） |
| `plugin_core/` FastCAE 骨架 | `AppBeamBridge` 33 工程 sln 已生成本机可编译 `FITKCore`/`FITKAppFramework`/`AppBeamBridge`；`-nogui` 端到端回归通过（fixtures 输出一致，忽略 `meta.elapsed_ms`）；D3 主窗口按路线 A 落地“参数/工况表单 → `req_cli.py --spec` 校验生成 `req.json` → `BeamRunController` 求解 → 极值表 + M/V/w/sigma SVG 曲线（`QSvgWidget`）+ 导出 CSV”两页闭环，`-uismoke` 自动化冒烟 4 用例（简支均布、悬臂端部集中力、后处理失败 `post_fail`、非法输入拒绝；`runs[].post_rc`、预设取自 `--form-spec` 并核对 `preset_match_spec`，PR #69 已合入 `cef310e`）；**D6/v2.0 改进项（Issue #93，PR #96，`4ae8333`）**：Python 解释器预检、校验/求解/后处理失败的契约错误码中文“处理建议”（`E_INVALID_JSON`/`E_MISSING_FIELD`/`E_INVALID_VALUE`/`E_INVALID_LOAD_X`/`E_UNSUPPORTED_TYPE`/`E_SOLVER_ERROR`/`E_WRITE_FAILED`）、输出目录提示；`-uismoke` 报告新增 `hint_shown` 断言（4/4 `ok=true`）；证据见 `plugin_core/evidence/d6/`；**B2 原生界面已取代路线 A（PR #121/#122 已合入，见上）** |
| 文档与评审 | `docs/01` 需求与设计说明书（**v0.10 定稿**：并入 D7 求解章节 v0.9 黄训涛、参数/工况章节 v0.10 马法镇核对）、`docs/质量计划.md`（v0.11：D7 收尾同步）、`docs/d3_interface_conventions.md`（三样接口约定 v1.2）已合入；`docs/02_软件评审报告.md` **v0.20 定稿**（PR #110 v0.19：D7 复核 R 33/33、BUG 24/24、175/175；PR #115 v0.20 补记 Issue #93 电子签名确认 5/5；PR #103 `8bfba8b` 电子签名录入）：设计评审①“有条件通过”，代码评审② R-006~R-033 共 28 条 **28/28 已复验关闭**，结论保持“有条件通过”不追溯改写，签字栏为各成员本人手写签名（电子签名，`docs/signatures/`，仅限本报告使用）；`docs/03` **v0.7 定稿**、`docs/04` **v0.7 定稿**（PR #113，杨喆：数字冻结 175/175、24/24、R 33/33、V1.0→V2.0 六项指标、批量 160.630/187.438 ms；最终证据归档 `tests/evidence/d7_final/` 含 SHA256SUMS）；`docs/05_操作说明.md` **v0.7 终稿**（PR #109 `cf1a245`：与 README 命令逐字一致、D7 终验 39/39、答辩截图 8 张、交付核验 115/115）；`docs/07_汇报视频素材.md` 素材保留、**07 视频环节本次延后**；`docs/06_答辩PPT/06_答辩PPT.pptx` 初版 16 页已入库（待试讲后定稿）；`docs/08_个人工作总结/` **收齐 5/5**（杨喆、马法镇、黄训涛、王嘉程、王鹏博）；D5 组织记录见 `docs/d5_test_record.md` v0.6 |
| 集成与流程 | D2 已完成（Issue #7~#11 全部关闭）；D3 集成（Issue #6）PR #24/#25/#29~#38 合入、`v1.0` tag 已打；D4 代码评审② R-006~R-033 共 28 条全部复验关闭；D5 集中测试已收尾（Issue #78 已关闭，`main @ de86116` 168/168，BUG-023 由 PR #90/#91 整改关闭）；**D6 改进发布**：BUG-024（#94，低，`ui_params` 极端输入健壮性）由马法镇按“先补红灯回归（`3796219`）再修复（`4fb141b`）”PR #98 整改、组长复验关闭（`c891b38`）；v2.0 改进项 PR #96、D6 初稿 PR #95（`73eacc0`）、02 v0.16 PR #99（`8311882`，PR #100 `5376f01` 升至 v0.17）均已合入；**`v2.0` annotated tag 已打并推送（@ `8311882`，2026-12-22）**，缺陷 **24/24 关闭**，全量 **175/175**，`verify_regression` 5/5、`verify_driver_call` 12/12、构建机 `-uismoke` 4/4 与 `-nogui` 一致；PR #102（03/04 v0.6 + V2.0 报告重生成 `328577d`）、PR #97（05 v0.6 + 交付核验 115/115 `30cea93`）、PR #103（02 v0.18 电子签名 `8bfba8b`）、PR #104（05/07 延后口径 + 批量统计归档 `710f6c1`）、PR #101（README/01/质量计划 同步最终基线 `e1ff8a4`）已合入；**D6 已退出（Issue #93 已关闭，2026-12-23；最终 `main @ e1ff8a4` 复核 175/175、`-nogui` 与 fixtures 一致）**；**D7 收尾（Issue #106）**：PR #107（求解打印口径与 03 对齐）、#108/#111（01 v0.9/v0.10）、#109（05 v0.7 终稿）、#110（02 v0.19 定稿）、#113（03/04 v0.7 定稿，数字冻结）、#114（08 马法镇 PDF）、#115（02 v0.20 电子签名 5/5 补记）已合入，PR #112（06 答辩 PPT 初版 16 页 / 01 v0.10 定稿 / 质量计划 v0.11 / README）在审；交付 zip 已按任务书结构打包并解压复跑 **175/175** + `-nogui` 一致（`out/d7/pack/`）；**07 汇报视频本次延后** |

已知限制：B2 已接入 FastCAE 原生 `GUIFrame::GUI::MainWindow`、`FITKPlotWindow`、`FITKAdaptor` 与 `FITKRenderWindowVTK`（PR #121/#122 已合入 `main`），主窗口与曲线不再走路线 A 的 Qt 原生控件 + `QSvgWidget` 降级方案（路线 A 仅作为 D3~D6 的历史记录保留在 `plugin_core/README.md` 第 6~7 节）；`continuous` 连续梁返回 `E_UNSUPPORTED_TYPE`（退出码 2，v1.1 预留）；D4 评审登记 R-006~R-033 共 28 条已全部复验关闭；D5 采用组内模拟外组测试（非真实第三方），`docs/03` 如实写明；`v2.0` 改进项范围限 `plugin_core/` 异常提示完善与错误处理小清理（未做无实测依据的性能重写，`tests/batch_runner.py` 实测数据供 03/04 对比）；主窗口目录选择对话框（`QFileDialog`）不在 `-uismoke` 自动化范围，导出动作由同一 `runPostExport` 路径覆盖；**07 汇报视频本次不交付（延后，`docs/07_汇报视频素材.md` 与 `post_export/evidence/d6_delivery/video/` 素材保留待后续可选拍摄）**。

**B2 原生界面与全链路原生补齐（已合入 `main`）**：PR #121（`14f26cc`）把主窗口迁移到 FastCAE 原生 `GUI::MainWindow` 工作台（Ribbon + 停靠面板 + 3D 视图 + 消息面板）；PR #122（`8ac6420`）补齐 `BeamData : FITKAbstractDataObject`（`GDTOther + 1`，`FITKDataFactory` 注册）、`BeamJsonIOAdaptor`（`FITKIOAdaptorFactory`）、`BeamViewAdaptor`（`FITKViewAdaptorFactory`，原生 3D 视图绘制梁体与挠曲线）、`OperBeamRun : FITKActionOperator`（`FITKOperatorRepo` 注册 4 个 `actionBeam*`，面板只做视图）、`BeamSolverDriver`（`FITKProgramDriverFactory` type 1001，经 `FITKProgramTaskManager::createProgram` 创建）、曲线经 `FITKPlotWindowsInterface::getWidget(0)` 创建；`-uismoke` 4/4、`-nogui` 与 fixtures 一致，详见 `plugin_core/README.md` 第 8、9 节与 `plugin_core/evidence/b2/`、`plugin_core/evidence/fullnative/`。

## 目录约定

| 目录 / 文件 | 负责人 | 作用 |
|---|---|---|
| `docs/data_contract.md` | 组长维护 | **接口契约 v1.0**：`req.json` / `res.json` 字段、单位、符号、错误码，所有模块的唯一依据 |
| `docs/d3_interface_conventions.md` | 组长维护 | **D3 三样接口约定 v1.0（冻结）**：表单字段/约束以 `ui_params/form_spec.py` 为准、`post_export` 输出文件名与 SVG/CSV 约定、`solve.py` 调用与 `-nogui`/`-uismoke` 约定；全员及 AI 助手以此为准 |
| `docs/01_需求与设计说明书.md`、`docs/质量计划.md` | 组长统稿 / 编制 | 需求与设计说明书（**v0.10 定稿**：`v2.0` 基线同步 + D7 求解/参数工况章节核对 + 定稿）、质量计划（v0.11：D7 收尾同步） |
| `docs/06_答辩PPT/06_答辩PPT.pptx` | 组长统稿 | 06 答辩 PPT（16 页：背景与目标、分工、架构与数据流、FastCAE 原生工作台与全链路原生、R-001 闭环、质量过程、V1.0→V2.0 对比、演示与复现、总结与遗留；2026-12-23 已更新为 B2 口径） |
| `docs/02_软件评审报告.md` | 马法镇主笔 | 02 软件评审报告：设计评审①与代码评审②记录及 R-xxx 台账（**v0.20 定稿**；R-001~R-033 **33/33 关闭**；BUG-023/BUG-024 关闭记录；第 4 节 4.1~4.3 已由主笔填写，签字栏为各成员本人手写签名电子签名 `docs/signatures/`，本人确认回帖见 Issue #93 5/5） |
| `docs/03_软件测试报告.md`、`docs/04_软件质量改进报告.md` | 杨喆主笔 | 03 测试报告 / 04 质量改进报告（**v0.7 定稿**：数字冻结 175/175、24/24、R 33/33、V1.0→V2.0 六项指标、批量 160.630/187.438 ms；`tests/evidence/test_report.{md,json}` 已重生成，V1.0 报告另存 `v1.0_report.*`；最终证据归档 `tests/evidence/d7_final/`，PR #113） |
| `docs/05_操作说明.md`、`docs/07_汇报视频素材.md` | 王嘉程 | 05 操作说明 **v0.7 终稿**（与 README 命令逐字一致、D7 终验 39/39、答辩截图 8 张、§9.3 交付核验 115/115、§10 已知限制与主窗口异常提示，PR #109）；07 汇报视频素材（`docs/07_汇报视频素材.md` 9 镜分镜/旁白/分镜帧）——**07 视频环节本次延后，不纳入交付** |
| `docs/d5_test_record.md` | 组长维护 | D5 集中测试工作记录（v0.6 定稿）：范围/基线、群消息发令稿、时间表与节点、模拟外组角色与 CT 编号段（CT-001~CT-020）、规则、组长回归证据（`plugin_core/evidence/d5_regression/`，含 `main @ 7f64cbb` 复核 `final_main/` 与最终 `main @ de86116` 复核 `final_d5/`）、组长模拟外组 `ui_params` CT-016~CT-020 记录、CT/BUG 汇总（P 17 / F 1 / 阻塞 2，新缺陷 BUG-023）、D5 缺陷分派表与发群稿、退出条件核对（6/6 满足）、D5 收尾整改闭环（PR #90/#91/#89，BUG-023 关闭、O 项闭环，D6 未启动） |
| `docs/d4_code_review_record.md` | 组长维护 | D4 代码评审②工作记录：评审范围/配对/期限、组长主审 16 个 PR + 配对交叉评审 5 条 Review + 整改复验 Approve 5 次链接、R-006~R-033 台账（28 条：中 6 低 22，27 条已关闭）、过程合规检查与过程质量指标取数（供 02 第 4 节与 04 报告） |
| `docs/d1_morning_checklist.md` | 组长维护 | D1 上午操作清单与并行开工验收标准 |
| `docs/env_setup.md` | 组长维护 | 本地环境准备：Qt 5.14.2、VS Build Tools、FastCAE 源码与子模块 |
| `docs/collaboration_guide.md` | 组长维护 | 小组协作流程指南（分工、协作流程、分支约定、测试要求；与 Word 版同步） |
| `fixtures/` | 只读，全员遵守 | 联调样例：`req_simple_uniform.json` / `res_simple_uniform.json`、`req_simple_midpoint.json` / `res_simple_midpoint.json` |
| `model_solver/` | 黄训涛 | 求解器与命令行入口 `solve.py`（解析解基线 + `beam_fem` 梁单元有限元内核）、`verify_convergence.py` 与验证报告 |
| `plugin_core/` | 王鹏博（组长） | FastCAE 应用 `AppBeamBridge` 骨架、主流程（读 `req.json` → 调 `solve.py` → 读 `res.json`）、`-nogui` 回归、部署/构建脚本与集成打包 |
| `ui_params/` | 马法镇 | 参数与工况表单/CLI、输入校验与 `req.json` 生成（72 项模块测试） |
| `post_export/` | 王嘉程 | 结果读取校验、SVG 曲线与极值标注、CSV 导出、运行期异常处理；`fastcae/` 为 `FITKPlotWindow` 对接源码（路线 B 后续可选，42 项模块测试） |
| `tests/` | 杨喆 | 61 条自动化用例、独立理论解 oracle、批量耗时统计、测试报告导出与交叉测试清单 v12 |

## 数据流（所有模块通过文件解耦，可并行开发）

```text
界面/参数(ui_params) --req.json--> 求解(model_solver/solve.py) --res.json--> 后处理(post_export)
                                     \--可选--> res.vtk
测试(tests) 读 req/res + 闭式理论解做独立校验
```

## 常用命令

```bat
:: 求解（缺省 analytic，与 fixtures 一致；传 solver.method=beam_fem 走有限元内核）
python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json
python model_solver/verify_convergence.py --out model_solver/verification_report.json

:: 参数/工况：命令行生成 req.json，或启动本地 Web 表单（仅监听 127.0.0.1）
python ui_params/req_cli.py --preset combo --out out/req.json
python ui_params/param_ui.py --port 8765

:: 后处理：读取 res.json 生成 SVG 曲线、摘要与 CSV
python post_export/post_export.py --res fixtures/res_simple_uniform.json --outdir out/post_export

:: FastCAE 无界面回归与界面自动化冒烟（需先按 plugin_core/README.md 完成构建）
D:\FastCAE\build_AppBeamBridge\output\bin\AppBeamBridge.exe -nogui -in fixtures/req_simple_uniform.json -out out/res.json
D:\FastCAE\build_AppBeamBridge\output\bin\AppBeamBridge.exe -uismoke out/ui_smoke

:: FastCAE 原生界面（B2）：带运行环境（PATH/PYTHONHOME）启动图形工作台，或直接双击
plugin_core\run_AppBeamBridge.bat

:: 测试、批量耗时与证据报告
python tests/batch_runner.py --repeat 3 --out out/batch_stats.json
python tests/report_export.py --label V2.0 --repeat 3 --all-suites
```

## 开发约定

- **不直接改 main**：每人开 `feat/<模块>`、`fix/<问题>`、`docs/<文档>` 或 `test/<模块>` 分支，小步提交、开 PR；PR 须至少 1 名非作者 Approve 后由非作者或组长合入（`protect-main` 规则集强制，含组长；推送新提交会清空旧 Approve，评审评论线程需 Resolve）。
- **不改契约**：字段/单位/符号变更必须由组长确认、走 PR 并在群里通知全员；`fixtures/` 只读。
- **只改自己目录**：`docs/`、`fixtures/`、根 `README.md`、`.gitignore`、主 `.pro` 等公共文件由组长维护，其他人修改前先与组长确认并走 PR。
- 提交信息：`feat(scope): ...`、`fix(scope): ...`、`docs(scope): ...`、`test(scope): ...`、`refactor(scope): ...`。
- 缺陷编号 `BUG-xxx`，评审意见 `R-xxx`，与 Issue 一一对应；PR 使用仓库模板并写 `Closes #<issue>`。
- 版本标签：D3 末打 `v1.0`（已打），D6 末打 `v2.0`（已打）。

## 理论验证基准（杨喆的 oracle）

| 编号 | 工况 | 闭式解 |
|---|---|---|
| V-001 | 简支梁全跨均布 `q` | `M_max = qL²/8`，`w_max = 5qL⁴/(384EI)`，`V = ±qL/2` |
| V-002 | 简支梁跨中集中力 `P` | `M_max = PL/4`，`w_max = PL³/(48EI)` |
| V-003 | 悬臂梁自由端集中力 `P` | `M_fixed = -PL`，`w_free = PL³/(3EI)` |

截面：`I = bh³/12`，`W = bh²/6`，`sigma = M/W`。样例梁 `L=20 m, b=0.3 m, h=0.8 m, E=30 GPa`。

## 环境

- Python 3.9+（标准库即可运行 `solve.py`、`ui_params`、`post_export`、`tests`；FastCAE 骨架通过外部进程调用 `python`，需保证 `python` 在 PATH 中）
- FastCAE 二次开发：`D:\FastCAE\FastCAECodeBase`，Qt 5.14.2 `msvc2017_64`（`C:\Qt\5.14.2\msvc2017_64`），VS2022 Build Tools（MSVC 14.44）+ Windows SDK 10.0.26100.0
- 参考应用：`FITK_Apps/APPRadioss`
