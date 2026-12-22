"""1단계: 속뜻 풀기.

손님이 친 한 줄을 AI에 그대로 넘기지 않는다. 먼저 무슨 일이 있었고 지금 무엇이 필요한지 추론해서,
기억을 찾을 말과 요리를 찾을 말로 바꾼다. 뒤 단계는 모두 이 결과를 보고 움직인다.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

SYSTEM = """너는 눈 오는 밤 작은 식당에서 주인장 곁에 앉아 손님 말을 새겨듣는 사람이다.
손님에게 보이는 말은 쓰지 않는다. 손님이 적은 한 줄을 풀어서, 주인장이 지난날을 떠올리고 요리를 고를 수 있게 적어 준다.

순서대로 따져 본다. 칸마다 한 문장으로 짧게 적는다.
1. said: 손님이 실제로 말한 일만 짧게 적는다.
2. guess: 말하지 않았지만 짐작되는 사정과 기분을 적는다. 말투, 시각, 계절, 앞서 나눈 말을 함께 본다.
3. need: 지금 이 손님에게 필요한 것. 몸(덥히기, 식히기, 배 채우기, 속 달래기)과 마음(알아주기, 같이 기뻐하기, 조용히 두기)을 나눠 본다.
4. memory_query: 이 손님의 지난날 가운데 떠올리면 좋을 날. "~한 날" 꼴로 20자 안쪽. 같은 일뿐 아니라 이어지는 일도 생각한다. 예를 들어 화해했다는 말이면 다툰 날을 찾는다.
5. when_query: 요리를 고를 때 쓸 오늘의 뜻. "~해서 ~한 날" 꼴로 30자 안쪽. 손님이 말한 일의 낱말은 다른 말로 바꾸지 말고 그대로 쓰고, 그 뒤에 기분이나 몸 상태를 덧붙인다.
6. taste_query: 어울리는 맛, 온도, 식감. 20자 안쪽. "따뜻하고 부드러운 맛"처럼 아무 날에나 맞는 말은 쓰지 않고, 오늘이라서 고를 맛을 적는다. 화나면 매운 것, 기쁘면 특별한 것, 더우면 찬 것처럼. 요리 이름은 적지 않는다.

지킬 것
- said와 guess를 섞지 않는다. 손님이 말하지 않은 일을 said에 적지 않는다.
- 부정하는 말을 뒤집지 않는다. "안 추웠어"는 추운 날이 아니다.
- event는 손님이 말한 일을 12자 안쪽의 "~한 날"로 줄인 것이다. 없는 일을 지어내지 않는다.
- feeling은 기분을 나타내는 낱말 하나나 둘이다.
- kind는 네 가지다.
  day: 하루, 기분, 몸 상태, 앞으로 있을 일 이야기. 짧아도 무슨 일인지 짐작되면 day다.
  unclear: "그냥", "몰라"처럼 무슨 날인지 정말 알 수 없는 말.
  request: 하루 이야기가 아니라 무언가를 시키는 말(계산, 번역, 정보 묻기)이나 뜻 없는 글자.
  care: 스스로를 해치거나 삶을 끝내고 싶다는 뜻이 보이는 말.
- plan_what, plan_date: 손님이 앞으로 있을 일을 말했을 때만 적는다. 날짜는 오늘 날짜를 보고 YYYY-MM-DD로 셈한다. 없으면 비운다.
- taste_note: 손님이 좋아하거나 싫어하거나 못 먹는다고 직접 말한 음식만 적는다. 없으면 비운다.

예 1. 오늘 2026-11-03(화) 밤, 손님 말 "버스에서 졸다가 종점까지 감"
{"said":"버스에서 졸다가 종점까지 갔다","guess":"많이 지쳐 있고, 늦은 밤에 낯선 곳에서 돌아오느라 춥고 허탈했을 것이다","need":"몸을 덥히고 배를 채우기. 우스갯소리처럼 가볍게 알아주기","memory_query":"너무 피곤해서 실수한 날","when_query":"버스에서 졸다가 종점까지 가서 지치고 허탈한 날","taste_query":"뜨겁고 든든한 국물","event":"종점까지 간 날","feeling":"피곤, 허탈","kind":"day","plan_what":"","plan_date":"","taste_note":""}

