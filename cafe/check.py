"""주인장 말 검사. AI가 쓴 모든 말은 손님에게 보내기 전에 여기서 확인."""

from __future__ import annotations

import re

from words import honored, join, past_stem, spell, split

LONGEST = 42
LINK = 0.49          # 뜻이 이만큼 가까우면 그날 일을 말한 것으로 판단. 직접 쓴 41문장으로 확인한 값(실험.md 3번)
# 기분이나 마음을 고친다는 말만 차단. "속을 달래세요", "몸부터 녹이세요"는 몸 이야기라 허용
CLAIM = re.compile(r"(?:기분|마음|슬픔|우울|피로|스트레스|시름)[가-힣]*\s*(?:\w{1,3}\s*)?(?:풀|달래|달랠|녹|낫|나아|가벼워|고쳐|좋아질|날아[가갈갑]|사라[지질집]|씻|전환|따뜻해[지질집])|행복해[지질집]|잘\s?될\s?(?:겁|거|것)|고쳐\s*(?:드|줄|준)|치유|힐링|위로(?:해|가\s*되)|괜찮아질|나아질")
CHEER = re.compile(r"힘내|힘\s*내|파이팅|화이팅|응원(?!하시|하셨|하느라|\s?소리)|할\s*수\s*있(?:습|어|을)|포기하지(?!\s*않으셨)|긍정|소중한|시길\s*바|기를\s*바|셨으면\s*(합|좋)")
ASKING = re.compile(r"\?|(습니까|ㅂ니까|나요|까요|가요|[는신한런]지요|은가요|래요)[\s.…]*$")
POLITE = re.compile(r"(요|니다|십시오)$")
WORD = re.compile(r"[가-힣A-Za-z0-9]{2,}")


def ending(final: int, but: str) -> str:
    """받침이 같은 글자 모음. 20은 ㅆ(했, 셨, 바꿨), 4는 ㄴ(다툰, 보내신)."""
    return "[" + "".join(chr(code) for code in range(ord("가") + final, ord("힣") + 1, 28) if chr(code) not in but) + "]"


PAST = ending(20, "있겠") + "|던"
# 언제였는지 못 박은 말. 쪽지에 적힌 때와 일치 필요
AGO = r"\s?전(?!화|자|부(?!터))"           # "오래 전화", "한 주전자"는 때가 아니라서 제외
WHEN = re.compile(rf"엊그제|엊그저께|엊저녁|어젯밤|간밤|어저께|어제|그저께|그제(?!야|서)|(?:\d+|[한두세네석넉]|다섯|여섯|몇)\s?(?:일|주일|주|달|개월|년|해){AGO}|"
                  rf"(?:이틀|사흘|나흘|닷새|엿새|열흘|보름|일주일|며칠|얼마|한참|오래){AGO}|지난\s?(?:밤|주말|주|달|해|[월화수목금토일]요일|봄|여름|가을|겨울)|저번\s?(?:주말|주|달)|재작년|작년")
SAME = {"어젯밤": "어제", "엊저녁": "어제", "지난밤": "어제", "간밤": "어제", "어저께": "어제", "그제": "그저께", "이틀전": "그저께", "사흘전": "3일전", "나흘전": "4일전", "닷새전": "5일전", "엿새전": "6일전",
        "일주일전": "지난주", "저번주": "지난주", "저번주말": "지난주말", "저번달": "지난달", "지난해": "작년"}
COOKED = re.compile(rf"(?:{WHEN.pattern})(?:에|부터)?\s(?=담근|담가|말린|끓인|고아|재운|절인)")            # "지난가을에 담근 유자입니다"는 요리 이야기라서 제외
# 둘러서 말한 지난 일
BEFORE = re.compile(rf"지난번|저번|먼젓번|요전|일전에|접때|(?:전에도|(?<!기 )전에는|(?<![가-힣])(?<![가-힣] )전에\s)(?!.*(?:찍|곁들|얹))|지난날|(?:옛날|예전)(?!\s?(?:방식|맛|그대로))|이번에도|(?:그때|그날)(?=처럼|.*(?:{PAST}))|"
                    r"오셨(?:을\s?때|던)|오신\s?날|두고\s?가[신셨]")
