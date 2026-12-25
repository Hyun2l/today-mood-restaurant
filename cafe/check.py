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
# 오늘 일을 그날 일에 섞었는지 볼 때 쓴다. 토씨가 붙은 이름("사원증을"의 "사원증", "면접에서도"의 "면접"), ~하셨다는 일("칭찬받으셨지요"의 "칭찬"), "면접 때도"의 "면접"
THING = re.compile(r"([가-힣A-Za-z0-9]{2,}?)(?:[은는이가을를도과와께랑]|이랑|께서|까지|에서|에게|에)+(?=[\s,]|$)|([가-힣]{2,})(?:하|받으|되|당하)(?=신|셨|시)|([가-힣A-Za-z0-9]{2,})(?=\s때)")
DID = re.compile(r"(?<![가-힣])(?!그러)[가-힣]{2,}(?<!하)(?=셨|시더니|시고|시던|신\s)")          # "싸우셨지요"의 "싸우", "젖으신 뒤로"의 "젖으". "그러셨지요"만으로는 무슨 일인지 알 수 없다
ALONE = re.compile(rf"(?:(?<![을를이가] )|(?<=많이 )){DID.pattern}")       # 홀로 선 동사. "월급을 받으셨지요"는 받은 것이 월급이라야 그날 일이다
# 여기부터는 오늘 이야기다. "지난주엔 우산, 오늘은 지갑을 잃어버리셨군요", "우산은 지난주에, 지갑은 오늘 잃어버리셨군요", "지난주엔 다투시고, 이제 화해하셨군요"
TODAY = re.compile(r"(?:^|[\s,]+)(?:[가-힣A-Za-z0-9]+[은는]\s)?오늘|(?<=[가-힣])[\s,]+(?:이번(?:\s?주)?(?:엔|에는)|이제는?|이젠|지금은?|요즘은?|요새는?|벌써)(?=[\s,])")
# 그날 이야기가 끝나는 곳. 다툰, 보내신, 떨리던. "비 오던 날"은 뒤에도 그날 이야기고, "우산 잃고"의 "우산"은 꾸미는 말이 아니다. "친구분하고"의 "하고"는 토씨다
TOLD = rf"(?:{ending(4, '은는엔분')}|던)(?=\s)(?!\s(?:그\s?)?(?:날|때|밤))(?!\s[가-힣]+(?:(?<!하)고|[아어해여와워셔]서)\s)"
# 그날과 오늘을 잇는 말. 다투셨는데, 떨린다더니, 그날과는 달리, 발표처럼. "지난주처럼 지갑을 잃어버리셨군요"는 그날도 지갑이었다는 말이라 아니다
TURN = rf"(?:더니|{ending(20, '있겠')}(?:는데|지만)|(?<=[가-힣])(?<!번)(?<!그날)(?<!그때)(?:처럼|에 이어)|[과와]는?\s?달리|(?:날|때|밤)(?:부터|보다|\s(?:뒤|이후)로?))(?=[\s,])"
CLAUSE = re.compile(f"{TOLD}|{TURN}")
THAT = re.compile(r"^의?\s*그\s[가-힣]+(?!.*(?:[을를도]|까지|마저)\s(?!하))")             # "지난주 그 친구분과 화해하셨군요"의 "그 친구분과"
# 있다고 했던 일을 두고 그 전에 한 말. "어제는 면접을 앞둔 날이셨지요", "지난주에 면접이 잡혔다 하셨지요". "어제 면접 잘 봤다 하셨지요"는 아니다
AHEAD = re.compile(rf"(?<!{ending(20, '있겠')})(?:[라다]고? (?:말?하|그러|들었)|던)|(?<![가-힣])(?<!다고 )들[었은]|말한|앞[두둔]|코앞|전날|(?<=\s)전[이에]|떨(?!어)|걱정|긴장|준비|연습|말씀|이야기|얘기|기억|생각|때문|예약|접수|신청|예매|잡[혔았]")
# 그날에는 아직 앞에 있던 일. "면접을 하루 앞둔 날", "내일 면접이라 떨린다"의 "면접"
COMING = re.compile(r"([가-힣A-Za-z0-9]{2,}?)(?:[을를]?\s(?:(?:하루|이틀|사흘|며칠)\s)?앞둔|\s전날)|(?:내일|모레)\s([가-힣A-Za-z0-9]{2,}?)(?=이?라|인데|이?다(?:[\s,]|$)|이에요|예요|입니다)")
TAIL = "고다서며면던이가은는을를도에로시신셨"          # 한 글자 말에 붙은 토씨나 끝. "맞고", "목이"는 첫 글자만으로 견줄 수 없어 넘어간다
# 덧붙여도 새로 한 말이 없는 것. echoes가 지우고 본다
PLAIN = re.compile(r"(?<![가-힣])(?:오늘[은도]?|하루|종일|온종일|드디어|정말|참|많이|크리스마스[에]?|저녁[에은]?|이\s밤[에]?|생각[이을]?|고생|수고|(?:많으|하|되|나|드|그러|이)(?:셨|시)[가-힣]*|했[가-힣]*|말씀[가-힣]*)(?![가-힣])")
COMMON = set("때문 많이 너무 정말 진짜 다시 아직 계속 먼저 처음 하루 종일 오래 같이 혼자 조금 사람 이야 얘기 생각 긴장 걱정".split())          # 오늘 말과 겹쳐도 무슨 일인지 알려 주지 않는 낱말
ALIAS = {"회사": "출근", "아르바이트": "알바", "핸드폰": "폰", "휴대폰": "폰", "남자친구": "남친", "여자친구": "여친", "어머니": "엄마", "어머님": "엄마", "아버지": "아빠", "아버님": "아빠"}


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
    """그날 있었던 일을 말한 것이 맞는가. 낱말이 겹치거나(싸웠다-싸웠), 줄기가 같거나(다툰-다투셨), 그날 기분이거나, 뜻이 가까우면(젖어서-젖었다) 맞다고 본다."""
    rest, known = AGAIN.sub("", BEFORE.sub("", WHEN.sub("", line))).strip("… "), facts(memory)
    then = [part for part in re.split(r"[.!…]+", line) if past_in(part)]          # "지난주에도 우셨지요. 든든히 드세요."의 "든든히"는 그날 기분이 아니다
    told, felt, did = " ".join(known), " ".join(then), " ".join(split_day(part)[0] for part in then) if then else rest
    felt = re.sub(r"[가-힣]+(?:서|다|고)(?=[\s,])", "", felt)                                              # "불안해서 잠이 안 온다 하셨지요"는 기분만 맞고 일은 지어낸 말이다
    same = (heads(rest) & pairs(told) | heads(told) & pairs(rest)) - {"오늘"} or stems(" ".join(ALONE.findall(did))) & stems(told) or moods(felt) & moods(memory.get("feeling") or "")
    return bool(same) or (near is not None and bool(known) and near(rest, known) >= LINK)


