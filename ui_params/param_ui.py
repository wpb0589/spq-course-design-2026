#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""参数 / 工况最小界面（本地 Web 表单，纯 Python 标准库，零第三方依赖）。

为什么不是 Qt 窗口：D1~D2 阶段本机未安装 Qt / VS Build Tools，先用标准库启动一个
仅监听 127.0.0.1 的本地表单，验证“表单字段 → 中文校验 → 合法 req.json → 样例结果占位”
整条交互；D3 接入 FastCAE 时，界面字段与校验直接复用 validator.py / form_spec.py。

用法:
    python ui_params/param_ui.py [--port 8765] [--no-browser] [--output out/req.json]

接口:
    GET  /                   参数/工况表单页面
    GET  /api/bootstrap      表单选项、字段定义、示例工况、占位结果
    GET  /api/fixture-result 占位结果（fixtures/res_simple_uniform.json 极值）
    POST /api/validate       仅校验，返回问题清单或规范化 req.json（不写文件）
    POST /api/export         校验通过后写出 req.json；失败不写文件
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ui_params import form_spec, presets  # noqa: E402
from ui_params.validator import (  # noqa: E402
    ValidationError,
    build_request,
    summarize_request,
    validate_form,
)

WEB_DIR = Path(__file__).resolve().parent / "web"
INDEX_FILE = WEB_DIR / "index.html"
DEFAULT_OUTPUT = ROOT / "out" / "req.json"
MAX_BODY_BYTES = 1024 * 1024
PLACEHOLDER_FIXTURE = ROOT / "fixtures" / "res_simple_uniform.json"


def load_placeholder_result(fixtures_dir: Path | None = None) -> dict:
    """读取只读样例 res_simple_uniform.json 的极值，供结果区占位显示。"""
    path = Path(fixtures_dir) / "res_simple_uniform.json" if fixtures_dir else PLACEHOLDER_FIXTURE
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"ok": False, "error": f"无法读取占位结果 {path}：{exc}"}
    first = next((r for r in data.get("results", []) if r.get("ok")), None)
    if first is None:
        return {"ok": False, "error": "占位结果文件中没有可用工况"}
    return {
        "ok": True,
        "source": "fixtures/res_simple_uniform.json",
        "note": "占位显示：读取只读样例，不代表当前输入的求解结果",
        "case_id": first.get("case_id"),
        "bridge": data.get("bridge"),
        "extrema": first.get("extrema"),
        "solver": first.get("meta", {}).get("solver"),
    }


def bootstrap_payload() -> dict:
    return {
        "schema_version": "1.0",
        "module": "ui_params",
        "owner": "马法镇",
        "bridge_types": form_spec.BRIDGE_TYPES,
        "bridge_fields": form_spec.BRIDGE_FIELDS,
        "case_kinds": form_spec.CASE_KINDS,
        "solver_methods": form_spec.SOLVER_METHODS,
        "solver_limits": form_spec.SOLVER_LIMITS,
        "presets": {
            name: {"title": item["title"], "description": item["description"], "raw": item["raw"]}
            for name, item in presets.PRESETS.items()
        },
        "default_preset": presets.DEFAULT_PRESET,
        "placeholder": load_placeholder_result(),
    }


def write_request(path: Path, req: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fp:
        json.dump(req, fp, ensure_ascii=False, indent=2)
        fp.write("\n")


class ParamUIServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, handler, output_path: Path, verbose: bool = False, fixtures_dir: Path | None = None):
        super().__init__(address, handler)
        self.output_path = Path(output_path)
        self.verbose = verbose
        self.fixtures_dir = fixtures_dir


