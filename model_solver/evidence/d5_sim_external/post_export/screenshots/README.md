# 截图说明（D5 模拟外组测试：黄训涛 → post_export）

性质：组内模拟外组测试（非真实第三方）。

| 文件 | 内容 | 来源 |
|---|---|---|
| `CT-011_015_summary.png` | CT-011~CT-015 的命令、退出码、stdout/stderr、输出文件与判定汇总（5/5 P） | 由 `../transcripts/CT-011.txt`~`CT-015.txt` 与 `../ct_results.json` 渲染的 HTML 经 Edge 无头模式截图（`out/d5_sim_external/shots/summary.html`，未入库） |
| `LC1_M.png` / `LC1_V.png` / `LC1_w.png` / `LC1_sigma.png` | 正常导出 4 张 SVG 的实际渲染效果（960×540，含极值标注与底部关键极值） | 打开 `../outputs/CT-011/LC1_{M,V,w,sigma}.svg` 经 Edge 无头模式截图 |

说明：截图仅作为可读性证据，原始命令输出与文件校验以 `../transcripts/*.txt`、`../outputs/` 与 `../ct_results.json` 为准；`run_ct.py` 可重跑复现 CT 与文本证据（截图需用浏览器/Edge 重新渲染）。
