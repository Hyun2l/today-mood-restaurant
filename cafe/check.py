"""주인장 말 검사. AI가 쓴 말은 손님에게 나가기 전에 모두 여기를 지난다."""

from __future__ import annotations

import re

from words import honored, join, past_stem, split

LONGEST = 42
LINK = 0.49          # 뜻이 이만큼 가까우면 그날 일을 말한 것으로 본다. 직접 쓴 41문장으로 재서 정했다(docs/실험.md)
# 기분이나 마음을 고친다는 말만 막는다. "속을 달래세요", "몸부터 녹이세요"는 몸 이야기라 괜찮다
CLAIM = re.compile(r"(?:기분|마음|슬픔|우울|피로|스트레스|시름)[가-힣]*\s*(?:\w{1,3}\s*)?(?:풀|달래|달랠|녹|낫|나아|가벼워|고쳐|좋아질)|고쳐\s*(?:드|줄|준)|치유|힐링|위로(?:해|가\s*되)|괜찮아질|나아질")
CHEER = re.compile(r"힘내|힘\s*내|파이팅|화이팅|응원|할\s*수\s*있|포기하지|긍정|소중한|시길\s*바|기를\s*바|셨으면\s*(합|좋)")
ASKING = re.compile(r"\?|(습니까|ㅂ니까|나요|까요|가요|는지요|은가요|래요)[\s.…]*$")
POLITE = re.compile(r"(요|니다|십시오)$")
EXACT = re.compile(r"어제|그저께|\d+일 전|지난주|\d+주 전|지난달|\d+달 전|작년|일주일 전|며칠 전")
VAGUE = re.compile(r"지난번|저번|그때|그날|전에도|전에는|지난날|옛날|예전|(?:(?<!오)늘|항상|매번|언제나)(?=\s.*셨)")


# 손님이 한 말에 없어도 되는 낱말. 높임말과 때, 이어 주는 말뿐이다
PLAIN = re.compile(r"^(?:오늘|하루|종일|내내|정말|하[셨신시는던]|하고|했|있[으었는던]|계[시셨신]|없[으었는던]|되[셨신]|그러|그런|그랬|이런|이렇|같[은았으]|이[셨시]|이군요|에도|또|날)")
HONOR = {"드시": "먹마", "드셨": "먹마", "드신": "먹마", "주무": "자잤잠", "편찮": "아", "말씀": "말", "혼자": "나혼", "댁에": "집", "받은": "주줬", "받으": "주줬"}
AHEAD = re.compile(r"내일|모레|글피|다음|이따|곧|앞두|앞둔|예정|할\s*거|해야|주말|\d+일")
ENDING = "셨신시으은을를었았였이가다던지고는도만에와과군의서써어아"


def _parts(letter: str) -> tuple[int, int]:
    return split(letter)[:2]


def _same_start(a: str, b: str) -> bool:
    """받침과 줄임만 다른 글자인가. 치-친-쳤, 쓰-썼, 떨-떨."""
    (x, i), (y, j) = _parts(a), _parts(b)
    return x == y and (i == j or {i, j} <= {0, 4, 6, 18, 20} or {i, j} <= {8, 9, 13, 14})


def same_word(a: str, b: str) -> bool:
    """활용만 다른 같은 낱말인가. 망친-망쳤다는 같고, 놓친-망쳤다는 다르다."""
    if a[:2] == b[:2]:
        return True
    if not _same_start(a[0], b[0]):
        return False
    if len(a) == 1 or len(b) == 1:
        return True
    return _same_start(a[1], b[1]) or _parts(a[1])[0] == _parts(b[1])[0] or (a[1] in ENDING and b[1] in ENDING)


def foreign(text: str, said: str) -> str:
    """손님이 하지 않은 말 가운데 첫 낱말. 모두 손님 말에 있으면 빈 글자다."""
    own = re.findall(r"[가-힣]+", said)
    for word in re.findall(r"[가-힣]{2,}", text):
        if PLAIN.match(word) or any(same_word(word, mine[i:]) for mine in own for i in range(max(1, len(mine) - 1))):       # '밤새웠다' 안의 '새우'도 손님 말이다
            continue
        bare = re.sub(r"(?:을|를|은|는|이|가|에|도|만|의|에서|에게|한테|까지)$", "", word)
        if bare and bare in said:
            continue
        if word[:2] in HONOR and any(mine[0] in HONOR[word[:2]] for mine in own):
            continue
        if word.startswith("앞두") or word.startswith("앞둔"):
            if AHEAD.search(said):
                continue
        return word
    return ""


