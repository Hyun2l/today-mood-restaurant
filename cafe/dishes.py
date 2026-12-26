"""요리 자료. data/menu.txt(사람이 고치는 표)와 식약처 레시피를 합친다.

재료 글자에서 알레르기와 화면에 그릴 모양을 저절로 만든다. 그래서 요리를 더하려면 표에 한 줄만 적으면 된다.
요리마다 흔히 아는 모습으로 담는 법은 looks.py에, 레시피의 조리 순서는 steps.py에 있고, 거기 없는 요리는 재료로 만든다.
영수증 뒷면의 레시피는 recipe.py가 만들고, 거기 넣을 조리 장면은 data/shots.txt에 있다.
더 다듬고 싶은 요리는 cards/에 카드를 쓴다. 카드에 적은 손님 말, 장면, 모양, 이름, 한마디가 먼저다.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

from config import DATA, ROOT
from looks import lay_out
from recipe import goods, load_shots
from steps import steps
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

class Part(NamedTuple):
    find: str                                                # 재료 글자에서 찾는 말
    name: str                                                # 부르는 말
    called: str                                              # 요리 이름에 나오는 말. 이름에 나온 재료를 먼저 보여 준다
    model: str                                               # 모형 이름 (design/blender/food/ingredients.py)
    board: bool                                              # 도마에 올려 써나


# 재료 글자 -> 화면 모형. 위에 있을수록 먼저 고른다.
PARTS = [Part(*row) for row in (
    (r"황태|북어", "황태", "황태", "hwangtae", True),
    (r"낙지|쭈꾸미|주꾸미|문어|오징어", "낙지", "낙지|해물", "nakji", True),
    (r"전복", "전복", "전복", "jeonbok", True),
    (r"연어", "연어", "연어", "salmon", True),
    (r"고등어", "고등어", "고등어", "mackerel", True),
    (r"대구살|민어", "생선살", "대구|매운탕", "whitefish", True),
    (r"새우", "새우", "새우|해물", "shrimp", False),
    (r"홍합|바지락|조개|굴 ", "조개", "조개|해물", "clam", False),
    (r"닭", "닭고기", "닭|치킨", "chicken", True),
    (r"L\.*A갈비|소고기|쇠고기|소불고기|안심|양지|등심얇게", "소고기", "소고기|불고기|갈비탕|안심|LA", "beef", True),
    (r"돼지|돈육|베이컨", "돼지고기", "돼지|제육|수육|갈비찜|돈가스", "pork", True),
    (r"떡볶이떡|조랭이떡", "떡", "떡", "tteok", False),
    (r"찹쌀", "찹쌀떡", "떡|경단", "chapssal", True),
    (r"어묵", "어묵", "어묵", "eomuk", True),
    (r"순두부|두부", "두부", "두부", "tofu", True),
    (r"김치", "김치", "김치", "kimchi", True),
    (r"톳", "톳", "톳", "tot", True),
    (r"미역|매생이", "미역", "미역", "miyeok", True),
    (r"자색고구마", "자색고구마", "자색고구마", "purple", True),
    (r"단호박", "단호박", "호박", "squash", True),
    (r"(?<!자색)고구마", "고구마", "고구마", "goguma", True),
    (r"감자(?!전분)", "감자", "감자", "potato", True),
    (r"고사리", "고사리", "고사리", "gosari", True),
    (r"콩나물|숙주", "숙주", "숙주", "sprout", False),
    (r"토마토", "토마토", "토마토", "tomato", True),
    (r"당근", "당근", "당근", "carrot", True),
    (r"애호박", "애호박", "애호박", "zucchini", True),
    (r"오이", "오이", "냉면", "cucumber", True),
    (r"무\(|무 \d", "무", "무", "radish", True),
    (r"버섯|양송이", "버섯", "버섯", "mushroom", True),
    (r"파프리카|피망", "파프리카", "파프리카", "paprika", True),
    (r"가지\(|가지 \d", "가지", "가지", "eggplant", True),
    (r"브로[콜컬]리", "브로콜리", "브로콜리", "broccoli", True),
    (r"시금치|미나리|쑥갓|나물|상추|양상추|새싹|청경채|아스파라거스|바질", "푸른 채소", "샐러드|그린", "greens", True),
    (r"수박", "수박", "수박", "watermelon", True),
    (r"복숭아", "복숭아", "복숭아", "peach", True),
    (r"키위|블루베리|체리", "과일", "과일", "fruit", True),
    (r"크랜베리", "크랜베리", "크랜베리", "cranberry", False),
    (r"바나나", "바나나", "바나나", "banana", True),
    (r"팥", "팥", "팥", "redbean", False),
    (r"유부", "유부", "유부", "yubu", False),
    (r"크림치즈|치즈", "치즈", "치즈", "cheese", True),
    (r"호두|아몬드|땅콩", "견과", "견과", "nuts", True),
    (r"양파", "양파", "양파", "onion", True),
    (r"대파|쪽파|파\(|파 \d", "대파", "대파", "scallion", True),
    (r"생강", "생강", "생강", "ginger", True),
    (r"당면|스파게티|푸실리|펜네|파스타|라면|국수|생면|메밀면|실곤약", "면", "국수|라면|냉면", "noodle", False),
    (r"달걀|계란", "달걀", "계란", "egg", False),
)]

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
    recipe: dict = field(default_factory=dict)               # 영수증 뒷면. 식약처 이름, 재료, 조리 순서와 순서마다 넣을 장면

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
        """화면이 차례로 보여 줄 조리 장면. 레시피의 순서대로이고(steps.py) 요리마다 둘에서 넷이다."""
        return [f"k{i}" for i in range(1, len(self.look["acts"]) + 1)]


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


def find_parts(ingredients: str) -> list[Part]:
    return [part for part in PARTS if re.search(part.find, ingredients)]


# 무엇으로 먹나. 이름에서 먼저 걸리는 것을 쓰고, 없으면 그릇을 보고 고른다.
EATEN_WITH = (
    (r"리조또|카레|커리", "spoon"),
    (r"파스타|스테이크|가스|떡볶이|꼬치|강정", "fork"),
    (r"국수|라면|냉면|볶음면|잡채|갈비찜", "chopsticks"),
)
TOOLS = {"plate": "fork", "steak": "chopsticks", "fry": "chopsticks", "jeon": "chopsticks", "roll": "chopsticks", "onigiri": "chopsticks",
         "bread": "fork", "cookie": "fork", "ball": "fork", "cake": "fork", "tart": "fork", "leaf": "fork"}      # 나머지는 숟가락


def eaten_with(name: str, kind: str) -> str:
    return next((tool for word, tool in EATEN_WITH if re.search(word, name)), TOOLS.get(kind, "spoon"))


def make_look(name: str, kind: str, fire: str, tint: str, parts: list[Part]) -> dict:
    """재료에서 화면 모양을 만든다. 도마에 올릴 것 둘(cut), 냄비에 넣을 것 셋(add), 그리고 담는 법(looks.py)."""
    cut = [p.model for p in parts if p.board][:2] or ["scallion" if tint in ("맑은", "된장", "빨강", "간장", "노릇") else "chapssal"]
    cut = (cut * 2)[:2]
    noodle = any(p.name == "면" for p in parts) or bool(re.search("국수|라면|냉면", name))
    melted = {"면"} if noodle and kind == "plate" else set()   # 접시 면 요리는 면을 따로 담는다
    if len(parts) > 1 and (kind in ("tart", "cake", "cup", "cookie", "ball") or "찜" in name):
        melted.add("달걀")                                   # 반죽이나 달걀물로 들어가서 눈에 안 보인다
    seen = sorted((p for p in parts if p.name not in melted), key=lambda p: not re.search(p.called, name))
    add = ([p.model for p in seen] + cut)[:3]
    add += [add[-1]] * (3 - len(add))
    if tint in ("호박", "팥"):
        add[2] = add[0]                                      # 죽에는 이름난 재료만 보이게 한다
    return {"cut": cut, "add": add, "vessel": fire or "pot", "tool": eaten_with(name, kind)} | lay_out(name, kind, fire, tint, TINTS[tint], add, noodle)


PART_NAMES = {part.model: part.name for part in PARTS} | {"zucchini_s": "애호박", "carrot_s": "당근"}
SERVED = {                                                   # 마지막 장면의 자막. 나머지는 '접시에 담는다'
    "rice": "밥 위에 가지런히 올린다", "bowl": "그릇에 넉넉히 담는다", "cup": "컵에 따른다", "glass": "유리잔에 담는다", "fry": "접시에 수북이 담는다",
    "jeon": "접시에 조심조심 옮긴다", "roll": "나란히 줄을 세운다", "onigiri": "나란히 올린다", "bread": "차곡차곡 쌓는다", "cookie": "접시에 하나씩 놓는다",
    "ball": "접시에 소복하게 쌓는다", "cake": "접시에 한 조각 올린다", "tart": "위에 하나씩 올린다", "ice": "소복하게 쌓아 올린다", "leaf": "큰 그릇에 옮겨 담는다",
}


def make_scenes(kind: str, cut: list[str], acts: list[dict]) -> list[str]:
    """장면마다 보여 줄 자막. ' / ' 뒤는 장면 중간에 바뀌는 말이다."""
    names = list(dict.fromkeys(PART_NAMES[model] for model in cut)) or ["재료"]
    first = josa(josa(names[0], "과/와") + " " + names[1] if len(names) == 2 else names[0], "을/를") + (" 채 썬다" if any(model.endswith("_s") for model in cut) else " 썬다")
    said = {"cut": lambda a: f"{first} / {a['flour']}" if a.get("flour") else first, "plate": lambda a: a["say"] or SERVED.get(kind, "접시에 담는다")}
    return [said[a["do"]](a) if a["do"] in said else a["say"] for a in acts]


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
    cards, shots = load_cards(), load_shots()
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
        dish.look = make_look(name, kind, dish.fire, tint, parts) | (card or {}).get("look", {})
        cut, acts = steps(name, kind, dish.fire, dish.look)
        dish.scenes = make_scenes(kind, cut, acts)
        if card:                                             # 카드에 적은 손질과 담기 글을 먼저 쓴다. 조리 장면이 하나면 가운데 글도
            first, middle, last = card["scenes"]
            dish.scenes = [first, *([middle] if len(acts) == 3 else dish.scenes[1:-1]), last]
        dish.look = {k: v for k, v in dish.look.items() if k not in ("add", "pot", "pan")} | {                 # 셋은 조리 순서를 정할 때만 쓴다
            "cut": (cut * 2)[:2], "hot": bool(dish.fire), "acts": [{k: v for k, v in a.items() if k != "say"} for a in acts]}
        if card:
            dish.days, dish.title, dish.lines = list(card.get("days", [])), card.get("title", ""), list(card.get("keeper", []))
        picked = shots.pop(name, {})
        dish.recipe = {"name": name, "source": doc["dish_name"], "goods": goods(doc["ingredients"]),
                       "steps": [{"text": text, "shots": picked.get(n, [])} for n, text in enumerate(doc["steps"], 1)]}
        menu[dish.id] = dish
    if shots:
        raise ValueError(f"shots.txt: 요리표에 없는 이름이다 {', '.join(shots)}")
    for number, lines in load_days({dish.name: dish.id for dish in menu.values()}).items():
        menu[number].days += lines
    return menu
