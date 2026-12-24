"""주인장 말 검사. AI가 쓴 말은 손님에게 나가기 전에 모두 여기를 지난다."""

from __future__ import annotations

import re

LONGEST = 42
LINK = 0.49          # 뜻이 이만큼 가까우면 그날 일을 말한 것으로 본다. 직접 쓴 41문장으로 재서 정했다(실험.md 3번)
# 기분이나 마음을 고친다는 말만 막는다. "속을 달래세요", "몸부터 녹이세요"는 몸 이야기라 괜찮다
CLAIM = re.compile(r"(?:기분|마음|슬픔|우울|피로|스트레스|시름)[가-힣]*\s*(?:\w{1,3}\s*)?(?:풀|달래|달랠|녹|낫|나아|가벼워|고쳐|좋아질)|고쳐\s*(?:드|줄|준)|치유|힐링|위로(?:해|가\s*되)|괜찮아질|나아질")
CHEER = re.compile(r"힘내|힘\s*내|파이팅|화이팅|응원(?!하시|하셨|하느라|\s?소리)|할\s*수\s*있(?:습|어|을)|포기하지(?!\s*않으셨)|긍정|소중한|시길\s*바|기를\s*바|셨으면\s*(합|좋)")
ASKING = re.compile(r"\?|(습니까|ㅂ니까|나요|까요|가요|는지요|은가요|래요)[\s.…]*$")
POLITE = re.compile(r"(요|니다|십시오)$")
WORD = re.compile(r"[가-힣A-Za-z0-9]{2,}")


def ending(final: int, but: str) -> str:
    """받침이 같은 글자를 모은다. 20은 ㅆ(했, 셨, 바꿨), 4는 ㄴ(다툰, 보내신)."""
    return "[" + "".join(chr(code) for code in range(ord("가") + final, ord("힣") + 1, 28) if chr(code) not in but) + "]"


PAST = ending(20, "있겠") + "|던"
# 언제였는지 못 박은 말. 쪽지에 적힌 때와 같아야 한다
AGO = r"\s?전(?!화|자|부(?!터))"           # "오래 전화", "한 주전자"는 때가 아니다
WHEN = re.compile(rf"엊그제|엊그저께|엊저녁|어젯밤|간밤|어저께|어제|그저께|그제(?!야|서)|(?:\d+|[한두세네석넉]|다섯|여섯|몇)\s?(?:일|주일|주|달|개월|년|해){AGO}|"
                  rf"(?:이틀|사흘|나흘|닷새|엿새|열흘|보름|일주일|며칠|얼마|한참|오래){AGO}|지난\s?(?:밤|주말|주|달|해|[월화수목금토일]요일|봄|여름|가을|겨울)|저번\s?(?:주말|주|달)|재작년|작년")
SAME = {"어젯밤": "어제", "엊저녁": "어제", "지난밤": "어제", "간밤": "어제", "어저께": "어제", "그제": "그저께", "이틀전": "그저께", "사흘전": "3일전", "나흘전": "4일전", "닷새전": "5일전", "엿새전": "6일전",
        "일주일전": "지난주", "저번주": "지난주", "저번주말": "지난주말", "저번달": "지난달", "지난해": "작년"}
COOKED = re.compile(rf"(?:{WHEN.pattern})(?:에|부터)?\s(?=담근|담가|말린|끓인|고아|재운|절인)")            # "지난가을에 담근 유자입니다"는 요리 이야기다
# 둘러서 말한 지난 일
BEFORE = re.compile(rf"지난번|저번|먼젓번|요전|일전에|접때|(?:전에도|(?<!기 )전에는|(?<![가-힣])(?<![가-힣] )전에\s)(?!.*(?:찍|곁들|얹))|지난날|(?:옛날|예전)(?!\s?(?:방식|맛|그대로))|이번에도|(?:그때|그날)(?=처럼|.*(?:{PAST}))|"
                    r"오셨(?:을\s?때|던)|오신\s?날|두고\s?가[신셨]")
