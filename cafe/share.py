"""식당을 팀에게 연다. python cafe/server.py --share

Cloudflare Quick Tunnel로 이 컴퓨터의 식당에 바깥 주소를 붙인다. 가입할 것이 없고, 끄면 주소도 사라진다.
주소에는 켤 때마다 새로 만드는 열쇠가 붙는다. 열쇠가 든 링크로 한 번 들어온 브라우저만 받는다.
"""

from __future__ import annotations

import hmac
import os
import re
import secrets
import subprocess
import sys
import urllib.error
import urllib.request
from http.cookies import CookieError, SimpleCookie
from threading import Thread
from urllib.parse import parse_qs, urlencode, urlsplit

COOKIE = "door"
KEY_ENV = "DINER_DOOR_KEY"          # 다시 켜도 같은 열쇠를 쓰도록 watch.py가 넘겨준다
CLOSED = "<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>오늘의 기분 식당</title><p style='font:18px sans-serif;padding:2em'>팀에서 받은 링크로 들어와 주세요."


def new_key() -> str:
    return secrets.token_urlsafe(12)


def same(given: str, key: str) -> bool:
    return hmac.compare_digest(given.encode(), key.encode())


def has_cookie(header: str, key: str) -> bool:
    try:
        cookie = SimpleCookie(header).get(COOKIE)
    except CookieError:
        return False
    return bool(cookie) and same(cookie.value, key)


def unlock(path: str, key: str) -> tuple[str, str] | None:
    """열쇠가 든 링크면 (열쇠를 뺀 주소, 브라우저에 맡길 쿠키)를 돌려준다."""
    url = urlsplit(path)
    query = parse_qs(url.query)
    if not same(query.pop("key", [""])[0], key):
        return None
    rest = urlencode(query, doseq=True)
    return "/" + url.path.lstrip("/\\") + (f"?{rest}" if rest else ""), f"{COOKIE}={key}; Path=/; Max-Age=2592000; HttpOnly; Secure; SameSite=Lax"


def locked(port: int) -> bool:
    """식당이 켜졌고, 열쇠 없이는 못 들어오는가. 이걸 보고 나서 바깥 주소를 붙인다."""
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=2).close()
    except urllib.error.HTTPError as error:
        return error.code == 403
    except OSError:
        pass
    return False


def open_door(port: int, key: str) -> subprocess.Popen:
    """바깥 주소를 받아 링크를 알린다. 켜 둔 동안 맥이 잠들지 않게 한다."""
    try:
        tunnel = subprocess.Popen(["cloudflared", "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{port}"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, errors="replace")
    except FileNotFoundError:
        raise SystemExit("cloudflared가 없습니다. 맥에서는 brew install cloudflared 로 받습니다.") from None
    tunnel.words = ""
    if sys.platform == "darwin":
        subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])

    def listen() -> None:
        address = ""
        for line in tunnel.stderr:
            found = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line)
            if found and not address:
                address = found[0]
                tunnel.words = f"팀에게 보낼 링크: {address}/?key={key}\n쪽지를 읽고 붙이는 곳: {address}/notes?key={key}\n처음 1분은 링크가 안 열릴 수 있습니다. 이 창을 닫으면 링크도 닫힙니다."
                print(tunnel.words, flush=True)
        print("바깥 주소가 닫혔습니다." if address else "바깥 주소를 받지 못했습니다. 인터넷을 확인하고 다시 켜 주세요.", flush=True)

    Thread(target=listen, daemon=True).start()
    return tunnel
