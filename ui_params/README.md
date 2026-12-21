# ui_params/ — 参数与工况界面（成员 2 负责）

在 FastCAE 的 `GUIDialog` / `FITKActionOperator` 里实现桥梁参数与工况表单，最终产出符合 `docs/data_contract.md` 的 `req.json`。

- 独立可跑通标准（不依赖求解器与主程序）：
  - 表单字段：`bridge.type`（简支/悬臂，连续梁置灰提示 v1.1）、`L`、`b`、`h`、`E`、`nu`；
  - 工况列表：增 / 删 / 选，`uniform` 填 `q`，`point` 填 `P` 与 `x`，每条有唯一 `id`；
  - 合法性校验：`L/b/h/E > 0`、`0 <= nu < 0.5`、集中力 `0 <= x <= L`、`q/P > 0`，错误以中文提示且不生成非法请求；
  - 导出按钮：写出 `req.json`（可先用独立 Python/命令行小工具先验证 JSON 结构与样例一致）。
- 占位显示：结果区未接通前读取 `fixtures/res_simple_uniform.json` 的极值做显示，不等成员 3。
- 对外输出只有 `req.json`；字段、单位、符号以 `docs/data_contract.md` 为唯一依据。
- 配对代码评审：与 `post_export/`（成员 4）互审。