# 되풀이된다는 말. 손님을 두고 한 말일 때만 지난 일이다. "불은 늘 켜 둡니다", "오늘도 고생하셨습니다"는 아니다
AGAIN = re.compile(r"(?<![가-힣])(?:늘|항상|매번|언제나|여전히|오늘도(?!\s?(?:고생|수고|애|오셨|뵙))|평소[가-힣]*|자주|또다시|또(?!\s?(?:오셨|뵙)))(?=\s)(?=.*(?:셨|시(?:는|듯|던|더|군|네)))")
REPEATED = re.compile(r"(?<![가-힣])(?:또|다시|늘|항상|매번|매일|맨날|자꾸|자주|계속|요즘|여전히|오늘도)|(?:일|주|달|번)째")          # 손님이 스스로 되풀이된다고 했는가
ALSO = re.compile(rf"(?:{WHEN.pattern}|지난번|저번|먼젓번)에?도")
# 다시 왔다는 말. 떠올린 지난날이 없으면 처음 온 손님일 수 있다
BACK = re.compile(r"(?:또|다시|오늘도)\s?(?:오셨|오실\s?줄|뵙)|같은\s?자리|오랜만에\s?(?:오셨|뵙)|오랜만(?:입니다|이군요|이지요)|(?<![이가] )안\s?보이[셔셨]|번째\s?(?:뵙|오[셨시])")
# 오늘 일을 그날 일에 섞었는지 볼 때 쓴다. 토씨가 붙은 이름("사원증을"의 "사원증")과 ~하셨다는 일("칭찬받으셨지요"의 "칭찬")
THING = re.compile(r"([가-힣A-Za-z0-9]{2,}?)(?:[은는이가을를도과와]|까지|에서|에게|에)(?=[\s,]|$)|([가-힣]{2,})(?:하|받으|되|당하)(?=신|셨|시)")
DID = re.compile(r"(?<![가-힣])[가-힣]{2,}(?<!하)(?=셨)")                 # "싸우셨지요"의 "싸우"
CLAUSE = re.compile(rf"(?:{ending(4, '은는')}|던|더니)(?=\s)")            # 뒷말을 꾸미는 말의 끝. 다툰, 보내신, 떨리던
ALIAS = {"아르바이트": "알바", "핸드폰": "폰", "휴대폰": "폰", "남자친구": "남친", "여자친구": "여친", "어머니": "엄마", "어머님": "엄마", "아버지": "아빠", "아버님": "아빠"}


def tidy(line: str) -> str:
    """군더더기를 걷고 주인장 말투의 시작을 맞춘다."""
    line = " ".join((line or "").split()).strip("\"'“”‘’` ")
    line = re.sub(r"^주인장\s*[:：]\s*", "", line)
    line = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF]", "", line).strip()
    line = line.lstrip(".…· ").strip()
    return f"…{line}" if line else ""


def pairs(text: str) -> set[str]:
    return {word[i:i + 2] for word in WORD.findall(text) for i in range(len(word) - 1)}


def heads(text: str) -> set[str]:
    """낱말의 앞 두 글자. '회의에서'와 '버스에서'가 '에서'로 겹치는 것은 이어진 것이 아니다."""
    return {word[:2] for word in WORD.findall(text)}


def times_in(text: str) -> set[str]:
    """'지난 주'와 '지난주', '어젯밤'과 '어제'를 같은 때로 맞춘다."""
    words = {re.sub(r"\s", "", word) for word in WHEN.findall(COOKED.sub("", text))}
    return {SAME.get(word, word) for word in words}


def past_in(line: str) -> set[str]:
    """주인장 말에서 지난 일을 가리키는 낱말."""
    return {word for part in re.split(r"[.!…]+", line) for word in times_in(part) | set(BEFORE.findall(part)) | set(AGAIN.findall(part))}


def facts(memory: dict) -> list[str]:
    return [part for name in ("event", "said", "diary", "dish", "what") for part in str(memory.get(name) or "").split(". ") if part.strip()]


def linked(line: str, memory: dict, near=None) -> bool:
    """그날 있었던 일을 말한 것이 맞는가. 낱말이 겹치거나(싸웠다-싸웠), 뜻이 가까우면(젖어서-젖었다) 맞다고 본다."""
    rest, known = AGAIN.sub("", BEFORE.sub("", WHEN.sub("", line))).strip("… "), facts(memory)
    told = " ".join(known)
    return bool((heads(rest) & pairs(told) | heads(told) & pairs(rest)) - {"오늘"}) or (near is not None and bool(known) and near(rest, known) >= LINK)