def tidy(line: str) -> str:
    """군더더기를 걷고 주인장 말투의 시작을 맞춘다."""
    line = " ".join((line or "").split()).strip("\"'“”‘’` ")
    line = re.sub(r"^주인장\s*[:：]\s*", "", line)
    line = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF]", "", line).strip()
    line = line.lstrip(".…· ").strip()
    return f"…{line}" if line else ""


def pairs(text: str) -> set[str]:
    words = re.findall(r"[가-힣]{2,}", text)
    return {word[i:i + 2] for word in words for i in range(len(word) - 1)}


def linked(line: str, memory: dict, said: str = "", near=None) -> bool:
    """그날 있었던 일을 말한 것이 맞는가. 글자가 겹치거나(싸웠다-싸웠), 뜻이 가까우면(젖어서-젖었다) 맞다고 본다."""
    rest = VAGUE.sub("", EXACT.sub("", line)).strip("… ")
    facts = [part for name in ("event", "said", "diary", "dish", "what") for part in str(memory.get(name) or "").split(". ") if part.strip()]
    if pairs(rest) & pairs(" ".join([*facts, said])):
        return True
    return near is not None and bool(facts) and near(rest, facts) >= LINK


def problem(line: str, memory: dict | None = None, said: str = "", near=None) -> str:
    """쓸 수 없는 까닭을 돌려준다. 빈 글자면 내보내도 된다. near(말, [일, 일, …])는 뜻이 얼마나 가까운지 돌려주는 함수다."""
    if len(line) < 5:
        return "말이 비었다"
    if len(line) > LONGEST:
        return f"{LONGEST}자를 넘었다"
    if not re.search(r"[가-힣]", line) or re.search(r"[一-龥ぁ-んァ-ン]|[A-Za-z]{4,}", line):
        return "한국어가 아닌 글자가 섞였다"
    if CLAIM.search(line):
        return "음식이나 말이 기분을 고친다고 했다"
    if CHEER.search(line):
        return "힘내라거나 가르치는 말이다"
    if ASKING.search(line):
        return "묻는 말이다"
    if re.search(r"오니다|옵니다|나이다|사옵", line) or not all(POLITE.search(part) for part in re.split(r"[.!…]+\s*", line) if len(part) > 4 or part == line.strip("….! ")):
        return "말투가 다르다. '~습니다, ~지요, ~세요'로 끝낸다"
    times = EXACT.findall(line)
    if times or VAGUE.search(line):                       # 지난 일을 말했다면 정말 있었던 일이어야 한다
        if memory is None:
            return "떠올린 기억이 없는데 지난 일을 말했다"
        if any(word not in (memory["ago"], memory.get("when")) for word in times):
            return f"때가 틀렸다. 그날은 {memory['ago']}이다"
        if not linked(line, memory, said, near):
            return "그날 있었던 일과 이어지지 않는다"
    return ""


def is_now(said: str) -> bool:
    """'떨린다, 아프다'처럼 지금 일을 말했는가. ㅆ 받침이 하나라도 있으면 지난 일로 본다."""
    return bool(re.search(r"다[.!~\s]*$", said)) and "것 같" not in said and not any(split(c)[2] == 20 for c in re.findall(r"[가-힣]", said))


def others(line: str, said: str) -> bool:
    """손님이 아닌 이나 물건이 한 일을 말하고 있는가. '보일러 고장 났군요'는 높이지 않는다."""
    return bool(re.search(r"[가-힣](?:이|가)\s", line)) or any(name in line for name in re.findall(r"([가-힣]{2,})(?:이|가)(?![가-힣])", said))


def nameless(text: str, said: str) -> bool:
    """다른 이가 겪은 일인데 누구인지 빠졌는가. '강아지가 무지개다리를 건넜다'를 '무지개다리를 건너셨군요'로 되짚으면 손님 일이 된다."""
    words = re.findall(r"[가-힣]+", text)
    words = words[:-1] if words and words[-1] == "날" else words
    for who, rest in re.findall(r"(?<![가-힣])(?!내가|제가|네가|우리가|많이|같이|없이|깊이|높이|굳이|나란히)([가-힣]+?)(?:이|가|께서)\s+([^.!?…]+)", said):
        did = re.findall(r"[가-힣]+", rest)
        did = next((word for word in did if re.search(r"(?:다|(?<![라다])고|서|어|음|함)$", word)), did[-1] if did else "")
        if did and words and who not in text and any(same_word(words[-1][i:], did) for i in range(max(1, len(words[-1]) - 1))):
            return True
    return False