# 되풀이된다는 말. 손님을 두고 한 말일 때만 지난 일로 판단. "불은 늘 켜 둡니다", "오늘도 고생하셨습니다"는 제외
AGAIN = re.compile(r"(?<![가-힣])(?:늘|항상|매번|언제나|여전히|오늘도(?!\s?(?:고생|수고|애|오셨|뵙))|평소[가-힣]*|자주|또다시|또(?!\s?(?:오셨|뵙)))(?=\s)(?=.*(?:셨|시(?:는|듯|던|더|군|네)))")
REPEATED = re.compile(r"(?<![가-힣])(?:또|다시|늘|항상|매번|매일|맨날|자꾸|자주|계속|요즘|여전히|오늘도)|(?:일|주|달|번)째")          # 손님이 스스로 되풀이된다고 한 말
ALSO = re.compile(rf"(?:{WHEN.pattern}|지난번|저번|먼젓번)에?도")
# 다시 왔다는 말. 떠올린 지난날이 없으면 처음 온 손님일 가능성 있음
BACK = re.compile(r"(?:또|다시|오늘도)\s?(?:오셨|오실\s?줄|뵙)|같은\s?자리|오랜만에\s?(?:오셨|뵙)|오랜만(?:입니다|이군요|이지요)|(?<![이가] )안\s?보이[셔셨]|번째\s?(?:뵙|오[셨시])")
# 오늘 일을 그날 일에 섞었는지 확인용. 토씨가 붙은 이름("사원증을"의 "사원증", "면접에서도"의 "면접"), ~하셨다는 일("칭찬받으셨지요"의 "칭찬"), "면접 때도"의 "면접"
THING = re.compile(r"([가-힣A-Za-z0-9]{2,}?)(?:[은는이가을를도과와께랑]|이랑|께서|까지|에서|에게|에)+(?=[\s,]|$)|([가-힣]{2,})(?:하|받으|되|당하)(?=신|셨|시)|([가-힣A-Za-z0-9]{2,})(?=\s때)")
DID = re.compile(r"(?<![가-힣])(?!그러)[가-힣]{2,}(?<!하)(?=셨|시더니|시고|시던|신\s)")          # "싸우셨지요"의 "싸우", "젖으신 뒤로"의 "젖으". "그러셨지요"는 무슨 일인지 알 수 없어 제외
ALONE = re.compile(rf"(?:(?<![을를이가] )|(?<=많이 )){DID.pattern}")       # 홀로 선 동사. "월급을 받으셨지요"는 받은 것이 월급이어야 그날 일이므로 제외
# AI가 없을 때 지난날을 꺼내도 되는지 확인용. "면접 붙었다"에 면접에 떨어진 날을 비슷하다고 말하는 오류 방지
GOOD = re.compile(r"붙었|붙은|합격|통과|성공|화해|나았|나은 날|칭찬|이겼|이긴|잘\s?(?:됐|된|봤|본|했|한|끝)|뽑혔|뽑힌|해냈|해낸|기쁘|기뻤|신난|신났|행복|좋았|좋은|취직|승진|사귀")
BAD = re.compile(r"떨어[졌진질]|불합격|탈락|망[쳤친했한]|실패|다[퉜툰투]|싸[웠운]|헤어[졌진]|혼[났난]|깨[졌진]|졌다|아[프팠픈]|울었|우울|슬[펐프픈]|힘들|잃|거절|미끄러|차였|차인|짜증|화[났난가]")
# 여기부터 오늘 이야기. "지난주엔 우산, 오늘은 지갑을 잃어버리셨군요", "우산은 지난주에, 지갑은 오늘 잃어버리셨군요", "지난주엔 다투시고, 이제 화해하셨군요"
TODAY = re.compile(r"(?:^|[\s,]+)(?:[가-힣A-Za-z0-9]+[은는]\s)?오늘|(?<=[가-힣])[\s,]+(?:이번(?:\s?주)?(?:엔|에는)|이제는?|이젠|지금은?|요즘은?|요새는?|벌써)(?=[\s,])")
# 그날 이야기가 끝나는 곳. 다툰, 보내신, 떨리던. 제외: "비 오던 날"(뒤에도 그날 이야기), "우산 잃고"의 "우산"(꾸미는 말이 아님), "친구분하고"의 "하고"(토씨)
TOLD = rf"(?:{ending(4, '은는엔분')}|던)(?=\s)(?!\s(?:그\s?)?(?:날|때|밤))(?!\s[가-힣]+(?:(?<!하)고|[아어해여와워셔]서)\s)"
# 그날과 오늘을 잇는 말. 다투셨는데, 떨린다더니, 그날과는 달리, 발표처럼. "지난주처럼 지갑을 잃어버리셨군요"는 그날도 지갑이었다는 뜻이라 제외
TURN = rf"(?:더니|{ending(20, '있겠')}(?:는데|지만)|(?<=[가-힣])(?<!번)(?<!그날)(?<!그때)(?:처럼|에 이어)|[과와]는?\s?달리|(?:날|때|밤)(?:부터|보다|\s(?:뒤|이후)로?))(?=[\s,])"
CLAUSE = re.compile(f"{TOLD}|{TURN}")
THAT = re.compile(r"^의?\s*그\s[가-힣]+(?!.*(?:[을를도]|까지|마저)\s(?!하))")             # "지난주 그 친구분과 화해하셨군요"의 "그 친구분과"
# 예정된 일을 두고 그 전에 한 말. "어제는 면접을 앞둔 날이셨지요", "지난주에 면접이 잡혔다 하셨지요". "어제 면접 잘 봤다 하셨지요"는 제외
AHEAD = re.compile(rf"(?<!{ending(20, '있겠')})(?:[라다]고? (?:말?하|그러|들었)|던)|(?<![가-힣])(?<!다고 )들[었은]|말한|앞[두둔]|코앞|전날|(?<=\s)전[이에]|떨(?!어)|걱정|긴장|준비|연습|말씀|이야기|얘기|기억|생각|때문|예약|접수|신청|예매|잡[혔았]")
# 그날에는 아직 앞에 있던 일. "면접을 하루 앞둔 날", "내일 면접이라 떨린다"의 "면접"
COMING = re.compile(r"([가-힣A-Za-z0-9]{2,}?)(?:[을를]?\s(?:(?:하루|이틀|사흘|며칠)\s)?앞둔|\s전날)|(?:내일|모레)\s([가-힣A-Za-z0-9]{2,}?)(?=이?라|인데|이?다(?:[\s,]|$)|이에요|예요|입니다)")
# 날짜를 말한 앞일. "모레 토익 본다"의 "토익", "다음 주에 이사 간다"의 "이사"
LATER = re.compile(r"(?:내일|모레|글피|다음\s?(?:주|달)|이번\s?주말)(?:에|엔)?\s([가-힣A-Za-z0-9]{2,}?)(?:[을를이가은는도]|이?라|인데)?(?=[\s,.!~]|$)")
TAIL = "고다서며면던이가은는을를도에로시신셨"          # 한 글자 말에 붙은 토씨나 끝. "맞고", "목이"는 첫 글자만으로 비교할 수 없어 제외
COMMON = set("때문 많이 너무 정말 진짜 다시 아직 계속 먼저 처음 하루 종일 오래 같이 혼자 조금 사람 이야 얘기 생각 긴장 걱정".split())          # 오늘 말과 겹쳐도 무슨 일인지 알려 주지 않는 낱말
ALIAS = {"회사": "출근", "아르바이트": "알바", "핸드폰": "폰", "휴대폰": "폰", "남자친구": "남친", "여자친구": "여친", "어머니": "엄마", "어머님": "엄마", "아버지": "아빠", "아버님": "아빠"}
# 가족·사람 호칭 뒤바뀜 검사. 같은 자리의 높임말(엄마->어머님, 할머니->할머님, 형->형님)은 허용, 다른 사람(아버지<->어머니 등)으로 바꾼 말만 차단
KIN_END_C = r"(?=(?:들)?(?:[이은을도과께의네만뿐]|이랑|하고|한테|에게|께서|까지|마저|부터|조차|이(?:시|라|야|에|고|셨|었|군요|지요))?(?:[^가-힣]|$))"
KIN_END_V = r"(?=(?:들)?(?:[가는를도와랑께의네만뿐]|하고|한테|에게|께서|까지|마저|부터|조차|시|라|야|에|고|셨|었|군요|지요)?(?:[^가-힣]|$))"
KIN_HON = rf"(?:(?:님|분){KIN_END_C}|{KIN_END_V})"
KINSHIP = {
    "father": re.compile(rf"(?<![할시외장가-힣])(?:친)?(?:아버지{KIN_END_V}|아버님{KIN_END_C}|아빠{KIN_END_V})"),
    "mother": re.compile(rf"(?<![할시외장가-힣])(?:친)?(?:어머니{KIN_END_V}|어머님{KIN_END_C}|엄마{KIN_END_V})"),
    "grandfather": re.compile(rf"(?<![가-힣])(?:외|친)?(?:할아버지{KIN_END_V}|할아버님{KIN_END_C}|할아범{KIN_END_C})"),
    "grandmother": re.compile(rf"(?<![가-힣])(?:외|친)?(?:할머니{KIN_END_V}|할머님{KIN_END_C}|할멈{KIN_END_C})"),
    "father_in_law": re.compile(rf"(?<![가-힣])(?:시아버지{KIN_END_V}|시아버님{KIN_END_C}|장인(?:어른|님|분)?{KIN_END_C})"),
    "mother_in_law": re.compile(rf"(?<![가-힣])(?:시어머니{KIN_END_V}|시어머님{KIN_END_C}|장모{KIN_HON})"),
    "hyung": re.compile(rf"(?<![가-힣A-Za-z0-9])(?:친|큰|작은|사촌)?형(?:님|분)?{KIN_END_C}"),
    "oppa": re.compile(rf"(?<![가-힣])(?:친|큰|작은|사촌)?오빠{KIN_HON}"),
    "nuna": re.compile(rf"(?<![가-힣])(?:친|큰|작은|사촌)?(?:누나{KIN_HON}|누님(?:분)?{KIN_END_C})"),
    "eonni": re.compile(rf"(?<![가-힣])(?:친|큰|작은|사촌)?언니{KIN_HON}"),
    "husband": re.compile(rf"(?<![가-힣])(?:남편|신랑|서방)(?:님|분)?{KIN_END_C}"),
    "wife": re.compile(rf"(?<![가-힣])(?:(?:아내|와이프|마누라){KIN_HON}|신부(?!님)(?:분{KIN_END_C}|{KIN_END_V})|부인(?:분)?{KIN_END_C})"),
    "son": re.compile(rf"(?<![가-힣])(?:큰|작은|외|막내)?(?:아들(?:님|분)?|아드님){KIN_END_C}"),
    "daughter": re.compile(rf"(?<![가-힣])(?:큰|작은|외|막내)?(?:(?:딸(?:님|분)?|따님){KIN_END_C}|딸아이{KIN_END_V})"),
    "boyfriend": re.compile(rf"(?<![가-힣])(?:남자친구{KIN_END_V}|남친{KIN_END_C})"),
    "girlfriend": re.compile(rf"(?<![가-힣])(?:여자친구{KIN_END_V}|여친{KIN_END_C})"),
    "uncle": re.compile(rf"(?<![가-힣])(?:외|큰|작은)?삼촌(?:님|분)?{KIN_END_C}"),
    "aunt": re.compile(rf"(?<![가-힣])(?:이모|고모|외숙모|숙모){KIN_HON}"),
}
KINSHIP_OPPOSITES: dict[str, set[str]] = {}
for _a, _b in (
    ("father", "mother"),
    ("grandfather", "grandmother"),
    ("father_in_law", "mother_in_law"),
    ("hyung", "nuna"),
    ("hyung", "eonni"),
    ("hyung", "oppa"),
    ("oppa", "nuna"),
    ("oppa", "eonni"),
    ("nuna", "eonni"),
    ("husband", "wife"),
    ("son", "daughter"),
    ("boyfriend", "girlfriend"),
    ("uncle", "aunt"),
    ("father", "grandfather"),
    ("mother", "grandmother"),
):
    KINSHIP_OPPOSITES.setdefault(_a, set()).add(_b)
    KINSHIP_OPPOSITES.setdefault(_b, set()).add(_a)


