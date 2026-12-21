# SPQ 课程设计小组协作流程指南

工程软件过程质量 2026 课程设计 · 第 08 组 · 梁桥受力分析软件开发与质量保障

| 课程名称 | 工程软件过程质量（2026） | 小组编号 | 第 08 组（5 人） |
|---|---|---|---|
| 课程设计题目 | 梁桥受力分析软件开发与质量保障 | 开发平台 | FastCAE 二次开发（7 天） |
| 代码仓库 | `https://github.com/wpb0589/spq-course-design-2026`（统一使用此小写地址；旧的大写地址已自动重定向） |  |  |
| 文档用途 | 新成员接入环境、日常协作流程与必查规则；组内人人按此执行，避免互相覆盖和提交身份错乱。 |  |  |

> 三条底线（先记住）
> 1. main 分支受保护：任何人不得直接 push，一律“开分支 → 提 PR → 他人 Approve → 合并”。
> 2. 每人用自己的 GitHub 账号提交：不共用账号、不拷别人的 .git 文件夹，保证贡献记录真实可查。
> 3. 小步提交、先拉后推：不提交构建产物和大文件；开工前先同步主干，减少冲突。

## 一、人员分工（并行版：每人一条独立交付线）

按“独立可交付模块 + 质量职责”划分：每个模块都有独立入口和输出文件，不依赖别人的代码就能跑通。D1 上午全员先冻结数据契约（见第二章），D1 下午起五条线同时开发；每人只改自己的目录，接口、主流程与 fixtures 只由组长维护。

| 成员 | 独立交付（可单独跑通） | 质量职责 | 主笔文档 / 个人汇报 |
|---|---|---|---|
| 王鹏博（组长） | 插件骨架、主流程串联、模块装配、集成打包发布；维护数据契约与 fixtures。先用桩模块串通骨架，D3 换成真实模块。 | 质量计划、配置管理（分支保护、打 tag）、主持设计评审与代码评审、进度跟踪。 | 01 需求与设计说明书统稿、06 PPT 统稿；汇报背景、架构、分工与质保总结。 |
| 马法镇 | 参数设置与工况设置界面、输入合法性校验，输出 req.json；界面先用样例 res.json 占位显示，不等求解。 | 设计评审记录；边界值测试（L/b/h≤0、q=0、P 超限等）。 | 02 软件评审报告主笔；汇报参数与工况模块。 |
| 黄训涛 | 梁桥参数化模型与网格；求解封装（CLI + 插件），读取 req.json 输出 res.json，不开界面即可独立计算。 | 数值正确性验证：3 个理论解算例、误差与收敛统计。 | 03 测试报告“工程计算正确性验证”章节；汇报建模与求解器集成。 |
| 王嘉程 | 模型导入与显示；后处理（M/V/挠度/应力图、极值）、CSV 导出、运行期异常处理；用样例 res.json 即可先开工。 | 结果展示与导出功能测试、异常测试 3 个、修复后的回归执行。 | 05 操作说明 README、07 汇报视频剪辑；汇报后处理、数据管理与异常处理。 |
| 杨喆 | 独立理论解 oracle 脚本、自动化测试与回归脚本、批量工况耗时统计、报告导出脚本。 | 测试方案与 ≥15 个用例设计、执行汇总、组织组间交叉测试、缺陷管理与原因分析、V1.0→V2.0 指标对比。 | 03 软件测试报告、04 软件质量改进报告主笔；汇报测试、缺陷分析与改进效果。 |

目录与边界：plugin_core/（王鹏博）、ui_params/（马法镇）、model_solver/（黄训涛）、post_export/（王嘉程）、tests/（杨喆）；公共文件只有组长可改，其他改动走 PR。代码评审结对：马法镇 ↔ 王嘉程、黄训涛 ↔ 杨喆，组长主审架构与集成。每人另交一份 08 个人工作总结（学号_姓名.pdf），写清本人代码提交、评审与测试参与记录。

