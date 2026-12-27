"""조사 붙이기, 날짜를 사람 말로 바꾸기."""

from __future__ import annotations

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
    if days < 14:
        return "지난주"
    if days < 28:
        return f"{days // 7}주 전"
    if days < 60:
        return "지난달"
    if days < 365:
        return f"{days // 30}달 전"
    return "작년" if today.year - then.year == 1 else "오래전"


def season(today: date) -> str:
    return {12: "겨울", 1: "겨울", 2: "겨울", 3: "봄", 4: "봄", 5: "봄", 6: "여름", 7: "여름", 8: "여름"}.get(today.month, "가을")
