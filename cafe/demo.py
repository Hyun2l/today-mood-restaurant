"""발표용 손님 '단골'. 2주 동안 여덟 번 다녀간 기록이며, 꾸며 낸 이야기다.

주소 끝에 ?guest=demo 를 붙여 들어가면 그날 날짜에 맞춰 기록이 저절로 만들어진다.
주방 뒤편의 '처음으로'를 누르면 다시 이 상태로 돌아간다.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from memory import Memory

GUEST = "demo"

# 며칠 전, 손님 말, 풀어 적은 일, 기분, 어떤 날, 요리 번호, 주인장 한마디, 식후 한 줄
VISITS = [
    (14, "첫 출근인데 하루 종일 긴장했다", "처음 출근해 긴장한 날", "긴장, 뿌듯함", "떨리는 날", 782, "…처음은 원래 깁니다.", "이름을 세 번이나 다시 말했다"),
    (12, "우산 잃어버리고 비 다 맞음", "우산을 잃어버리고 비를 맞은 날", "속상함, 지침", "지친 날", 2991, "…국물이 뜨겁습니다. 천천히요.", "양말까지 다 젖었다"),
    (10, "친구랑 싸웠다. 내가 먼저 짜증 냄", "친구와 다툰 날", "화, 미안함", "지친 날", 250, "…맵지요. 물은 여기 있습니다.", "먼저 연락할까 말까"),
    (8, "룸메가 말도 없이 설거지를 다 해 놨다", "룸메이트가 챙겨 준 날", "고마움", "기쁜 날", 2958, "…좋은 사람이 옆에 있군요.", "고맙다는 말을 못 했다"),
    (7, "엄마가 반찬을 한 상자 보내 줬다", "엄마가 반찬을 보내 준 날", "그리움, 든든함", "기쁜 날", 137, "…밥은 더 있습니다.", "멸치볶음이 제일 맛있다"),
    (5, "발표하다가 말을 더듬었다", "발표에서 말을 더듬은 날", "창피함, 아쉬움", "지친 날", 450, "…끝까지 하셨으면 됐습니다.", "그래도 끝까지는 했다"),
    (3, "집 가는 길에 첫눈 봤다", "첫눈을 본 날", "설렘", "기쁜 날", 747, "…오늘은 길이 하얗겠군요.", "사진은 다 흔들렸다"),
    (1, "내일 면접이라 떨린다", "면접을 하루 앞둔 날", "불안, 기대", "떨리는 날", 1055, "…목부터 따뜻하게 하시지요.", "자기소개를 열 번 읽었다"),
]
PLANS = [(1, "면접", 0)]          # 며칠 전에 말했나, 무슨 일, 오늘부터 며칠 뒤


def moment(today: date, days: int) -> datetime:
    return datetime.combine(today - timedelta(days=days), time(20, 10))


def seed(memory: Memory, menu: dict, today: date | None = None, guest: str = GUEST) -> int:
    today = today or date.today()
    memory.forget_all(guest)
    made = {}
    for days, said, event, feeling, mood, dish, line, diary in VISITS:
        made[days] = memory.add_visit(guest, moment(today, days), said, event, feeling, {"id": dish, "name": menu[dish].name}, line, diary, "", False, mood)
    for days, what, after in PLANS:
        on = today + timedelta(days=after)
        memory.add_note(guest, "plan", today - timedelta(days=days), f"{what} ({on.isoformat()})", {"what": what, "on": on.isoformat(), "from": str(made[days])})
    memory.add_note(guest, "made", today, "단골 기록을 만든 날", {})          # 영수증을 골라 지워도 언제 만든 기록인지 남는다
    return len(VISITS)


def refresh(memory: Memory, menu: dict, today: date | None = None) -> bool:
    """기록이 없거나 다른 날에 만든 것이면 오늘 기준으로 새로 만든다. 몇 장을 지웠어도 오늘 만든 것이 남아 있으면 그대로 둔다."""
    today = today or date.today()
    if any(note["day"] == today.isoformat() for note in memory.notes(GUEST, "made")):
        return False
    seed(memory, menu, today)
    return True
