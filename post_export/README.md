# post_export/ — 结果展示与导出（成员 4 负责）

读取 `res.json`（以及 `req.json` 做工况名/参数显示），完成图表、极值标注、CSV 导出与运行期异常提示。

- D1 下午即可开工：**只依赖 `fixtures/res_simple_uniform.json`**，不等待求解器真实现。
- FastCAE 内展示：用 `FITKPlotWindow`（`FITKXYPlotWindow` + `FITKXYCurveDrawManager`）画 `M(x)`、`V(x)`、`w(x)` 曲线并标 `extrema`；表格摘要显示 `M_max`、`M_min`、`w_max`、`sigma_max`。
- 独立可跑通标准：写一个只依赖标准库的导出/检查函数，能把 `res.json` 转成 CSV（列：`x,M,V,w,sigma`）并检查数组长度一致；FastCAE 侧再用同样字段对接。
- 异常处理（至少 3 个用例）：`res.json` 缺失、JSON 损坏、某工况 `ok=false` 或数组长度不一致 → 用中文提示写入控制台（`FITKMessage` / `FITKCompMessageWidget`），不得崩溃。
- 对外输入只有 `res.json`；字段与符号以 `docs/data_contract.md` 为准。
- 配对代码评审：与 `ui_params/`（成员 2）互审。