class ParamUIHandler(BaseHTTPRequestHandler):
    server_version = "BeamBridgeParamUI/1.0"

    # ---------------- 基础发送 ----------------
    def log_message(self, fmt, *args):  # noqa: A003
        if getattr(self.server, "verbose", False):
            super().log_message(fmt, *args)

    def _send_bytes(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status, body, "application/json; charset=utf-8")

    def _send_html(self, path: Path) -> None:
        try:
            body = path.read_bytes()
        except OSError as exc:
            self._send_json(500, {"ok": False, "error": f"页面文件不可读：{exc}"})
            return
        self._send_bytes(200, body, "text/html; charset=utf-8")

    # ---------------- GET ----------------
    def do_GET(self):  # noqa: N802
        route = urlparse(self.path).path
        if route in ("/", "/index.html"):
            self._send_html(INDEX_FILE)
        elif route == "/api/bootstrap":
            self._send_json(200, bootstrap_payload())
        elif route == "/api/fixture-result":
            self._send_json(200, load_placeholder_result(getattr(self.server, "fixtures_dir", None)))
        elif route == "/api/presets":
            self._send_json(200, {
                name: {"title": item["title"], "description": item["description"], "raw": item["raw"]}
                for name, item in presets.PRESETS.items()
            })
        elif route == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        else:
            self._send_json(404, {"ok": False, "error": f"未找到资源：{route}"})

    # ---------------- POST ----------------
    def do_POST(self):  # noqa: N802
        route = urlparse(self.path).path
        if route not in ("/api/validate", "/api/export"):
            self._send_json(404, {"ok": False, "error": f"未找到接口：{route}"})
            return

        raw, error = self._read_json_body()
        if error is not None:
            self._send_json(400, {
                "ok": False,
                "issues": [{"field": "", "code": "E_INVALID_JSON", "message": error}],
                "req": None,
            })
            return

        if route == "/api/validate":
            issues = validate_form(raw)
            if issues:
                self._send_json(200, {"ok": False, "issues": [i.as_dict() for i in issues], "req": None})
                return
            req = build_request(raw)
            self._send_json(200, {
                "ok": True,
                "issues": [],
                "req": req,
                "summary": summarize_request(req),
            })
            return

        # /api/export：校验不通过绝不写文件
        try:
            req = build_request(raw)
        except ValidationError as exc:
            self._send_json(200, {"ok": False, "issues": [i.as_dict() for i in exc.issues], "req": None})
            return

        out_path: Path = self.server.output_path
        try:
            write_request(out_path, req)
        except OSError as exc:
            self._send_json(500, {
                "ok": False,
                "issues": [{"field": "", "code": "E_IO_ERROR", "message": f"写出 req.json 失败：{exc}"}],
                "req": None,
            })
            return

        self._send_json(200, {
            "ok": True,
            "issues": [],
            "req": req,
            "summary": summarize_request(req),
            "path": str(out_path),
            "written_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        })

    def _read_json_body(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return None, "Content-Length 不合法"
        if length <= 0:
            return None, "请求体为空"
        if length > MAX_BODY_BYTES:
            return None, "请求体过大（上限 1 MB）"
        body = self.rfile.read(length)
        try:
            return json.loads(body.decode("utf-8-sig")), None
        except UnicodeDecodeError as exc:
            return None, f"请求体不是 UTF-8 文本：{exc}"
        except json.JSONDecodeError as exc:
            return None, f"请求体不是合法 JSON：第 {exc.lineno} 行第 {exc.colno} 列，{exc.msg}"
        except RecursionError:
            return None, "请求体不是合法 JSON：嵌套层数过深，无法解析"
        except ValueError as exc:
            return None, f"请求体不是合法 JSON：数值或内容超出可解析范围（{exc}）"


def make_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    output_path: str | Path | None = None,
    verbose: bool = False,
    fixtures_dir: str | Path | None = None,
) -> ParamUIServer:
    """创建本地表单服务（测试用 port=0 即可拿到随机端口）。"""
    resolved_output = Path(output_path).expanduser().resolve() if output_path else DEFAULT_OUTPUT
    return ParamUIServer(
        (host, port),
        ParamUIHandler,
        output_path=resolved_output,
        verbose=verbose,
        fixtures_dir=Path(fixtures_dir) if fixtures_dir else None,
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="梁桥参数/工况最小界面（本地 Web 表单，纯标准库）")
    parser.add_argument("--host", default="127.0.0.1", help="监听地址（默认仅本机 127.0.0.1）")
    parser.add_argument("--port", type=int, default=8765, help="监听端口（默认 8765；0 表示随机端口）")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="导出 req.json 的默认路径")
    parser.add_argument("--no-browser", action="store_true", help="启动后不自动打开浏览器")
    parser.add_argument("--verbose", action="store_true", help="打印每条请求日志")
    args = parser.parse_args(argv)

    try:
        server = make_server(args.host, args.port, args.output, args.verbose)
    except OSError as exc:
        print(f"[错误] 无法监听 {args.host}:{args.port}：{exc}", file=sys.stderr)
        return 1

    host, port = server.server_address[:2]
    display_host = "127.0.0.1" if host in ("0.0.0.0", "::") else host
    url = f"http://{display_host}:{port}/"
    print(f"[OK] 参数/工况界面已启动：{url}")
    print(f"     导出 req.json 默认路径：{server.output_path}")
    print("     按 Ctrl+C 停止。")
    sys.stdout.flush()
    if not args.no_browser:
        try:
            webbrowser.open(url)
        except Exception:  # noqa: BLE001 - 打不开浏览器不影响服务
            pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