## 二、并行协作的前提：数据契约与样例

“界面→建模→求解→后处理”本质上有先后依赖。要让五个人从 D1 下午同时开工，就把“人等人”改成“人对着同一份契约写代码”：D1 上午全员用 1～2 小时完成下面三件事，之后各模块互不等待。

1. 冻结数据契约：建立 docs/data_contract.md，写死 req.json 与 res.json 的字段、单位（统一用 N、m、Pa）、符号约定和坐标原点；任何修改必须走 PR 并在群里通知全员。

2. 建目录与桩入口：每个模块都提供可独立运行的入口，例如求解模块支持 solve.py --in req.json --out res.json，不启动界面也能计算；组长先用桩模块把主流程串通。

3. 提交只读样例：把 fixtures/req_simple_uniform.json 与 fixtures/res_simple_uniform.json 入库；输入、后处理与测试分别用这两个文件开发和校验，不必等别人的代码。

契约示例（具体字段以 docs/data_contract.md 为准）：

```
// req.json
{
  "bridge": { "type": "simply_supported", "L": 20.0, "b": 0.3,
              "h": 0.8, "E": 3.0e10, "nu": 0.2 },
  "cases": [
    { "id": "LC1", "kind": "uniform", "q": 10.0 },
    { "id": "LC2", "kind": "mid_point", "P": 100.0, "x": 10.0 }
  ]
}
// res.json
{
  "case_id": "LC1", "x": [...], "M": [...], "V": [...], "w": [...],
  "sigma_max": 0.0,
  "extrema": { "M_max": 0.0, "w_max": 0.0, "x_wmax": 10.0 },
  "meta": { "solver": "beam-analytic", "elapsed_ms": 12 }
}
```

提醒：接口一旦冻结就尽量不再改名或改单位，否则马法镇、王嘉程、杨喆的代码与用例都要跟着返工；确需变更时由组长在群里通知，并在半天内集中更新。

## 三、并行时间线（D1 下午～D7）

五条线并行推进；只有定契约、评审、集成、交叉测试和集中修复需要全员同时在场，其余时间各自按自己的分支干活。

| 时段 | 并行推进内容与里程碑 |
|---|---|
| D1 上午 | 【全员串行】冻结数据契约、建目录与桩入口、提交 fixtures 样例（第二章 3 件事，1～2 小时）。 |
| D1 下午～D2 | 五条线同时开工：王鹏博用桩模块串通骨架；马法镇做参数/工况表单与校验并输出 req.json；黄训涛求解 CLI 先跑通简支梁解析算例，再接连续梁/求解器；王嘉程读样例 res.json 做图表与导出；杨喆写理论解 oracle 与 JSON 格式校验用例。D2 晚设计评审（正式评审 ①）。 |
| D3 | 集成联调：用接口测试确认各模块输出一致、替换桩数据，完成首个完整算例，打 tag v1.0（软件初始版 V1.0）。 |
| D4 | 代码评审（正式评审 ②）：交叉对审，问题登记 R-xxx 并分配整改人与期限。 |
| D5 | 集中测试：执行 ≥15 个用例与 3 个理论算例，开展组间交叉测试，输出测试报告与缺陷清单。 |
| D6 | 缺陷修复、回归测试、统计 V1.0→V2.0 指标对比，打 tag v2.0（最终改进版）。 |
| D7 | 打包 zip、录屏与个人汇报、答辩 PPT，提交全部交付物。 |

无法并行、必须全员在线的只有：D1 上午定契约、D2 晚设计评审、D3 集成联调、D5 交叉测试和 D6 集中修复；其余时段各条线按自己的分支推进，每日下班前在群里同步一次进度与阻塞。

## 四、D1 上午操作清单（并行开工 · 全员 4 小时）

目标：上午结束时，五条线都能不等别人开始干活；下午起各写各的分支，只在群里同步接口变更。以下内容与仓库 docs/d1_morning_checklist.md 同步，第 5 节是上午宣布、全程执行的纪律。

