# D5 集中测试 · 主窗口表单功能 / 边界 / 异常回归记录（ui_params）

- 生成时间：2026-12-22 06:54:28（UTC）
- 被测基线：`test/d5-ui-form-regression` @ `e55b4e2`（dirty=False）
- 环境：Python 3.13.14，Windows 11；仅标准库
- 结论：**59/59 通过**（功能 13/13，边界 21/21，异常 19/19，接口健壮性 6/6），新缺陷 0。

## 1. 方法与口径

- 主窗口（`plugin_core/app/BeamBridgeMainWindow.cpp`）表单不自行校验，`BeamReqBuilder::toRawJson` 将 Qt 表单按“数值字符串 + 首尾 trim + 空 nu/name 省略”序列化为 raw form JSON，再调 `python ui_params/req_cli.py --spec <raw> --out <req.json>`（冻结接口）；本回归按同一转换与同一命令逐条实跑，脚本复刻规则见 `run_form_regression.py::to_raw`。
- 每条用例预置哨兵 `req.json`：合法输入须生成/覆盖并满足字段断言 + `--check` 严格复核（功能代表用例另跑 `solve.py` 全链路）；非法输入须退出码 2、`--report` 列出全部 `(field, code)`、stderr 含统一前缀与错误码、且哨兵文件原样保留（不生成/不覆盖）。
- 本机无 Qt 5.14.2 / MSVC 构建环境，未启动 `AppBeamBridge.exe`；GUI 视觉与 `-uismoke` 4/4 以构建机证据为准（见 `plugin_core/README.md` §3.2/§5 与 Issue #78 §6）。

## 2. 用例结果

