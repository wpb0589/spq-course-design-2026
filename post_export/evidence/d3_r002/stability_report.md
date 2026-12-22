# D3 稳定调用验证报告（R-002 证据）

- 日期：2026-12-22
- 分支：`feat/d3-post-integration`
- 环境：Windows，Python 3.13.14
- 调用命令：`python post_export/post_export.py --res <res.json> --outdir <dir>`
- 判定：两个 fixture 各运行两遍，退出码均为 `0`；每个工况固定产出 6 个文件，两遍全部文件 SHA-256 一致（字节级稳定）。

## uniform（LC1：`fixtures/res_simple_uniform.json`）

- 退出码：run1=0，run2=0；全部文件字节级一致：**True**

| 文件 | 大小 (B) | SHA-256（run1 = run2） |
|---|---:|---|
| `LC1.csv` | 404 | `6e8e13676abd86eb0002b0e039b8eaa2a2570459f8350e35a974e6521afd99dd` |
| `LC1_M.svg` | 6071 | `1d26d3153a700cdda4965c160dc220468c8f6c761969c8346c5f36ba7e1c08d4` |
| `LC1_V.svg` | 6460 | `1e8b9a6872b5704d91accde7850bbb3d69bef54f8390f350851c6775eb27f3cd` |
| `LC1_sigma.svg` | 5754 | `42e0b06c48222abdc00cfdcfa9d9e64084ca25e3cae66fa603c2bb8a0d299d00` |
| `LC1_summary.txt` | 710 | `97dd3237b6af430ac610658b9bf9537a4ef6051b477ba1835f4da95e831fcbca` |
| `LC1_w.svg` | 5558 | `fd3ac18c029c51753023df03cf36ade3034adc1101d0b314dd6f27e9cf3e26f4` |

## midpoint（LC2：`fixtures/res_simple_midpoint.json`）

- 退出码：run1=0，run2=0；全部文件字节级一致：**True**

| 文件 | 大小 (B) | SHA-256（run1 = run2） |
|---|---:|---|
| `LC2.csv` | 398 | `a4a486fe5ae6ada85e03bb37cf7c2d1f193a36c8a62b4174d2229e49cf4c07fe` |
| `LC2_M.svg` | 6071 | `80d4b277643045b85d800c0144d8d58195433835d51c76679e1c019633f55b56` |
| `LC2_V.svg` | 6802 | `e2e56dc133aff9e9b4c88b28e0fc7039ba59d98be7968715b1e7ff0147fa2d85` |
| `LC2_sigma.svg` | 5754 | `1cc66995caca0483abba72f31349a93c8a118be1cd92ef1e5396d27cc8b6b0c4` |
| `LC2_summary.txt` | 711 | `42c7eacdbdaa89b063965080831b20c4ddb5b55a6d8e5cb0d3a7ddbea7c9c8f8` |
| `LC2_w.svg` | 5896 | `70d6b802c98f6043b2c101ab0ab29e92fa9c4bcbce154f2024859f9762bbe671` |

## 约定摘要

- 每个成功工况 `<case_id>` 产出：`<case_id>.csv`、`<case_id>_M.svg`、`<case_id>_V.svg`、`<case_id>_w.svg`、`<case_id>_sigma.svg`、`<case_id>_summary.txt`。
- CSV：UTF-8 无 BOM，表头 `x,M,V,w,sigma`，11 行数据（`n_points=11`）。
- SVG：UTF-8，根元素 `width=960 height=540 viewBox="0 0 960 540"`，纯 SVG 无脚本/外链/时间戳/随机 ID。
- 摘要“来源文件”行随 `--res` 路径文本变化；其余内容（含 SVG/CSV）只由 `res.json` 与输出文件名决定。
- 详细约定见 `post_export/README.md` 第 3.1 节。
