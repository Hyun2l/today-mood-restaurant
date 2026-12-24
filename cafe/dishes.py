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

# 묶어 부르는 말. 여기에 드는 재료를 모두 뺀다.
MEAT, SEAFOOD = r"(?<![가-힣])고기|육류", r"해산물|해물"
ONE = r"(?=[\s을를은는이가도만과와랑에,/알못]|하고|$)"      # 밀, 게, 굴처럼 한 글자인 이름은 뒤에 이런 말이 올 때만 재료로 읽는다. "밀린 일", "게다가"가 있어서다

# 현호 님이 만든 알레르기 표. 재료 글자에서 읽는다. (손님이 하는 말, 재료 글자)
# 간장과 된장의 밀, 김치의 새우젓처럼 재료 글자에는 안 보여도 흔히 드는 것까지 적는다.
ALLERGENS = {
    "우유": (r"우유|유제품|유당|치즈|(?<!땅콩)버터|(?<![선썬])크림|요거트|요구르트|라떼|밀크", r"우유|밀크|버터|치즈|크림|요거트|요구르트"),
    "밀": (rf"밀[가까]루|글루텐|(?<![가-힣])밀{ONE}", r"밀가루|박력분|파스타|스파게티|펜네|푸실리|국수|면|빵|바게트|크루[통퉁]|카스텔라|카레가루|어묵|고추장|된장|간장"),
    "메밀": (r"메밀|(?<![가-힣])소바", r"메밀"),
    "달걀": (r"달걀|계란|난류|마요네즈", r"달걀|계란|마요네즈|카스텔라"),
    "땅콩": (r"땅콩|견과", r"땅콩"),
    "새우": (rf"새우|갑각류|{SEAFOOD}", r"새우|김치"),
    "게": (rf"[꽃대홍]게|게[장살]|랍스터|킹크랩|갑각류|{SEAFOOD}|(?:(?<=[저나]는\s)|(?<![가-힣])(?<![는은던한인운른을할]\s))게{ONE}", r"꽃게|게살|게장|대게"),
    "대두": (r"대두|두부|두유|(?<![땅홍])콩(?!닥|깍지)", r"두부|유부|된장|간장|고추장|(?<!땅)콩(?!카세)|두유"),
    "견과": (r"견과|호두|아몬드|캐슈|피스타치오|헤이즐넛|(?<![가-힣])잣", r"호두|잣|아몬드"),
    "조개": (rf"조개|패류|바지락|(?<![가-힣])생?굴(?:전|국|튀김|{ONE})|홍합|전복|꼬막|가리비|골뱅이|{SEAFOOD}", r"조개|바지락|굴\s|홍합|전복|굴소스"),
    "오징어": (rf"오징어|낙지|문어|[주쭈]꾸미|한치|연체류|{SEAFOOD}", r"오징어|낙지|문어|[주쭈]꾸미|먹물"),
    "토마토": (r"토마토|케[첩찹]", r"토마토|케첩|케찹"),
    "복숭아": (r"복숭아", r"복숭아"),
    "돼지고기": (rf"돼지(?:고기)?|삼겹|족발|제육|돈[가까]스|순대|소시지|베이컨|(?<![가-힣])햄(?!버거|스터|릿)|{MEAT}", r"돼지|돈육|베이컨|햄|삼겹"),
    "쇠고기": (rf"소고기|쇠고기|한우|{MEAT}", r"소고기|쇠고기|소불고기|(?<!닭)안심|L\.*A갈비|등심얇게"),
    "닭고기": (rf"닭(?!살\s)(?:고기)?|치킨|{MEAT}", r"닭"),
    "생선": (rf"생선|등푸른|물고기|고등어|연어|참치|멸치|황태|갈치|꽁치|삼치|장어|명태|동태|도미|광어|우럭|어묵|(?<![가-힣])대구(?=[는은를도탕살전\s]\s*(?:못|안|알|먹))|(?<!유부)초밥|(?<![가-힣\d])회(?=[를는도]?\s)|{SEAFOOD}",
           r"고등어|연어|대구|민어|황태|참치|도미|가다랑어|가츠오|멸치|앤쵸비|어묵|김치"),
}
BREADY = r"(?<![가-힣])(?:빵|면|라면|국수|파스타|피자)(?=이?[을를은는이가도만과와랑,류\s])"      # "빵을 못 먹어요". 밀이 든 요리가 많아서, 이 말로는 오늘만 뺀다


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
                "path": self.path, "taste": self.taste.split(".")[0], "bite": self.taste.replace(". ", ".. ") + ".."}

    @property
    def path(self) -> list[str]:
        """어떤 요리 장면을 보여 줄까. 불을 쓰지 않는 요리는 끓이는 장면을 건너뛴다."""
        return ["k1", "k2", "k3"] if self.fire else ["k1", "k3"]