| 编号 | 分组 | 场景 | 期望 | 实际 | 结果 |
|---|---|---|---|---|---|
| F-01 | 功能 | 默认简支均布（主窗口初始表单 / simple_uniform 预设） | rc=0 | rc=0 | PASS |
| F-02 | 功能 | 悬臂自由端集中力（cantilever_tip 预设） | rc=0 | rc=0 | PASS |
| F-03 | 功能 | 多工况混合（uniform + point）且名称首尾空格自动 trim | rc=0 | rc=0 | PASS |
| F-04 | 功能 | 求解方法 beam_fem 可选 | rc=0 | rc=0 | PASS |
| F-05 | 功能 | n_points 下界 5 接受并规范化为 int | rc=0 | rc=0 | PASS |
| F-06 | 功能 | n_points 上界 10001 接受并规范化为 int | rc=0 | rc=0 | PASS |
| F-07 | 功能 | n_points 留空 → 默认 101；采样点数输入框空值不报错 | rc=0 | rc=0 | PASS |
| F-08 | 功能 | nu=0 与 x=0（合法下界）均通过 | rc=0 | rc=0 | PASS |
| F-09 | 功能 | x=L=20（支座处）与科学计数法输入 E=3e10 通过 | rc=0 | rc=0 | PASS |
| F-10 | 功能 | 工况 id 1 位与 16 位边界均通过 | rc=0 | rc=0 | PASS |
| F-11 | 功能 | nu=0.499999（上界内侧）通过 | rc=0 | rc=0 | PASS |
| F-12 | 功能 | 切换 kind=point 后残留的 q 不写入 req.json（仅取 P/x） | rc=0 | rc=0 | PASS |
| F-13 | 功能 | 4 工况组合（2 uniform + 2 point，名称保留） | rc=0 | rc=0 | PASS |
| B-01 | 边界 | L=0 拒绝 | rc=2 bridge.L:E_INVALID_VALUE | rc=2 bridge.L:E_INVALID_VALUE | PASS |
| B-02 | 边界 | L=-0.001 负数拒绝 | rc=2 bridge.L:E_INVALID_VALUE | rc=2 bridge.L:E_INVALID_VALUE | PASS |
| B-03 | 边界 | b=0 拒绝 | rc=2 bridge.b:E_INVALID_VALUE | rc=2 bridge.b:E_INVALID_VALUE | PASS |
| B-04 | 边界 | h=-0.1 负数拒绝 | rc=2 bridge.h:E_INVALID_VALUE | rc=2 bridge.h:E_INVALID_VALUE | PASS |
| B-05 | 边界 | E=0 拒绝 | rc=2 bridge.E:E_INVALID_VALUE | rc=2 bridge.E:E_INVALID_VALUE | PASS |
| B-06 | 边界 | nu=0.5 拒绝（上界不含） | rc=2 bridge.nu:E_INVALID_VALUE | rc=2 bridge.nu:E_INVALID_VALUE | PASS |
| B-07 | 边界 | nu=-0.0001 拒绝 | rc=2 bridge.nu:E_INVALID_VALUE | rc=2 bridge.nu:E_INVALID_VALUE | PASS |
| B-08 | 边界 | q=0 拒绝 | rc=2 cases[0].q:E_INVALID_VALUE | rc=2 cases[0].q:E_INVALID_VALUE | PASS |
| B-09 | 边界 | q=-5000 负数拒绝 | rc=2 cases[0].q:E_INVALID_VALUE | rc=2 cases[0].q:E_INVALID_VALUE | PASS |
| B-10 | 边界 | P=0 拒绝 | rc=2 cases[0].P:E_INVALID_VALUE | rc=2 cases[0].P:E_INVALID_VALUE | PASS |
| B-11 | 边界 | P=-100 负数拒绝 | rc=2 cases[0].P:E_INVALID_VALUE | rc=2 cases[0].P:E_INVALID_VALUE | PASS |
| B-12 | 边界 | x=-0.001 越界拒绝 E_INVALID_LOAD_X | rc=2 cases[0].x:E_INVALID_LOAD_X | rc=2 cases[0].x:E_INVALID_LOAD_X | PASS |
| B-13 | 边界 | x=20.001 超过 L=20 拒绝 E_INVALID_LOAD_X | rc=2 cases[0].x:E_INVALID_LOAD_X | rc=2 cases[0].x:E_INVALID_LOAD_X | PASS |
| B-14 | 边界 | x=25 > L=20 拒绝 E_INVALID_LOAD_X | rc=2 cases[0].x:E_INVALID_LOAD_X | rc=2 cases[0].x:E_INVALID_LOAD_X | PASS |
| B-15 | 边界 | n_points=4 低于下界拒绝 | rc=2 solver.n_points:E_INVALID_VALUE | rc=2 solver.n_points:E_INVALID_VALUE | PASS |
| B-16 | 边界 | n_points=10002 超过上界拒绝 | rc=2 solver.n_points:E_INVALID_VALUE | rc=2 solver.n_points:E_INVALID_VALUE | PASS |
| B-17 | 边界 | id 17 位超长拒绝 | rc=2 cases[0].id:E_INVALID_VALUE | rc=2 cases[0].id:E_INVALID_VALUE | PASS |
| B-18 | 边界 | id 为空拒绝（E_MISSING_FIELD） | rc=2 cases[0].id:E_MISSING_FIELD | rc=2 cases[0].id:E_MISSING_FIELD | PASS |
| B-19 | 边界 | L 全空白视为未填写（E_MISSING_FIELD） | rc=2 bridge.L:E_MISSING_FIELD | rc=2 bridge.L:E_MISSING_FIELD | PASS |
| B-20 | 边界 | q 为空视为未填写（E_MISSING_FIELD） | rc=2 cases[0].q:E_MISSING_FIELD | rc=2 cases[0].q:E_MISSING_FIELD | PASS |
| B-21 | 边界 | q=1e-9 极小正值接受 | rc=0 | rc=0 | PASS |
| E-01 | 异常 | 填错值 L=abc 拒绝 | rc=2 bridge.L:E_INVALID_VALUE | rc=2 bridge.L:E_INVALID_VALUE | PASS |
| E-02 | 异常 | 填错值 L=1e309（溢出非有限数）拒绝 | rc=2 bridge.L:E_INVALID_VALUE | rc=2 bridge.L:E_INVALID_VALUE | PASS |
| E-03 | 异常 | 填错值 q=nan 拒绝 | rc=2 cases[0].q:E_INVALID_VALUE | rc=2 cases[0].q:E_INVALID_VALUE | PASS |
| E-04 | 异常 | n_points=abc 拒绝 | rc=2 solver.n_points:E_INVALID_VALUE | rc=2 solver.n_points:E_INVALID_VALUE | PASS |
| E-05 | 异常 | n_points=11.5 非整数拒绝 | rc=2 solver.n_points:E_INVALID_VALUE | rc=2 solver.n_points:E_INVALID_VALUE | PASS |
| E-06 | 异常 | 求解方法 fdm 非法拒绝 | rc=2 solver.method:E_INVALID_VALUE | rc=2 solver.method:E_INVALID_VALUE | PASS |
| E-07 | 异常 | 桥型 truss 非法拒绝 | rc=2 bridge.type:E_INVALID_VALUE | rc=2 bridge.type:E_INVALID_VALUE | PASS |
| E-08 | 异常 | 桥型 continuous 连续梁不支持（E_UNSUPPORTED_TYPE） | rc=2 bridge.type:E_UNSUPPORTED_TYPE | rc=2 bridge.type:E_UNSUPPORTED_TYPE | PASS |
| E-09 | 异常 | 荷载类型 distributed 非法拒绝 | rc=2 cases[0].kind:E_INVALID_VALUE | rc=2 cases[0].kind:E_INVALID_VALUE | PASS |
| E-10 | 异常 | 工况全部删除（cases=[]）拒绝 | rc=2 cases:E_MISSING_FIELD | rc=2 cases:E_MISSING_FIELD | PASS |
| E-11 | 异常 | 重复工况 id（LC1, LC2, LC1）定位到第 3 条 | rc=2 cases[2].id:E_INVALID_VALUE | rc=2 cases[2].id:E_INVALID_VALUE | PASS |
| E-12 | 异常 | 工况 id 含空格（LC 1）拒绝 | rc=2 cases[0].id:E_INVALID_VALUE | rc=2 cases[0].id:E_INVALID_VALUE | PASS |
| E-13 | 异常 | 工况 id 含中文（梁1）拒绝 | rc=2 cases[0].id:E_INVALID_VALUE | rc=2 cases[0].id:E_INVALID_VALUE | PASS |
| E-14 | 异常 | point 缺集中力 P 拒绝 | rc=2 cases[0].P:E_MISSING_FIELD | rc=2 cases[0].P:E_MISSING_FIELD | PASS |
| E-15 | 异常 | point 缺作用位置 x 拒绝 | rc=2 cases[0].x:E_MISSING_FIELD | rc=2 cases[0].x:E_MISSING_FIELD | PASS |
| E-16 | 异常 | point 位置 x=abc 非法拒绝（E_INVALID_VALUE 而非 LOAD_X） | rc=2 cases[0].x:E_INVALID_VALUE | rc=2 cases[0].x:E_INVALID_VALUE | PASS |
| E-17 | 异常 | 一次收集全部问题（L<0、nu=0.6、q<0、n_points=3） | rc=2 bridge.L:E_INVALID_VALUE,bridge.nu:E_INVALID_VALUE,cases[0].q:E_INVALID_VALUE,solver.n_points:E_INVALID_VALUE | rc=2 bridge.L:E_INVALID_VALUE,bridge.nu:E_INVALID_VALUE,cases[0].q:E_INVALID_VALUE,solver.n_points:E_INVALID_VALUE | PASS |
| E-18 | 异常 | 重复 id 与 x 越界同时存在时一次列出两项 | rc=2 cases[1].id:E_INVALID_VALUE,cases[1].x:E_INVALID_LOAD_X | rc=2 cases[1].id:E_INVALID_VALUE,cases[1].x:E_INVALID_LOAD_X | PASS |
| E-19 | 异常 | 主窗口 -uismoke invalid_input 同型（L=-5、nu=0.6）拒绝且不写 req.json | rc=2 bridge.L:E_INVALID_VALUE,bridge.nu:E_INVALID_VALUE | rc=2 bridge.L:E_INVALID_VALUE,bridge.nu:E_INVALID_VALUE | PASS |
| D-01 | 接口健壮性 | raw JSON 语法错误 → E_INVALID_JSON、退出码 2、无 traceback | rc=2 :E_INVALID_JSON | rc=2 :E_INVALID_JSON | PASS |
| D-02 | 接口健壮性 | raw JSON 非 UTF-8（GBK 字节）→ E_INVALID_JSON、无 traceback | rc=2 :E_INVALID_JSON | rc=2 :E_INVALID_JSON | PASS |
| D-03 | 接口健壮性 | raw 文件缺失 → E_INVALID_JSON、无 traceback | rc=2 :E_INVALID_JSON | rc=2 :E_INVALID_JSON | PASS |
| D-04 | 接口健壮性 | raw 中工况 id 尾部换行（D4-01 回归）仍拒绝 | rc=2 cases[0].id:E_INVALID_VALUE | rc=2 cases[0].id:E_INVALID_VALUE | PASS |
| D-05 | 接口健壮性 | raw 顶层非对象（[]）→ E_INVALID_JSON | rc=2 :E_INVALID_JSON | rc=2 :E_INVALID_JSON | PASS |
| D-06 | 接口健壮性 | raw 空文件 → E_INVALID_JSON | rc=2 :E_INVALID_JSON | rc=2 :E_INVALID_JSON | PASS |

## 3. 失败详情

无（全部断言通过）。

## 4. 复跑与证据

```bat
python ui_params/evidence/d5_form_regression/run_form_regression.py
```

- 完整输入/输出与逐条断言：`ui_params/evidence/d5_form_regression/results.json`
- 代表性错误输出摘录：`ui_params/evidence/d5_form_regression/transcripts/`
- 回归脚本：`ui_params/evidence/d5_form_regression/run_form_regression.py`

> 说明：本记录为 D5 集中测试的主窗口表单同链路回归证据（模拟外组黑盒口径：以表单可见规则与中文提示判定期望），不含 UI 截图像素级核对。