def politely(line: str, said: str) -> str:
    """AI가 자주 틀리는 활용만 고친다. 만들셨-만드셨, 떨어졌군요-떨어지셨군요, 내일 일이면 떨리셨군요-떨리시는군요."""
    line = re.sub(r"([가-힣])(?=셨|시는|시군)", lambda m: join(*split(m[1])[:2]) if split(m[1])[2] == 8 else m[1], line)
    last = (re.findall(r"[가-힣]+", said) or [""])[-1]
    found = re.search(r"([가-힣]+?)셨(군요|지요|네요)", line)
    if found and is_now(said) and same_word(found[1], last):
        line = line.replace(found[0], found[1] + ("시는" if len(last) > 1 and split(last[-2])[2] == 4 else "시") + found[2])
    if re.search(r"[셨계]|시는|시군|시지|드시", line) or others(line, said):
        return line
    found = re.search(r"([가-힣]+)(군요|지요|네요)[.…]*$", line)
    if found and past_stem(found[1]):
        return line.replace(found[0], honored(past_stem(found[1])) + found[2] + ".")
    if found and found[1].endswith("는") and len(found[1]) > 1 and split(found[1][-2])[2] == 0:
        return line.replace(found[0], found[1][:-1] + "시는" + found[2] + ".")
    return line


LOW = re.compile(r"(친구|동생|후배|조카|아들|딸|아이|애기|아기|강아지|고양이|개|버스|지하철|보일러|컴퓨터|노트북|핸드폰|휴대폰)(?:들)?(?:이|가)\s(?:[가-힣]+\s){0,3}?[가-힣]*(?:셨|시는|시군)")


def heard_problem(line: str, memory: dict | None = None, said: str = "", near=None) -> str:
    """알아주는 말을 쓸 수 없는 까닭. 손님이나 지난날에 없는 일을 보태면 안 된다."""
    wrong = problem(line, memory, said, near)
    if wrong:
        return wrong
    if len(line) > 28:
        return "28자를 넘었다"
    if not re.search(r"(군요|지요|네요)[.…]*$", line):
        return "'~하셨군요'나 '~하셨지요'로 끝나는 알아주는 말이 아니다"
    if LOW.search(line):
        return "손님이 아닌 이를 높였다"
    if memory is None and nameless(line, said):
        return "누구의 일인지 빠져서 손님이 겪은 일처럼 들린다"
    if re.search(r"것\s*같|같군요|같으시|나\s*봅니다|모양이", line):
        return "넘겨짚는 말이다. 들은 일을 그대로 말한다"
    if not re.search(r"[셨계]|시는|시군|시지|드시", line) and not others(line, said) and not re.search(r"(?:이|모레|내일)군요", line):
        return "손님이 한 일인데 높임말이 빠졌다"
    if re.search(r"(?:안|못)\s*하셨", line):
        return "나무라는 말로 들린다"
    facts = " ".join(str((memory or {}).get(name) or "") for name in ("event", "said", "diary", "dish", "what"))
    word = foreign(VAGUE.sub("", EXACT.sub("", line)) if memory else line, f"{said} {facts}")
    return f"손님이 하지 않은 말 '{word}'을 보탰다" if word else ""


def name_problem(event: str, said: str) -> str:
    """그날의 이름으로 쓸 수 없는 까닭. '~한 날' 꼴이고, 손님이 쓴 낱말로만 되어 있어야 한다."""
    if not event.endswith("날") or not 2 < len(event) <= 16:
        return "16자 안쪽의 '~한 날'이 아니다"
    before = event[:-1].rstrip()
    if not event.endswith("첫날") and (not re.search(r"[가-힣]$", before) or split(before[-1])[2] != 4):
        return "'~한 날'로 끝나지 않는다"
    if nameless(event, said):
        return "누구의 일인지 빠졌다"
    word = foreign(before, said)
    return f"손님이 하지 않은 말 '{word}'을 썼다" if word else ""
