# D1 上午操作清单：并行协作前提与开工（2026-12-22 上午，全员 4 小时）

目标：上午结束时，五条线都能**不等别人**开始干活；下午起各写各的分支，只在群里同步接口变更。

## 0. 已完成（本次已由组长侧备好，直接验收即可）

| 事项 | 状态 | 位置 / 验证 |
|---|---|---|
| 数据契约冻结 | ✅ 已写 | `docs/data_contract.md`（`req.json` / `res.json` 字段、单位 N·m·Pa、符号约定、错误码、退出码） |
| 样例文件 | ✅ 已生成 | `fixtures/req_simple_uniform.json` / `res_simple_uniform.json`、`fixtures/req_simple_midpoint.json` / `res_simple_midpoint.json` |
| 求解器独立入口（桩） | ✅ 已能跑 | `python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json`，支持简支/悬臂的均布与集中力解析解，含可选 `--vtk` |
| 契约与理论基准测试 | ✅ 11 个用例全过 | `python -m unittest discover -s tests`；含 V-001 / V-002 / V-003、越界、连续梁未支持等 |
| 各模块边界说明 | ✅ 已建 | `plugin_core/README.md`（成员 1）、`ui_params/README.md`（成员 2）、`post_export/README.md`（成员 4）、`tests/`（成员 5）、`model_solver/`（成员 3） |
| Qt 5.14.2 | ✅ 已装 | `C:\Qt\5.14.2\msvc2017_64`，`qmake -v` 输出 Qt 5.14.2；smoke 工程与 `FITKCore.dll` 已编译验证 |
| FastCAE 源码子模块 | ✅ 已拉 | `D:\FastCAE\FastCAECodeBase` 一级 50/50，`APPRadioss` 嵌套 34/34 |
| 示例解决方案 | ✅ 已生成 | `output/APPRadioss_sln/APPRadioss.sln`（42 个工程），用作建 `AppBeamBridge` 的参照 |

## 1. 全员各自完成（每人 ≤30 分钟）

1. **接受仓库邀请**：登录 GitHub → 通知或邮箱点 Accept invitation；确认能看到 `https://github.com/wpb0589/spq-course-design-2026`。
2. **配置本机身份**（用自己的姓名与已验证邮箱 / noreply 邮箱，不要共用账号）：
   ```bat
   git config --global user.name "你的名字"
   git config --global user.email "你的已验证邮箱或GitHub noreply邮箱"
   git config --global core.autocrlf true
   git config --global core.longpaths true
   ```
3. **克隆并使用小写地址**（旧的 `WPB0589` 大写地址已重定向，统一按下述地址）：
   ```bat
   git clone https://github.com/wpb0589/spq-course-design-2026.git
   cd spq-course-design-2026
   git checkout -b feat/<你的模块>
   ```
4. **跑通自检**：
   ```bat
   python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json
   python -m unittest discover -s tests
   ```
   前者退出码 0、生成 `out/res.json`；后者显示 `OK`（11 个用例）。
5. **确认 `main` 已保护**：仓库首页 `main` 旁应有 `Protected` 标记；没有则组长去 Settings → Rules 检查 `protect-main` 为 `Active`。
6. **GitHub 建 Issues 拆任务**：按五条线各开一个 Issue 并指派给自己，Labels 至少建 `类型:功能/缺陷/文档`、`严重程度:高/中/低`、`阶段:D1~D7`。

## 2. 上午 1~2 小时：组长主持的三件“冻结”事（其余人旁听、当场确认）

1. **逐字段过一遍 `docs/data_contract.md`**：确认 `req.json` / `res.json` 字段、单位、正负号（`w` 向下为正、`M` 下缘受拉为正、`V=dM/dx`、`sigma=M/W`）。有异议当场改，**改完再散会**；散会后改动只能走 PR + 群通知。
2. **认领样例与桩**：全员确认以 `fixtures/` 四个文件为唯一联调数据；成员 3 确认 `model_solver/solve.py` 的 CLI 签名 `--in/--out/--vtk` 与退出码 `0/2/3` 不变；成员 1 确认调用方式为外部进程驱动。
3. **确认各线独立可跑**：成员 2 能仅凭契约写出 `req.json`；成员 4 能仅凭 `res_simple_uniform.json` 画图/导出；成员 5 能仅凭公式写 oracle；三条线都**不需要等**成员 1/3 的代码。

## 3. 上午收尾：各线“开工就绪”验收标准（下午起并行）

| 成员 | 上午产出的验收物 | 下午第一条分支（建议名） |
|---|---|---|
| 1 组长 | 复制 `APPRadioss` 结构建 `FITK_Apps\AppBeamBridge`（去 Radioss 子工程）、改名 `Create_BeamBridge_Sln.bat`、生成 sln；`plugin_core` 骨架可启动空主窗口 | `feat/app-skeleton` |
| 2 界面/工况 | 按 `ui_params/README.md` 列好表单字段与校验规则清单；先用独立脚本/最小界面产出合法 `req.json` | `feat/param-ui` |
| 3 求解/驱动 | 确认 `solve.py` 桩输出与 `fixtures/res_*.json` 一致；列好 FEM 内核替换计划（单元刚度、组装、回代） | `feat/beam-solver` |
| 4 后处理 | 用 `res_simple_uniform.json` 读出曲线数据并画出/导出 CSV 原型（可先用独立脚本验证） | `feat/post-plot` |
| 5 测试/质量 | 把 `tests/test_contract.py` 扩成 ≥15 用例清单（边界值、异常、并发/耗时）；准备组间交叉测试对接人 | `test/test-cases` |

## 4. 会议与提交纪律（上午宣布、全程执行）

- 提交规范：`feat(scope): ...` / `fix(scope): ...` / `docs(scope): ...` / `test(scope): ...`。
- 每人只改自己目录；公共文件（`docs/`、`fixtures/`、根 `README.md`、`.gitignore`、主 `.pro`）只能通过 PR 修改，合并需另一人 Approve。
- 代码评审结对：成员 2 ↔ 成员 4，成员 3 ↔ 成员 5，组长主审架构与集成日。
- 每日下班前（建议 21:30）群里同步三条：今天做了什么、明天做什么、被什么卡住（@ 对应人）。
- 缺陷编号 `BUG-xxx` / 评审项 `R-xxx` 填进 Issue 与对应报告，一物一号。
