# plugin_core/ — 主程序骨架（成员 1 负责）

对应 FastCAE 应用 `AppBeamBridge` 的外壳与集成部分，D1 下午起独立推进，不等待界面与求解器。

- 当前状态：D1 上午仅冻结接口，源码在 `D:\FastCAE\FastCAECodeBase\FITK_Apps\AppBeamBridge` 下搭建（参照 `APPRadioss` 结构，去掉 Radioss 相关子工程）；定稿后把可入库部分同步到本目录。
- 独立可跑通标准：不接界面、不接真实求解器，用桩模块（样例 `req.json` / `res.json`）启动空主窗口并走通“读请求 → 调外部进程 → 读结果”主流程。
- 对外约定：
  - 只认 `fixtures/req_simple_uniform.json`、`fixtures/res_simple_uniform.json` 与 `docs/data_contract.md`；
  - 调用求解器的命令固定为 `python model_solver/solve.py --in <req.json> --out <res.json>`（实现上通过 `FITKExecProgramDriver` / `FITKProgramInputInfo`）；
  - 主流程入口支持命令行 `-nogui`，供成员 5 做端到端回归。
- 公共文件（主 `.pro`、主流程、`.gitignore`、`docs/`、`fixtures/`）只有成员 1 可改，其他人通过 PR 提建议。