def allergens_in(ingredients: str) -> list[str]:
    return sorted(name for name, (_said, inside) in ALLERGENS.items() if re.search(inside, ingredients))


# ---------- 손님이 못 먹는 재료 알아듣기 ----------
# 재료가 나온 문장에 못 먹는다는 말이 있는지 본다. 둘을 따로 읽는다.
#   오늘 뺄 재료: 헷갈리면 뺀다. 요리가 많아서 몇 가지가 빠져도 낼 것은 남는다.
#   앞으로도 뺄 재료: 재료와 말이 이어져서 분명할 때만 읽는다. 한 번 적으면 다음에 와도 계속 빠지기 때문이다.
FOOD = "|".join(said for said, _inside in ALLERGENS.values())
PAST = "[" + "".join(chr(c) for c in range(ord("가"), ord("힣") + 1) if (c - ord("가")) % 28 == 20 and chr(c) not in "있겠") + "]"      # 받침이 ㅆ인 글자. "못 먹었다", "못 먹고 잤다"처럼 지나간 일을 가려낸다
WORDS = r"(?:[가-힣]+\s+){0,4}?"

ALLERGY = r"(?:알(?:[레래]르|[러레])[기지쥐]|알르레기|앨러지|불내증)"
RASH = (r"(?:두드러기|발진|가려[워우움]|가렵|간지[러럽]|간질|근질|따끔|따가|부어|부[었풀]|붓|시?[뻘빨][개갛게겋]|숨[이도을]?\s*(?:막|안|차|가쁘|못)|목[이도]?\s*막|호흡|쇼크|아나필락시스|쓰러(?!져\s*[자잤])|응급실)")
BELLY = (r"(?:배탈|설사|화장실|탈[이도]?\s*[나났]|(?<![가-힣])체[해하했할함한]|얹[혀혔히힌]|(?<![가-힣])토[해하했할함]|구토|메스|큰일|더부룩|꾸르?륵|부글|가스|부대[끼껴낀]|"
         r"배[가도]?\s*(?:너무\s*|자주\s*|살살\s*|많이\s*|계속\s*)?아[파프팠픈]|속[이도]?\s*(?:안\s*좋|쓰|아[파프팠픈]|뒤집|울렁))")
WHENEVER = (r"(?:(?:먹|마시|닿|만지|맡|들어가|들어\s*있)(?:으|기만\s*하)?면|(?:먹|마시|만지|닿)기만\s*해도|(?:먹어|마셔|닿아|만져|맡아)도|(?:먹을|마실|만질)\s*때마다|먹음|마심)\s*")
AFTER = r"(?:(?:먹|마[시셨])(?:고|었는데|었더니|는데|더니|었다가|다가|자마자)|때문에)\s*(?:나서\s*)?"
REACTS = rf"(?:{WHENEVER}{WORDS}(?:{RASH}|{BELLY}|{ALLERGY})|{AFTER}{WORDS}(?:{RASH}|{ALLERGY}))"      # "우유 마시면 배 아파요", "새우 먹고 두드러기 났어요". 배탈은 한 번으로는 재료 탓인지 모른다
WONT = (rf"(?:(?:못|안)\s*(?:먹|머[거것])(?!{PAST}|[을겠던]|다가|으[면려]|어도|어\s*[봤본]|고|은(?!\s*지[^.!?]{{1,6}}[년해])|는(?:대|다고\s*[하해그]|다는|\s*[거게것건][은는이]?\s*아[니닌]))|(?:못|안)\s*마(?:셔(?!도|\s*[봤본])|시(?![고겠면던다려]|는(?:대|다고\s*[하해그]|다는))|십|심)|"
              rf"(?:못|안)\s*(?:먹|마시)고(?!(?:(?![요다]\s).)*(?:{PAST}|\s옴))|평생\s*(?:못|안)\s*먹|입에도?\s*(?:못|안)\s*[대댄댑]|(?:먹|마시)지[를도]?\s*(?:못\s*[해한합]|않(?:아(?!도)|는|습)))")
