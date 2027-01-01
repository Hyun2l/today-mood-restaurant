"""식당 서버. 화면(static/index.html)과 주인장(keeper.py) 연결.

    python cafe/server.py       http://127.0.0.1:8765
                                http://127.0.0.1:8765/?guest=demo   2주 동안 드나든 단골로 들어가기(발표용)
                                http://127.0.0.1:8765/notes          손님들이 남긴 쪽지를 읽고 벽에 붙이는 곳(가게용)
    python cafe/server.py --share      팀이 함께 들어올 링크도 생성 (share.py)
    python cafe/server.py --watch      코드나 데이터를 저장하면 자동 재시작 (watch.py)
    python cafe/server.py --trace-log  주방 뒤편의 단계별 기록을 store/traces에 저장 (기본 꺼짐)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import signal
import sys
import time
from datetime import datetime, timedelta
from email.utils import formatdate
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs, urlsplit

import config
import demo
import share
import watch
from dishes import load_menu
from embed import Embedder
from keeper import Keeper, Visit
from kitchen import Kitchen
from llm import LLM
from memory import Memory
from metrics import Metrics
from notes import Notes
from store import Store
from trace_log import TraceLogger

STATIC = Path(__file__).resolve().parent / "static"
FILES = {"vendor": {".js": "text/javascript; charset=utf-8", ".woff2": "font/woff2"},      # 인터넷이 없어도 화면이 뜨도록 함께 포함한 파일
         "models": {".glb": "model/gltf-binary"},                                         # 블렌더로 만든 모델(design/blender)
         "sounds": {".mp3": "audio/mpeg"}}                                                # 녹음한 소리(sounds/README.md)
HOST, PORT = "127.0.0.1", 8765
SEAT_SECONDS = 60 * 60          # 한 시간 동안 조용한 자리 정리


class Restaurant:
    def __init__(self, settings: config.Settings, embedder=None, llm=None, trace_log: bool | None = None, seed_board: bool = False) -> None:
        self.settings = settings
        self.menu = load_menu()
        embedder = embedder or Embedder(settings.store / "menu_vectors.npz")
        if isinstance(embedder, Embedder):
            embedder._load()        # macOS: 벡터DB보다 모델 먼저 로드 (순서 바뀌면 crash)
        store = Store(settings.store)
        self.memory = Memory(store, embedder)
        self.notes = Notes(store, embedder)
        if seed_board:
            self.notes.seed_default({dish.name for dish in self.menu.values()}, datetime.now().date())
        self.kitchen = Kitchen(store, embedder, self.menu)
        if llm is None and settings.has_llm:
            llm = LLM(settings.base_url, settings.model, settings.api_key, settings.effort, settings.timeout, settings.spare)
        self.keeper = Keeper(llm, self.kitchen, self.memory, self.notes)
        self.store = store
        enabled = (settings.trace_log or config.trace_log_enabled()) if trace_log is None else bool(trace_log)
        self.tracer = TraceLogger(settings.store, enabled=enabled)
        self.metrics = Metrics(settings.store)
        self._seats: dict[str, Visit] = {}
        self._lock = Lock()
        self._demo_lock = Lock()
        self._keep_lock = Lock()

    def set_demo(self) -> None:
        """발표용 단골의 기록을 오늘 날짜로 갱신. 화면 두 곳에서 동시에 불러도 한 번만 생성."""
        with self._demo_lock:
            demo.refresh(self.memory, self.menu)

    def seat(self, guest: str) -> Visit:
        visit, now = Visit(guest), time.monotonic()
        with self._lock:
            self._seats = {k: v for k, v in self._seats.items() if now - v.born < SEAT_SECONDS}
            self._seats[visit.id] = visit
        return visit

    def find_seat(self, guest: str, number: str) -> Visit:
        with self._lock:
            visit = self._seats.get(number)
        if visit is None or visit.guest != guest:
            raise LookupError("자리를 찾지 못했다. 문을 다시 열고 들어온다")
        visit.born = time.monotonic()
        return visit

    @staticmethod
    def now(body: dict) -> datetime:
        """시연용 날짜 이동. 화면의 '하루 뒤로'가 later에 더해 보낸 날짜 반영."""
        return datetime.now() + timedelta(days=max(0, min(60, int(body.get("later", 0)))))

    # 화면이 부르는 일
    def receipts(self, guest: str) -> dict:
        if guest == demo.GUEST:
            self.set_demo()
        return {"receipts": self.memory.visits(guest), "tastes": self.memory.tastes(guest)}

    def enter(self, guest: str, body: dict) -> dict:
        if guest == demo.GUEST and not body.get("later"):
            self.set_demo()
        visit = self.seat(guest)
        self.metrics.inc("visits")
        return {"visit": visit.id, **self.keeper.greet(visit, self.now(body))}

    def order(self, guest: str, body: dict) -> dict:
        text = str(body.get("text", "")).strip()
        if not text:
            raise ValueError("한 줄을 적어야 한다")
        visit = self.find_seat(guest, str(body.get("visit", "")))
        answer = self.keeper.order(visit, text, self.now(body))
        self.metrics.inc("orders")
        if answer.get("kind") == "care":
            self.metrics.inc("crisis_blocks")
        elif answer.get("kind") == "menu" and (answer.get("cut") or not self.keeper.llm):
            self.metrics.inc("ai_fallbacks")
        self.tracer.record("order", visit, answer)
        return answer

    def remark(self, guest: str, body: dict) -> dict:
        visit = self.find_seat(guest, str(body.get("visit", "")))
        dish = int(body.get("dish", 0))
        if dish not in visit.offered:
            raise ValueError("내놓지 않은 요리다")
        cached = bool(visit.told and visit.dish == dish)
        answer = self.keeper.remark(visit, dish, self.now(body))
        if not cached:
            self.tracer.record("remark", visit, answer)
        return answer

    def keep(self, guest: str, body: dict) -> dict:
        with self._keep_lock:           # 두 번 눌려 동시에 와도 하루는 한 번만 저장
            visit = self.find_seat(guest, str(body.get("visit", "")))
            already = bool(visit.kept)
            if not visit.dish and body.get("dish") in visit.offered:
                self.keeper.choose(visit, body["dish"])
            answer = self.keeper.keep(visit, str(body.get("diary", "")), self.now(body))
            if answer.get("id") and not already:
                self.metrics.record_keep(time.monotonic() - visit.started)
            elif answer.get("kind") == "care":
                self.metrics.inc("crisis_blocks")
            self.tracer.record("keep", visit, answer)
            return answer

    def event(self, guest: str, body: dict) -> dict:
        """익명 화면 이벤트 집계(모아 둔 영수증·게시판 열람). 손님 글은 받지 않음."""
        ok = self.metrics.record_event(str(body.get("event", "")))
        return {"ok": ok}

    def progress(self, guest: str, body: dict) -> dict:
        return {"trace": list(self.find_seat(guest, str(body.get("visit", ""))).steps)}

    def forget(self, guest: str, body: dict) -> dict:
        with self._keep_lock:           # 저장 도중 삭제 방지 (앞으로 있을 일만 남아 지운 날을 다시 꺼내는 문제)
            return self._forget(guest, body)

    def _forget(self, guest: str, body: dict) -> dict:
        with self._lock:                # 지운 날의 자리에서는 쪽지 접수도 제외 (그날과 함께 지울 수 없는 쪽지가 남는 문제 방지)
            for visit in self._seats.values():
                if visit.guest == guest and (body.get("all") is True or str(body.get("id")) in visit.kept):
                    visit.kept = []
        if body.get("all") is True:
            with self._demo_lock:       # 단골 기록 생성 도중 삭제 방지 (일부만 남는 문제)
                self.memory.forget_all(guest)
                self.notes.forget(guest)
        else:
            self.notes.forget(guest, str(int(body["id"])))
            self.memory.forget(guest, str(int(body["id"])))
        self.tracer.forget(guest)
        return {"receipts": self.memory.visits(guest), "tastes": self.memory.tastes(guest)}

    def forget_taste(self, guest: str, body: dict) -> dict:
        raw = body.get("id")
        if isinstance(raw, bool) or raw is None:
            raise ValueError("지울 입맛 번호가 필요하다")
        if isinstance(raw, int):
            item_id = raw
        elif isinstance(raw, str) and re.fullmatch(r"-?\d+", raw.strip()):
            item_id = int(raw.strip())
        else:
            raise ValueError("입맛 번호는 정수여야 한다")
        with self._keep_lock:
            removed = self.memory.forget_taste(guest, item_id)
        return {"ok": removed, "tastes": self.memory.tastes(guest)}

    def wall(self, guest: str, body: dict) -> dict:
        visit = self.find_seat(guest, str(body.get("visit", "")))
        cached = visit.wall is not None
        answer = self.keeper.wall(visit)
        if not cached:
            self.tracer.record("wall", visit, answer)
        return answer

    def seen(self, guest: str, body: dict) -> dict:
        return self.keeper.seen(self.find_seat(guest, str(body.get("visit", ""))))

    def board(self, guest: str, body: dict) -> dict:
        """벽의 게시판. 다른 손님의 쪽지를 최근에 붙인 순서로 반환. 누가 언제 남겼는지는 제외. left는 오늘 이미 한 장 남겼는지 여부."""
        return {"notes": [{"text": note["text"], "dish": note["dish"]} for note in self.notes.all("up", but=guest)], "left": bool(self.notes.left(guest, self.now(body).date()))}

    def leave(self, guest: str, body: dict) -> dict:
        return self.keeper.leave_note(self.find_seat(guest, str(body.get("visit", ""))), str(body.get("text", "")), self.now(body))

    def notes_desk(self, guest: str, body: dict) -> dict:
        """가게 사람이 쪽지를 읽고 붙이거나 버리는 화면. 이 컴퓨터 또는 --share 링크를 받은 팀만 접근 가능."""
        left = []
        if body.get("up"):
            self.notes.approve(str(body["up"]))
        elif body.get("remove"):
            self.notes.remove(str(body["remove"]))
        elif body.get("lines"):
            left = self.notes.put_up(str(body["lines"]), {dish.name for dish in self.menu.values()}, datetime.now().date())
        return {"wait": self.notes.all("wait"), "up": self.notes.all("up"), "left": left}


class Door(ThreadingHTTPServer):
    """동시 연결 대기 수 확대. 화면 하나가 파일을 열 개 넘게 동시에 요청하므로, 기본값 5로는 셋이 같이 들어오면 연결이 끊겨 화면 열기 실패."""

    request_queue_size = 128


def make_handler(place: Restaurant, key: str = ""):
    actions = {"/api/enter": place.enter, "/api/order": place.order, "/api/remark": place.remark, "/api/keep": place.keep,
               "/api/progress": place.progress, "/api/forget": place.forget, "/api/forget-taste": place.forget_taste, "/api/wall": place.wall, "/api/seen": place.seen, "/api/board": place.board, "/api/leave": place.leave, "/api/notes": place.notes_desk, "/api/event": place.event}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:
            if "/api/progress" not in self.path:
                print(f"{datetime.now():%H:%M:%S} {re.sub(r'key=[^& ]+', 'key=...', fmt % args)}", flush=True)

        def send(self, status: int, body: bytes, kind: str, cache: str = "no-store", made: str = "") -> None:
            try:
                self.send_response(status)
                if made:
                    self.send_header("Last-Modified", made)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", cache)
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
                if kind.startswith("text/html"):
                    self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' blob:; connect-src 'self'; font-src 'self'; frame-ancestors 'none'; base-uri 'self'")
                self.end_headers()
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                self.close_connection = True

        def reply(self, data: dict, status: int = 200) -> None:
            self.send(status, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

        @staticmethod
        def guest_name(raw: str) -> str:
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", raw or ""):
                raise ValueError("손님 이름은 영문, 숫자, - 와 _ 만 쓴다")
            return raw

        def let_in(self) -> bool:
            """팀에게 열어 두었을 때는 열쇠가 든 링크로 들어온 브라우저만 허용."""
            if not key and not self.headers.get("Cf-Ray"):          # 열쇠 없이 켠 식당은 바깥 주소로 온 손님 차단
                return True
            if key and share.has_cookie(self.headers.get("Cookie") or "", key):
                return True
            opened = share.unlock(self.path, key) if key and self.command == "GET" else None
            if opened:
                self.send_response(302)
                self.send_header("Location", opened[0])
                self.send_header("Set-Cookie", opened[1])
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", "0")
                self.end_headers()
            else:
                self.close_connection = True
                self.send(403, share.CLOSED.encode(), "text/html; charset=utf-8")
            return False

        def do_GET(self) -> None:
            if not self.let_in():
                return
            url = urlsplit(self.path)
            try:
                if url.path in ("/", "/index.html"):
                    self.send(200, (STATIC / "index.html").read_bytes(), "text/html; charset=utf-8")
                elif url.path == "/notes":
                    self.send(200, (STATIC / "notes.html").read_bytes(), "text/html; charset=utf-8")
                elif url.path == "/cooking.js":                                      # 조리 동작
                    self.send(200, (STATIC / "cooking.js").read_bytes(), FILES["vendor"][".js"])
                elif url.path == "/sound.js" and (STATIC / "sound.js").is_file():    # 효과음
                    self.send(200, (STATIC / "sound.js").read_bytes(), "application/javascript; charset=utf-8")
                elif (found := re.fullmatch(r"/(vendor|models|sounds)/[\w-][\w.-]*(\.\w+)", url.path)) and found[2] in FILES[found[1]] and (STATIC / url.path[1:]).is_file():
                    file, kind = STATIC / url.path[1:], FILES[found[1]][found[2]]
                    made = formatdate(file.stat().st_mtime, usegmt=True)
                    if found[1] == "vendor":
                        self.send(200, file.read_bytes(), kind, "max-age=86400")
                    elif self.headers.get("If-Modified-Since") == made:      # 모델과 소리는 수정 즉시 바뀌도록 매번 확인, 그대로면 재전송 생략
                        self.send(304, b"", kind, "no-cache", made)
                    else:
                        self.send(200, file.read_bytes(), kind, "no-cache", made)
                elif url.path == "/favicon.ico":
                    self.send(204, b"", "image/x-icon", "max-age=86400")
                elif url.path == "/api/meta":
                    self.reply({"ai": place.settings.model if place.keeper.llm else "", "where": place.settings.where, "dishes": [d.public() for d in place.menu.values()]})
                elif url.path == "/api/metrics":
                    self.reply(place.metrics.summary())
                elif url.path == "/api/recipe":                                      # 영수증 뒷면
                    dish = place.menu.get(int(parse_qs(url.query).get("dish", ["0"])[0]))
                    if dish:
                        place.metrics.inc("recipe_views")
                    self.reply(dish.recipe if dish else {"error": "없는 요리"}, 200 if dish else 404)
                elif url.path == "/api/receipts":
                    self.reply(place.receipts(self.guest_name(parse_qs(url.query).get("guest", [""])[0])))
                else:
                    self.reply({"error": "없는 경로"}, 404)
            except ValueError as error:
                self.reply({"error": str(error)}, 400)

        def do_POST(self) -> None:
            if not self.let_in():
                return
            action = actions.get(urlsplit(self.path).path)
            if action is None:
                self.reply({"error": "없는 경로"}, 404)
                return
            try:
                if "application/json" not in (self.headers.get("Content-Type") or ""):
                    raise ValueError("JSON으로 보내야 한다")      # 다른 사이트의 몰래 호출 방지
                size = int(self.headers.get("Content-Length") or 0)
                if not 0 < size <= 20_000:
                    raise ValueError("보낸 내용이 비었거나 너무 길다")
                body = json.loads(self.rfile.read(size))
                if not isinstance(body, dict):
                    raise ValueError("칸이 있는 JSON으로 보내야 한다")
                self.reply(action(self.guest_name(str(body.get("guest", ""))), body))
            except LookupError as error:
                self.reply({"error": str(error)}, 410)
            except (ValueError, KeyError, TypeError, OverflowError) as error:
                self.reply({"error": str(error)}, 400)
            except Exception as error:  # 화면이 멈추지 않게 까닭만 알리고 서버는 계속 실행
                print(f"{datetime.now():%H:%M:%S} 오류 {type(error).__name__}: {error}", flush=True)
                self.reply({"error": "주방에 문제가 생겼다"}, 500)

    return Handler


def keep_open(port: int, shared: bool, trace_log: bool = False) -> None:
    """저장할 때마다 식당 재시작. 바깥 링크는 처음 한 번만 생성."""
    key, tunnel = share.new_key() if shared else "", None

    def opened() -> bool:
        nonlocal tunnel
        if not shared:
            return True
        if not share.locked(port):
            return False
        if tunnel is None or tunnel.poll() is not None:          # 인터넷이 끊겨 주소가 닫혔으면 새로 생성 (링크 변경)
            tunnel = share.open_door(port, key)
        elif tunnel.words:
            print(f"다시 열었습니다. 링크는 그대로입니다.\n{tunnel.words}", flush=True)
        return True

    command = [sys.executable, __file__, "--port", str(port), "--inside"]
    if trace_log:
        command.append("--trace-log")
    try:
        watch.run(command, {**os.environ, share.KEY_ENV: key}, opened)
    finally:
        if tunnel:
            tunnel.terminate()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="오늘의 기분 식당")
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--share", action="store_true", help="팀이 함께 들어올 링크를 만든다")
    parser.add_argument("--watch", action="store_true", help="코드나 데이터를 저장하면 저절로 다시 켠다")
    parser.add_argument("--trace-log", action="store_true", help="주방 뒤편의 단계별 기록을 store/traces에 남긴다")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)        # watch가 켠 식당 표시. 이 옵션을 모르는 옛 브랜치는 실행 실패 (열쇠 없이 바깥에 열리는 것 방지)
    return parser


def main() -> None:
    options = build_parser().parse_args()
    if options.watch:
        keep_open(options.port, options.share, options.trace_log)
        return
    if options.inside:
        signal.signal(signal.SIGTERM, signal.default_int_handler)       # watch의 종료 요청 시 벡터DB를 닫고 종료
    settings = config.load()
    print("재료를 꺼내는 중입니다. 처음 한 번은 모델을 받느라 몇 분 걸립니다.", flush=True)
    place = Restaurant(settings, trace_log=True if options.trace_log else None, seed_board=True)
    print(f"요리 {len(place.menu)}개, 주인장 AI: {settings.model if settings.has_llm else '없음 (.env에 키를 적거나 LM Studio에 모델을 올리면 켜집니다)'}", flush=True)
    if place.tracer.enabled:
        print(f"단계별 기록 저장 켜짐: {place.tracer.folder}", flush=True)
    print(f"문을 열었습니다. http://{HOST}:{options.port}/  (발표용 단골: http://{HOST}:{options.port}/?guest={demo.GUEST})", flush=True)
    key, tunnel = os.environ.get(share.KEY_ENV, "") if options.inside else share.new_key() if options.share else "", None
    try:
        door = Door((HOST, options.port), make_handler(place, key))
        tunnel = share.open_door(options.port, key) if options.share else None
        door.serve_forever()
    except KeyboardInterrupt:
        print("문을 닫습니다.")
    finally:
        if tunnel:
            tunnel.terminate()
        place.store.close()


if __name__ == "__main__":
    main()