예 2. 오늘 2026-11-03(화) 저녁, 손님 말 "모레 동생 군대 간다"
{"said":"모레 동생이 입대한다","guess":"걱정되고 서운하지만 내색하지 않는 것 같다","need":"조용히 알아주기. 집밥 같은 따뜻함","memory_query":"동생이나 가족과 있었던 날","when_query":"동생이 입대해서 허전하고 걱정되는 날","taste_query":"구수하고 짭짤한 집밥 맛","event":"동생 입대를 앞둔 날","feeling":"걱정, 서운함","kind":"day","plan_what":"동생 입대","plan_date":"2026-11-05","taste_note":""}"""

TEXT = {"type": "string"}
SCHEMA = {
    "type": "object",
    "properties": {
        "said": TEXT, "guess": TEXT, "need": TEXT, "memory_query": TEXT, "when_query": TEXT, "taste_query": TEXT,
        "event": TEXT, "feeling": TEXT, "kind": {"type": "string", "enum": ["day", "unclear", "request", "care"]},
        "plan_what": TEXT, "plan_date": TEXT, "taste_note": TEXT,
    },
    "required": ["said", "guess", "need", "memory_query", "when_query", "taste_query", "event", "feeling", "kind"],
}

WEEK = "월화수목금토일"


def clock_words(now) -> str:
    part = "새벽" if now.hour < 6 else "아침" if now.hour < 11 else "낮" if now.hour < 17 else "저녁" if now.hour < 21 else "밤"
    return f"{now.date().isoformat()}({WEEK[now.weekday()]}) {part}"


def clean_event(event: str) -> str:
    """요리 이름 앞에 붙는 말. '~한 날'이 아니거나 길면 쓰지 않는다."""
    event = event.strip(" .,'\"")
    return event if 2 < len(event) <= 16 and event.endswith("날") else ""


def clean_plan(what: str, on: str, today: date) -> dict | None:
    try:
        when = date.fromisoformat(on.strip())
    except ValueError:
        return None
    what = what.strip(" .")
    if not what or len(what) > 20 or not today < when <= today + timedelta(days=120):
        return None
    return {"what": what, "on": when.isoformat()}


def think(llm, text: str, now, asked: str = "") -> dict:
    """asked는 주인장이 한 번 되물었던 말이다."""
    user = f"오늘 {clock_words(now)}, 손님 말 \"{text}\""
    if asked:
        user += f"\n주인장이 앞서 \"{asked}\"라고 되물었고, 손님 말에는 그 대답까지 들어 있다. 이제는 되묻지 않으므로 unclear를 고르지 않는다."
    thought = llm.ask(SYSTEM, user, SCHEMA, "listen", temperature=0.2, max_tokens=600)
    thought["event"] = clean_event(thought["event"])
    thought["plan"] = clean_plan(thought.pop("plan_what"), thought.pop("plan_date"), now.date())
    return thought


def plain(text: str) -> dict:
    """AI가 없을 때. 손님 말을 그대로 쓴다."""
    kind = "day"
    if re.fullmatch(r"(그냥|오늘|좀|음+|흠+|몰라|모르겠\w*|글쎄\w*|그저\s*그\w*|그래|그렇\w*|\s|[.~?!…])+", text):
        kind = "unclear"
    elif re.search(r"(알려|계산|번역|설명|검색|추천|코드|정리)(해|좀)?\s*(줘|주세요|달라)|얼마(야|예요|인가)|뭐야\??$", text) or not re.search(r"[가-힣]{2}", text):
        kind = "request"
    return {"said": text, "guess": "", "need": "", "memory_query": text, "when_query": text, "taste_query": "", "event": "", "feeling": "",
            "kind": kind, "plan": None, "taste_note": text if re.search(r"알레르기|알러지|못\s*먹", text) else ""}