NOT_EATING = (rf"(?:{WONT}|(?:먹으|마시)면\s*(?:절대\s*)?안\s*[되돼된됨됩댄]|(?:먹|마실)을?\s*수\s*가?\s*없|(?:먹|마시)지\s*말[라래]|소화[가를도]?\s*(?:잘\s*)?(?:못|안)\s*[시돼되됩해한])")
TROUBLE = re.compile(rf"{ALLERGY}|{REACTS}|{AFTER}{WORDS}{BELLY}|{NOT_EATING}|(?:못|안)\s*(?:먹는|마신)(?:대|다)|(?:저|나|혼자)만?\s*못\s*먹|들어\S*\s*(?:있어서\s*|거라\s*)?못\s*먹|있어서\s*못\s*먹")

# 재료 이야기가 아닌 말은 먼저 지운다. 다 나은 알레르기, 꽃가루 알레르기, 거른 끼니, 남의 이야기
CURED = re.compile(rf"{ALLERGY}(?:인\s*줄\s*알았[^.!?]*|[은는이가도]?\s*(?:같은\s*[건거것][은도]?\s*)?(?:(?:전혀|하나도|딱히|따로|이제|이젠|지금은|다|싹|완전히)\s*)*(?:없|나[았아]|사라[졌져]|안\s|아니(?!지만)|아닙)|[^.!?]*(?:지금|이제|요즘|다|싹)[은는]?\s*(?:다\s*|싹\s*|완전히\s*)?(?:나[았아]|괜찮|없))")
ASIDE = re.compile(rf"(?<![가-힣])(?:꽃가루|고양이|강아지|개|동물|집?먼지|진드기|햇[빛볕]|금속|약|비염)\s*(?:털|진드기)?\s*{ALLERGY}(?:\s*약)?|없어서\s*못\s*먹|못\s*먹는\s*[가-힣]+\s*(?:(?:딱히|따로|전혀|하나도)\s*)?없|"
                   r"(?<![가-힣])(?<![랑고와과나,]\s)(?:아침|점심|저녁|밥|죽|끼니|식사|한\s*끼|아무\s*것|종일|제대로)(?:도|은|을|를|이)?\s*(?:(?:제대로|거의|잘|하나도|아직|아무\s*것도)\s*)*(?:(?:못|안)\s*(?:먹|마)|(?:먹|마시)지[도를]?\s*(?:못|않))[가-힣]*")
PEOPLE = (r"(?:사람|친구|동생|엄마|아빠|어머니|아버지|부모님|언니|오빠|누나|남친|여친|애인|남편|아내|와이프|신랑|신부|아들|딸(?!기)|아이(?![스고템폰])|아기|애기|조카|첫째|둘째|막내|할머니|할아버지|이모|고모|삼촌|사촌|선배|후배|동료|팀장|부장|과장|사장|"
          r"룸메이?트?|손님|(?<!의사\s)선생|교수|강아지|고양이|(?<![가-힣])[형애](?=[이가은는도들\s]))(?:님|들)*")
