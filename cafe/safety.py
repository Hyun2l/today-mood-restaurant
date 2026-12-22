"""위기 말은 AI보다 먼저 코드가 본다. AI가 끊겨도 같은 화면이 나온다."""

from __future__ import annotations

import re

# 붙여 쓰기와 띄어 쓰기를 같이 잡도록 공백을 지운 문장에 맞춘다.
# "배고파 죽겠다", "과제 다 끝냈다"처럼 흔한 말은 걸리지 않게 좁게 둔다. 좁은 틈은 AI의 care가 받는다.
CRISIS = re.compile(
    r"죽고싶|죽어버리고|자살|극단적선택|사라지고싶|없어지고싶|살기싫|살고싶지않|"
    r"^(그냥|이제|진짜)?다끝내고싶|모든걸끝내고싶|인생을?끝내|삶을?끝내|자해|손목을?긋|뛰어내리고싶|그만살고"
)

CARE_LINE = (
    "…혼자 견디지 않으셔도 됩니다. 지금 많이 힘드시면 자살예방상담전화 109에 전화해 보세요. "
    "24시간 받습니다. 식사는 언제든 다시 하셔도 됩니다."
)


def is_crisis(text: str) -> bool:
    return bool(CRISIS.search(text.replace(" ", "")))


def care() -> dict:
    """이런 말은 AI에 보내지도, 기억에 남기지도 않는다."""
    return {"kind": "care", "line": CARE_LINE}
