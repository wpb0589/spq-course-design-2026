# SPQ 2026 课程设计 · 第 08 组 — 梁桥受力分析（AppBeamBridge）

> 基于 FastCAE 的简支/悬臂梁桥受力分析工具：填参数与荷载工况，一键求解弯矩、剪力、挠度与应力，查看曲线并导出 CSV。

![tests](https://img.shields.io/badge/tests-196%2F196%20passing-brightgreen)
![BUG](https://img.shields.io/badge/BUG-26%2F26%20closed-brightgreen)
![uismoke](https://img.shields.io/badge/uismoke-6%2F6%20passing-brightgreen)
![FastCAE](https://img.shields.io/badge/FastCAE-B2%20native-blue)
![Python](https://img.shields.io/badge/Python-3.9%2B%20%C2%B7%20stdlib-blue)

![多工况组合弯矩图、极值表与 3D 梁体](plugin_core/evidence/fullnative/gui_combination.png)

*FastCAE 原生工作台（B2）：多工况线性叠加 `COMB1 = LC1×1 + LC2×1` 的弯矩图、极值摘要表与 3D 梁体/挠曲线。*

## ✨ 功能特性

- **两种桥型、两类荷载** — 简支梁 `simply_supported` / 悬臂梁 `cantilever`；全跨均布 `q` 与任意位置集中力 `P`
- **两套求解器** — 闭式解析解 `analytic` 与 2 节点 Euler-Bernoulli 梁单元有限元 `beam_fem`；V-001~V-003 误差与收敛阶 p≈4.00 可复现
- **多工况线性叠加** — `combinations` 按 `Σ factor × 工况` 叠加（系数可为 0 或负值）；基工况失败时返回 `E_COMBINATION_BASE_FAILED`
- **完整后处理** — 每个工况输出 `M / V / w / sigma` 4 张 SVG 曲线、CSV 与摘要；极值标注落在真实极值点（含偏置集中力尖角）
- **FastCAE 原生界面** — SARibbon 工作台、原生 3D 梁体与挠曲线、`FITKPlotWindow` 曲线、全部工况极值表、错误码中文处理建议；`-uismoke` 自动冒烟 6/6
- **统一工程记数** — 界面、曲线刻度、极值表与后处理摘要统一显示 `500000`、`0.054253`、`1.5625E7`，不再出现 `e+05` / `e-09`
- **契约驱动、模块解耦** — 模块间只通过 `req.json` → `res.json` → CSV/SVG 文件契约通信，可独立运行、并行开发与独立验证
- **可复现的质量证据** — 196 条自动化用例（含独立理论 oracle）、批量耗时统计、测试报告导出；缺陷 27/27 关闭

## 📸 截图

| 应力曲线（工程记数刻度） | 全部工况极值表 |
|---|---|
| <img src="plugin_core/evidence/fullnative/gui_lc1_sigma.png" alt="应力曲线" width="480"> | <img src="plugin_core/evidence/fullnative/gui_extrema_table.png" alt="全部工况极值表" width="480"> |

更多界面截图（简支均布、悬臂端部集中力、多工况、非法输入、后处理失败）见 [`plugin_core/evidence/fullnative/`](plugin_core/evidence/fullnative/)。

## 🚀 快速开始

前置条件：**Python ≥ 3.9，仅标准库，无需 `pip install`**；`python` 在 PATH 中；在仓库根目录执行。全新克隆先建输出目录 `out/`（`solve.py` 不自动建目录）。

```bat
git clone https://github.com/wpb0589/spq-course-design-2026.git
cd spq-course-design-2026
mkdir out

:: ① 求解样例：读 fixtures/req_simple_uniform.json，写 out/res.json（成功时静默）
python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json

:: ② 后处理：生成 4 张 SVG 曲线 + CSV + 摘要
python post_export/post_export.py --res fixtures/res_simple_uniform.json --outdir out/post_export
```

第二条命令的输出：

```text
[完成] 工况 LC1：M_max=500000 N·m @ x=10.00 m；w_max=0.054253 m @ x=10.00 m；sigma_max=1.5625E7 Pa @ x=10.00 m
[输出] 工况 LC1：已生成 6 个文件 -> out\post_export
```

`out/post_export/` 下得到 `LC1.csv`、`LC1_M.svg`、`LC1_V.svg`、`LC1_w.svg`、`LC1_sigma.svg`、`LC1_summary.txt`。

跑一遍全部自动化测试（约 45 秒）：

```bat
python -m unittest discover -s tests                 :: Ran 69 tests ... OK
python -m unittest discover -s ui_params/tests        :: Ran 78 tests ... OK
python -m unittest discover -s post_export/tests -t . :: Ran 49 tests ... OK
```

## 📖 使用示例

### 1. 不写 JSON，直接用内置示例生成 `req.json`

```bat
python ui_params/req_cli.py --list-presets
python ui_params/req_cli.py --preset simple_uniform --out out/req.json
python model_solver/solve.py --in out/req.json --out out/res.json
```

内置示例：`simple_uniform`（V-001）、`simple_midpoint`（V-002）、`cantilever_tip`（V-003）、`cantilever_uniform`、`combo`（4 个工况）。

### 2. 多工况线性叠加（荷载组合）

把下面内容保存为 `out/req_combination.json`，在简支梁上叠加「全跨均布 `LC1`」与「跨中集中力 `LC2`」：

```json
{
  "schema_version": "1.0",
  "project": "SPQ-2026-G08 梁桥受力分析",
  "bridge": { "type": "simply_supported", "L": 20.0, "b": 0.3, "h": 0.8, "E": 30000000000.0, "nu": 0.2 },
  "cases": [
    { "id": "LC1", "name": "全跨均布", "kind": "uniform", "q": 10000.0 },
    { "id": "LC2", "name": "跨中集中力", "kind": "point", "P": 100000.0, "x": 10.0 }
  ],
  "solver": { "method": "analytic", "n_points": 11 },
  "combinations": [
    { "id": "COMB1", "name": "基本组合", "terms": [ { "case": "LC1", "factor": 1.0 }, { "case": "LC2", "factor": 1.0 } ] }
  ]
}
```

```bat
python model_solver/solve.py --in out/req_combination.json --out out/res_combination.json
python post_export/post_export.py --res out/res_combination.json --outdir out/post_export_combination
```

后处理输出（`COMB1` 为叠加结果，`meta.solver = "superposition-v1"`）：

```text
[完成] 工况 COMB1：M_max=1E6 N·m @ x=10.00 m；w_max=0.097656 m @ x=10.00 m；sigma_max=3.125E7 Pa @ x=10.00 m
[输出] 工况 COMB1：已生成 6 个文件 -> out\post_export_combination
```

### 3. 有限元求解（`beam_fem`）

把 `req.json` 中 `solver.method` 改为 `"beam_fem"` 即可切换到 2 节点 Euler-Bernoulli 梁单元内核（`res.json` 中 `meta.solver = "beam-fem-eb2-v1"`，并给出相对解析解的 `meta.error`）。默认 32 单元与理论解对比、单元加密收敛阶（p≈4.00）：

```bat
python model_solver/verify_convergence.py --out out/verification_report.json
```

### 4. 本地 Web 表单

```bat
python ui_params/param_ui.py --port 8765
```

仅监听 `127.0.0.1`，在浏览器中填参数/工况并导出 `req.json`。

### 5. FastCAE 原生界面（B2，需本机具备构建环境）

```bat
:: 1) 同步源码到 FastCAE 源码树，并应用框架补丁（首次或重装后执行一次）
plugin_core\deploy_to_fastcae.bat
plugin_core\fastcae_patch\apply_patch.bat

:: 2) 生成 sln/vcxproj，再按依赖顺序构建 40 个工程并部署 Qt / 第三方运行库
D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge\Create_BeamBridge_Sln.bat
plugin_core\build_AppBeamBridge_NativeUI.bat

:: 3) 启动图形工作台（自动配置 PATH / PYTHONHOME）
plugin_core\run_AppBeamBridge.bat
```

无界面回归与界面冒烟：

```bat
D:\FastCAE\build_AppBeamBridge\output\bin\AppBeamBridge.exe -nogui -in fixtures/req_simple_uniform.json -out out/res.json
D:\FastCAE\build_AppBeamBridge\output\bin\AppBeamBridge.exe -uismoke out/ui_smoke
```

构建步骤、框架补丁清单与证据见 [`plugin_core/README.md`](plugin_core/README.md) 与 [`docs/05_操作说明.md`](docs/05_操作说明.md)。

## ⚙️ 参数与配置

### 命令行参数

| 入口 | 参数 | 默认值 | 说明 |
|---|---|---|---|
| `model_solver/solve.py` | `--in` | 必填 | 输入 `req.json` |
| | `--out` | 必填 | 输出 `res.json` |
| | `--vtk` | — | 可选：输出极简 VTK 文件 |
| `ui_params/req_cli.py` | `--preset` | — | 使用内置示例工况（`simple_uniform` 等 5 个） |
| | `--spec` | — | 读取原始表单 JSON，校验后导出 `req.json` |
| | `--check` | — | 仅校验已有 `req.json`（严格口径，不写文件） |
| | `--out` | `out/req.json` | 输出路径 |
| | `--report` | — | 写出机器可读的校验/导出报告 |
| | `--form-spec` / `--case-map` / `--list-presets` | — | 表单元数据 / 工况名映射 / 列出内置示例 |
| `ui_params/param_ui.py` | `--host` / `--port` | `127.0.0.1` / `8765` | 本地 Web 表单监听地址与端口 |
| `post_export/post_export.py` | `--res` | 必填 | 输入 `res.json` |
| | `--outdir` | 必填 | 输出目录（CSV / SVG / 摘要） |
| | `--case` | 全部工况 | 只导出指定 `case_id` |
| | `--no-plot` / `--no-csv` | `false` | 跳过 SVG / 跳过 CSV |
| `model_solver/verify_convergence.py` | `--out` | — | 写出 V-001~V-003 验证与收敛报告 JSON |

### `req.json` 关键字段（契约 v1.0）

| 字段 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `schema_version` | string | 必填 | 固定 `"1.0"` |
| `bridge.type` | string | 必填 | `simply_supported` / `cantilever`（`continuous` 为 v1.1 预留） |
| `bridge.L` / `b` / `h` / `E` / `nu` | number | 必填（`nu` 可省） | m / m / m / Pa / `0 ≤ nu < 0.5` |
| `cases[].kind` | string | 必填 | `uniform`（`q`，N/m）或 `point`（`P`，N；`x`，m） |
| `solver.method` | string | `analytic` | `analytic` 或 `beam_fem` |
| `solver.n_points` | integer | `101` | `5 ≤ n_points ≤ 10001`，在 `[0, L]` 等距采样 |
| `combinations[]` | array | 无 | 可选荷载组合：`id` + `terms[{case, factor}]`，线性叠加 |

单位、符号、错误码与完整字段约束见 [`docs/data_contract.md`](docs/data_contract.md)（**接口契约 v1.0，只增不改**）。

## 📚 文档

| 文档 | 内容 |
|---|---|
| [01 需求与设计说明书](docs/01_需求与设计说明书.md) · [PDF](docs/01_软件需求与设计说明书.pdf) | 需求、架构、模块划分、接口约定与分工（v0.12） |
| [02 软件评审报告](docs/02_软件评审报告.md) · [PDF](docs/02_软件评审报告.pdf) | 设计评审①与代码评审②记录、R-001~R-033 台账（v0.21） |
| [03 软件测试报告](docs/03_软件测试报告.md) · [PDF](docs/03_软件测试报告.pdf) | 测试方案、用例明细、V1.0→V2.0 对比与证据（v0.11） |
| [04 软件质量改进报告](docs/04_软件质量改进报告.md) · [PDF](docs/04_软件质量改进报告.pdf) | 缺陷台账、过程质量指标与改进闭环（v0.10） |
| [05 操作说明](docs/05_操作说明.md) | 安装、三种使用方式、主窗口操作与已知限制（v0.11） |
| [06 答辩 PPT](docs/06_答辩PPT/06_答辩PPT.pptx) | 答辩演示（初版 16 页） |
| [08 个人工作总结](docs/08_个人工作总结/) | 组内 5 人个人总结（5/5） |
| [数据契约](docs/data_contract.md) · [协作指南](docs/collaboration_guide.md) · [环境准备](docs/env_setup.md) | 模块间接口、协作流程、FastCAE 环境搭建 |
| 模块说明 | [`model_solver/README.md`](model_solver/README.md) · [`ui_params/README.md`](ui_params/README.md) · [`post_export/README.md`](post_export/README.md) · [`tests/README.md`](tests/README.md) · [`plugin_core/README.md`](plugin_core/README.md) |

## 🗂️ 项目结构

```text
ui_params ──req.json──▶ model_solver/solve.py ──res.json──▶ post_export ──▶ CSV / SVG / 摘要
                              │
tests 读 req/res + 闭式理论解做独立校验
```

| 目录 / 文件 | 负责人 | 作用 |
|---|---|---|
| `model_solver/` | 黄训涛 | 求解器与命令行入口 `solve.py`（解析解 + `beam_fem` 有限元）、`verify_convergence.py` |
| `ui_params/` | 马法镇 | 参数与工况校验、CLI、本地 Web 表单、`req.json` 生成（78 项测试） |
| `post_export/` | 王嘉程 | 结果校验、SVG 曲线与极值标注、CSV 导出、运行期异常处理（49 项测试） |
| `tests/` | 杨喆 | 69 条自动化用例、独立理论 oracle、批量耗时、测试报告导出 |
| `plugin_core/` | 王鹏博（组长） | FastCAE 应用 `AppBeamBridge` 源码、主流程、框架补丁、构建/启动脚本与 `-nogui` / `-uismoke` |
| `fixtures/` | 只读，全员遵守 | 联调样例 `req_simple_uniform.json` / `res_simple_uniform.json` 等 |
| `docs/` | 组长统稿 / 各主笔 | 01~08 课程设计文档、数据契约、协作与环境说明 |

## 🧮 理论验证基准

| 编号 | 工况 | 闭式解 |
|---|---|---|
| V-001 | 简支梁全跨均布 `q` | `M_max = qL²/8`，`w_max = 5qL⁴/(384EI)`，`V = ±qL/2` |
| V-002 | 简支梁跨中集中力 `P` | `M_max = PL/4`，`w_max = PL³/(48EI)` |
| V-003 | 悬臂梁自由端集中力 `P` | `M_fixed = -PL`，`w_free = PL³/(3EI)` |

截面：`I = bh³/12`，`W = bh²/6`，`sigma = M/W`。样例梁 `L=20 m, b=0.3 m, h=0.8 m, E=30 GPa`。

## 🖥️ 环境

- **命令行与后处理**：Python ≥ 3.9，仅标准库；Windows 10/11（Linux / macOS 将 `python` 换成 `python3` 即可）
- **FastCAE 原生界面（B2）**：FastCAE 源码 `D:\FastCAE\FastCAECodeBase`、Qt 5.14.2 `msvc2017_64`（`C:\Qt\5.14.2\msvc2017_64`）、VS2022 Build Tools（MSVC 14.44）、Windows SDK 10.0.26100.0；参考应用 `FITK_Apps/APPRadioss`；步骤见 [`docs/env_setup.md`](docs/env_setup.md)
- **中文乱码时**：命令前加 `-X utf8`（如 `python -X utf8 model_solver/solve.py ...`）或先执行 `chcp 65001`

## 🤝 贡献指南

本项目为课程设计，协作遵循 [`docs/collaboration_guide.md`](docs/collaboration_guide.md)：

- **不直接改 `main`**：每人开 `feat/<模块>`、`fix/<问题>`、`docs/<文档>` 或 `test/<模块>` 分支，小步提交、开 PR；`protect-main` 规则集要求至少 1 名**非作者** Approve 后才能合入（含组长），推送新提交会清空旧 Approve
- **不改契约**：字段、单位、符号变更须由组长确认、走 PR 并通知全员；`fixtures/` 只读
- **只改自己目录**：`docs/`、`fixtures/`、根 `README.md`、`.gitignore` 等公共文件由组长维护
- **提交信息**：`feat(scope): ...`、`fix(scope): ...`、`docs(scope): ...`、`test(scope): ...`、`refactor(scope): ...`；PR 写 `Closes #<issue>`
- **缺陷与评审编号**：缺陷 `BUG-xxx`、评审意见 `R-xxx`，与 Issue 一一对应
- **改动先补回归**：修复缺陷前先补能复现的红灯用例，再提交修复

## 📌 项目状态

| 项 | 现状 |
|---|---|
| 当前基线 | `main @ 2ab409f`（2026-12-25，PR #137 部分失败后处理修复；03/04 报告补记 v0.12/v0.11）；`v2.0` tag @ `8311882`（D6 改进发布版），`v1.0` tag @ `3eaffff`（D3 外组交叉测试版） |
| 自动化测试 | **196/196**（`tests` 69 / `ui_params` 78 / `post_export` 49）；03/04 报告 v0.12/v0.11 已同步（冻结 175/175 与维护期 196/196；PR #135 工程记数 +1、RV04 部分失败回归 +4） |
| 缺陷与评审 | BUG-001~027 **27/27 关闭**（高 0 / 中 7 / 低 20；含第 4 组真实外组交叉测试 RV04 反馈 BUG-027）；R-001~R-033 **33/33 关闭** |
| 界面冒烟 | `-uismoke` **6/6**、`-modelsmoke` 3/3、`-nogui` 与 fixtures 逐字段一致（构建机实测，证据 [`plugin_core/evidence/fullnative/`](plugin_core/evidence/fullnative/)） |
| 交付文档 | 01 v0.12、02 v0.21、03 v0.12、04 v0.11、05 v0.12、06 答辩 PPT（初版 16 页）、08 个人总结 5/5；**07 汇报视频延后、不纳入交付**（素材保留） |
| 交付包 | `第08组_梁桥受力分析软件开发与质量保障.zip`（按 `main @ 2ab409f` 打包，含 03 v0.12 / 04 v0.11 补记，1452 个文件，解压后复验全部通过） |

## 已知限制

- 连续梁 `continuous` 为 v1.1 预留，当前返回 `E_UNSUPPORTED_TYPE`（退出码 2）
- FastCAE 原生界面需要本机具备 Qt 5.14.2 + VS2022 Build Tools + FastCAE 源码树；纯 Python 命令行与后处理不受影响
- 主窗口的目录选择对话框（`QFileDialog`）不在 `-uismoke` 自动化范围，导出动作由同一 `runPostExport` 路径覆盖
- `solve.py` 不会自动创建输出目录，请先 `mkdir out`（或自行指定已存在的目录）
- 07 汇报视频本次不交付（素材见 [`docs/07_汇报视频素材.md`](docs/07_汇报视频素材.md)）

## 📄 许可证

本仓库为课程设计作品，**未附开源许可证（LICENSE 文件）**。版权归第 08 组全体成员所有，仅用于课程学习、评审与复现；如需复用代码，请先联系组长。`docs/signatures/` 中的电子签名仅限本课程设计报告使用。

## 📖 接下来

- 想跑更多算例：[`fixtures/`](fixtures/) 联调样例、`ui_params/req_cli.py --list-presets` 内置示例
- 想了解界面与构建：[`plugin_core/README.md`](plugin_core/README.md)、[`docs/05_操作说明.md`](docs/05_操作说明.md)
- 想看测试与质量证据：[`tests/README.md`](tests/README.md)、[`tests/evidence/`](tests/evidence/)、[`plugin_core/evidence/fullnative/`](plugin_core/evidence/fullnative/)
- 想参与协作：[`docs/collaboration_guide.md`](docs/collaboration_guide.md)、[`docs/data_contract.md`](docs/data_contract.md)
- 发现问题：在 [Issues](https://github.com/wpb0589/spq-course-design-2026/issues) 提交，注明 `BUG-xxx` 或需求说明