# 손님이 한 말에 없어도 되는 낱말. 높임말, 때, 이어 주는 말만 포함
PLAIN = re.compile(r"^(?:오늘|하루|종일|내내|정말|하[셨신시는던]|하고|했|있[으었는던]|계[시셨신]|없[으었는던]|되[셨신]|그러|그런|그랬|이런|이렇|같[은았으]|이[셨시]|이군요|에도|또|날)")
HONOR = {"드시": "먹마", "드셨": "먹마", "드신": "먹마", "주무": "자잤잠", "편찮": "아", "말씀": "말", "혼자": "나혼", "댁에": "집", "받은": "주줬", "받으": "주줬"}
SOON = re.compile(r"내일|모레|글피|다음|이따|곧|앞두|앞둔|예정|할\s*거|해야|주말|\d+일")
ENDING = "셨신시으은을를었았였이가다던지고는도만에와과군의서써어아"


def alike(now: str, then: str) -> bool:
    """오늘과 그날이 좋은 일과 나쁜 일로 엇갈리지 않는지 확인. 앞둔 일과 지나간 일도 다른 일로 판단."""
    side = lambda text: bool(GOOD.search(text) and not re.search("불합격|못", text)) - bool(BAD.search(text))
    return side(now) * side(then) >= 0 and bool(SOON.search(now)) == bool(SOON.search(then))


