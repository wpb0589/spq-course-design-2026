# D6 BUG-023（#86）post_export 协同整改证据：悬臂自由端 V 极值位置与取值口径一致

- 日期：2026-12-22（D6 首日）；期限 2026-12-23
- 协同人：王嘉程（`post_export` 侧）；主责：黄训涛（`model_solver`，PR #90）
- 关联：Issue #86（BUG-023，低，阶段 D5）；`model_solver/README.md` §6 DC-03、§4.2/§4.4；`docs/data_contract.md` v1.0
- 本 PR 分支基线：`main @ 1828c8c`（被测 `post_export/`）；**联合验证**用临时 worktree 合并 PR #90（`fix/d6-bug023-vmin-o01` @ `2691185`）跑端到端（PR #90 的提交不在本 PR 内，避免夹带他人目录改动）
- 结论：post_export 侧已按黄训涛确认的口径完成整改——**取值不变（`V_min=0`）、位置采用 `res.extrema` 只增的可选 `V_max_x`/`V_min_x` 并注明“突变另一侧约定值，README DC-03”**；CSV 与曲线数据未变（sha256 四者相同），fixtures 输出与改动前逐字节一致；`post_export/tests` **42/42**、`run_error_cases.py` 6/6、`d5_regression` **93/93**、`run_ct.py`（CT-006~CT-010）**97/97**、BUG-023 复验脚本 **9/9**。

## 1. 口径对齐（与黄训涛 / #86 一致）

| 项 | 结论 | 依据 |
|---|---|---|
| `V` 序列 | 集中力作用点取**左极限** → `cantilever_tip`（`P=50000 N @ x=L=20 m`）11 点恒 `50000`（不变） | `docs/data_contract.md` §1；`model_solver/README.md` §4.2/§4.4 |
| `extrema` 取值 | `V_max=50000`、`V_min=0`（**取值不变**） | `model_solver/README.md` §6 DC-03（V-003 期望 `V_min=0`） |
| `extrema` 位置（新，只增可选） | `V_max_x=0.0`、`V_min_x=20.0`（`V_min=0` 位于自由端外侧突变另一侧）；仅当采样序列无法体现该 V 极值时输出（`cantilever_tip` 触发；fixtures 等不触发） | PR #90（`model_solver/solve.py::_extrema_for_output`） |
| 摘要 / SVG 标注 | 位置优先用 `V_max_x`/`V_min_x`；`V_max` 不再带“（采样点）”；`V_min=0` 标注 `@ x = 20.00 m（突变另一侧约定值，README DC-03）`；V 图纵轴纳入该约定值（`0 ~ 5.00e+04`） | 本 PR `post_export/` |
| 主窗口极值表 | 读取 `res.extrema` 的 `V_max`/`V_min`：`V_min (N) = 0`，与 `extrema` 一致；V 曲线/CSV 为左极限 `+50000`，由摘要/SVG 注明约定口径（主窗口源码未改） | `plugin_core/app/BeamBridgeMainWindow.cpp::populateResultArea`；README §3.1/DC-03 |
| CSV / 曲线数据 | **不变**：仅由 `x/M/V/w/sigma` 数组决定 | 见 §3 sha256 |

## 2. 修复前后对比（`req_cli --preset cantilever_tip` → `solve.py` → `post_export.py`）

| 场景 | `res.extrema`（V 字段） | `LC3_summary.txt`（V 行） | `LC3_V.svg` 标注 | V 图纵轴 | 结论 |
|---|---|---|---|---|---|
| **修复前**（`main @ 1828c8c` 旧 solver + 旧 post） | `V_max=50000, V_min=0`（无位置） | `V_max = 5.000e+04 N @ x = 0.00 m（采样点）`<br>`V_min = 0 N @ x = 0.00 m（采样点）` ❌ | `V_min = 0 N @ x = 0.00 m` ❌ | `4.60e+4 ~ 5.40e+4`（0 不在轴内，标点被钳到图框） | 原始 BUG（`V_min=0` 与 `V[0]=50000` 自相矛盾） |
| 仅换新 solver（PR #90 res）+ 旧 post | `V_max=50000, V_max_x=0.0, V_min=0, V_min_x=20.0` | `V_min = 0 N @ x = 20.00 m（采样点）`（位置已正确，但仍误标“采样点”） | `V_min = 0 N @ x = 20.00 m` | `4.60e+4 ~ 5.40e+4` | 说明旧 post 需同步 |
| **修复后**（PR #90 新 solver + 本 PR 新 post） | 同上 | `V_max = 5.000e+04 N @ x = 0.00 m`<br>`V_min = 0 N @ x = 20.00 m（突变另一侧约定值，README DC-03）` ✅ | `V_max = 5.000e+04 N @ x = 0.00 m`<br>`V_min = 0 N @ x = 20.00 m（突变另一侧约定值，README DC-03）` ✅ | `0 ~ 5.00e+04`（标点落在真实数值 `(20, 0)`） | 位置与取值口径自洽 |

- 修复后摘要（`after/LC3_summary.txt` 节选）：

```text
  M_max     = 0 N·m   @ x = 20.00 m
  M_min     = -1.000e+06 N·m   @ x = 0.00 m
  V_max     = 5.000e+04 N     @ x = 0.00 m
  V_min     = 0 N     @ x = 20.00 m（突变另一侧约定值，README DC-03）
  w_max     = 3.472e-01 m     @ x = 20.00 m
  sigma_max = 3.125e+07 Pa    @ x = 0.00 m（采样点）
```

