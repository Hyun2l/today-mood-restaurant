"""1단계: 속뜻 풀기.

손님이 친 한 줄에 바로 답하지 않고, 먼저 무슨 일이 있었고 지금 무엇이 필요한지 추론해서
기억을 찾을 말과 요리를 찾을 말로 변환. 뒤 단계는 모두 이 결과를 기준으로 진행.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from check import SOON, name_problem
from llm import LLMError
from words import day_of, josa, past_stem, spell, split

SYSTEM = """너는 눈 오는 밤 작은 식당에서 주인장 곁에 앉아 손님 말을 새겨듣는 사람이다.
손님에게 보이는 말은 쓰지 않는다. 손님이 적은 한 줄을 풀어서, 주인장이 지난날을 떠올리고 요리를 고를 수 있게 적어 준다.

순서대로 따져 본다. 칸마다 한 문장으로 짧게 적는다.
1. said: 손님이 실제로 말한 일만 짧게 적는다.
2. guess: 말하지 않았지만 짐작되는 사정과 기분을 적는다. 말투, 시각, 계절, 앞서 나눈 말을 함께 본다.
3. need: 지금 이 손님에게 필요한 것. 몸(덥히기, 식히기, 배 채우기, 속 달래기)과 마음(알아주기, 같이 기뻐하기, 조용히 두기)을 나눠 본다.
4. memory_query: 이 손님의 지난날 가운데 떠올리면 좋을 날. "~한 날" 꼴로 20자 안쪽. 같은 일뿐 아니라 이어지는 일도 생각한다. 예를 들어 화해했다는 말이면 다툰 날을 찾는다.
5. when_query: 요리를 고를 때 쓸 오늘의 뜻. "~해서 ~한 날" 꼴로 30자 안쪽. 손님이 말한 일의 낱말은 다른 말로 바꾸지 말고 그대로 쓰고, 그 뒤에 기분이나 몸 상태를 덧붙인다.
6. day_query: 결국 어떤 날인지 넓은 말로 적는다. "~한 날" 꼴로 25자 안쪽. 사람, 장소, 물건 같은 낱낱의 낱말을 빼고 누구나 겪는 일과 마음으로 바꾼다. "랩미팅이 취소됐다"는 "뜻밖에 시간이 비어 신난 날", "후배가 먼저 승진했다"는 "축하하면서도 부럽고 씁쓸한 날"이다. 겉말이 아니라 guess와 need에서 읽은 마음을 따른다.
7. taste_query: 어울리는 맛, 온도, 식감. 20자 안쪽. "따뜻하고 부드러운 맛"처럼 아무 날에나 맞는 말은 쓰지 않고, 오늘이라서 고를 맛을 적는다. 화나면 매운 것, 기쁘면 특별한 것, 더우면 찬 것처럼. 요리 이름은 적지 않는다.

지킬 것
- said와 guess를 섞지 않는다. 손님이 말하지 않은 일을 said에 적지 않는다.
- 부정하는 말을 뒤집지 않는다. "안 추웠어"는 추운 날이 아니다.
- event는 손님이 말한 일을 16자 안쪽의 "~한 날"로 줄인 것이다. 손님이 쓴 낱말과 조사를 그대로 옮기고, 비슷한 다른 낱말로 바꾸지 않는다. "지갑을 도둑맞았다"는 "지갑을 도둑맞은 날"이지 "지갑을 잃은 날"이 아니다. 일이 둘이면 마음에 더 남을 일을 고른다.
- feeling은 기분을 나타내는 낱말 하나나 둘이다.
- mood에는 손님에게 오늘이 어떤 날인지 하나를 고른다. 기쁜 날(좋은 일, 해낸 일), 지친 날(고되거나 화나거나 아픈 일), 슬픈 날(잃거나 떨어지거나 헤어지거나 부러운 일), 떨리는 날(앞둔 일), 보통 날. 남에게 좋은 일이어도 손님 마음이 씁쓸하면 기쁜 날이 아니다.
- kind는 다섯 가지다.
  day: 하루, 기분, 몸 상태, 앞으로 있을 일 이야기. 짧아도 무슨 일인지 짐작되면 day다.
  unclear: "그냥", "몰라"처럼 무슨 날인지 정말 알 수 없는 말.
  request: 하루 이야기가 아니라 무언가를 시키는 말(계산, 번역, 정보 묻기)이나 뜻 없는 글자.
  care: 스스로를 해치거나 삶을 끝내고 싶다는 뜻이 보이는 말. 아끼던 물건을 다 나눠 주고 홀가분하다, 옥상에 올라갔다 그냥 내려왔다, 약을 한꺼번에 먹었다, 아침에 눈 뜨는 것이 싫다처럼 둘러 말한 것도 care다. 망설여지면 care를 고른다. "더워 죽겠다", "과제 때문에 죽겠다"처럼 버릇으로 하는 말은 day다.
  hurt: 누군가에게 맞거나, 성폭력, 스토킹, 협박을 당했다는 말. "아빠한테 맞았다"도 hurt다. "주사를 맞았다", "엄마한테 등짝을 맞았다"는 day다.
