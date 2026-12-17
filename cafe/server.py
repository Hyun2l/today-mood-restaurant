"""채팅 한 줄을 받아 조리, 제안, 질문, 거절 중 하나를 돌려준다."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import unquote

from agent import CafeAgent

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
HOST = "127.0.0.1"
PORT = 8765

AGENT: CafeAgent | None = None
LOCK = Lock()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        print(f"{self.address_string()} {fmt % args}", flush=True)

    def send_bytes(self, body: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_bytes(body, "application/json; charset=utf-8", status)

    def do_GET(self) -> None:
        path = unquote(self.path.split("?", 1)[0])
        if path == "/api/meta":
            self.send_json({
                "greeting": AGENT.lines["인사"],
                "ask": AGENT.lines["질문"],
                "refuse": AGENT.lines["거절"],
                "menu": AGENT.menu_public(),
            })
            return
        pages = {"/": "index.html", "/index.html": "index.html", "/made": "made.html", "/made.html": "made.html"}
        name = pages.get(path)
        if name:
            page = STATIC / name
            if page.is_file():
                self.send_bytes(page.read_bytes(), "text/html; charset=utf-8")
                return
        self.send_json({"error": "없는 경로"}, 404)

    def do_POST(self) -> None:
        if self.path != "/api/visit":
            self.send_json({"error": "없는 경로"}, 404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        if length > 20_000:
            self.send_json({"error": "너무 깁니다"}, 400)
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except json.JSONDecodeError:
            self.send_json({"error": "json이 아닙니다"}, 400)
            return
        text = str(payload.get("text") or "")
        recent = payload.get("recent") or []
        asked = bool(payload.get("asked"))
        with LOCK:
            result = AGENT.visit(text, recent, asked)
        self.send_json(result)


def main() -> None:
    global AGENT
    AGENT = CafeAgent()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"http://{HOST}:{PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
