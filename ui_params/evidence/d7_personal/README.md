# D7 个人证据包（马法镇 / 202400202028）

本目录是 D7 收尾阶段本人（马法镇）的个人材料与可复跑证据，对应交付物 **08 个人工作总结** 与组内试讲 / 个人答辩片段。所有内容均可在仓库提交、Issue / PR 与本机实跑中核对；不包含夸大或替代他人完成的内容。

## 目录

| 文件 / 目录 | 说明 |
|---|---|
| `08_personal_summary.html` | 08 个人工作总结的排版源文件（A4 打印样式，中文微软雅黑）；成品 PDF 见 `docs/08_个人工作总结/202400202028_马法镇.pdf` |
| `答辩片段_马法镇.md` | 个人答辩片段：A 参数/工况与校验、B 02 评审组织、C 边界值测试与缺陷；含口播要点、现场命令、预设问答与时间分配 |
| `run_defense_checks.py` | 答辩核对脚本：在仓库根目录运行，实跑 `--preset / --report / --check / --case-map / --form-spec / --spec` 非法输入与三套单元测试，并把转录写到 `defense/verify_*.txt`（只额外写 `out/d7_personal/`，不入库） |
| `defense/verify_01`~`verify_07` `.txt` | 本机实跑转录（预设导出与报告、严格复核、显示名映射、12 项非法输入、表单元数据摘要、`ui_params` 72 项、全量 175/175） |
| `defense/01`~`04_*.png` | **构建机**（组长）`-uismoke` 主窗口截图，复制自 `plugin_core/evidence/d6/uismoke/`：简支均布结果页、非法输入提示、后处理失败提示、悬臂端部集中力。本机无 Qt 5.14.2 / MSVC，无法本地启动 `AppBeamBridge.exe` |
| `defense/05`~`06_*.png` | 本机 Web 表单截图，复制自 `ui_params/evidence/ui_default.png` / `ui_invalid.png` |
| `defense/07_同链路面板_异常输入.png` | 本机同链路实跑渲染面板（**非 GUI 截图**），复制自 `ui_params/evidence/d5_ct_mainwindow/panels/ct005_invalid_inputs.png` |

## 复跑方式（仓库根目录）

```bat
python ui_params/evidence/d7_personal/run_defense_checks.py
python -m unittest discover -s ui_params/tests
python -m unittest discover -s tests
python -m unittest discover -s post_export/tests -t .
```

预期：脚本输出 `OK` 并刷新 `defense/verify_*.txt`；三套测试分别为 72 / 61 / 42 项全部 OK（合计 175/175）。

## 重新生成 08 个人总结 PDF（Windows，需要本机 Edge）

```bat
"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --headless=new --disable-gpu ^
  --no-pdf-header-footer --print-to-pdf="docs\08_个人工作总结\202400202028_马法镇.pdf" ^
  "file:///C:/<仓库路径>/ui_params/evidence/d7_personal/08_personal_summary.html"
```

## 口径与边界说明

- **提交统计**：截至 `origin/main` @ `386e4bf`，本人非合并提交 31 个（27 个绑定邮箱 + 4 个 D1 历史邮箱提交；PR #4 与 PR #13 各含一组内容相同的 4 个 D1 提交，按不同内容折算 27 项）；以合并人身份合入 PR 21 个；发起 PR 20 个（已合入 19、关闭未合并 1、在审 1：PR #114）；对 24 个非本人 PR 提交 Review 25 次。核对方法：`git log origin/main --no-merges --format='%h|%an|%ae|%s'`、GitHub API `/pulls`、`/issues`、`/reviews`。
- **GUI 证据**：`defense/01`~`04` 为构建机产物，仅复制展示，未在本机生成；`defense/07` 为同链路渲染面板，不是 `AppBeamBridge.exe` 窗口截图。
- **在审事项**：PR #110（02 v0.19）已合入 `45875f8`；PR #111（01 v0.10 参数/工况章节核对，承接 #108 的 v0.9 求解章节核对）已合入 `386e4bf`；本证据包 PR #114 截至整理时为 open，待非作者 Approve 合入；Issue #93 电子签名本人确认已回帖（comment-7975331039），王鹏博、杨喆待本人回帖确认，主笔不代签、不代确认。