def split_day(part: str) -> tuple[str, str]:
    """한 문장을 그날 이야기와 오늘 이야기로 나눈다. "지난주엔 우산, 오늘은 지갑을 잃어버리셨군요"면 "우산"까지와 그 뒤다."""
    bare = WHEN.sub("", part)
    today = TODAY.search(bare)
    return (bare[:today.start()], bare[today.start():]) if today else (bare, "")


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


def moods(text: str) -> set[str]:
    """낱말의 앞 두 글자에서 둘째 글자의 받침을 뗀 것. 기분은 "지침"과 "지치셨"처럼 받침만 다를 때 같은 말로 본다. "기대"와 "기다리셨"은 다른 말이다."""
    return {word[0] + chr(ord(word[1]) - (ord(word[1]) - ord("가")) % 28) for word in re.findall(r"[가-힣]{2,}", text)}


def done(then: str, name: str, felt: str = "") -> bool:
    """그날 아직 앞에 있던 일을 벌써 치른 것처럼 말했는가. "어제 면접 보셨지요", "어제 면접에서 긴장하셨지요"는 그렇고, "어제 면접 앞두고 떨리셨지요"는 아니다."""
    over = rf"^[이가]\s(?!.*(?:전|앞))|(?<!던 ){re.escape(name)}(?:장?에서|\s?때(?!문)|[은는]\s(?!.*[다고] 하셨))|보(?:[시셨고]|신(?!다))"          # "어제가 면접이라 하셨지요"의 "가"
    return name in then and bool(re.search(over, then) or not (AHEAD.search(then) or THAT.search(then) or moods(then) & moods(felt)))


