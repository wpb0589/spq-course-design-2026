# D6 / V2.0 可复现命令清单（杨喆，测试与质量度量）

> 用途：D6 测试报告与质量改进报告（`docs/03`、`docs/04`）的取数与复验命令，按顺序在仓库根目录（Windows，`python` 在 PATH）执行；所有数据只来自实际运行输出，不手工填写。**执行状态：已于 2026-12-22 17:44~17:46 在 `v2.0` annotated tag @ `8311882` 的干净 worktree 执行完毕，结果回填 `docs/03` v0.6 §10、`docs/04` v0.6 §8，原始输出 `tests/evidence/d6_v2_verify.txt`；`docs/03` v0.5、`docs/04` v0.5 为骨架阶段历史版本。**

## 0 环境与同步

```bat
python --version
git --version
git checkout main
git pull --ff-only origin main
git rev-parse --short HEAD
git fetch --tags
git tag --list
mkdir out
```

- 预期：Python ≥ 3.9（本机 3.13.14），仅标准库；`v1.0` tag 指向 `3eaffff`；`v2.0` tag 在组长打出后可见，且 `git describe --tags --exact-match` 返回 `v2.0`。
- 注意：`out/` 被 `.gitignore` 忽略，全新克隆需先 `mkdir out`（`solve.py` 不自动建目录）。

## 1 全量自动化测试（三套件）

```bat
python -m unittest discover -s tests
python -m unittest discover -s ui_params/tests
python -m unittest discover -s post_export/tests -t .
```

- 预期（D6 初稿，`main @ d754b63` + TC-061 后）：`tests` **61/61**、`ui_params` **66/66**、`post_export` **42/42** = **169/169**，均 `OK`。
- **V2.0 实测（`v2.0` @ `8311882`，2026-12-22 17:44~17:46）**：`tests` **61/61**、`ui_params` **72/72**、`post_export` **42/42** = **175/175**，均 `OK`（`ui_params` 66→72 为 BUG-024 极端输入回归）。
- 对照：V1.0 为 `53/60/31 = 144`；D5 收尾为 `60/66/42 = 168`；V2.0 为 `61/72/42 = 175`（新增 TC-061 为 BUG-023 回归用例、`ui_params` +6 为 BUG-024 回归用例）。

## 2 一键测试报告（V2.0）

```bat
:: 等 v2.0 tag 打出、且工作区干净（git status 无已跟踪文件改动）后执行
python tests/report_export.py --label V2.0 --repeat 3 --all-suites
```

- 输出：覆盖写 `tests/evidence/test_report.json` 与 `tests/evidence/test_report.md`。**D6 已执行**：V1.0 报告先原样另存为 `tests/evidence/v1.0_report.{md,json}`，随后 `test_report.{md,json}` 覆盖为 V2.0 报告（生成时间 2026-12-22 17:45:32，标签 `V2.0`、环境行 `git v2.0 @ 8311882`、`dirty=false`、`args=["--label","V2.0","--repeat","3","--all-suites"]`）。
- 校验报告首部：版本标签 `V2.0`（`label_source=manual`）、环境行 `git v2.0 @ 8311882`、`dirty=false`；第 1 节全量回归表 `tests` 61 / `ui_params` 72 / `post_export` 42，合计 175。
- 报告含：V-001~V-003 误差表（analytic + `beam_fem` 对 `tests/oracle.py`）、FEM 收敛阶、批量耗时（第 5 节：单批平均 157.993 ms，152.982~160.088 ms）。
- 如需另存其他版本报告，可用 `--out/--md` 指定路径，例如：
  ```bat
  python tests/report_export.py --label V2.0 --repeat 3 --all-suites --out tests/evidence/v2.0_report.json --md tests/evidence/v2.0_report.md
  ```
  本次实际采用覆盖 `test_report.*` + V1.0 另存 `v1.0_report.*` 的方式，`docs/03` §9 证据索引已写明。

## 3 批量统计（O-02 整改后口径）

```bat
python tests/batch_runner.py --repeat 3 --out out/batch_stats.json
```

- 预期：退出码 0，4/4 批次通过（14 工况），`out/batch_stats.json` 含 `generated_at`/`args`/`summary`/`details`；记录 `summary` 中单批平均/最小/最大毫秒。
- **V2.0 实测（2026-12-22 17:45:37）**：4/4 通过，`summary` 单批平均 **160.630 ms**、最小 154.932 ms、最大 162.736 ms；各批次 162.463 / 154.932 / 162.388 / 162.736 ms。
- 对照：V1.0 `test_report.json` 单批平均 124.492 ms；D5 收尾各次 145.013 / 160.748 / 156.08 ms；V2.0 另一次（报告第 5 节）157.993 ms（随负载波动）。

## 4 理论算例与收敛性

```bat
python model_solver/verify_convergence.py
python model_solver/verify_driver_call.py
python tests/oracle.py
```

- 预期：`verify_convergence.py` 与 `model_solver/verification_report.json` 逐字段一致；`verify_driver_call.py` 12/12 PASS；`tests/oracle.py` 为独立 oracle 库（无 CLI 输出，由 `report_export.py` 调用计算闭式解期望）。
- **V2.0 实测**：`verify_convergence.py` 一致；driver **12/12 PASS**；analytic 极值最大 6.40e-13；beam_fem 极值最大 2.95e-11（`V_max` 4.55e-11）；解析/FEM 数组最大 1.90e-07；收敛阶 `p=4.00`（与 V1.0/D5 逐字段一致）。