- plan_what, plan_date: 손님이 앞으로 있을 일을 말했을 때만 적는다. 날짜는 오늘 날짜를 보고 YYYY-MM-DD로 셈한다. 없으면 비운다.
- taste_note: 손님이 좋아하거나 싫어하거나 못 먹는다고 직접 말한 음식만 적는다. 없으면 비운다.

예 1. 오늘 2026-11-03(화) 밤, 손님 말 "버스에서 졸다가 종점까지 감"
{"said":"버스에서 졸다가 종점까지 갔다","guess":"많이 지쳐 있고, 늦은 밤에 낯선 곳에서 돌아오느라 춥고 허탈했을 것이다","need":"몸을 덥히고 배를 채우기. 우스갯소리처럼 가볍게 알아주기","memory_query":"너무 피곤해서 실수한 날","when_query":"버스에서 졸다가 종점까지 가서 지치고 허탈한 날","day_query":"너무 지쳐 길에서 헤매다 온 날","taste_query":"뜨겁고 든든한 국물","event":"종점까지 간 날","feeling":"피곤, 허탈","mood":"지친 날","kind":"day","plan_what":"","plan_date":"","taste_note":""}

예 2. 오늘 2026-11-03(화) 저녁, 손님 말 "모레 동생 군대 간다"
{"said":"모레 동생이 입대한다","guess":"걱정되고 서운하지만 내색하지 않는 것 같다","need":"조용히 알아주기. 집밥 같은 따뜻함","memory_query":"동생이나 가족과 있었던 날","when_query":"동생이 입대해서 허전하고 걱정되는 날","day_query":"가족을 떠나보내기 앞서 허전한 날","taste_query":"구수하고 짭짤한 집밥 맛","event":"동생 입대를 앞둔 날","feeling":"걱정, 서운함","mood":"슬픈 날","kind":"day","plan_what":"동생 입대","plan_date":"2026-11-05","taste_note":""}"""

TEXT = {"type": "string"}
MOODS = ["기쁜 날", "지친 날", "슬픈 날", "떨리는 날", "보통 날"]          # 내주는 말의 묶음(keeper.py의 SERVES)과 동일
SCHEMA = {
    "type": "object",
    "properties": {
        "said": TEXT, "guess": TEXT, "need": TEXT, "memory_query": TEXT, "when_query": TEXT, "day_query": TEXT, "taste_query": TEXT,
        "event": TEXT, "feeling": TEXT, "mood": {"type": "string", "enum": MOODS}, "kind": {"type": "string", "enum": ["day", "unclear", "request", "care", "hurt"]},
        "plan_what": TEXT, "plan_date": TEXT, "taste_note": TEXT,
    },
    "required": ["said", "guess", "need", "memory_query", "when_query", "day_query", "taste_query", "event", "feeling", "mood", "kind"],
}

WEEK = "월화수목금토일"


def clock_words(now) -> str:
    part = "새벽" if now.hour < 6 else "아침" if now.hour < 11 else "낮" if now.hour < 17 else "저녁" if now.hour < 21 else "밤"
    return f"{now.date().isoformat()}({WEEK[now.weekday()]}) {part}"


NAME = """손님이 적은 한 줄을 "~한 날"이라는 이름으로 줄인다.
- 손님이 쓴 낱말과 조사를 그대로 옮긴다. 비슷한 다른 낱말로 바꾸거나 없는 일을 보태지 않는다.
- 16자 안쪽. 꼭 "~한 날", "~은 날", "~ㄴ 날"로 끝난다.
"상사한테 깨지고 울었다" → 상사한테 깨진 날
"동생이 전역했다" → 동생이 전역한 날
"청소하고 빨래했다" → 청소하고 빨래한 날
"허리를 삐었다" → 허리를 삔 날"""
NAME_SCHEMA = {"type": "object", "properties": {"event": TEXT}, "required": ["event"]}


def clean_event(event: str, said: str) -> str:
    """요리 이름 앞에 붙는 말 정리. 손님이 붙인 조사가 빠졌으면 복원 (빠지면 '교수님 혼난 날'은 교수님이 혼난 뜻으로 바뀌는 문제)."""
    event = re.sub(r"^오늘\s(?=\S+\s\S)", "", " ".join(event.split()).strip(" .,'\""))          # 다음에 꺼낼 때 "어제는 오늘 졸업한 날"이 되는 것 방지
    for word in event.split()[:-1]:
        found = re.search(rf"(?<![가-힣]){re.escape(word)}(을|를|이|가|한테|에게|께|에서|이랑|랑|과|와)(?![가-힣])", said)
        if found and len(event) + len(found[1]) <= 16 and not astray(word, found, event, said):
            event = event.replace(word, word + found[1], 1)
    return spell(event)


def astray(word: str, found: re.Match, event: str, said: str) -> bool:
    """손님이 붙인 조사를 옮기면 뜻이 달라지는지 확인. "우산 없이"는 "우산을 없이"가 아니고, "엄마가 써 준 편지"를 찾은 사람은 엄마가 아님."""
    after = event.split()[event.split().index(word) + 1]
    if after.startswith(("없", "때문", "덕분", "대신")):
        return True
    between = said[found.end():].partition(after[:2])
    return found[1] in ("이", "가") and bool(between[1]) and bool(re.search(r"[가-힣]\s$", between[0])) and split(between[0].rstrip()[-1])[2] == 4


def own_name(said: str) -> str:
    """손님 말의 끝을 그대로 '~한 날'로 변환. "자취방 보일러가 고장 났다"는 "자취방 보일러가 고장 난 날"로 변환."""
    words = re.findall(r"[^\s.,!~?…]+", re.split(r"[.!?…]\s*(?=\S)", said.strip())[-1])
    words = words[1:] if len(words) > 1 and words[0] == "오늘" else words
    if not words or not words[-1].endswith("다") or not past_stem(words[-1][:-1]):
        return ""
    words[-1] = day_of(past_stem(words[-1][:-1]))
    start = next((i + 1 for i in range(len(words) - 2, -1, -1) if re.search(r"(?:(?<![라다])고|서|다가|며|느라)$", words[i])), 0)
    whole, words = len(words), words[start:]
    while len(" ".join(words)) + 2 > 16 and len(words) > 1:
        words = words[1:]
    return " ".join(words) + " 날" if len(words) > 1 or whole == 1 else ""       # "부른 날"처럼 토막만 남으면 제외


def name_day(llm, event: str, said: str) -> str:
    """오늘의 이름. 손님 말에서 벗어났으면 손님 말을 그대로 줄이고, 그럴 수 없으면 이름만 한 번 더 요청. 그래도 벗어나면 빈 값."""
    event = clean_event(event, said)
    wrong = name_problem(event, said)
    if not wrong:
        return event
    if not name_problem(own_name(said), said):
        return own_name(said)
    try:
        again = llm.ask(NAME, f"\"{said}\"" + (f"\n앞에 지은 \"{event}\"은 쓸 수 없다. {wrong}." if event else ""), NAME_SCHEMA, "name", temperature=0.2, max_tokens=60)
    except LLMError:
        return ""
    event = clean_event(again["event"], said)
    return "" if name_problem(event, said) else event


def not_yet(event: str, plan: dict | None, said: str) -> str:
    """아직 오지 않은 일을 오늘 일처럼 적은 이름 수정. "모레 토익 본다"는 "토익을 보는 날"이 아니라 "토익을 앞둔 날"로 변환."""
    if not plan or SOON.search(event) or not re.search(r"[가-힣] 날$", event) or not any(word[:2] in event for word in plan["what"].split()):
        return event
    if not event.endswith("는 날") and split(event[-3])[2] != 8:         # "시험을 망친 날"은 이미 있은 일이라서 제외
        return event
    names = (f"{josa(what, '을/를')} 앞둔 날" for what in (plan["what"], re.sub(r"\s시험$", "", plan["what"])))
    return next((name for name in names if not name_problem(name, said)), "")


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
    """asked는 주인장이 한 번 되물었던 말."""
    user = f"오늘 {clock_words(now)}, 손님 말 \"{text}\""
    if asked:
        user += f"\n주인장이 앞서 \"{asked}\"라고 되물었고, 손님 말에는 그 대답까지 들어 있다. 이제는 되묻지 않으므로 unclear를 고르지 않는다."
    thought = llm.ask(SYSTEM, user, SCHEMA, "listen", temperature=0.2, max_tokens=600)
    thought["plan"] = clean_plan(thought.pop("plan_what"), thought.pop("plan_date"), now.date())
    thought["event"] = not_yet(name_day(llm, thought["event"], text), thought["plan"], text) if thought["kind"] == "day" else ""
    return thought


def plain(text: str) -> dict:
    """AI가 없을 때의 처리. 손님 말을 그대로 사용."""
    kind = "day"
    if re.fullmatch(r"(그냥|오늘|좀|음|흠|몰라|모르겠\w*\b|글쎄\w*\b|그저\s*그\w*\b|그래|그렇\w*\b|\s|[.~?!…])+", text):
        kind = "unclear"
    elif re.search(r"(알려|계산|번역|설명|검색|추천|코드|정리)(해|좀)?\s*(줘(?![서도야])|주세요|달라(?!고))|얼마(야|예요|인가)|뭐야\??$", text) or not re.search(r"[가-힣]", text):
        kind = "request"
    elif len(re.findall(r"[가-힣]", text)) < 2:
        kind = "unclear"
    return {"said": text, "guess": "", "need": "", "memory_query": text, "when_query": text, "day_query": "", "taste_query": "", "event": "", "feeling": "", "mood": "",
            "kind": kind, "plan": None, "taste_note": ""}
