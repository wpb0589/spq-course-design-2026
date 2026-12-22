# 07 汇报视频素材（D6，`post_export/evidence/d6_delivery/video/`）

配套文档：**`docs/07_汇报视频素材.md`**（分镜表、旁白逐字稿、主窗口实机录制步骤、CLI 录屏命令、素材清单）。本目录只放脚本、实跑 transcripts 与分镜帧 PNG。

## 1. 目录结构

```text
video/
├── README.md                 # 本文件
├── run_cli_demo.py           # CLI 演示脚本：镜头 1~6 一键实跑 → out/d6_video/ + transcripts/
├── render_frames.py          # 分镜帧渲染（Edge headless，Windows）→ frames/*.png
├── transcripts/              # 01~06 镜头命令与原始输出（run_cli_demo.py 生成）
└── frames/                   # 14 张 1280×720 分镜帧（07_curves_2x2 为 1720×1040）
    ├── 00_title.png
    ├── 01_terminal_form_req.png
    ├── 02_terminal_solve.png
    ├── 03_terminal_post_extrema_curves.png
    ├── 04_terminal_export_case.png
    ├── 05_terminal_cantilever_bug023.png
    ├── 06_terminal_exception_demo.png
    ├── 07_curves_2x2.png
    ├── 08_gui_simply_uniform.png      # 构建机 D6/v2.0 -uismoke 截图（复制自 plugin_core/evidence/d6/uismoke/）
    ├── 09_gui_cantilever_tip.png      # 同上
    ├── 10_gui_invalid_input.png       # 同上
    ├── 11_gui_post_fail.png           # 同上
    ├── 12_web_form.png                # 本机 ui_params/param_ui.py 实截
    └── 13_closing.png
```

## 2. 复跑

```bat
:: 1) 一键 CLI 演示（产出 out/d6_video/ 与 transcripts/01~06_*.txt）
python post_export/evidence/d6_delivery/video/run_cli_demo.py
:: 2) 重新渲染分镜帧（需 Microsoft Edge；先运行上一步）
python post_export/evidence/d6_delivery/video/render_frames.py
```

## 3. 来源与边界（如实说明）

- CLI 帧（01~07）与 `12_web_form.png` 为本机 `main @ 5376f01`（v2.0）实跑输出/实截渲染，命令与输出全文见 `transcripts/`。
- `08~11` 为**构建机**（组长王鹏博环境，D6/v2.0，`main @ 5376f01` 系列）`-uismoke` 4/4（`post_fail`/`invalid_input` 的 `hint_shown=true`）真实运行截图，来自 `plugin_core/evidence/d6/uismoke/`；本机无 Qt/FastCAE 构建树，未实机录主窗口。若需主窗口实机录屏，按 `docs/07_汇报视频素材.md` §4 在构建机补录。
- 修复前后 BUG-023 V 图对比可用 `post_export/evidence/d6_bug023/before/V.png` 与 `after/V.png`。
- 引用 D5 交叉测试时须写“组内模拟外组测试（非真实第三方）”。
