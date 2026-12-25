"""요리 자료. data/menu.txt(사람이 고치는 표)와 식약처 레시피를 합친다.

재료 글자에서 알레르기와 화면에 그릴 모양을 저절로 만든다. 그래서 요리를 더하려면 표에 한 줄만 적으면 된다.
더 다듬고 싶은 요리는 cards/에 카드를 쓴다. 카드에 적은 손님 말, 장면, 모양, 이름, 한마디가 먼저다.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from config import DATA, ROOT
from words import josa

# 요리표의 그릇 이름 -> 화면이 쓰는 이름
KINDS = {
    "국그릇": "bowl", "밥그릇": "rice", "면접시": "plate", "구이": "steak", "볶음": "fry", "전": "jeon", "컵": "cup", "유리잔": "glass", "김밥": "roll",
    "주먹밥": "onigiri", "빵": "bread", "쿠키": "cookie", "경단": "ball", "케이크": "cake", "타르트": "tart", "빙수": "ice", "샐러드": "leaf",
}
FIRES = {"냄비": "pot", "팬": "pan", "없음": ""}

# 국물과 소스 빛깔. 끓기 전 색, 끓은 뒤 색.
TINTS = {
    "맑은": ("#e2d9b0", "#efe6c4"), "된장": ("#8a6a3e", "#b5803c"), "빨강": ("#a03a28", "#d2452b"),
    "크림": ("#e6dcc0", "#f7efd8"), "카레": ("#b5782a", "#e0a03a"), "토마토": ("#a8402a", "#d9573a"),
    "로제": ("#e39a8a", "#f3b9a8"), "간장": ("#5f3a22", "#8a5530"), "초코": ("#3a2012", "#5c3317"),
    "콩": ("#d8d0b4", "#ece4c8"), "호박": ("#d98a2e", "#f0b04a"), "팥": ("#5a2430", "#8a3a46"),
    "미역": ("#d9c48e", "#b9b27a"), "노릇": ("#c98a3a", "#e9b85a"), "김": ("#22382a", "#2f4a35"), "유부": ("#b8803a", "#d9a250"),
    "없음": ("#e9d8b0", "#f6ead0"),
}

# 재료 글자 -> 화면 모양. 위에 있을수록 먼저 고른다. (찾는 말, 부르는 말, 색 둘, 모양, 도마에 올리나)
PARTS = [
    (r"황태|북어", "황태", "#ecbc6c", "#dca878", "strip", True),
    (r"낙지|쭈꾸미|주꾸미|문어|오징어", "낙지", "#d98a7a", "#f0c4b4", "strip", True),
    (r"전복", "전복", "#f0e2cf", "#d9b8a8", "slab", True),
    (r"연어", "연어", "#f29a76", "#f7b89a", "slab", True),
    (r"고등어", "고등어", "#6f8a90", "#a9bcc0", "slab", True),
    (r"대구살|민어", "생선살", "#f6efe0", "#e6dac4", "cube", True),
    (r"새우", "새우", "#f0a58a", "#f7c9b0", "blob", False),
    (r"홍합|바지락|조개|굴 ", "조개", "#d8c4a4", "#b9a184", "blob", False),
    (r"닭", "닭고기", "#f3dcc0", "#e7c49a", "blob", True),
    (r"L\.*A갈비|소고기|쇠고기|소불고기|안심|양지|등심얇게", "소고기", "#8a4b2a", "#6b3a28", "slab", True),
    (r"돼지|돈육|베이컨", "돼지고기", "#e0a08a", "#c97a62", "slab", True),
    (r"떡볶이떡|조랭이떡", "떡", "#fbf3e2", "#f1e6cc", "tteok", False),
    (r"찹쌀", "찹쌀떡", "#fbf6e6", "#f1e6cc", "tteok", True),
    (r"어묵", "어묵", "#d8a766", "#c98f4c", "slab", True),
    (r"순두부|두부", "두부", "#fbf3e2", "#f1e6cc", "cube", True),
    (r"김치", "김치", "#c4472e", "#e0785a", "slab", True),
    (r"톳", "톳", "#22382a", "#3a5240", "strip", True),
    (r"미역|매생이", "미역", "#2f4a35", "#47604c", "flake", True),
    (r"자색고구마", "자색고구마", "#7a4a8a", "#a07ab0", "cube", True),
    (r"단호박", "단호박", "#e8943a", "#f6c56a", "cube", True),
    (r"(?<!자색)고구마", "고구마", "#d98a3a", "#f0c27a", "cube", True),
    (r"감자(?!전분)", "감자", "#f0dca0", "#e2c987", "cube", True),
    (r"고사리", "고사리", "#7a5a3a", "#9a7a54", "strip", True),
    (r"콩나물|숙주", "숙주", "#f4ecc4", "#e2cf7a", "strip", False),
    (r"토마토", "토마토", "#d2452b", "#ee7a5a", "dice", True),
    (r"당근", "당근", "#df7a2f", "#ee9544", "dice", True),
    (r"애호박", "애호박", "#9cc25a", "#c5d98c", "coin", True),
    (r"오이", "오이", "#7faf62", "#b7d49a", "coin", True),
    (r"무\(|무 \d", "무", "#f4f1e4", "#e2decb", "slab", True),
    (r"버섯|양송이", "버섯", "#b08a5c", "#8a6a44", "blob", True),
    (r"파프리카|피망", "파프리카", "#e0502e", "#f2b13c", "strip", True),
    (r"가지\(|가지 \d", "가지", "#5a3a6a", "#8a6a9a", "coin", True),
    (r"브로[콜컬]리", "브로콜리", "#5f8f4a", "#7faf62", "blob", True),
    (r"시금치|미나리|쑥갓|나물|상추|양상추|새싹|청경채|아스파라거스|바질", "푸른 채소", "#5f8f4a", "#8ab86a", "flake", True),
    (r"수박", "수박", "#e23b4a", "#f27a84", "cube", True),
    (r"복숭아", "복숭아", "#f0a878", "#f7c9a4", "slab", True),
    (r"키위|블루베리|체리", "과일", "#7faf62", "#4a5a9a", "dice", True),
    (r"크랜베리", "크랜베리", "#b8304a", "#d9607a", "dice", False),
    (r"바나나", "바나나", "#f6e2a0", "#e9c96a", "coin", True),
    (r"팥", "팥", "#6b2a34", "#8d3a44", "dice", False),
    (r"유부", "유부", "#d9a250", "#c08a3a", "slab", False),
    (r"크림치즈|치즈", "치즈", "#f6d36a", "#fff1b0", "dice", True),
    (r"호두|아몬드|땅콩", "견과", "#c99a5e", "#a87a44", "dice", True),
    (r"양파", "양파", "#f6f0dc", "#e2d8b4", "ring", True),
    (r"대파|쪽파|파\(|파 \d", "대파", "#84ad5c", "#b9cf86", "ring", True),
    (r"생강", "생강", "#e2c078", "#f0d9a0", "coin", True),
    (r"당면|스파게티|푸실리|펜네|파스타|라면|국수|생면|메밀면|실곤약", "면", "#f3e2b8", "#e2c987", "strip", False),
    (r"달걀|계란", "달걀", "#f2b13c", "#fff1c0", "dice", False),
]

# 현호 님이 만든 알레르기 표. 재료 글자에서 읽는다. (손님이 하는 말, 재료 글자)
ALLERGENS = {
    "우유": (r"우유|유제품|유당|치즈|버터", r"우유|밀크|버터|치즈|크림|요거트|요구르트"),
    "밀": (r"밀가루|글루텐|(?<![가-힣])밀(?=[\s을은이도만과에,알못]|$)", r"밀가루|박력분|파스타|스파게티|펜네|푸실리|국수|면|빵|바게트|어묵|고추장|간장"),
    "달걀": (r"달걀|계란", r"달걀|계란|마요네즈"),
    "땅콩": (r"땅콩", r"땅콩"),
    "새우": (r"새우|갑각류", r"새우"),
    "게": (r"꽃게|갑각류|(?<![가-힣])게(?=[\s를는도만랑와에,알못]|$)", r"꽃게|게살|게장|대게"),
    "대두": (r"대두|(?<!땅)콩", r"두부|된장|간장|고추장|(?<!땅)콩|두유"),
    "견과": (r"견과|호두|아몬드|(?<![가-힣])잣", r"호두|잣|아몬드"),
    "조개": (r"조개|바지락|(?<![가-힣])굴|홍합|전복", r"조개|바지락|굴\s|홍합|전복|굴소스"),
    "토마토": (r"토마토", r"토마토|케첩|케찹"),
    "복숭아": (r"복숭아", r"복숭아"),
    "돼지고기": (r"돼지", r"돼지|돈육|베이컨|햄|삼겹"),
    "쇠고기": (r"소고기|쇠고기", r"소고기|쇠고기|소불고기|안심|L\.*A갈비|등심얇게"),
    "닭고기": (r"닭고기|(?<![가-힣])닭", r"닭"),
    "생선": (r"생선|등푸른", r"고등어|연어|대구|민어|황태|참치|도미|가다랑어|멸치|앤쵸비"),
}


# 먹기 전에 눈에 보이는 것. 맛 설명에서 먼저 걸리는 말로 앞을 짓고, 김이 안 나는 요리는 그릇마다 다른 말로 끝낸다
SEEN = [("뜨겁", "뜨거워"), ("뜨거", "뜨거워"), ("따뜻", "따뜻해"), ("차갑", "시원해"), ("바삭", "바삭해"), ("폭신", "폭신해"), ("촉촉", "촉촉해"), ("말랑", "말랑해"),
        ("쫀득", "쫀득해"), ("쫄깃", "쫄깃해"), ("부드럽", "부드러워"), ("맵", "매워"), ("매콤", "매콤해"), ("든든", "든든해"), ("달", "달콤해")]
SPOTTED = {"glass": "잔에 물방울이 맺혔다", "ice": "얼음이 소복하다", "leaf": "잎이 파릇하다", "roll": "한 입에 쏙 들어가겠다", "bread": "속이 꽉 찼다", "cookie": "아직 온기가 있다",
           "ball": "동글동글하다", "cake": "한 조각이 큼직하다", "tart": "색이 곱다", "cup": "숟가락이 폭 들어가겠다"}


@dataclass
class Dish:
    id: int
    name: str
    kind: str
    fire: str
    tint: str
    taste: str
    when: list[str]
    source_name: str
    method: str
    ingredients: str
    allergens: list[str] = field(default_factory=list)
    days: list[str] = field(default_factory=list)
    scenes: list[str] = field(default_factory=list)
    look: dict = field(default_factory=dict)
    title: str = ""                                          # 카드에 적은 이름과 한마디. AI가 없을 때 쓴다
    lines: list[str] = field(default_factory=list)

    def public(self) -> dict:
        return {"id": self.id, "name": self.name, "kind": self.kind, "scenes": self.scenes, "look": self.look,
                "path": self.path, "taste": self.taste.split(".")[0], "bite": self.taste.replace(". ", ".. ") + "..",
                "sight": self.sight}

    @property
    def sight(self) -> str:
        """첫술을 뜨기 전에 손님이 하는 생각. '따뜻해 보이는 호박죽이다.. 김이 난다..'"""
        looks = next((seen for word, seen in SEEN if word in self.taste), "맛있어")
        rest = "김이 난다" if self.fire else SPOTTED.get(self.kind, "보기만 해도 산뜻하다" if "차갑" in self.taste else "양이 넉넉하다")
        return f"{looks} 보이는 {josa(self.name, '이다/다')}.. {rest}.."

    @property
    def path(self) -> list[str]:
        """어떤 요리 장면을 보여 줄까. 불을 쓰지 않는 요리는 끓이는 장면을 건너뛴다."""
        return ["k1", "k2", "k3"] if self.fire else ["k1", "k3"]


def allergens_in(ingredients: str) -> list[str]:
    return sorted(name for name, (_said, inside) in ALLERGENS.items() if re.search(inside, ingredients))


ALLERGY = r"(?:알레르기|알러지)(?![은는이가도]?\s*없)"
FOOD = "|".join(said for said, _inside in ALLERGENS.values())
LINK = rf"(?:{FOOD}|[은는을를이가도만랑과와에,·\s]|고기|류|하고|든|들어간|[건것거]|다|전혀|아예|절대|원래|잘|먹으면)*+"      # "우유, 계란, 새우 다"처럼 이어지는 말


def allergens_said(text: str) -> set[str]:
    """손님이 '못 먹는다'고 말한 재료. 오늘 낼 요리를 거를 때 쓰므로 헷갈리면 빼는 쪽으로 읽는다."""
    if not re.search(rf"{ALLERGY}|(?:못|안)\s*먹|먹지\s*(?:못|않)|빼\s*[줘주고]|없이\s*[해주]", text):
        return set()
    return {name for name, (said, _inside) in ALLERGENS.items() if re.search(said, text)}


def allergens_noted(note: str, said: str) -> set[str]:
    """AI가 적어 둔 입맛에서 못 먹는 재료만 고른다. "우유"처럼 이름만 적었으면 손님이 한 말을 보고 정한다."""
    heard = note if "좋아" in note else f"{said}. {note}"
    return allergens_said(heard) & {name for name, (word, _inside) in ALLERGENS.items() if re.search(word, note)}


def never_eats(text: str) -> set[str]:
    """다음에 와도 빼야 할 재료. '우유 알레르기', '새우는 못 먹어요'처럼 재료에 바로 이어진 말만 읽는다.

    "점심도 못 먹고 우유만 마셨다"를 듣고 앞으로 우유를 계속 빼면 안 된다.
    """
    return {name for name, (said, _inside) in ALLERGENS.items()
            if re.search(rf"(?:{said}){LINK}(?:{ALLERGY}|(?:못|안)\s*먹(?!었|은|을|고|어\s*[봤본]|는(?:대|다고|다는)))", text)}


def find_parts(ingredients: str) -> list[tuple]:
    return [part for part in PARTS if re.search(part[0], ingredients)]


def make_look(kind: str, fire: str, tint: str, parts: list[tuple]) -> dict:
    """재료에서 화면 모양을 만든다. 도마에 올릴 것 둘, 냄비에 넣을 것 셋."""
    cut = [p for p in parts if p[5]][:2] or [("", "대파", "#84ad5c", "#b9cf86", "ring", True) if tint in ("맑은", "된장", "빨강", "간장", "노릇") else ("", "떡", "#fbf6e6", "#f1e6cc", "tteok", True)]
    if len(cut) == 1:
        cut = cut * 2
    add = (parts + cut)[:3]
    while len(add) < 3:
        add.append(add[-1])
    look = {
        "cut": [{"rod": [p[2], p[3]], "flat": [1, 1], "bits": [p[2], p[3]], "shape": None if p[4] in ("ring", "blob") else p[4]} for p in cut],
        "vessel": fire or "pot",
        "soup": list(TINTS[tint]),
        "add": [[p[2], p[4]] for p in add],
        "chunk": [[add[0][2], add[0][4]], [add[1][2], add[1][4]]],
        "garnish": ["scallion"] if kind == "bowl" and tint in ("맑은", "된장", "빨강") else [],
        "tint": tint,
        "noodle": any(p[1] == "면" for p in parts),
    }
    if kind == "rice":
        colors = [p[2] for p in (parts + cut)][:5]
        while len(colors) < 5:
            colors += [p[3] for p in (parts + cut)]
        look["arrange"] = {"rice": "#fff6dc", "parts": colors[:5], "mid": [add[0][2], add[0][3]]}
        look["soup"] = None
    return look


def make_scenes(kind: str, fire: str, tint: str, method: str, parts: list[tuple]) -> list[str]:
    names = list(dict.fromkeys(p[1] for p in parts if p[5]))[:2] or ["재료"]
    first = josa(josa(names[0], "과/와") + " " + names[1] if len(names) == 2 else names[0], "을/를") + " 썬다"
    if not fire:
        middle = "차갑게 둔 것을 꺼낸다"
    elif method == "튀기기":
        middle = "바삭하게 튀겨 낸다"
    elif method == "굽기":
        middle = "앞뒤로 노릇하게 굽는다"
    elif fire == "pan":
        middle = "센 불에 달달 볶는다"
    elif tint in ("크림", "호박", "팥"):
        middle = "약한 불에서 천천히 젓는다"
    else:
        middle = "보글보글 끓인다"
    last = {
        "rice": "밥 위에 가지런히 올린다", "bowl": "그릇에 넉넉히 담는다", "cup": "컵에 따른다", "glass": "유리잔에 담는다", "fry": "접시에 수북이 담는다",
        "jeon": "접시에 조심조심 옮긴다", "roll": "나란히 줄을 세운다", "onigiri": "세모나게 뭉친다", "bread": "차곡차곡 쌓는다", "cookie": "접시에 하나씩 놓는다",
        "ball": "동글동글 빚는다", "cake": "접시에 한 조각 올린다", "tart": "위에 하나씩 올린다", "ice": "소복하게 쌓아 올린다", "leaf": "큰 그릇에 버무린다",
    }.get(kind, "접시에 담는다")
    return [first, middle, last]


def load_days(numbers: dict[str, int], path: Path = DATA / "days.txt") -> dict[int, list[str]]:
    """[요리 이름] 아래 적힌 손님 말을 요리 번호로 묶는다."""
    days: dict[int, list[str]] = {}
    here = None
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            here = numbers.get(line[1:-1].strip())
            if here is None:
                raise ValueError(f"{path.name} {number}번째 줄: 요리표에 없는 이름이다 {line}")
        elif here is None:
            raise ValueError(f"{path.name} {number}번째 줄: 먼저 [요리 이름]을 적는다")
        else:
            days.setdefault(here, []).append(line)
    return days


def load_cards(folder: Path = ROOT / "cards") -> dict[int, dict]:
    return {int(p.stem): json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))}


def load_menu(table: Path = DATA / "menu.txt", recipes: Path = DATA / "recipes.json") -> dict[int, Dish]:
    source = {item["rcp_seq"]: item for item in json.loads(recipes.read_text(encoding="utf-8"))}
    cards = load_cards()
    menu: dict[int, Dish] = {}
    for number, raw in enumerate(table.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        cells = [cell.strip() for cell in line.split("|")]
        if len(cells) != 7:
            raise ValueError(f"{table.name} {number}번째 줄: 칸이 7개여야 하는데 {len(cells)}개다")
        seq, name, kind, fire, tint, taste, when = cells
        if kind not in KINDS or fire not in FIRES or tint not in TINTS:
            raise ValueError(f"{table.name} {number}번째 줄: 그릇·불·빛깔 이름을 확인한다 ({kind}, {fire}, {tint})")
        doc = source.get(int(seq))
        if doc is None:
            raise ValueError(f"{table.name} {number}번째 줄: 식약처 번호 {seq}가 없다")
        if int(seq) in menu:
            raise ValueError(f"{table.name} {number}번째 줄: {seq}번이 두 번 나온다")
        parts, card = find_parts(doc["ingredients"]), cards.get(int(seq))
        kind = KINDS[kind]
        dish = Dish(int(seq), name, kind, FIRES[fire], tint, taste, [w.strip() for w in when.split(",") if w.strip()],
                    doc["dish_name"], doc["method"], doc["ingredients"])
        dish.allergens = sorted(set(allergens_in(doc["ingredients"])) | set((card or {}).get("allergens", [])))
        dish.look = dict(card["look"]) if card else make_look(kind, dish.fire, tint, parts)
        dish.look["chunk"] = dish.look["chunk"] or dish.look["add"][:2]
        dish.scenes = card["scenes"] if card else make_scenes(kind, dish.fire, tint, doc["method"], parts)
        if card:
            dish.days, dish.title, dish.lines = list(card.get("days", [])), card.get("title", ""), list(card.get("keeper", []))
        menu[dish.id] = dish
    for number, lines in load_days({dish.name: dish.id for dish in menu.values()}).items():
        menu[number].days += lines
    return menu