- 修复前图：`before/V.png`（对应 `before/LC3_V.svg`），修复后图：`after/V.png`（对应 `after/LC3_V.svg`）；仅换新 solver、旧 post 的输出见 `before/old_post_on_new_res/`。
- 旧 `res.json` 兼容（无 `V_max_x`/`V_min_x`，模拟 v1.0 / D5 前 solver）：摘要写 `V_min = 0 N @ 位置未提供（突变另一侧约定值，README DC-03）`，**不再输出 `x = 0.00 m（采样点）`**；SVG 不画错位标点（绘图区左下角说明“位置未提供”），纵轴仍纳入 0；CSV 不变（见 `run_d6_bug023.py` 检查 D6-08/09）。

## 3. CSV 不变与 fixtures 零影响

- `LC3.csv` sha256（四者完全相同 `741337b969937b3bab4f8b6ffd9a2c8b9da1445accdd7d5f5326719931eb38d9`）：修复前 main 链路 / 旧 post + 新 res / 新 post 全量 / 新 post `--case LC3`。
- `LC1`/`LC2` 两个 fixture 走新 post：12 个输出文件（CSV×2、SVG×8、摘要×2）与 `main @ 1828c8c` 旧 post **逐字节一致**（D5 的 `d3_r003`/`d5_regression` 证据口径不被破坏）。
- 仅当 `res.extrema` 的可选字段/突变另一侧极值出现时才改变摘要/SVG 标注；`M/w/sigma` 图、CSV、`--case`、退出码、异常提示均未改。

## 4. 回归与复验结果

| 环境 | post_export 套件 | 异常演示 | d5_regression | CT-006~CT-010（run_ct.py） | BUG-023 复验脚本 | 新 solver 单测 |
|---|---|---|---|---|---|---|
| 本 PR 分支（`main @ 1828c8c` 旧 solver，仅 post_export 改动） | **42/42** OK | 6/6 通过 | **93/93**（post 42 / tests 60 / ui_params 66 / err 6） | **97/97**（7/7、9/9、20/20、19/19、42/42） | —（需含 `V_max_x/V_min_x` 的 solver，旧 solver 下按设计提示 SKIP exit 2） | — |
| 临时 worktree：本 PR + PR #90 合并（端到端） | **42/42** OK | 6/6 通过 | **93/93**（post 42 / tests 60 / ui_params 66 / err 6） | **97/97** | **9/9** PASS | 3/3 OK |

- `run_d5_regression.py` / `run_ct.py` 在本 PR 分支复跑仍为 **93/93** / **97/97**（CT 证据无需重做；已贴到 PR 评论）。
- 复验脚本：`python post_export/evidence/d6_bug023/run_d6_bug023.py`（**前置：`model_solver` 含 `V_max_x/V_min_x`，即 PR #90 已合入或在其分支上**；产出 `out/d6_bug023/`、`verify_results.json`）。本证据中的 9/9 结果由 PR #90 合并后的临时 worktree 生成（`transcripts/e2e_run_d6_script.txt`）；PR #90 合入 `main` 后可直接在 `main` 复跑。
- 主窗口：`plugin_core` 未改；极值表读 `res.extrema`（`V_min=0` 与 extrema 一致）。本机无 Qt 构建环境未启动 GUI；`-uismoke` 由构建机（组长）按需复跑。
- 注：D5 时点 `post_export` 为 38 项（D5 基线 164/164 = tests 60 + ui_params 66 + post_export 38）；本 PR 新增 `TestBug023VExtremaAnnotation` 4 项 → **42 项**（合入后全量 60+66+42 = 168；`tests` 60→61 的新增用例由杨喆按 #86 回帖计划合入）。

## 5. 目录与复现

| 路径 | 内容 |
|---|---|
| `before/LC3_summary.txt`、`before/LC3_V.svg`、`before/V.png` | 修复前（main 旧 solver + 旧 post，BUG-023 原始现象） |
| `before/old_post_on_new_res/` | PR #90 新 res + 旧 post（旧 post 仍误标“采样点”、纵轴不含 0） |
| `after/LC3_summary.txt`、`after/LC3_V.svg`、`after/V.png` | 修复后（PR #90 新 solver + 本 PR 新 post） |
| `compare_results.json` | 结构化对比：摘要 V 行、SVG 标注、纵轴刻度、CSV sha256、extrema 新旧、回归计数 |
| `run_d6_bug023.py` | 复验脚本（D6-01~D6-09，9 项检查；需含 `V_max_x/V_min_x` 的 solver） |
| `transcripts/` | 修复前后命令/输出原文（`before_*`、`e2e_*`、`fix_*`） |

复现（PR #90 合入后，或在其分支 worktree 内）：

```bat
python ui_params/req_cli.py --preset cantilever_tip --out out/d6/req.json
python model_solver/solve.py --in out/d6/req.json --out out/d6/res.json     :: extrema 含 V_max_x=0.0、V_min_x=20.0
python post_export/post_export.py --res out/d6/res.json --outdir out/d6/post
python post_export/evidence/d6_bug023/run_d6_bug023.py                       :: 9/9 checks passed
```