MYSELF = r"(?<![가-힣])(?:[저나](?:는|도|만|두|혼자)?|[제내]가|난|전)\s"
OTHERS = re.compile(rf"{PEOPLE}(?:[이가은는도네]|께서는?)?\s(?:(?!데\s|지만\s|길래\s|(?<![먹마][어셔])서\s|{MYSELF})[^.!?])*(?:{ALLERGY}|{RASH}|{BELLY}|{WONT}|(?:못|안)\s*(?:먹는|마신)[대다])|"                  # "동생이 우유를 못 먹어서". "동생이 케이크를 사 왔는데 제가"부터는 손님 이야기다
                    rf"(?:{FOOD})[^.!?,]{{0,12}}?(?:{ALLERGY}[가-힣]*\s*(?:있는|가진)|(?:못|안)\s*(?:먹|마시)는)\s*(?!사람){PEOPLE}")                                        # "새우 못 먹는 친구"

# 재료와 못 먹는다는 말 사이에 올 수 있는 말. "우유, 계란, 새우 다"처럼 이어진다
LINK = re.compile(rf"(?:{FOOD}|고기|볶음밥|덮밥|볶음|구이|튀김|소스|들어간|들어\s*있는|같은|종류|음식|이런|그런|그리고|참고로|하고|및|모두|전부|전혀|아예|절대|원래|평생|이제|아직도|지금도|진짜|정말|너무|도저히|좀|꼭|제발|미리|되도록|가능하면|반드시|그거|몸에|속에|제가|내가|술|커피|빵|면|"
                  rf"(?!나[와왔])[은는을를이가도만나랑과와에살탕류털든건것거다둘셋넷잘저난아음요](?=[은는을를이가도만랑나과와요,·ㆍ:/+&\sㄱ-ㅎㅏ-ㅣ못안먹마알빼싫]|$|{FOOD})|[,·ㆍ:/+&\sㄱ-ㅎㅏ-ㅣ])*+")
CLEAR = re.compile(rf"(?:(?!\S*(?:데|지만)\s)[가-힣]+\s+){{0,2}}?(?:[가-힣]{{1,5}}\s?)??{REACTS}|{NOT_EATING}|끊었|안\s*(?:맞|받)[아는습음]|피(?:해[요야]|하고\s*있|합니다|하는|하라)|안\s*(?:돼(?![가-힣])|돼[요서]|됩니다|되[는고요])|"
                   rf"(?!.*(?:오늘|어제|아까)).{{0,30}}?(?:비[려린]|냄새|식감|맛이|종교|체질|어릴|소화).{{0,30}}?{NOT_EATING}|.{{0,20}}{ALLERGY}")                      # "생선은 비려서 못 먹어요", "새우 들어간 과자만 먹어도 알레르기가"
SURE = re.compile(rf"{ALLERGY}|{REACTS}")
ALSO = re.compile(r"도\s*(?:(?:좀|살짝|조금|역시)\s*)?(?:$|요|그[래렇]|마찬가지|똑같|조심|안\s*[되돼좋]|올라|피하)")                                                # "우유 알레르기가 있어요. 계란도 조심해야 해요"
END = re.compile(r"(?:이?에요|예요|입니다|임|이?래요?|이?야|양성.*|$)(?:\s|$)|나[왔와]")                                                                               # "제가 못 먹는 건 토마토예요"
LEAVE_OUT = re.compile(r"빼|뺀|뺐|제외|패스|넣지\s*[마말않]|안\s*(?:넣|들어|든|된)|없는\s*[걸거것메요음]|없이|말고|아니면|아닌\s*[걸거것]|싫|끊[은었는고]|조심|냄새[도만]?\s*(?:못|싫|역)")
WANTED = re.compile(rf"\S{{0,8}}만\s|\S{{0,5}}[은는]\s*(?:잘\s*|다\s*)?먹|\S{{0,8}}\s*(?:\S+\s+){{0,3}}?(?:(?:먹|마시)고\s*[싶시십]|땡|당[기긴겨]|생각|그[립리]|좋아|최고|맛있|괜찮|먹(?:{PAST}|는다|어요|습니다|는\s*중|고\s)|마(?:셨|셔요|신다|십니다|시고\s)|때[웠우]|버[텼티]|주세요|시[켰키]|샀|끓|구[웠워])")
FOR_NOW = r"요즘|당분간|며칠|한동안|오늘[은만]|돈이?\s*없|비싸|바[빠쁘]|기숙사|출장|해외|군대"                                                                                # 한때 못 먹는 것이라 계속 기억하지는 않는다
ILL = r"장염|한약|입덧|다이어트|교정|임신|수술|검진|내시경|사랑니|치과|이가\s*아|감기|(?:배탈|체)\S{0,2}\s*[나해했]서|입맛|약\s*먹는"                                              # 이것은 바로 앞 문장에 있어도 그렇다. "사랑니 뽑았어요. 고기를 못 먹어요"


