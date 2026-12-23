# D7 答辩截图（后处理 / 导出 / 异常提示）

1600×900 PNG（03 为 1600×900），由 `post_export/evidence/d7_final/render_defense.py` 基于 `main @ 7ef206b`（D7 交付基线）实跑产物与构建机 D6/v2.0 `-uismoke` 截图渲染，可直接放入 06 答辩 PPT 或展示。

| 文件 | 主题 | 素材来源 |
|---|---|---|
| `01_流程总览.png` | 后处理与导出链路：参数/工况 → req.json → solve → res.json → post_export → 6 文件/工况；主窗口结果区与异常提示；交付数据徽标 | 本机渲染（契约/实现/README） |
| `02_主窗口结果区.png` | 填参数 → 生成 req → 运行 → 极值表 11 行 + M/V/w/σ 曲线 + “导出当前工况 CSV…” | **构建机 D6/v2.0 `-uismoke` 截图** `plugin_core/evidence/d6/uismoke/gui_simply_uniform.png`（4/4，`hint_shown=true`） |
| `03_四曲线与极值.png` | LC1 的 M(x)/V(x)/w(x)/σ(x) 四图与极值标注（SVG 960×540） | 本机 `out/post_export/LC1_{M,V,w,sigma}.svg` 实跑渲染 |
| `04_CSV导出.png` | `post_export.py --case LC2` 输出、6 文件清单、LC2.csv 前 10 行（101 行数据） | 本机 `out/d7_final/chain/` 实跑 |
| `05_异常提示_命令行.png` | E-01/E-02/E-03a/E-03b/E-03c/E-04 中文提示与退出码 2 | 本机 `d7_final/transcripts/error_E-*.txt` 实跑 |
| `06_异常提示_主窗口.png` | 主窗口非法输入（`[E_INVALID_VALUE]` + 处理建议、不生成 req.json）与后处理目录不可写（退出码 3 + 处理建议） | **构建机 D6/v2.0 `-uismoke` 截图** `gui_invalid_input.png` / `gui_post_fail.png` |
| `07_BUG023修复对比.png` | 修复前 `V_min=0` 误标 `x=0.00 m` vs 修复后 `@ x=20.00 m（突变另一侧约定值，README DC-03）`，纵轴含 0 | `post_export/evidence/d6_bug023/before/V.png`、`after/V.png` |
| `08_交付与测试数据.png` | 42/42、175/175、115/115、44/44、24/24、6/6、9/9 与 D1→D7 个人时间线 | 本机渲染（实测数据） |

> 来源如实说明：`02` / `06` 为构建机（组长王鹏博环境，D6/v2.0）`-uismoke` 真实运行截图；其余基于本机 `main @ 7ef206b`（D7 交付基线）实跑输出渲染，未伪造界面。