### 1. 已由组长侧备好（直接验收）

| 事项 | 状态 | 位置 / 验证 |
|---|---|---|
| 数据契约冻结 | 已写好 | docs/data_contract.md（req.json / res.json 字段、单位 N·m·Pa、符号约定、错误码、退出码） |
| 样例文件 | 已生成 | fixtures/req_simple_uniform.json、res_simple_uniform.json、req_simple_midpoint.json、res_simple_midpoint.json |
| 求解器独立入口（桩） | 已能跑 | python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json；支持简支/悬臂的均布与集中力解析解，可选 --vtk |
| 契约与理论基准测试 | 11 个用例全过 | python -m unittest discover -s tests；含 V-001 / V-002 / V-003、越界、连续梁未支持等 |
| 各模块边界说明 | 已建 | plugin_core/README.md（王鹏博）、ui_params/README.md（马法镇）、post_export/README.md（王嘉程）、tests/（杨喆）、`model_solver/`（黄训涛） |
| Qt 5.14.2 | 已安装 | `C:\Qt\5.14.2\msvc2017_64`；qmake -v 输出 Qt 5.14.2，冒烟工程与 FITKCore.dll 已编译验证 |
| FastCAE 源码子模块 | 已拉取 | `D:\FastCAE\FastCAECodeBase` 一级 50/50，APPRadioss 嵌套 34/34 |
| 示例解决方案 | 已生成 | 组长本机 output/APPRadioss_sln/APPRadioss.sln（42 个工程），用作建 AppBeamBridge 的参照 |

### 2. 全员各自完成（每人 ≤30 分钟）

1. 接受仓库邀请：登录 GitHub → 通知或邮箱点 Accept invitation；能看到 https://github.com/wpb0589/spq-course-design-2026 即可。

2. 配置本机身份：使用本人姓名与已验证邮箱（或 GitHub noreply 邮箱），不要共用账号；三条配置命令及注意事项见第五章第 2 节。

3. 用小写地址克隆并建分支：git clone https://github.com/wpb0589/spq-course-design-2026.git → cd spq-course-design-2026 → git checkout -b feat/<你的模块>。

4. 跑通自检：python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res.json（退出码 0、生成 out/res.json）；python -m unittest discover -s tests（显示 OK，11 个用例）。

5. 确认 main 已保护：仓库首页 main 旁应有 Protected 标记；没有则组长去 Settings → Rules 检查 protect-main 为 Active。

6. 在 GitHub 建 Issues 拆任务：按五条线各开一个 Issue 并指派给自己；Labels 至少建 类型:功能/缺陷/文档、严重程度:高/中/低、阶段:D1~D7。

### 3. 上午 1～2 小时：组长主持的三件“冻结”事（其余人旁听、当场确认）

1. 逐字段过一遍 docs/data_contract.md：确认 req.json / res.json 字段、单位、正负号（w 向下为正、M 下缘受拉为正、V=dM/dx、sigma=M/W）。有异议当场改，改完再散会；散会后改动只能走 PR + 群通知。

2. 认领样例与桩：全员确认以 fixtures/ 四个文件为唯一联调数据；黄训涛确认 model_solver/solve.py 的 CLI 签名 --in/--out/--vtk 与退出码 0/2/3 不变；王鹏博确认调用方式为外部进程驱动。

3. 确认各线独立可跑：马法镇能仅凭契约写出 req.json；王嘉程能仅凭 res_simple_uniform.json 画图/导出；杨喆能仅凭公式写 oracle；三条线都不需要等王鹏博/黄训涛的代码。

### 4. 上午收尾：各线开工就绪验收标准（下午起并行）

