"""조사 붙이기, 날짜를 사람 말로 바꾸기."""

from __future__ import annotations

import re
from datetime import date


def has_final(word: str) -> bool:
    """마지막 글자에 받침이 있는가."""
    for ch in reversed(word):
        if "가" <= ch <= "힣":
            return (ord(ch) - 0xAC00) % 28 != 0
        if ch.isalnum():
            return ch in "013678LMNRlmnr"
    return False


def josa(word: str, pair: str) -> str:
    """josa('당근', '을/를') -> '당근을'. 앞이 받침 있을 때, 뒤가 없을 때."""
    with_final, without = pair.split("/")
    return word + (with_final if has_final(word) else without)


def ago(then: date, today: date) -> str:
    """기억을 말할 때 쓸 날짜. 모델이 날짜를 지어내지 않게 코드가 정해 준다."""
    days = (today - then).days
    if days <= 0:
        return "오늘"
    if days == 1:
        return "어제"
    if days == 2:
        return "그저께"
    if days < 7:
        return f"{days}일 전"
    if days < 14:          # 월요일에 열이틀 전은 지난주가 아니다
        return "지난주" if days <= today.weekday() + 7 else f"{days}일 전"
    if days < 28:
        return f"{days // 7}주 전"
    if days < 60:
        return "지난달" if (today.month - then.month) % 12 == 1 else f"{days // 7}주 전"
    if days < 365:
        return f"{days // 30}달 전"
    return "작년" if today.year - then.year == 1 else "오래전"


def season(today: date) -> str:
    return {12: "겨울", 1: "겨울", 2: "겨울", 3: "봄", 4: "봄", 5: "봄", 6: "여름", 7: "여름", 8: "여름"}.get(today.month, "가을")


# ---------- 활용 ----------
# 글자 하나를 첫소리, 가운뎃소리, 받침 번호로 나눈다. 가운뎃소리 0ㅏ 4ㅓ 6ㅕ 8ㅗ 9ㅘ 10ㅙ 11ㅚ 13ㅜ 14ㅝ 18ㅡ 20ㅣ, 받침 4ㄴ 8ㄹ 20ㅆ
def split(letter: str) -> tuple[int, int, int]:
    code = ord(letter) - 0xAC00
    return code // 588, code % 588 // 28, code % 28


def join(first: int, middle: int, last: int = 0) -> str:
    return chr(0xAC00 + first * 588 + middle * 28 + last)


WORN = re.compile(r"(?<![가-힣])(놀|만들|힘들|떠들|흔들|까불|졸|울|팔|풀|살|빌|밀|끌|벌|돌)(?:으(?=[시셨신십실])|(은)(?=\s날(?![가-힣])))")


def spell(text: str) -> str:
    """ㄹ이 떨어져야 하는 말을 바로잡는다. '놀으셨군요'는 '노셨군요', '놀은 날'은 '논 날'이다."""
    return WORN.sub(lambda found: found[1][:-1] + join(*split(found[1][-1])[:2], 4 if found[2] else 0), text)


def past_stem(word: str) -> str:
    """'떨어졌, 받았, 했'에서 '떨어지, 받, 하'를 얻는다. 소리만으로 가릴 수 없는 말(들었, 걸었, 지었)은 빈 글자다."""
    if not word or split(word[-1])[2] != 20 or word[-2:] in ("들었", "걸었", "물었", "지었", "부었", "나았", "이었") and len(word) == 2:
        return ""
    if word[-1] in "있겠" or re.search(r"(?:실었|깨달았|도왔|고왔|[파노]랬|[그이저]랬|어땠|하얬|빨갰|까맸|퍼렜)$", word):          # 지나간 말이 아니거나, 규칙대로 바뀌지 않는다
        return ""
    head, last = word[:-1], word[-1]
    first, middle, _ = split(last)
    if last in "았었" and head:
        return head
    if last == "였" and head:
        return head + "이"
    if last in "랐렀" and head and split(head[-1])[2] == 8:         # 몰랐-모르, 불렀-부르
        return head[:-1] + join(*split(head[-1])[:2]) + "르"
    if last == "했":
        return head + "하"
    if middle in (0, 4) and first in (1, 4, 8, 10, 15, 17):           # 껐-끄, 떴-뜨, 바빴-바쁘, 썼-쓰, 컸-크, 아팠-아프
        return head + join(first, 18)
    return head + join(first, {6: 20, 9: 8, 14: 13, 10: 11}.get(middle, middle))


def day_of(stem: str) -> str:
    """'떨어지'를 '떨어진'으로. '~한 날'의 '~한'이다."""
    first, middle, last = split(stem[-1])
    if last in (0, 8):
        return stem[:-1] + join(first, middle, 4)
    return stem + ("던" if stem[-1] in "있없" else "은")


def honored(stem: str) -> str:
    """'떨어지'를 '떨어지셨'으로."""
    first, middle, last = split(stem[-1])
    return stem[:-1] + join(first, middle) + "셨" if last in (0, 8) else stem + "으셨"
