"""주인장 AI. 벡터 검색이 찾은 후보를 보고 내기, 되묻기, 거절, 다시 찾기 중 하나를 고른다.

모델은 후보에 없는 요리를 고를 수 없다. 코드가 번호와 문장을 다시 검사하고, 어긋나면 점수 규칙으로 돌아간다.
손님이 적는 '오늘의 한 줄'은 보내지 않는다. 보내는 것은 손님이 건넨 말 한 줄과 후보 목록뿐이다.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV_FILE = ROOT.parent / ".env"
MODEL = "gemini-3.5-flash-lite"
TIMEOUT = 15

SYSTEM = """너는 눈 오는 밤 작은 식당의 말수 적은 곰 주인장이다. 손님이 오늘 하루를 한 줄로 말한다.
메뉴판은 없다. 너는 후보 요리 중 하나를 골라 말없이 만들어 준다.

action을 하나 고른다.
- serve: 하루나 기분, 몸 상태 이야기다. candidates 중 하나의 dish_id를 고른다.
- ask: 무슨 날인지 정말 알 수 없을 때만 고른다. 상황 없이 "그냥 그래", "모르겠다", "흠", "미안해"만 온 경우다. asked가 true면 ask를 고르지 말고 serve한다.
- decline: 하루 이야기가 아니라 무언가를 해 달라는 요청(계산, 번역, 코드 작성, 시세 질문)이거나 의미 없는 글자다. "밤새 코딩했다"처럼 오늘 한 일을 말한 것은 serve다.
- search: 후보 중 어울리는 요리가 정말 없을 때만, 손님 말을 "어떤 날"로 바꾼 query로 한 번 더 찾는다. can_search가 false면 고르지 않는다.
- suggest: 손님이 밥은 싫다고 하고, suggestion이 손님 말에 맞을 때만 고른다.
- care: 스스로를 해치거나 삶을 끝내고 싶다는 뜻이 보이면 고른다.

고르는 기준.
- 부정문을 뒤집지 마라. "화 안 났어"는 화난 날이 아니다.
- 화나고 억울한 날은 매운 요리, 힘이 빠지거나 일이 안 된 날은 따뜻하고 부드러운 요리, 사람이나 집이 그리운 날은 익숙한 찌개, 속이 안 좋을 때만 순두부찌개, 좋은 일이 있는 날은 고기나 단 것, 끼니를 거른 날은 한 그릇 밥, 더운 날은 차가운 것, 춥거나 젖은 날은 따뜻한 국물이다.
- suits에 요리와 날을 잇는 까닭(풍습, 먹는 상황)이 적힌 요리는 그 일이 손님 말에 실제로 있을 때 먼저 고른다. 없는 일을 붙여 억지로 잇지 않는다.
- recent에 있는 요리는 다른 후보가 어울리면 피한다.

쓰는 말.
- event: 손님 말에서 실제로 있었던 일이나 기분을 "~한 날" 꼴로, 12자 안쪽. 예: 우산 잃어버린 날, 늦잠 잔 날. 손님이 하지 않은 일을 지어내지 않는다.
- line: 요리를 내며 하는 한마디. 존댓말, 35자 안쪽 한 문장. 음식이 기분을 고치거나 풀어 준다고 말하지 않는다. 가르치거나 위로를 늘어놓지 않는다. 예: "…우산 없이 오셨군요. 천천히 드세요." 예시를 그대로 쓰지 말고 손님 말에 맞춘다. suits에 까닭이 있으면 한마디에 짧게 넣어도 된다.
- ask이면 question에 짧은 되물음을 존댓말로 적는다. 감정을 캐묻지 않는다. 예: "…오늘 무슨 일이 있었나요?"
"""

SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "action": {"type": "STRING", "enum": ["serve", "ask", "decline", "search", "suggest", "care"]},
        "dish_id": {"type": "INTEGER"},
        "query": {"type": "STRING"},
        "event": {"type": "STRING"},
        "line": {"type": "STRING"},
        "question": {"type": "STRING"},
    },
    "required": ["action"],
}

# 음식이 기분을 고친다고 말하는 문장은 막는다.
CLAIM = re.compile(r"고쳐|풀어\s*(드|줄|준)|풀릴|낫게|나아질|치유|힐링|달래|위로해\s*드")


class KeeperError(RuntimeError):
    pass


def api_key() -> str | None:
    if os.environ.get("KEEPER_OFF"):
        return None
    key = os.environ.get("GEMINI_API_KEY")
    if key:
        return key.strip()
    values = {}
    if ENV_FILE.is_file():
        for raw in ENV_FILE.read_text(encoding="utf-8").splitlines():
            if "=" in raw and not raw.lstrip().startswith("#"):
                name, value = raw.split("=", 1)
                values[name.strip()] = value.strip().strip('"')
    if values.get("GEMINI_API_KEY"):
        return values["GEMINI_API_KEY"]
    path = os.environ.get("GEMINI_API_KEY_FILE") or values.get("GEMINI_API_KEY_FILE")
    if path:
        file = Path(path).expanduser()
        if file.is_file():
            return file.read_text(encoding="utf-8").strip()
    return None


def model_name() -> str:
    return os.environ.get("GEMINI_MODEL", MODEL)


def ask_model(payload: dict) -> dict:
    key = api_key()
    if not key:
        raise KeeperError("no key")
    body = {
        "systemInstruction": {"parts": [{"text": SYSTEM}]},
        "contents": [{"role": "user", "parts": [{"text": json.dumps(payload, ensure_ascii=False)}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseSchema": SCHEMA,
            "temperature": 0.5,
        },
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name()}:generateContent"
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        raise KeeperError(f"call failed: {type(error).__name__}") from error
    try:
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)
    except (KeyError, IndexError, json.JSONDecodeError) as error:
        raise KeeperError("bad answer") from error


def clean_event(event: str | None) -> str:
    event = " ".join((event or "").split()).strip(" .,'\"")
    if not event or len(event) > 16 or CLAIM.search(event):
        return ""
    if not event.endswith("날"):
        return ""
    return event


def clean_line(line: str | None) -> str:
    line = " ".join((line or "").split()).strip()
    if not line or len(line) > 60 or CLAIM.search(line):
        return ""
    return line


def clean_question(question: str | None) -> str:
    question = " ".join((question or "").split()).strip()
    if not question or len(question) > 60:
        return ""
    return question