def mixed(line: str, memory: dict, said: str) -> bool:
    """오늘 일을 그날 일에 섞었는가. 오늘 사원증을 잃어버린 손님에게 "…지난주에는 우산과 사원증을 잃어버리셨지요."라고 하면 안 된다."""
    happened, felt = one_name(" ".join(facts(memory))), one_name(str(memory.get("feeling") or ""))
    told, said = f"{happened} {felt}", one_name(said)          # 그날 기분도 그날 일이다
    for part in re.split(r"[.!…]+", one_name(line)):
        if not past_in(part):
            continue
        (then, after), also = split_day(part), ALSO.search(part)                      # "지난주에도 ~하셨군요"는 그날도 그랬다는 말이다
        now = re.search(r"군요$|다니(?=[\s,])", part.strip())                          # 오늘 들은 일을 말하는 끝
        cut = now and (re.search(TURN, then) if also else CLAUSE.search(then) or THAT.search(then))          # "지난주에 다툰 친구분과 화해를 하셨군요."는 '다툰'까지만 그날 일이다
        then = then[:cut.end()] if cut else then
        if said and any(done(then, name, felt) for found in COMING.findall(told) for name in found if name):          # 그날은 면접 전날이다
            return True
        names = {word[:2] for found in THING.findall(then) for word in found if word}          # "졸업식"과 "졸업했다"도 같은 일이다
        if cut or also or not now:                                                    # 토씨가 없는 이름까지 본다. "지갑 잃고"의 "지갑"
            names |= {word[:2] for word in WORD.findall(DID.sub("", then)) if word[1] not in TAIL}
        if any(name in said and name not in told for name in names - COMMON):
            return True
        did = " ".join(word for word in DID.findall(then) if not moods(word) & moods(felt))
        if stems(did) & stems(said) - stems(happened) - stems(after):                  # "지난주엔 반찬을 받으시고 오늘은 용돈을 받으셨군요"는 괜찮다
            return True
    return False


def missed(line: str, what: str, when: str, near=None) -> str:
    """손님이 있다고 했던 일을 인사에서 제대로 꺼냈는가. 꺼낼 기회가 한 번뿐이라, 못 꺼냈으면 까닭을 돌려준다."""
    name = ([word for word in what.split() if len(word) > 1] or [what])[-1]                # "동생 졸업식"의 "졸업식". 앞 낱말은 지난번 이야기에도 나온다
    about = [part for part in re.split(r"[.!…]+", line) if name in part or linked(part, {"what": what})]
    right = [part for part in about if when in part or times_in(when) & times_in(part)]
    if any(part not in right and (re.search("오늘|내일|모레", part) or times_in(part) and done(split_day(part)[0], name)) for part in about):
        return f"때가 틀렸다. {what}, {when}이다"
    if not right and not any(name in part for part in about) and not linked(line, {"what": name}, near):
        return f"손님이 있다고 했던 일({what})을 꺼내지 않았다"
    return ""


def echoes(line: str, said: str) -> bool:
    """손님 말을 끝만 바꿔 되돌려 준 말인가. "머리가 아파"에 "…머리가 아프시군요."는 듣기만 한 말이다."""
    words, single = re.findall(r"[가-힣]{2,}", PLAIN.sub(" ", line)), set(re.findall(r"(?<![가-힣])[가-힣](?![가-힣])", said))
    known = stems(said)
    return bool(said) and not any(not stems(word) & known and not (len(word) == 2 and word[0] in single) for word in words)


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