| 成员 | 上午产出的验收物 | 下午第一条分支（建议名） |
|---|---|---|
| 王鹏博（组长） | 复制 APPRadioss 结构建 FITK_Apps\AppBeamBridge（去 Radioss 子工程）、改名 Create_BeamBridge_Sln.bat、生成 sln；plugin_core 骨架可启动空主窗口 | feat/app-skeleton |
| 马法镇（界面/工况） | 按 ui_params/README.md 列好表单字段与校验规则清单；先用独立脚本/最小界面产出合法 req.json | feat/param-ui |
| 黄训涛（求解/驱动） | 确认 solve.py 桩输出与 fixtures/res_*.json 一致；列好 FEM 内核替换计划（单元刚度、组装、回代） | feat/beam-solver |
| 王嘉程（后处理） | 用 res_simple_uniform.json 读出曲线数据并画出/导出 CSV 原型（可先用独立脚本验证） | feat/post-plot |
| 杨喆（测试/质量） | 把 tests/test_contract.py 扩成 ≥15 用例清单（边界值、异常、并发/耗时）；准备组间交叉测试对接人 | test/test-cases |

### 5. 会议与提交纪律（上午宣布、全程执行）

• 提交规范：feat(scope): … / fix(scope): … / docs(scope): … / test(scope): …。

• 每人只改自己目录；公共文件（docs/、fixtures/、根 README.md、.gitignore、主 .pro）只能通过 PR 修改，合并需另一人 Approve。

• 代码评审结对：马法镇 ↔ 王嘉程，黄训涛 ↔ 杨喆，组长主审架构与集成。

• 每日下班前（建议 21:30）群里同步三条：今天做了什么、明天做什么、被什么卡住（@ 对应人）。

• 缺陷编号 BUG-xxx / 评审项 R-xxx 填进 Issue 与对应报告，一物一号。

## 五、每人一次性准备（只在第一次做）

### 1. 加入仓库

把自己的 GitHub 用户名发给组长 → 组长在 Settings → Collaborators 里添加（权限选 Write）→ 你在 GitHub 通知或邀请链接里点 `Accept invitation`。接受后就能看到仓库并推送分支。

### 2. 安装 Git 并配置提交身份

安装 Git for Windows 后，打开 Git Bash 执行（把姓名、邮箱换成自己的）：

```
git config --global user.name "你的名字"
git config --global user.email "你的 GitHub 已验证邮箱"
git config --global core.autocrlf true
git config --global --list
```

关键：`user.email` 必须是已在 GitHub 账号 Settings → Emails 中验证过的邮箱，否则提交记录不会关联到你的头像和账号，影响贡献认定。建议勾选 `Keep my email addresses private`，改用 GitHub 给出的 noreply 邮箱（形如 数字ID+用户名@users.noreply.github.com），避免真实邮箱公开。若用学校机房等共用电脑，克隆进项目目录后再用 `git config --local` 单独设置。

### 3. 推送认证（通常无需手动配置）

用 HTTPS 地址克隆后，第一次 push 时 Windows 的 Git 凭据管理器通常会弹出 GitHub 浏览器登录窗口，登录授权即可，凭据会被记住。若终端反而提示 `Username` / `Password`，密码填**个人访问令牌 PAT**，不是账号密码：GitHub 头像 → Settings → Developer settings → Personal access tokens → Fine-grained tokens，仅授权本仓库，`Contents` 与 `Pull requests` 设为 Read and write，生成后立即复制保存（只显示一次）。也可以改用 SSH 密钥（Settings → SSH and GPG keys 添加公钥），两种方式选一种即可，不必都配。

### 4. 克隆仓库并自检

```
git clone https://github.com/wpb0589/spq-course-design-2026.git
cd spq-course-design-2026
git config user.name
git config user.email
```

最后两条命令应输出你自己的姓名和邮箱。看到 `LF will be replaced by CRLF` 属正常提示，无需处理。

## 六、日常开发流程（每天照做）

