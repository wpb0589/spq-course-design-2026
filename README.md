# SPQ 2026 课程设计 — 第 08 组 · 梁桥受力分析

工程软件过程质量 2026 课程设计。基于 FastCAE 开源版（OpenFascae 生态版，FITK 架构）二次开发，完成简支/悬臂/连续梁桥的参数化建模、荷载工况、求解计算、结果后处理与数据导出。

- 课程要求：见《工程软件过程与质量课程设计要求.pdf》（群文件）
- 仓库：<https://github.com/wpb0589/spq-course-design-2026>（私有，main 受保护）

## 快速开始（任何成员克隆后先跑这两条）

```bat
python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json
python -m unittest discover -s tests
```

第一条按 `docs/data_contract.md` 读请求、写结果（退出码 0 为成功）；第二条应显示 `OK`（11 个用例）。

## 目录约定

| 目录 / 文件 | 负责人 | 作用 |
|---|---|---|
| `docs/data_contract.md` | 组长维护 | **接口契约 v1.0**：`req.json` / `res.json` 字段、单位、符号、错误码，所有模块的唯一依据 |
| `docs/d1_morning_checklist.md` | 组长维护 | D1 上午操作清单与并行开工验收标准 |
| `docs/env_setup.md` | 组长维护 | 本地环境准备：Qt 5.14.2、VS Build Tools、FastCAE 源码与子模块 |
| `docs/collaboration_guide.md` | 组长维护 | 小组协作流程指南（分工、协作流程、分支约定、测试要求；与 Word 版同步） |
| `fixtures/` | 只读，全员遵守 | 联调样例：`req_simple_uniform.json` / `res_simple_uniform.json`、`req_simple_midpoint.json` / `res_simple_midpoint.json` |
| `model_solver/` | 黄训涛 | 求解器与命令行入口 `solve.py`（当前为解析解桩实现，D2 替换为梁单元有限元内核） |
| `plugin_core/` | 王鹏博（组长） | FastCAE 应用 `AppBeamBridge` 骨架、主流程、集成打包 |
| `ui_params/` | 马法镇 | 参数与工况界面、输入校验，输出 `req.json` |
| `post_export/` | 王嘉程 | 曲线/云图、极值标注、CSV 导出、运行期异常处理 |
| `tests/` | 杨喆 | 契约测试、理论解 oracle、回归与耗时统计 |

## 数据流（所有模块通过文件解耦，可并行开发）

```text
界面/参数(ui_params) --req.json--> 求解(model_solver/solve.py) --res.json--> 后处理(post_export)
                                     \--可选--> res.vtk
测试(tests) 读 req/res + 闭式理论解做独立校验
```

## 开发约定

- **不直接改 main**：每人 `feat/<模块>` 分支，小步提交、开 PR、另一人 Review 后合并。
- **不改契约**：字段/单位/符号变更必须走 PR 并在群里通知全员；`fixtures/` 只读。
- 提交信息：`feat(scope): ...`、`fix(scope): ...`、`docs(scope): ...`、`test(scope): ...`。
- 缺陷编号 `BUG-xxx`，评审意见 `R-xxx`，与 Issue 一一对应。
- 版本标签：D3 末打 `v1.0`，D6 末打 `v2.0`。

## 理论验证基准（杨喆的 oracle）

| 编号 | 工况 | 闭式解 |
|---|---|---|
| V-001 | 简支梁全跨均布 `q` | `M_max = qL²/8`，`w_max = 5qL⁴/(384EI)`，`V = ±qL/2` |
| V-002 | 简支梁跨中集中力 `P` | `M_max = PL/4`，`w_max = PL³/(48EI)` |
| V-003 | 悬臂梁自由端集中力 `P` | `M_fixed = -PL`，`w_free = PL³/(3EI)` |

截面：`I = bh³/12`，`W = bh²/6`，`sigma = M/W`。样例梁 `L=20 m, b=0.3 m, h=0.8 m, E=30 GPa`。

## 环境

- Python 3.9+（标准库即可运行 `solve.py` 与测试）
- FastCAE 二次开发：`D:\FastCAE\FastCAECodeBase`，Qt 5.14.2 `msvc2017_64`（`C:\Qt\5.14.2\msvc2017_64`），VS2022 Build Tools（MSVC 14.44）+ Windows SDK 10.0.26100.0
- 参考应用：`FITK_Apps/APPRadioss`