def _parts(letter: str) -> tuple[int, int]:
    return split(letter)[:2]


def _same_start(a: str, b: str) -> bool:
    """받침과 줄임만 다른 글자인지 확인. 치-친-쳤, 쓰-썼, 떨-떨."""
    (x, i), (y, j) = _parts(a), _parts(b)
    return x == y and (i == j or {i, j} <= {0, 4, 6, 18, 20} or {i, j} <= {8, 9, 13, 14})


def same_word(a: str, b: str) -> bool:
    """활용만 다른 같은 낱말인지 확인. 망친-망쳤다는 같은 낱말, 놓친-망쳤다는 다른 낱말."""
    if a[:2] == b[:2]:
        return True
    if not _same_start(a[0], b[0]):
        return False
    if len(a) == 1 or len(b) == 1:
        return True
    return _same_start(a[1], b[1]) or _parts(a[1])[0] == _parts(b[1])[0] or (a[1] in ENDING and b[1] in ENDING)


def foreign(text: str, said: str) -> str:
    """손님이 하지 않은 말 가운데 첫 낱말. 모두 손님 말에 있으면 빈 글자."""
    own = re.findall(r"[가-힣]+", said)
    for word in re.findall(r"[가-힣]{2,}", text):
        if PLAIN.match(word) or any(same_word(word, mine[i:]) for mine in own for i in range(max(1, len(mine) - 1))):       # '밤새웠다' 안의 '새우'도 손님 말로 인정
            continue
        bare = re.sub(r"(?:을|를|은|는|이|가|에|도|만|의|에서|에게|한테|까지)$", "", word)
        if bare and bare in said:
            continue
        if word[:2] in HONOR and any(mine[0] in HONOR[word[:2]] for mine in own):
            continue
        if word.startswith("앞두") or word.startswith("앞둔"):
            if SOON.search(said):
                continue
        return word
    return ""