| 步骤 | 做什么 | 命令 / 说明 |
|---|---|---|
| 1 | 同步主干 | `git checkout main` 然后 `git pull` |
| 2 | 开自己的分支 | 新任务：`git checkout -b feat/param-ui`；继续已有分支：`git checkout feat/param-ui` 后 `git pull --rebase origin main` |
| 3 | 改代码、小步提交 | `git add .` → `git commit -m "feat(ui): 新增参数输入校验"`（一次只做一件事，说明写清楚） |
| 4 | 推送到远端 | 首次：`git push -u origin feat/param-ui`；之后直接 `git push` |
| 5 | 网页上开 PR | 点终端返回的链接，或点 `Compare & pull request`；标题写清改动，描述写“改了什么、怎么验证”，并指定评审人。 |
| 6 | 评审与合入 | 至少 1 名组员 Review 并 Approve，评审意见处理完 → 点 `Squash and merge` → 删除远端分支。 |
| 7 | 进入下一件事 | 回到步骤 1，重新从最新 main 切新分支。 |

## 七、分支、提交与版本约定

| 项目 | 约定 |
|---|---|
| 分支命名 | `main`（受保护，仅经 PR 合入）；`feat/<模块>` 新功能；`fix/<问题>` 缺陷修复；`docs/<文档>` 文档。禁止 force push main。 |
| 提交信息 | 类型（范围）：说明。常用类型：`feat` 新功能、`fix` 修复、`docs` 文档、`test` 测试、`refactor` 重构。例：`fix(solver): 修正连续梁支座反力符号`。 |
| Issue 编号 | `R-xxx` 评审问题，`BUG-xxx` 测试缺陷，与各报告表格编号保持一致；建议标签设为“类型 / 严重程度 / 阶段 D1~D7”，指派责任人，关闭前附修复提交或截图。 |
| 版本标签 | D3 结束时在 main 上打 tag `v1.0`（软件初始版）；D6 结束时打 tag `v2.0`（质量改进版）。任务书要求能明确区分两个版本。 |
| 不要提交 | `build/`、CMake 中间文件、`*.obj` / `*.exe`、IDE 配置、数据集等大文件、任何 token / 密码。`.gitignore` 已含 C++ / CMake 规则；如需补 Python 与 IDE 规则（`__pycache__/`、`.venv/`、`.idea/`、`.vs/`、`.vscode/`），先改 `.gitignore` 再提交。 |
| 仓库目录 | 建议：`docs/`（说明书、评审/测试/改进记录）、`src/`（插件源码）、`models/`（梁桥模型与网格）、`testcases/`（测试用例与理论解脚本）、`evidence/`（运行截图、测试记录）。 |

## 八、七天节奏与里程碑

| 时间 | 主要工作 | 阶段成果 | 牵头 |
|---|---|---|---|
| 第 1 天 | 按第四章 D1 清单执行：冻结数据契约与 fixtures 样例、全员认领开工验收物，组长建 AppBeamBridge 应用骨架；需求分析、分工与质量计划同步完成；全员跑通 FastCAE 与 Git 环境。 | 01 需求与设计说明书初稿、质量计划；仓库规范建立。 | 全员（1 统筹） |
| 第 2 天 | 按数据契约并行开发：工程骨架、参数/工况界面、参数化模型、求解封装、后处理框架、测试脚本框架；晚间**设计评审（正式评审 ①）**。 | 可运行的基础功能版本；R-xxx 评审记录。 | 全员（1 主持） |
| 第 3 天 | 求解器集成、工况→求解→后处理联调，跑通首个算例并发布初始版。 | 软件初始版本 V1.0（tag v1.0）。 | 3 主导，2/4 联调 |
| 第 4 天 | **代码评审（正式评审 ②）**：交叉对审并登记问题，当天定整改人与期限。 | 02 软件评审报告、问题整改清单。 | 1 主持，全员参与 |
| 第 5 天 | 执行 15+ 测试用例并截图留证；3 个理论算例正确性验证；与其他小组开展组间交叉测试。 | 03 软件测试报告、缺陷清单。 | 5 统筹，2/3/4 执行 |
| 第 6 天 | 缺陷修复、代码优化与过程改进；全部回归测试；统计 V1.0 与 V2.0 质量指标并对比。 | 最终版本 V2.0（tag v2.0）、04 软件质量改进报告。 | 全员修复，5 统计 |
| 第 7 天 | 按任务书目录结构打包 zip；录制功能演示与每人个人汇报；制作答辩 PPT 并提交。 | 全部交付物（01~08）、汇报视频、PPT。 | 1 汇总，4 剪辑 |