def told_today(line: str, said: str, near=None) -> bool:
    """손님이 오늘 스스로 꺼낸 지난 일인가. "어제 시험 망쳤다"에 "…어제 시험이 어려우셨군요."는 지어낸 말이 아니다."""
    if any(re.sub(r"\s", "", word) not in re.sub(r"\s", "", said) for word in ALSO.findall(line)):       # "지난주에도 ~하셨지요"는 그때도 여기 왔다는 말이다
        return False
    if re.search(r"밤새|밤\S?\s?(?:샜|새|설)|못\s?[잤자]|한숨도", said):                                   # 밤을 새웠다는 말은 어젯밤 이야기다
        line = re.sub(r"어젯밤|간밤|지난\s?밤", "", line)
    line, said = (re.sub(r"저번(?!\s?[주달])|먼젓번|접때", "지난번", text) for text in (line, said))
    if "두고" in said:                                                                                # "엄마가 반찬 두고 갔다"
        line = re.sub(r"두고\s?가[신셨]", "", line)
    if re.search(r"왔|오셨|오신", said):
        line = re.sub(r"오신\s?날", "", line)
    again = set(AGAIN.findall(line)) | {"이번에도"} if REPEATED.search(said) else set()
    heard = all(word in again or word in times_in(said) or re.search(rf"(?<![가-힣]){re.escape(word)}", said) for word in past_in(line))         # "오늘"에 든 "늘"은 아니다
    return heard and (not WHEN.search(line) and not BEFORE.search(line) or linked(line, {"said": said}, near))                 # "또", "매번"은 손님이 한 말이면 된다


def one_name(text: str) -> str:
    """그날과 오늘 다르게 부른 같은 것을 한 이름으로 맞춘다."""
    for word, short in ALIAS.items():
        text = text.replace(word, short)
    return text


def stems(text: str) -> set[tuple]:
    """낱말의 첫 글자와 다음 글자의 첫소리. 같은 말이 "싸우셨"과 "싸웠다"로 끝이 달라져도 알아본다."""
    return {(word[0], (ord(word[1]) - ord("가")) // 588) for word in re.findall(r"[가-힣]{2,}", text)}


def mixed(line: str, memory: dict, said: str) -> bool:
    """오늘 일을 그날 일에 섞었는가. 오늘 사원증을 잃어버린 손님에게 "…지난주에는 우산과 사원증을 잃어버리셨지요."라고 하면 안 된다."""
    told, said = one_name(" ".join(facts(memory))), one_name(said)
    for part in re.split(r"[.!…]+", line):
        if not past_in(part) or "오늘" in part:
            continue
        then = WHEN.sub("", part)
        cut = CLAUSE.search(then) if part.strip().endswith("군요") else None          # "지난주에 다툰 친구분과 화해를 하셨군요."는 '다툰'까지만 그날 일이다
        then = then[:cut.end()] if cut else then
        names = {one_name(word) for pair in THING.findall(then) for word in pair if word}
        if any(name in said and name not in told for name in names):
            return True
        if stems(" ".join(DID.findall(then))) & stems(said) - stems(told):
            return True
    return False


def missed(line: str, what: str, when: str, near=None) -> str:
    """손님이 있다고 했던 일을 인사에서 제대로 꺼냈는가. 꺼낼 기회가 한 번뿐이라, 못 꺼냈으면 까닭을 돌려준다."""
    name = ([word for word in what.split() if len(word) > 1] or [what])[-1]                # "동생 졸업식"의 "졸업식". 앞 낱말은 지난번 이야기에도 나온다
    about = [part for part in re.split(r"[.!…]+", line) if name in part or linked(part, {"what": what})]
    if any(when not in part and re.search("오늘|내일|모레", part) for part in about):
        return f"때가 틀렸다. {what}, {when}이다"
    if not any(name in part or when in part for part in about) and not linked(line, {"what": name}, near):
        return f"손님이 있다고 했던 일({what})을 꺼내지 않았다"
    return ""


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
    if re.search(r"오니다|[하사이리]옵니다|나이다|사옵", line) or not all(POLITE.search(part) for part in re.split(r"[.!…]+\s*", line) if len(part) > 4 or part == line.strip("….! ")):
        return "말투가 다르다. '~습니다, ~지요, ~세요'로 끝낸다"
    back = BACK.search(line)
    if memory is None and back and back[0] not in said:          # "시어머니가 또 오셨다"는 손님이 한 이야기다
        return "떠올린 기억이 없는데 다시 온 손님처럼 말했다"
    if past_in(line) and not told_today(line, said, near):       # 지난 일을 말했다면 정말 있었던 일이어야 한다
        if memory is None:
            return "떠올린 기억이 없는데 지난 일을 말했다"
        if times_in(line) - times_in(f"{memory['ago']} {memory.get('when', '')}"):
            return f"때가 틀렸다. 그날은 {memory['ago']}이다"
        if not linked(line, memory, near):
            return "그날 있었던 일과 이어지지 않는다"
        if mixed(line, memory, said):
            return "오늘 일을 그날 일처럼 말했다"
    return ""