def tidy(line: str) -> str:
    """군더더기 제거, 주인장 말투에 맞게 시작 부분 정리."""
    line = " ".join((line or "").split()).strip("\"'“”‘’` ")
    line = re.sub(r"^주인장\s*[:：]\s*", "", line)
    line = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF]", "", line).strip()
    line = line.lstrip(".…· ").strip()
    return f"…{spell(line)}" if line else ""


def pairs(text: str) -> set[str]:
    return {word[i:i + 2] for word in WORD.findall(text) for i in range(len(word) - 1)}


def heads(text: str) -> set[str]:
    """낱말의 앞 두 글자 ('회의에서'와 '버스에서'가 '에서'로 겹쳐 이어진 것으로 판단되는 오류 방지)."""
    return {word[:2] for word in WORD.findall(text)}


def times_in(text: str) -> set[str]:
    """'지난 주'와 '지난주', '어젯밤'과 '어제'를 같은 때로 통일."""
    words = {re.sub(r"\s", "", word) for word in WHEN.findall(COOKED.sub("", text))}
    return {SAME.get(word, word) for word in words}


def past_in(line: str) -> set[str]:
    """주인장 말에서 지난 일을 가리키는 낱말."""
    return {word for part in re.split(r"[.!…]+", line) for word in times_in(part) | set(BEFORE.findall(part)) | set(AGAIN.findall(part))}


def facts(memory: dict) -> list[str]:
    return [part for name in ("event", "said", "diary", "dish", "what") for part in str(memory.get(name) or "").split(". ") if part.strip()]


def linked(line: str, memory: dict, near=None) -> bool:
    """그날 있었던 일을 말한 것이 맞는지 확인. 낱말이 겹치거나(싸웠다-싸웠), 줄기가 같거나(다툰-다투셨), 그날 기분이거나, 뜻이 가까우면(젖어서-젖었다) 인정."""
    rest, known = AGAIN.sub("", BEFORE.sub("", WHEN.sub("", line))).strip("… "), facts(memory)
    then = [part for part in re.split(r"[.!…]+", line) if past_in(part)]          # "지난주에도 우셨지요" 뒤에 이어진 "든든히 드세요"의 "든든히"는 그날 기분이 아니라서 제외
    told, felt, did = " ".join(known), " ".join(then), " ".join(split_day(part)[0] for part in then) if then else rest
    felt = re.sub(r"[가-힣]+(?:서|다|고)(?=[\s,])", "", felt)                                              # "불안해서 잠이 안 온다 하셨지요"는 기분만 맞고 일은 지어낸 말
    same = (heads(rest) & pairs(told) | heads(told) & pairs(rest)) - {"오늘"} or stems(" ".join(ALONE.findall(did))) & stems(told) or moods(felt) & moods(memory.get("feeling") or "")
    return bool(same) or (near is not None and bool(known) and near(rest, known) >= LINK)