## 九、任务书硬指标速查（提交前逐项核对）

| 指标 | 要求 |
|---|---|
| 核心功能 | 至少 5 项：模型管理、参数与工况设置、求解计算、结果展示为必备；再加数据管理、异常处理、输入检查，本组目标共 7 项。必须是实际的 FastCAE 功能定制、代码开发或求解器集成，不能只跑一次现成仿真。 |
| 技术评审 | 至少 2 次正式评审（设计评审、代码评审），形成评审报告，问题记录含编号、对象、描述、严重程度、改进建议、责任人、整改状态（R-001 起）。 |
| 测试用例 | 不少于 15 个：功能测试 5、接口与集成测试 2、边界值测试 2、异常测试 3、数值正确性测试 3，另加缺陷修复后的回归测试；至少 1 个理论解或可信参考算例；至少参与 1 次组间交叉测试。 |
| 质量改进 | 保留 V1.0 与 V2.0 两个版本；建立缺陷清单并做原因分析、措施、回归；对比测试通过率、缺陷数量、修复率、数值计算误差、运行效率、可维护性六项指标。所有数据须来自实际工作，不得编造。 |
| 理论验证算例 | V-001 简支梁全跨均布 q：跨中挠度 5qL⁴/(384EI)，跨中弯矩 qL²/8；V-002 简支梁跨中集中力 P：挠度 PL³/(48EI)，弯矩 PL/4；V-003 悬臂梁自由端集中力 P：挠度 PL³/(3EI)，固端弯矩 PL。应力 σmax = M/W，矩形截面 I = bh³/12、W = bh²/6。 |
| 提交物清单 | 01 需求与设计说明书、02 软件评审报告、03 软件测试报告、04 软件质量改进报告、05 软件开发成果（SourceCode、Models、TestCases、Version_V1.0、Version_V2.0、DevelopmentRecord、README）、06 答辩 PPT、07 汇报视频、08 个人工作总结（每人“学号_姓名.pdf”）。各报告注明课程、题目、组号、姓名、学号与分工。 |

## 十、常见问题处理

| 现象 | 处理办法 |
|---|---|
| 克隆或推送时弹登录窗口 / 要求输密码 | 弹浏览器就直接登录授权；若终端问密码，填 PAT（个人访问令牌），不能填 GitHub 账号密码。 |
| push 被拒，提示 protected branch | main 已开启分支保护，先把提交推到自己分支，再开 PR 走评审合入。 |
| GitHub 上提交作者没有头像、不是自己 | 本地 user.email 未在 GitHub 验证或写错；修正配置（必要时用仓库内 local 配置）后重新提交。 |
| 出现 LF will be replaced by CRLF 警告 | Windows 换行符转换提示，属正常现象，无需处理。 |
| 提示 repository moved，要求使用新地址 | 仓库地址曾重命名，执行 `git remote set-url origin https://github.com/wpb0589/spq-course-design-2026.git` 更新即可。 |
| 改错了想“回退历史” | 不要 force push main；用新提交修正或 revert，保留完整开发与改进记录（也是任务书评分依据）。 |

> 拿不准就问：分支怎么切、冲突怎么解、该不该提交某个文件，先在群里说一声，不要直接往 main 推，也不要私自改写别人已经推送的历史。

依据：《工程软件过程与质量》课程设计要求（7 天，FastCAE 二次开发，团队 5～7 人）；仓库实际配置以 GitHub 当前状态为准。
