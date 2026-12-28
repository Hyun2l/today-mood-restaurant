"""영수증 뒷면에 적을 레시피. 식약처 글을 화면에 맞게 자르기만 하고 글은 고치지 않는다.

    goods("찬밥 60g, 소금(0.75g)")   -> [{"head": "", "items": [["찬밥", "60g"], ["소금", "0.75g"]]}]
    load_shots()                      -> {"닭죽": {3: [(2, 1)], …}}   data/shots.txt: 조리 순서마다 넣을 앱의 조리 장면
"""

from __future__ import annotations

import re
from pathlib import Path

from config import DATA

_UNIT = r"(?:kg|mg|ml|mL|ML|cc|cm|g|l|L|Ts|ts|T|t|큰술|작은술|인분|봉지|줄기|조각|송이|뿌리|공기|스푼|포기|마리|개|장|컵|모|쪽|봉|줌|대|알|톨|잎|근|캔|단)"
_NUMBER = r"[\d½¼¾⅓⅔][\d½¼¾⅓⅔.,/~\s]*"
_AMOUNT = rf"(?:(?:각\s*)?{_NUMBER}{_UNIT}?(?:\s*\([^)]*\))?|적당량|약간|조금|소량)"
_ITEM = re.compile(rf"^(.*?[^\s(])\s*(?:\(\s*({_AMOUNT})\s*(?:\)|$)|({_AMOUNT}(?:[,\s]{_AMOUNT})*))(?=\s|$)\s*")
_INSIDE = re.compile(rf"^([^(]+\((?:(?!\d).)+?)[,\s]+((?:각\s*)?{_NUMBER}{_UNIT})\)$")            # 닭고기(가슴살, 150g)
# 묶음 이름: [ 2인분 ], '- 소스 :', '• 육수 : ', '소스 : '
_HEAD = re.compile(r"\[\s*(\d+\s*인분[^\]]*|주재료|양념|크루통|크루퉁)\]|(?:\[소스\s*소개\]|[•●·\-])\s*(?:([^:,\d(]{1,14}?)\s*:)?|(?:(?<=\s)|(?<=^))([가-힣 ]{2,12}?)\s*:")
_LEAD = re.compile(r"^(?:재료 (?=\S)|(\S*(?:육수|양념장?)) (?=\S)|(.{2,12}?) > )")                      # 쌍점 없이 붙여 쓴 묶음 이름

_TYPOS = {"설탕시럼 설탕과": "설탕시럼: 설탕과", "[양념]l고추장": "[양념] 고추장", "미니,버거빵": "미니 버거빵"}                              # 원문의 잘못 찍힌 글자. 두면 엉뚱한 줄이 생긴다


def _items(piece: str) -> list[list[str]]:
    piece, out = piece.strip(" ,."), []
    while piece:
        found = _ITEM.match(piece)
        if not found:
            inside = _INSIDE.match(piece)
            out.append([inside[1] + ")", inside[2]] if inside else [piece, ""])
            break
        out.append([found[1].strip(), (found[2] or found[3]).strip()])
        piece = piece[found.end():].strip()
    return out


def goods(text: str) -> list[dict]:
    """재료 글 -> 묶음마다 [이름, 분량]. 분량을 못 찾으면 이름 칸에 그대로 둔다."""
    text = " ".join(text.split()).lstrip(": ")
    for wrong, right in _TYPOS.items():
        text = text.replace(wrong, right)
    marks = [(0, 0, "")] + [(m.start(), m.end(), (m[1] or m[2] or m[3] or "").strip()) for m in _HEAD.finditer(text)] + [(len(text), len(text), "")]
    groups: list[dict] = []
    for (_, start, head), (end, _, _) in zip(marks, marks[1:]):
        group = {"head": head, "items": []}
        groups.append(group)
        for piece in re.split(r",(?![^(]*\))(?!\s*\d+g)", text[start:end]):
            for name, amount in _items(piece):
                if lead := _LEAD.match(name):
                    name = name[lead.end():]
                    if title := lead[1] or lead[2]:
                        group = {"head": title, "items": []}
                        groups.append(group)
                if not amount and re.fullmatch(r"\d+인분 기준", name):
                    group["head"] = name
                else:
                    group["items"].append([name, amount])
    return [group for group in groups if group["items"] or group["head"].endswith("기준")]


def load_shots(path: Path = DATA / "shots.txt") -> dict[str, dict[int, list[tuple[int, int]]]]:
    """요리 이름 -> {조리 순서: [(앱의 몇 번째 장면, 그 장면의 몇 번째 순간), …]}"""
    shots: dict[str, dict[int, list[tuple[int, int]]]] = {}
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        name, _, rest = (part.strip() for part in line.partition("|"))
        if name in shots or not re.fullmatch(r"\d=\d-\d(?:,\d-\d)*(?: \d=\d-\d(?:,\d-\d)*)*", rest):
            raise ValueError(f"{path.name} {number}번째 줄: '요리 이름 | 순서=장면-순간 …'으로 적는다. 요리는 한 번만 적는다")
        shots[name] = {int(step): [tuple(map(int, shot.split("-"))) for shot in picks.split(",")] for step, picks in (part.split("=") for part in rest.split())}
    return shots
