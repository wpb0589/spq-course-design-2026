# D7 最终证据归档（v0.7 定稿，2026-12-23）

> 用途：`docs/03_软件测试报告.md`（v0.7 定稿）与 `docs/04_软件质量改进报告.md`（v0.7 定稿）所引用关键证据的集中归档，供交付检查与答辩复核。
> 定稿基线：`v2.0` annotated tag @ `8311882`；D7 定稿 `main` @ `386e4bf`（PR #100~#111 仅文档/说明与验证脚本打印口径同步，求解与测试代码及 `verification_report.json` 与 `v2.0` 相同）。
> 原则：所有数值只来自脚本实际运行输出，不手工填写；本目录文件为对应原始证据的**只读副本**（原件路径见下表），`SHA256SUMS.txt` 用于核对一致性。

## 1. 归档文件清单

| 文件 | 内容 | 原件路径 |
|---|---|---|
| `v2.0_test_report.md` / `.json` | V2.0 测试报告（标签 `V2.0`、环境行 `git v2.0 @ 8311882`、`dirty=false`、`args=["--label","V2.0","--repeat","3","--all-suites"]`；`tests` 61/61、`ui_params` 72/72、`post_export` 42/42 = **175/175（100.0%）**；V-001~V-003 误差、收敛阶 p=4.00、批量耗时） | `tests/evidence/test_report.{md,json}` |
| `v1.0_report.json` | V1.0 测试报告（`v1.0 @ 3eaffff`，53/60/31 = 144/144；`batch.summary.avg_ms=124.492`） | `tests/evidence/v1.0_report.json`（`.md` 同名另存） |
| `v2.0_batch_stats.json` | V2.0 批量统计归档（`generated_at` 2026-12-23 00:04:02，`args` `repeat=3, out=out/batch_stats.json`，4/4 通过、14 工况，`avg_ms=187.438`、`min_ms=182.038`、`max_ms=197.170`） | `tests/evidence/d6_v2_batch_stats.json` |
| `defect_ledger.md` | 缺陷清单 BUG-001~BUG-024（24 条，高 0/中 6/低 18，24/24 关闭；按阶段、模块、根因、观察项） | `tests/README.md` §5、`tests/cross_test_checklist.md` §6、GitHub Issues |
| `ct_summary.md` | 交叉测试汇总（组内模拟外组、非真实第三方）：主口径 CT-001~CT-020（P 17/F 1/阻塞 2，BUG-023）、补充表 v8-CT-001~CT-027（27/27 P）、抽查 4/4、证据与截图路径 | `docs/03` §5、各角色 `CT_REPORT.md`、`tests/evidence/cross_test_2026-12-22_sim/` |
| `ENV.txt` | 环境与版本快照（OS/Python/CPU/git 提交/tag/文件哈希） | 本目录生成 |
| `SHA256SUMS.txt` | 本目录归档文件 SHA256 校验和 | 本目录生成 |
| `defense_notes.md` | 答辩片段（测试设计、指标对比、缺陷根因分析）与可能提问要点 | 本目录编写 |
| `verification_final_note.md` | 黄训涛《03 报告「工程计算正确性验证」最终稿》交付说明原件（2026-12-23，D7）：最终稿文件清单、表数据逐位一致结论、基线 `main @ 86f557a` 复核（`verification_report.json` 16919 B、sha256 `2a74acf5…`、`verify_d5_numeric.py` 116/116、`verify_regression.py` 5/5、`verify_driver_call.py` 12/12）、PR #107 打印口径与表 3 表头更正；对应 03 §4.2 D7 定稿附注与图 1/图 2（`model_solver/evidence/d5_numeric/figures/`） | 交付说明原件（黄训涛→杨喆，2026-12-23） |

## 2. 可复现命令（仓库根目录，Windows + Python 3.13.14，仅标准库）

```bat
:: 0) 取到 v2.0 代码基线（或直接使用 D7 定稿 main，代码相同）
git fetch origin --tags
git worktree add --detach ..\v2_worktree v2.0
cd ..\v2_worktree
mkdir out

:: 1) 三套件自动化测试（预期 tests 61 / ui_params 72 / post_export 42，均 OK）
python -m unittest discover -s tests
python -m unittest discover -s ui_params/tests
python -m unittest discover -s post_export/tests -t .

:: 2) V2.0 测试报告（覆盖生成 tests/evidence/test_report.{md,json}；如需保留 V1.0 先另存）
python tests/report_export.py --label V2.0 --repeat 3 --all-suites
::    或另存到指定文件：加 --out tests/evidence/v2.0_report.json --md tests/evidence/v2.0_report.md

:: 3) 批量耗时统计（4 批次 / 14 工况 / repeat=3；未传 --out 时默认落盘 out/batch_stats.json）
python tests/batch_runner.py --repeat 3 --out out/batch_stats.json

:: 4) 理论算例与收敛性
python model_solver/verify_convergence.py
python model_solver/verify_driver_call.py
python tests/oracle.py

:: 5) 复验缺陷与观察项场景（BUG-003/004、BUG-023、BUG-024、O-01）
::    原始输出见 tests/evidence/d6_v2_verify.txt（D6 在 v2.0 干净 worktree 实跑）
```

- 校验要点：报告首部标签 `V2.0`（`label_source=manual`）、环境行 `git v2.0 @ 8311882`、`dirty=false`；第 1 节全量回归 `tests 61/61`、`ui_params 72/72`、`post_export 42/42`；`retried=false`；`out/batch_stats.json` 的 `summary.pass_rate=1.0`、`total_batches=4`、`total_cases=14`。
- 耗时说明：批量耗时随同机负载波动（V1.0 124.492 ms；D5 145.013~160.748 ms；V2.0 160.630 ms / 报告另次 157.993 ms / 归档复跑 187.438 ms），各次均 4/4 通过，只作同机趋势对比。

## 3. 关键数字冻结清单（与 `docs/03` v0.7、`docs/04` v0.7 一致）

| 项目 | 数值 |
|---|---|
| 自动化用例（V2.0） | `tests` 61/61、`ui_params` 72/72、`post_export` 42/42 = **175/175（100.0%）** |
| 自动化用例（V1.0） | `tests` 53/53、`ui_params` 60/60、`post_export` 31/31 = **144/144（100.0%）** |
| 缺陷 / 修复率 | BUG-001~024 共 24 条（高 0 / 中 6 / 低 18），**24/24 关闭（100.0%）**，高/中 6/6 |
| 理论误差 | analytic ≤6.40e-13；beam_fem ≤2.95e-11（`V_max` 4.55e-11）；解析/FEM 数组 1.90e-07；收敛阶 p=4.00 |
| 批量耗时 | V1.0 124.492 ms；V2.0 160.630 ms（154.932~162.736 ms）/ 归档复跑 187.438 ms（182.038~197.170 ms）；均 4/4 通过 |
| 交叉测试（组内模拟外组，非真实第三方） | 主口径 CT-001~020：P 17 / F 1（BUG-023，已关闭）/ 阻塞 2（构建机复核闭环）；补充表 v8-CT-001~027：27/27 P；抽查 4/4 |
| 评审问题 | R-001~R-033 共 33 条，33/33 关闭 |
| 复现性 | `v2.0` 干净 worktree `dirty=false`；`verify_convergence.py` 与 `verification_report.json` 逐字段一致；`verify_driver_call.py` 12/12 PASS |