def cannot_eat(text: str) -> tuple[set[str], set[str]]:
    """손님 말에서 (오늘 뺄 재료, 앞으로도 뺄 재료)를 읽는다. "점심도 못 먹고 우유만 마셨다"를 듣고 우유를 빼면 안 된다."""
    text = re.sub(r"…|\.{2,}|[()~\"']", " ", text)
    for aside in (CURED, ASIDE, OTHERS):
        text = aside.sub(" ", text)
    lines = [line for line in re.split(r"[.!?\n]+", text) if line.strip()]
    found = [sorted((hit.start(), hit.end(), name) for name, (said, _inside) in ALLERGENS.items() for hit in re.finditer(said, line)) for line in lines]
    alone = [bool(TROUBLE.search(line)) and not hits for line, hits in zip(lines, found)] + [False]                  # "저 알레르기 있어요. 새우요"의 앞 문장
    today, always, told = set(), set(), False
    for i, (line, hits) in enumerate(zip(lines, found)):
        first, trouble = line[:hits[0][0]] if hits else "", TROUBLE.search(line)
        opened, bare = re.search(rf"{TROUBLE.pattern}|못\s*대|피하라", first), not LINK.sub("", first, count=1)
        for start, end, name in hits:
            after, raw = LINK.sub("", line[end:], count=1), re.split(FOOD, line[end:])[0]
            near = re.split(FOOD, after)[0]
            clear = CLEAR.match(near)
            listed = (told or trouble and trouble.start() < start) and ALSO.match(raw) or (opened or any(alone) and bare) and END.match(after)
            once = clear and not SURE.search(clear[0]) and re.search(rf"{FOR_NOW}|{ILL}", line[:end] + clear[0]) or i and re.search(ILL, lines[i - 1])
            if listed or clear and (SURE.search(clear[0]) or not once):
                always.add(name)
            wanted = WANTED.match(raw) and not TROUBLE.search(raw)
            if listed or clear or LEAVE_OUT.match(near) or re.search(r"빼\s*[주줘]", first) or alone[i + 1] or trouble and not wanted:
                today.add(name)
        if trouble and re.search(BREADY, line):
            today.add("밀")
        told = told or bool(trouble)
    return today | always, always


def never_eats(text: str) -> set[str]:
    return cannot_eat(text)[1]


def allergens_said(text: str) -> set[str]:
    return cannot_eat(text)[0]


def allergens_noted(note: str, said: str) -> tuple[set[str], set[str]]:
    """AI가 적어 둔 입맛에서 (오늘 뺄 재료, 앞으로도 뺄 재료)를 고른다. "우유"처럼 이름만 적었으면 손님이 한 말을 보고 정한다."""
    named = {name for name, (word, _inside) in ALLERGENS.items() if re.search(word, note)}
    today, always = cannot_eat(note if "좋아" in note else f"{said}. {note}")
    once = set() if re.search(ALLERGY, note) else allergens_said(said) - never_eats(said)      # 손님이 오늘만 빼 달라고 한 것을 AI가 "새우를 못 먹는다"로 줄여 적기도 한다
    return today & named, (always & named) - once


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