def split_day(part: str) -> tuple[str, str]:
    """한 문장을 그날 이야기와 오늘 이야기로 구분. "지난주엔 우산, 오늘은 지갑을 잃어버리셨군요"면 "우산"까지와 그 뒤."""
    bare = WHEN.sub("", part)
    today = TODAY.search(bare)
    return (bare[:today.start()], bare[today.start():]) if today else (bare, "")


def told_today(line: str, said: str, near=None) -> bool:
    """손님이 오늘 스스로 꺼낸 지난 일인지 확인. "어제 시험 망쳤다"에 "…어제 시험이 어려우셨군요."는 지어낸 말이 아니므로 허용."""
    if any(re.sub(r"\s", "", word) not in re.sub(r"\s", "", said) for word in ALSO.findall(line)):       # "지난주에도 ~하셨지요"는 그때도 여기 왔다는 뜻
        return False
    if re.search(r"밤새|밤\S?\s?(?:샜|새|설)|못\s?[잤자]|한숨도", said):                                   # 밤을 새웠다는 말은 어젯밤 이야기로 처리
        line = re.sub(r"어젯밤|간밤|지난\s?밤", "", line)
    line, said = (re.sub(r"저번(?!\s?[주달])|먼젓번|접때", "지난번", text) for text in (line, said))
    if "두고" in said:                                                                                # "엄마가 반찬 두고 갔다" 같은 말
        line = re.sub(r"두고\s?가[신셨]", "", line)
    if re.search(r"왔|오셨|오신", said):
        line = re.sub(r"오신\s?날", "", line)
    again = set(AGAIN.findall(line)) | {"이번에도"} if REPEATED.search(said) else set()
    heard = all(word in again or word in times_in(said) or re.search(rf"(?<![가-힣]){re.escape(word)}", said) for word in past_in(line))         # "오늘"에 든 "늘"은 제외
    return heard and (not WHEN.search(line) and not BEFORE.search(line) or linked(line, {"said": said}, near))                 # "또", "매번"은 손님이 한 말이면 허용


def one_name(text: str) -> str:
    """그날과 오늘 다르게 부른 같은 것을 한 이름으로 통일."""
    for word, short in ALIAS.items():
        text = text.replace(word, short)
    return text


