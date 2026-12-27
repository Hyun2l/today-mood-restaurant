"""주인장 말 검사. AI가 쓴 말은 손님에게 나가기 전에 모두 여기를 지난다."""

from __future__ import annotations

import re

LONGEST = 42
LINK = 0.49          # 뜻이 이만큼 가까우면 그날 일을 말한 것으로 본다. 직접 쓴 41문장으로 재서 정했다(docs/실험.md)
# 기분이나 마음을 고친다는 말만 막는다. "속을 달래세요", "몸부터 녹이세요"는 몸 이야기라 괜찮다
CLAIM = re.compile(r"(?:기분|마음|슬픔|우울|피로|스트레스|시름)[가-힣]*\s*(?:\w{1,3}\s*)?(?:풀|달래|달랠|녹|낫|나아|가벼워|고쳐|좋아질)|고쳐\s*(?:드|줄|준)|치유|힐링|위로(?:해|가\s*되)|괜찮아질|나아질")
CHEER = re.compile(r"힘내|힘\s*내|파이팅|화이팅|응원|할\s*수\s*있|포기하지|긍정|소중한|시길\s*바|기를\s*바|셨으면\s*(합|좋)")
ASKING = re.compile(r"\?|(습니까|ㅂ니까|나요|까요|가요|는지요|은가요|래요)[\s.…]*$")
POLITE = re.compile(r"(요|니다|십시오)$")
EXACT = re.compile(r"어제|그저께|\d+일 전|지난주|\d+주 전|지난달|\d+달 전|작년|일주일 전|며칠 전")
VAGUE = re.compile(r"지난번|저번|그때|그날|전에도|전에는|지난날|옛날|예전|(?:(?<!오)늘|항상|매번|언제나)(?=\s.*셨)")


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