## 5 缺陷与观察项复验

```bat
:: BUG-023（#86）：悬臂自由端集中力 V 极值与位置标注一致
python ui_params/req_cli.py --preset cantilever_tip --out out/req_ct.json
python model_solver/solve.py --in out/req_ct.json --out out/res_ct.json
python post_export/post_export.py --res out/res_ct.json --outdir out/post_ct
python -c "import json;e=json.load(open('out/res_ct.json',encoding='utf-8'))['results'][0]['extrema'];print({k:e.get(k) for k in ('V_max','V_max_x','V_min','V_min_x')})"
findstr /C:"V_min" out\post_ct\LC3_summary.txt
:: 回归用例（tests TC-061）
python -m unittest tests.test_contract.TestTheory.test_v003_v_extrema_position_consistent -v

:: O-01：输出目录不存在时中文提示 + errno + 退出码 3
python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/no_such_dir/res.json

:: O-MS-02 / O-MS-03：契约与 README 措辞/上界
findstr /N "顶层非对象" docs\data_contract.md
findstr /N "DC-06" model_solver\README.md
```

- 预期：`extrema` 含 `V_max=50000.0, V_max_x=0.0, V_min=0.0, V_min_x=20.0`；摘要/SVG 标 `V_min = 0 N @ x = 20.00 m（突变另一侧约定值，README DC-03）`；`LC3.csv` sha256 `741337b969937b3bab4f8b6ffd9a2c8b9da1445accdd7d5f5326719931eb38d9`；O-01 stderr 中文且 `errno=2`、rc=3。
- D6 首日复验留痕：`tests/evidence/d6_bug023_verify.txt`（`main @ d754b63`，2026-12-22 17:11）。
- **V2.0 复验留痕：`tests/evidence/d6_v2_verify.txt`（`v2.0 @ 8311882`，2026-12-22 17:46）**——BUG-003（非 ASCII id）rc=2 工况级 `E_INVALID_VALUE`、BUG-004（`meta=[1,2]`）rc=2 顶层 `E_INVALID_VALUE`（不复现）；BUG-023 位置字段与摘要/SVG 一致、`LC3.csv` sha256 `741337b9…` 不变；BUG-024 五类极端输入（`L=10**400`、`n_points` 5000 位数字串、5000 位整数字面量、10000 层嵌套、全角数字 `"２０"`）均 rc=2、无 Traceback、不写 `req.json`；O-01 rc=3 中文 + `errno=2`；O-MS-02/O-MS-03 文档句对齐。

## 6 端到端与构建机回归（引用既有证据，必要时组长复跑）

```bat
:: 无界面端到端（本机）
python model_solver/solve.py --in fixtures/req_simple_uniform.json --out out/res_simple_uniform.json
python post_export/post_export.py --res out/res_simple_uniform.json --outdir out/post_e2e
python post_export/run_error_cases.py
```

- 构建机项（本机无 Qt/MSVC/FastCAE 构建树时引用组长证据）：`AppBeamBridge.exe -nogui -in fixtures/req_simple_uniform.json -out out/res.json`、`-uismoke`。
- 证据：`plugin_core/evidence/d5_regression/final_d5/`、`post_export/evidence/d6_bug023/`、`model_solver/test_bug023_cantilever_tip.py`。

## 7 数据 → 报告章节映射

| 报告位置 | 数据项 | 取数命令 / 来源 |
|---|---|---|
| `docs/03` §4.1 | 三套件通过数、合计、通过率 | §1 命令输出 + `report_export.py --label V2.0 --all-suites` 第 1 节 |
| `docs/03` §4.2 | V-001~V-003 误差、收敛阶 | §2 报告第 3/4 节；§4 命令 |
| `docs/03` §4.3 | 批量耗时（4 批、单批平均/范围） | §3 `out/batch_stats.json` 的 `summary`/`details` |
| `docs/03` §6 | 缺陷数量/修复率（按阶段、严重程度） | GitHub Issues 状态 + 本文件 §5 复验 + `tests/README.md` §5 |
| `docs/03` §10 | V2.0 汇总表（v0.6 已回填） | 上述 §1~§6 实际输出 |
| `docs/04` §3 / §8 | 六项指标 V1.0→V2.0 对比（v0.6 已回填） | `tests/evidence/v1.0_report.{json,md}`（V1.0）+ `tests/evidence/test_report.{json,md}`（V2.0）+ `out/batch_stats.json` + 缺陷台账 + 评审记录 |
| `docs/04` §8.3 | 可维护性 | 用例数（三套件合计）、单用例平均耗时（tests 总耗时 / 61）、`R-001~R-033` 关闭情况、`tests` 新增回归与脚本零依赖 |

## 8 留痕要求

- 每次取数把命令与关键输出追加到 `tests/evidence/d6_*.txt`；报告与 Issue 回帖只引用实际输出。
- `docs/03` / `docs/04` 修订记录写明版本、日期、修改人、数据来源文件与提交号。