def stems(text: str) -> set[tuple]:
    """낱말의 첫 글자와 다음 글자의 첫소리 ("싸우셨"과 "싸웠다"처럼 끝이 달라진 같은 말 확인용)."""
    return {(word[0], (ord(word[1]) - ord("가")) // 588) for word in re.findall(r"[가-힣]{2,}", text)}


def moods(text: str) -> set[str]:
    """낱말의 앞 두 글자에서 둘째 글자의 받침을 뗀 것. 기분은 "지침"과 "지치셨"처럼 받침만 다를 때 같은 말로 판단. "기대"와 "기다리셨"은 다른 말."""
    return {word[0] + chr(ord(word[1]) - (ord(word[1]) - ord("가")) % 28) for word in re.findall(r"[가-힣]{2,}", text)}


def done(then: str, name: str, felt: str = "") -> bool:
    """그날 아직 앞에 있던 일을 벌써 치른 것처럼 말했는지 확인. "어제 면접 보셨지요", "어제 면접에서 긴장하셨지요"는 해당, "어제 면접 앞두고 떨리셨지요"는 제외."""
    over = rf"^[이가]\s(?!.*(?:전|앞))|(?<!던 ){re.escape(name)}(?:장?에서|\s?때(?!문)|[은는]\s(?!.*[다고] 하셨))|보(?:[시셨고]|신(?!다))"          # "어제가 면접이라 하셨지요"의 "가"
    did = rf"{re.escape(name)}(?:[을를이가은는도에]|에서)?\s?(?:[가-힣]+[에을를]\s)?[가-힣]*{ending(20, '있겠')}"          # "그저께 이사 가셨지요", "그저께 동생이 군대에 갔지요" 같은 말
    if re.search(rf"{re.escape(name)}[은는이가]?\s?(?:잘\s)?지[나났]", then):          # "며칠 전 면접은 지나갔군요"는 날이 지났다는 뜻일 뿐이라 제외
        return False
    if name in then and re.search(did, then) and not AHEAD.search(then):
        return True
    return name in then and bool(re.search(over, then) or not (AHEAD.search(then) or THAT.search(then) or moods(then) & moods(felt)))


def ahead(memory: dict) -> set[str]:
    """그날에는 아직 앞에 있던 일들. 손님이 한 말과 AI가 앞일로 적어 둔 것에서 추출."""
    told, plan = one_name(" ".join(facts(memory))), [word for word in one_name(str(memory.get("plan") or "")).split() if len(word) > 1]
    return {name for found in COMING.findall(told) for name in found if name} | set(LATER.findall(one_name(str(memory.get("said") or "")))) | set(plan[-1:])


def mixed(line: str, memory: dict, said: str) -> bool:
    """오늘 일을 그날 일에 섞었는지 확인. 오늘 사원증을 잃어버린 손님에게 "…지난주에는 우산과 사원증을 잃어버리셨지요."라고 말하는 오류 방지."""
    happened, felt = one_name(" ".join(facts(memory))), one_name(str(memory.get("feeling") or ""))
    told, said = f"{happened} {felt}", one_name(said)          # 그날 기분도 그날 일에 포함
    for part in re.split(r"[.!…]+", one_name(line)):
        if not past_in(part):
            continue
        (then, after), also = split_day(part), ALSO.search(part)                      # "지난주에도 ~하셨군요"는 그날도 그랬다는 뜻
        now = re.search(r"군요$|다니(?=[\s,])", part.strip())                          # 오늘 들은 일을 말하는 끝
        cut = now and (re.search(TURN, then) if also else CLAUSE.search(then) or THAT.search(then))          # "지난주에 다툰 친구분과 화해를 하셨군요."는 '다툰'까지만 그날 일
        then = then[:cut.end()] if cut else then
        if any(done(then, name, felt) for name in ahead(memory)):          # 예: 그날이 면접 전날인 경우
            return True
        names = {word[:2] for found in THING.findall(then) for word in found if word}          # "졸업식"과 "졸업했다"도 같은 일로 처리
        if cut or also or not now:                                                    # 토씨가 없는 이름까지 확인. "지갑 잃고"의 "지갑"
            names |= {word[:2] for word in WORD.findall(DID.sub("", then)) if word[1] not in TAIL}
        if any(name in said and name not in told for name in names - COMMON):
            return True
        did = " ".join(word for word in DID.findall(then) if not moods(word) & moods(felt))
        if stems(did) & stems(said) - stems(happened) - stems(after):                  # "지난주엔 반찬을 받으시고 오늘은 용돈을 받으셨군요"는 허용
            return True
    return False


def kin_roles(text: str) -> set[str]:
    """문장에 등장하는 가족·사람 호칭의 역할 묶음."""
    return {role for role, pattern in KINSHIP.items() if pattern.search(text)}


def _swapped(said_roles: set[str], known_roles: set[str]) -> bool:
    return any(role not in known_roles and bool(KINSHIP_OPPOSITES.get(role, set()) & known_roles) for role in said_roles)


def kinship_swapped(line: str, memory: dict | None = None, said: str = "") -> bool:
    """손님 말이나 과거 기억의 가족·사람 호칭을 다른 사람(아버지<->어머니, 할아버지<->할머니 등)으로 바꿔 말했는지 확인."""
    mem_text = " ".join(facts(memory)) if memory else ""
    source_roles = kin_roles(f"{said} {mem_text}")
    line_roles = kin_roles(line)
    if line_roles and _swapped(line_roles, source_roles):
        return True
    if memory:
        mem_roles = kin_roles(mem_text)
        if mem_roles:
            for part in re.split(r"[.!…]+", line):
                if not past_in(part):
                    continue
                (then, _after), also = split_day(part), ALSO.search(part)
                now = re.search(r"군요$|다니(?=[\s,])", part.strip())
                cut = now and (re.search(TURN, then) if also else CLAUSE.search(then) or THAT.search(then))
                then = then[:cut.end()] if cut else then
                if _swapped(kin_roles(then), mem_roles):
                    return True
    return False


def problem(line: str, memory: dict | None = None, said: str = "", near=None) -> str:
    """쓸 수 없는 까닭 반환. 빈 글자면 사용 가능. near(말, [일, 일, …])는 뜻이 가까운 정도를 반환하는 함수."""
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
    if kinship_swapped(line, memory, said):
        return "가족·사람 호칭이 뒤바뀌었다"
    back = BACK.search(line)
    if memory is None and back and back[0] not in said:          # "시어머니가 또 오셨다"는 손님이 한 이야기라서 허용
        return "떠올린 기억이 없는데 다시 온 손님처럼 말했다"
    if past_in(line) and not told_today(line, said, near):       # 지난 일을 말했다면 실제로 있었던 일인지 확인
        if memory is None:
            return "떠올린 기억이 없는데 지난 일을 말했다"
        if times_in(line) - times_in(f"{memory['ago']} {memory.get('when', '')}"):
            return f"때가 틀렸다. 그날은 {memory['ago']}이다"
        if not linked(line, memory, near):
            return "그날 있었던 일과 이어지지 않는다"
        if mixed(line, memory, said):
            return "오늘 일을 그날 일처럼 말했다"
    return ""


def is_now(said: str) -> bool:
    """'떨린다, 아프다'처럼 지금 일을 말했는지 확인. ㅆ 받침이 하나라도 있으면 지난 일로 판단."""
    return bool(re.search(r"다[.!~\s]*$", said)) and "것 같" not in said and not any(split(c)[2] == 20 for c in re.findall(r"[가-힣]", said))


def others(line: str, said: str) -> bool:
    """손님이 아닌 사람이나 물건이 한 일인지 확인. '보일러 고장 났군요'는 높임말 제외."""
    return bool(re.search(r"[가-힣](?:이|가)\s", line)) or any(name in line for name in re.findall(r"([가-힣]{2,})(?:이|가)(?![가-힣])", said))


def nameless(text: str, said: str) -> bool:
    """다른 이가 겪은 일인데 누구인지 빠졌는지 확인. '강아지가 무지개다리를 건넜다'를 '무지개다리를 건너셨군요'로 되짚어 손님 일이 되는 오류 방지."""
    words = re.findall(r"[가-힣]+", text)
    words = words[:-1] if words and words[-1] == "날" else words
    for who, rest in re.findall(r"(?<![가-힣])(?!내가|제가|네가|우리가|많이|같이|없이|깊이|높이|굳이|나란히)([가-힣]+?)(?:이|가|께서)\s+([^.!?…]+)", said):
        did = re.findall(r"[가-힣]+", rest)
        did = next((word for word in did if re.search(r"(?:다|(?<![라다])고|서|어|음|함)$", word)), did[-1] if did else "")
        if did and words and who not in text and any(same_word(words[-1][i:], did) for i in range(max(1, len(words[-1]) - 1))):
            return True
    return False


def politely(line: str, said: str) -> str:
    """AI가 자주 틀리는 활용만 수정. 만들셨-만드셨, 떨어졌군요-떨어지셨군요, 내일 일이면 떨리셨군요-떨리시는군요."""
    line = re.sub(r"(?<![가-힣])(?:[나저]|[나저]는|내가|제가)\s(?!때문)(?=[가-힣])", "", line)          # "나 혼자 다 했다"를 "…나 혼자 다 하셨군요"로 옮겨 주인장 이야기가 되는 오류 방지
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
    """알아주는 말을 쓸 수 없는 까닭. 손님 말이나 지난날에 없는 일 추가 금지."""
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
    word = foreign(AGAIN.sub("", BEFORE.sub("", WHEN.sub("", line))) if memory else line, f"{said} {facts}")
    return f"손님이 하지 않은 말 '{word}'을 보탰다" if word else ""


def name_problem(event: str, said: str) -> str:
    """그날의 이름으로 쓸 수 없는 까닭. '~한 날' 꼴이고 손님이 쓴 낱말로만 된 이름만 허용."""
    if not event.endswith("날") or not 2 < len(event) <= 16:
        return "16자 안쪽의 '~한 날'이 아니다"
    before = event[:-1].rstrip()
    if not event.endswith("첫날") and (not re.search(r"[가-힣]$", before) or split(before[-1])[2] != 4):
        return "'~한 날'로 끝나지 않는다"
    if nameless(event, said):
        return "누구의 일인지 빠졌다"
    word = foreign(before, said)
    return f"손님이 하지 않은 말 '{word}'을 썼다" if word else ""
