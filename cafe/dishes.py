"""요리 자료. data/menu.txt(사람이 고치는 표)와 식약처 레시피를 합친다.

재료 글자에서 알레르기와 화면에 그릴 모양을 저절로 만든다. 그래서 요리를 더하려면 표에 한 줄만 적으면 된다.
더 다듬고 싶은 요리는 cards/에 카드를 쓴다. 카드에 적은 손님 말, 장면, 모양, 이름, 한마디가 먼저다.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from itertools import takewhile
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

ALLERGY = r"(?:알(?:[레래러]르|[러레])[기긴깁지쥐]|알르레기|[앨엘]러지|불내증)"
RASH = (r"(?:두드러기|발진|가려[워우움]|가렵|간지[러럽]|간질|근질|따끔|따가|부어|부[었풀]|붓|시?[뻘빨][개갛게겋]|숨[이도을]?\s*(?:막|안|차|가쁘|못)|목[이도]?\s*막|호흡|쇼크|아나필락시스|쓰러(?!져\s*[자잤])|응급실)")
UPSET = (r"(?:배탈|설사|화장실(?!\s*(?:청소|공사|수리))|(?<!멘)탈[이도]?\s*[나났]|(?<![가-힣])체[해하했할함한]|얹[혀혔히힌]|(?<![가-힣])토[해하했할함]|구토|메스|더부룩|꾸르?륵|부글|(?<!시)가스(?!비|\s*(?:점검|검침|요금))|부대[끼껴낀]|"
         r"배[가도]?\s*(?:너무\s*|자주\s*|살살\s*|많이\s*|계속\s*)?아[파프팠픈]|(?<!계)속[이도]?\s*(?:안\s*좋|쓰|아[파프팠픈]|뒤집|울렁))")
BELLY = rf"(?:{UPSET}|큰일)"
WHENEVER = (r"(?:(?:먹|마시|닿|만지|맡|들어가|들어\s*있)(?:으|기만\s*하|고\s*나)?면|(?:먹|마시|만지|닿)기만\s*해도|(?:먹어|마셔|닿아|만져|맡아)도|(?:먹을|마실|만질)\s*때마다|(?<![못안])(?<![못안]\s)(?:먹음|마심))\s*")
ATE = r"(?:먹|마[시셨])(?:고|었는데|었더니|는데|더니|었다가|다가|자마자)\s*(?:나서\s*)?"
AFTER = rf"(?:{ATE}|때문에\s*)"
REACTS = rf"(?:{WHENEVER}{WORDS}(?:{RASH}|{BELLY}|{ALLERGY})|{AFTER}{WORDS}(?:{RASH}|{ALLERGY}))"      # "우유 마시면 배 아파요", "새우 먹고 두드러기 났어요". 배탈은 한 번으로는 재료 탓인지 모른다
WONT = (rf"(?:(?:못|안)\s*(?:먹|머[거것])(?!{PAST}|[이여]|[을겠던]|다가|으[면려]|어도|어\s*[봤본]|고|은(?!\s*지[^.!?]{{1,6}}[년해])|는(?:대|다고\s*[하해그]|다는|\s*[거게것건][은는이]?\s*아[니닌]))|(?:못|안)\s*마(?:셔(?!도|\s*[봤본])|시(?![고겠면던다려]|는(?:대|다고\s*[하해그]|다는))|십|심)|"
              rf"(?:못|안)\s*(?:먹|마시)고(?!(?:(?![요다]\s).)*(?:{PAST}|\s옴))|평생\s*(?:못|안)\s*먹|입에도?\s*(?:못|안)\s*[대댄댑]|(?:먹|마시)지[를도]?\s*(?:못\s*[해한합]|않(?:아(?!도)|는|습)))")
NOT_EATING = (rf"(?:{WONT}|(?:먹으|마시)면\s*(?:절대\s*)?안\s*[되돼된됨됩댄]|(?:먹|마실)을?\s*수\s*가?\s*없|(?:먹|마시)지\s*말[라래]|소화[가를도]?\s*(?:잘\s*)?(?:못|안)\s*[시돼되됩해한])")
TROUBLE = re.compile(rf"{ALLERGY}|{REACTS}|{AFTER}{WORDS}{BELLY}|{NOT_EATING}|(?:못|안)\s*(?:먹는|마신)(?:대|다)|(?:저|나|혼자)만?\s*못\s*먹|들어\S*\s*(?:있어서\s*|거라\s*)?못\s*먹|있어서\s*못\s*먹")

# 재료 이야기가 아닌 말은 먼저 지운다. 다 나은 알레르기, 꽃가루 알레르기, 거른 끼니, 남의 이야기
CURED = re.compile(rf"{ALLERGY}(?:인?\s*줄\s*알았[^.!?]*|[은는이가도]?\s*(?:같은\s*[건거것][은도]?\s*)?(?:(?:전혀|하나도|딱히|따로|이제|이젠|지금은|다|싹|완전히)\s*)*(?:없|나[았아]|사라[졌져]|안\s|아니(?!지만)|아닙)|(?:(?!있(?:어요|습니다|음|거든요?|네요?)(?![가-힣])|있어[ㅋㅎㅠㅜ~])[^.!?])*(?:지금|이제|요즘|다|싹)[은는]?\s*(?:다\s*|싹\s*|완전히\s*)?(?:나[았아]|괜찮|없))")
POLLEN = r"(?:꽃가루|고양이|강아지|개|동물|집?먼지|진드기|햇[빛볕]|금속|약|비염)\s*(?:털|진드기)?\s*"
BOTH = re.compile(rf"(?<!\S)(?<![은엔]\s)(?P<food>\S*?(?:{FOOD})류?)(?:(?P<and>이?랑|하고|[와과]|\s그리고)\s|,)\s*{POLLEN}(?={ALLERGY}[가이도]?\s*(?:있(?!는\s*줄|던)|이?에요|예요|입니|(?(and)(?:때문|심|둘\s*다)|(?!))))")          # "새우랑 꽃가루 알레르기 있어요"의 새우는 남긴다
ASIDE = re.compile(rf"(?<![가-힣]){POLLEN}{ALLERGY}(?:\s*약)?|눈이\s(?:(?![와왔내])\S+\s)?감기[가-힣]*|없어서\s*못\s*먹|못\s*먹는\s*[가-힣]+\s*(?:(?:딱히|따로|전혀|하나도)\s*)?없|"
                   r"(?<![가-힣])(?<![랑고와과나,]\s)(?:아침|점심|저녁|밥|죽|끼니|식사|한\s*끼|아무\s*것|종일|제대로)(?:도|은|을|를|이)?\s*(?:(?:제대로|거의|잘|하나도|아직|아무\s*것도)\s*)*(?:(?:못|안)\s*(?:먹|마)|(?:먹|마시)지[도를]?\s*(?:못|않))[가-힣]*")
SNEEZE = re.compile(rf"{ALLERGY}성?\s*(?:비염|결막염|약(?![간하한해]))")                                                             # 음식과 상관없는 알레르기
PEOPLE = (r"(?:사람|친구|동생|엄마|아빠|어머니|아버지|부모님|언니|오빠|누나|남친|여친|애인|남편|아내|와이프|신랑|신부|아들|딸(?!기)|아이(?![스고템폰])|아기|애기|조카|첫째|둘째|막내|할머니|할아버지|이모|고모|삼촌|사촌|선배|후배|동료|팀장|부장|과장|사장|"
          r"룸메이?트?|손님|(?<!의사\s)선생|교수|강아지|고양이|(?<![가-힣])[형애](?=[이가은는도들\s]))(?:님|들)*")
MYSELF = r"(?<![가-힣])(?:[저나](?:는|도|만|두|혼자)?|[제내]가|난|전)\s"
POLITE = r"(?:요|니다|죠)(?![가-힣?])"
CALL = re.compile(rf"(?<!\S)(?:(?<![가-힣A-Za-z0-9]\s)|(?<=[요죠다까]\s))(?:곰\s?할아버지|(?:곰\s?)?(?:사장|이모|선생)님),*\s+(?!때문|덕|(?:[^\s.!?]+\s+)*?\S*(?:(?:님|일행|짝꿍|직원|분|[얘걔쟤])[은는도]?|(?<![제내같많])[이가])\s+\S{{0,5}}?(?:{FOOD}))"          # "사장님 새우 못 먹어요"처럼 주인장을 부르며 하는 말
                  rf"(?=[^.!?]*?(?:주세요|주실|[될을]까요|부탁)|(?:(?!\S*(?:{FOOD}))[^\s.!?]+\s+)*?"
                  rf"(?:[^\s.!?]{{0,5}}?(?:{FOOD})\S{{0,5}}?\s*(?:(?!\S*(?:{POLITE}|(?:서|데|니까|길래|지만)\s+(?![못안]\s*[먹마])))[^\s.!?]+\s+)*?)?"          # "사장님 새우 알레르기 있어서 고깃집 갔어요"는 남의 이야기다
                  rf"(?:{ALLERGY}(?:(?:이?에|예|입|거든|인데)?|[가이도는]?\s+(?:\S+\s+)?(?:있(?:어|습|거든|는데)|심[해합]))|적[이도]?\s있[어습]|[못안]\s*[먹마](?!\S*대)\S*?|안\s*(?:돼|됩|맞|받|좋)\S*?|두드[러레]기\S*\s났[어습]|(?<!안\s)(?:아파|토해|체해|설사해|부어|가려워|올라와|나)){POLITE})")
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
NOT_NOW = re.compile(r"(?:[가-힣]+\s+){0,2}?(?:못\s*(?:먹|마시|씹)겠(?!다고|대)|안\s*(?:먹을|마실)[래게]요|안\s*(?:먹으|마시)려고(?!\s*해서))")          # "고기는 못 먹겠어요"는 지금 이야기다. 알레르기나 병 이야기가 같이 있을 때만 계속 기억한다
WANTED = re.compile(rf"\S{{0,8}}만\s|\S{{0,5}}[은는]\s*(?:잘\s*|다\s*)?먹|\S{{0,8}}\s*(?:\S+\s+){{0,3}}?(?:(?:먹|마시)고\s*[싶시십]|땡|당[기긴겨]|생각|그[립리]|좋아|최고|맛있|괜찮|먹(?:{PAST}|는다|어요|습니다|는\s*중|고\s)|마(?:셨|셔요|신다|십니다|시고\s)|때[웠우]|버[텼티]|주세요|시[켰키]|샀|끓|구[웠워])")
FOR_NOW = r"요즘|당분간|며칠|한동안|오늘[은만]|돈이?\s*없|비싸|바[빠쁘]|기숙사|출장|해외|군대"                                                                                # 한때 못 먹는 것이라 계속 기억하지는 않는다
ILL = r"장염|한약|입덧|다이어트|교정|임신|수술|검진|내시경|사랑니|치과|이가\s*아|감기|(?:배탈|체)\S{0,2}\s*[나해했]서|입맛[이도은을]?\s*(?:\S+\s){0,2}(?:없|떨|잃|사라|달아|돌아[오와])|약\s*먹는"                                              # 이것은 바로 앞 문장에 있어도 그렇다. "사랑니 뽑았어요. 고기를 못 먹어요"

# 까닭을 대고 못 먹는다고 하면, 앞으로도 그럴 까닭일 때만 계속 기억한다. "시험 기간이라 고기를 못 먹어요"는 시험이 끝나면 먹는다
def letters(last: int, vowels=range(21)) -> str:
    """받침(없음 0, ㄴ 4)과 홀소리로 고른 글자들."""
    return "[" + "".join(chr(c) for c in range(ord("가"), ord("힣") + 1) if (c - ord("가")) % 28 == last and (c - ord("가")) // 28 % 21 in vowels) + "]"


SIGH = r"(?:[^\w\s]|[ㄱ-ㅎㅏ-ㅣ])"                                                                                                  # ㅠㅠ, ^^, 그림 글자
WHY = (rf"(?:(?<={letters(0)})(?<!아니)(?<![나소보로따])라|(?<={letters(0, (0, 1, 4, 6, 9, 10, 11, 14))})(?<!혼자|말해|어나|\s가)(?<!고\s나)서(?:인지)?|느라고?|(?<!보)니까|다\s보니까|"
       r"때문(?:에|인지)|때매|땜[에시]|탓에|덕(?:분)?에|바람에|까\s?봐서?|려고|위해|가지고|갖고)")                                              # "감기라", "아파서", "야근하느라". "콜라", "회사에서"는 아니다
GAP = (rf"(?:(?!\S*거든)\S*{letters(4)}|\S+(?:랑|하고|와|과|에|도|고)|[저나]|[제내]가|오늘|지금|잘|좀|더|다|못|안|아예|전혀|절대|도저히|아무래도|그냥|진짜|정말|특히|당연히|일부러|아직|거의|내내|계속|그런[데지]|(?={SIGH}))")
GAPS = rf"{SIGH}*(?:\s+{GAP}{SIGH}*){{0,4}}\s*$"                                                                                   # 까닭과 재료 사이에 올 수 있는 말. "저는", "차가운"
BECAUSE = re.compile(rf"{WHY}(?={GAPS})")
SO = re.compile(rf"(?:(?<=[가-힣])(?<!{PAST})(?<!겠)(?<!상(?=어))(?<!올(?=해))(?:[어아해워돼려빠퍼뻐쳐져켜써커꺼]|(?<!여)러|(?<=아)파)|안\s돼|(?:[가이]|탈)\s나|\s[와써])(?=\s$)")                                                          # '서'를 뺀 까닭. "시간이 없어 고기를 못 먹어요"
THUS = re.compile(rf"(?<!\S)(?:[그이]래서|그러니까?|그[러렇]다\s?보니까?|그(?:렇기)?\s?때문에|그래\s?(?:가지|갖)고)(?={GAPS})")          # 까닭은 그 앞에 있다
UNTIL = r"\S*(?<!지금|아직|여태|이제|이때|이날|현재|나이)(?<!아직\s|여태\s)(?<!죽을\s때)까(?:지[는만]?|진)"          # "금요일까지"처럼 기한을 말한 것
TODAY = re.compile(rf"(?<!\S)(?:오늘도?|지금|내일|이번\s?[주달]\S*|당장\S*|잠깐|잠시|요새|{UNTIL}|\S*(?<!고르)(?<!주문하)(?<!시키)기\s전(?:엔|에는?)|\S*[일흘주달틀새]\s?[째간]|\S*(?:(?<!과)일|[흘틀])[은만]|\S*(?:(?<!오랜\s)기간|(?<!오랫)(?<!오랜\s시간\s)(?<!년)(?<!년\s)동안)(?:은|엔|에|에는)?|\S*앞두고|(?:어제|아침|새벽|엊그제|지난주)부터)(?={GAPS})|(?:먹은|마신)\s+$")
HARM = rf"{ALLERGY}|두드[러레]기|(?<![개급])발진|아나필락|쇼크(?!\s*[받먹])|(?<![가-힣])기도[가이]?\s*(?:부|막)"
SWELL = r"가려[워운움]|가렵|간지[러럽]|간질|근질|(?:몸|얼굴|팔|피부)\S*\s뭐가\s*(?:막\s)?(?:나|올라)|숨\s?쉬기|호흡[이도]?\s*(?:곤|안\s*[돼되]|힘|가)|숨[이을]?\s*(?:막(?!히[게는])|못|안)|(?:입술|입\s주변|입안|혀|목|얼굴|(?<!잇)몸|눈)\S*\s*(?:\S+\s)?(?:부[어었]|붓|빨[개갛]|벌[게겋])"          # 울거나 이를 뽑아도 붓는다. 새우, 땅콩처럼 알레르기가 흔한 재료를 말할 때만 본다
ILLNESS = (r"체질|유당|만성|지병|가족력|(?<!임신성\s)당뇨|혈[당압]|통풍|신장|신부전|콩팥|투석|콜레스테롤|고지혈|중성지방|지방간|간경화|이식을?\s?(?:수술|받)|(?<![가-힣])요산|담[석낭]|쓸개|췌장|크론병|과민성|(?<!번아웃\s)증후군|갑상선|셀리악|(?<![가-힣])당[이도]\s*(?:있|높)|(?:성인|위장|희귀|심장)병|틀니|"
           r"비건|채식|베지|페스[코카]|락토|스님이라|(?<![가-힣])신자(?!마자)|종교(?!\s*행사)|교리|무슬림|이슬람|할랄|힌두|불교|불자|유대[교인]|안식교|신앙|신념|가치관|평생\s*(?:먹|못|안)|(?:사람|출신|집안|음인|양인|교인)이라")                     # 오늘 알았어도 앞으로 그럴 병과 믿음
LASTS = re.compile(                                                                                                                 # 앞으로도 그럴 까닭. 체질과 병, 믿음, 입맛, 오래되었거나 늘 그런 일
    rf"{WHENEVER}|구급차|응급실\s*실려|소화|비위|[이가도]\s*약[해하한]|예민|민감|면역|아토피|건선|여드름|피부|(?<!추)천식|심장[이도]?\s*(?:안|약|나)|식도염|요로|건강|나이(?!트|키)|늙|유전|내력|닮|(?<![가-힣])(?:이|치아|턱|턱관절|간|장|위)[이가]\s*(?:안\s*좋|없|부실|시원찮|다\s*빠)|"
    r"육식|윤리|동물(?!\s*병?원)|환경(?!\s때문)|기후|지구(?!\s?과학)|불쌍|잔인|죄책감|(?:절|교회|성당)에?\s*다(?!녀[와왔오]|음)|"
    r"비[려린릿리]|누린|잡내|(?<!라\s)(?<!옷에\s)냄새(?!\S*\s*(?:날까|배|밸))|특유|식감|(?<![살입밥])맛(?!있|집|이?\s*[안없])|느끼|쿰쿰|물컹|질[겨기]|안\s*좋아[하해]|좋아하[지던]|(?<!속이\s)(?<!컨디션이\s)별로라|취향|"
    r"싫어[하해]|(?:(?<!회사)(?<!기)[이가]|그냥|너무|[은한]\s게|먹는\s게)\s싫|징그러[워웠]|무서[워운]|무섭|(?<![가-힣])역[해겨]|거부|적응|익숙|편식|입이\s*짧|까다로|트라우마|기억|크게\s*(?:탈|체|데|고생)|키[우워]|길[러렀]|[못안]\s*(?:먹어서|먹으니|마셔서|마시니)|"
    r"과거|작년|그때(?!부터)|학교\s*때(?!문)|적[이도]?\s*(?:있|없)|안\s*먹어|자라서|오래[돼되]|자꾸|자주|잦|툭하면|꼭\s*(?:배|탈|체)|바로\s*화장실|매번|맨날|(?<![가-힣])늘\s|잘\s*(?:나|체|차|아)|또\s.*까\s?봐|걸릴까|몸[이도]\s*(?:차|찬)|열이\s*많|에서\s*(?:와서|왔|나고)|"
    r"(?:(?<![이가]\s)몸|입|저|장|속에)\S*\s*안\s*[맞받]|(?<![이가에랑과와]\s)안\s맞[아는]|상극|효소|분해|냉[해한]|느글|편두통|반대[해하]|화장실행|끊어서|[\d몇]\s?년이나|오래\s?(?:해|살)")
MOUTH = (r"(?:(?:(?<![가-힣])이(?:빨)?|어금니|앞니|치아)(?:[를가도]\s*|\s+)(?:\S+\s)?(?:뽑|아[프파]|흔들|시[리려](?!즈))|혓바늘|구내염|발치|임플란트|"
         r"(?:입안|입천장|입술|혀|잇몸|(?<![손발])목|볼|턱|앞니)[이가을를도]?\s*(?:\S+\s)?(?:헐|터[서졌져]|까[졌져]|데[었였어]|아[프파]|다[쳤치]|부러[졌져])|(?:잇몸|볼|턱)[이도]?\s*(?:\S+\s)?부[었어러])")
SICK = (rf"(?:{UPSET}|{ILL}|{MOUTH}|(?:(?<!계)속|(?<![가-힣])위)[이가도은]?\s*(?:\S+\s)?[안않]\s*[좋조]|배(?:[가도]?\s*|[가도]?\s+\S+\s)(?:부[르른]|불[러렀])|(?:입안|입천장|입술|혀|(?<![손발])목)[이도]?\s*(?:\S+\s)?부[었어러]|"
        r"몸살|열[이도]?\s*(?:[나났\d](?!게)|있[어었])|위염|독감|코로나|생리통|숙취|과음|항생제|약\s*먹|금식|단식|식단|(?<![가-힣])살\s*빼)"
        r"\S*(?:\s(?:나|났|남|걸|먹|있|중|왔|같|그래|됐|받|시작|심|기운|하|했|날|뽑|\d)\S*){0,2}")
BUSY = rf"(?:시험|야근|회의|마감|대회|시합|촬영|(?<![가-힣])바디\S*|바프|(?<!\S)\S*검사|당직|근무|면접|발표)(?:이|인|예|거든|$|\s(?:기간|준비|중|있))(?!\S*{PAST})\S*(?:\s(?:중|있|그래|참)(?!\S*{PAST})\S*){{0,2}}"
NOW = re.compile(rf"(?:{SICK}|{BUSY})(?!{SIGH})(?={GAPS})")                                                                                  # 지금 몸이 안 좋거나 매인 일이 있다는 말. 까닭이라고 하지 않고 앞뒤에 따로 적기도 한다
SKIPPED = ("우유", "밀", "돼지고기", "쇠고기", "닭고기")                                                                                # 알레르기가 아니어도 거르는 일이 잦은 재료. 까닭을 대면 그날만 뺀다
RISKY = "|".join(said for name, (said, _inside) in ALLERGENS.items() if name not in SKIPPED)                                         # 새우, 땅콩처럼 알레르기가 흔한 재료. 아는 까닭일 때만 그날만 빼고, 헷갈리면 계속 기억한다
LIKED = r"(?:좋아|즐겨|잘\s|자주\s|먹[던는]|마시[던는]|먹었|마셨|달고)"                                                                    # "원래 좋아하던 고기"의 '원래'는 못 먹는 까닭이 아니다
AGO = r"(?:어[릴렸]\S*|(?:학교|학생|유치원|대학|군대|군|신입|인턴|살|돌|애기|아기|신혼)\S*)\s?(?:때(?!문)|시절)|시절|년\s?전|달\s?전|예전|옛날|작년|재작년|저번|언젠가|한\s?번\s|지난\s?(?:봄|여름|가을|겨울|해)|군대|신혼"          # 오래전에 탈 난 재료는 지금도 피하는 것이다
# 못 먹는다는 말 옆에 따로 적은 까닭. "오늘 새우 못 먹어요. 저번에 먹고 응급실 갔어요"
SINCE = re.compile(rf"에피펜|(?:예전|옛날|어[릴렸]\s?때|원래)부터(?!\s(?:\S+\s)?{LIKED})|상관\s?없|평생\s(?:\S+\s)?(?:조심|[못안]\s*[먹마]|먹지)")
START = rf"^(?:\s|{SIGH})*(?:(?:근데|그리고|사실|저는?|전|제가|평소\S*|항상|조금만|어제|아까|방금|모르고|실수로)\s+){{0,2}}"
OWN = re.compile(rf"{START}(?:{WHENEVER}(?:(?:(?!안\s)[^\s먹]+\s+){{0,4}}?(?:두드[러레]기|발진)\S*\s(?:\S+\s){{0,2}}?(?:나|남|났|난다(?![가-힣])|올라[오와왔옴]|생[기겨겼김]|돋|일어[나났])|(?:\S*(?:몸|피부|얼굴)\S*\s(?:\S+\s)?)?가(?:려워(?![진질])|려운|렵)|\S*(?:몸|피부|얼굴)\S*\s(?:\S+\s)?간지[러럽]|입술\S*\s(?:(?!더\s)\S+\s)?(?:부[어었음푸풀]|붓))|"
                 rf"{ATE}{WORDS}(?:두드[러레]기|발진|(?:응급실|쓰러|기절)\S*\s(?:\S+\s)?적)|원래도?\s(?:채식|비건|[못안]\s*(?:먹(?:어(?![야도]|\s?[본봤])|습|거든|네)|머거|마(?:셔(?![야도]|\s?[본봤])|십|시거든|시네))))|"
                 rf"^\s*(?:(?:저는?|전|제가)\s+)?(?:전에|지난\s?번\S*|(?:[몇한두세]\s)?\S*?(?:{AGO})\S*)\s+(?:(?:모르고|실수로|한\s?번)\s+)?{ATE}(?!(?:\S+\s)?더\s){WORDS}(?:두드[러레]기|발진|응급실(?!\S*\s?간\s(?!적))|구급차|실려|쓰러|기절|입원)")          # 못 먹는다는 말에 바로 이어서 재료 탓이라고 한 말. "감기라 우유 못 마셔요. 먹으면 두드러기 나요"
BLAMED = re.compile(rf"{START}(?:{WHENEVER}{WORDS}(?:목|입안|혀)\S*\s(?:(?!더\s)\S+\s)?부[었어]\S*|원래도?\s(?!.*(?:오늘|어제|당분간|요즘|며칠|지금)){BELLY}[이도]?(?:[아려하해]{{0,2}}(?:요|서)|은데|\s(?:잘|자주)\s[나체]\S*))")                                                    # "오늘 우유 못 마셔요. 먹으면 목이 부어요"의 목은 오늘 아픈 것이 아니다
BADLY = re.compile(rf"실려\s?[갔간]|(?:피부|몸)\S*\s(?:\S+\s)?뒤집|{WHENEVER}{WORDS}(?:두드[러레]기|발진|가려[워운움]|가렵|간지[러럽]|숨|호흡|목[이도]?\s*막|부[어었풀]|붓|입술|쓰러|기절|위험|죽|응급실)|"
                   rf"(?:^|[에때번전]도?\s|(?:어제|아까|방금|오늘|조금|모르고)\s)\s*{ATE}{WORDS}(?:{RASH}|입원|기절|죽을)|(?:원래|항상)\S*(?!.*(?:나|그러|하)는데)\s(?:\S+(?<!데)\s){{0,2}}?(?:[못안]\s*[먹머마좋받맞]|싫|{BELLY})")
USUALLY = re.compile(rf"{WHENEVER}{WORDS}(?:{BELLY}|\S*뒤집|난리|고생)(?!\S*\s?[것거]\s?같)|(?:몸|입|저|속)\S*\s*안\s*[맞받]|소화[가를도]?\s*(?:잘\s*)?[못안]|(?:{BELLY}|고생)\S*\s적[이도]?\s있|"
                     rf"(?:작년|예전|옛날|어[릴렸]|번|전)\S*\s(?:\S+\s)?{ATE}{WORDS}(?:{BELLY}|고생)")                                      # 지금 몸이 안 좋다고 했으면 "먹으면 토해요"는 오늘 이야기일 수 있다
HABIT = rf"(?:더라고?|(?:[나붓헐]|[토체]하|설사하|뒤집어지|해지)거든|(?<!열이)\s나|부어(?:올라)?|토해|체해|헐어|[가-힣]져)요?{SIGH}*$"          # "배탈 나요", "아프더라고요". 지금이 아니라 먹을 때마다 그렇다는 말
DUTY = r"중이|기간|날이|느라|야\s*(?:해|돼|되|하)"                                                                                         # "치료 받는 중이라", "뛰어야 해서"처럼 곧 끝날 일
TOLD = r"[는신]다(?:고|니까?)|[는신]단\s|는데도|는\s(?!날|중|하루|기간|동안|상황|상태|처지|신세|주\s|때)\S"                                                       # 못 먹는다는 것을 이미 아는 일처럼 하는 말
STOP = rf"(?:[요죠네]|(?<!아)까(?!\s*봐)|(?<=[가-힣])(?<!마)다(?!\s보니)){SIGH}*\s+|{PAST}어\s?[ㅋㅎㅠㅜ~]+\s+"                                                                    # 말이 끝나는 곳
CLAUSE = rf"{STOP}|(?:데|지만){SIGH}*\s+"                                                                                          # 앞말과 뒷말이 갈리는 곳


def passing(lines: list[str], i: int, start: int, stop: int, clear: bool) -> bool | None:
    """못 먹는 까닭이 지나갈 일이면 True, 앞으로도 그럴 일이면 False, 대지 않았으면 None. i번째 문장의 start부터 stop까지가 "고기를 못 먹어요"이고, clear는 못 먹는다는 말까지 있는지다."""
    last, before, words, after = lines[i - 1] if i else "", lines[i][:start], lines[i][start:stop], lines[i][stop:]
    if not any(said.search(before) for said in (BECAUSE, TODAY, NOW)):
        before = re.sub(r"(?<=\s)[가-힣]{1,4}$", "", before)          # "시험 기간이라 양념치킨을 못 먹어요"의 '양념'은 까닭과 재료 사이를 막는다
    past, rest, risky, close = [before, *lines[:i]], [after, *lines[i + 1:]], re.search(RISKY, words), re.split(CLAUSE, before)[-1]
    soon = clear and (re.search(rf"{FOR_NOW}|{ILL}", close + words) or "임신" in before)                     # "요즘", "장염"은 바로 앞에 있어야 까닭이다. "오늘은 바빴어요 저 새우 못 먹어요"의 '오늘은'은 아니다
    once = bool(soon or clear and re.search(ILL, f"{last} {before}"))
    refused = lambda line: re.search(FOOD, line) and TROUBLE.search(line)
    follow = next((said for line in (after, *lines[i + 1:i + 2]) if (said := re.sub(rf"(?:\s|{SIGH})+$", "", line))), "")
    sick = not risky and any(re.search(SICK, BLAMED.sub(" ", line) if line is before or not BECAUSE.search(before) else line) for line in [*past, *rest])
    own = lambda said: (hit := OWN.match(said)) and not re.search(rf"[건게거것]도?\s*아[니닌]|아플\s*때|(?:지금|이제)\S*\s(?:\S+\s)?(?:괜찮|잘\s*[먹마])|[는던]\s+(?:{FOOD})", said) and (re.search(r"우유|라[떼테]|밀크|요구르트", words) or not re.search(r"마[시셨셔십]", hit[0]))          # "숙취 때문에 고기 못 먹어요. 저는 원래 못 마셔요"는 술 이야기다
    if own(follow):
        return False
    # 알레르기라고 했거나 크게 탈 난 적이 있으면 오늘 사정을 같이 적었어도 계속 기억한다. 못 먹는 다른 재료에 붙은 말은 뺀다
    harm = rf"{ALLERGY}(?!성?\s*(?:비염|결막염))|아나필락|체질|(?<![이가]\s)몸에\s안\s맞" + ("" if once else rf"|{HARM}|{SWELL}" if risky else rf"|{HARM}")
    for line in [*past, *rest] if risky else [*([before] if once or any(map(refused, lines[:i])) else past), *takewhile(lambda line: not refused(line), rest)]:
        if re.search(FOOD, line):
            continue
        usual = not sick and line is not before and USUALLY.search(line) and not re.search(r"오늘|어제|아까|방금|지금|요즘|요새|며칠", line)
        if re.search(harm, line) or not re.search(PEOPLE, line) and (SINCE.search(line) or not sick and BADLY.search(line) or usual):
            return False
    if any(re.search(rf"(?:(?<!마)다|모두|전부)\s.*{ALLERGY}|{ALLERGY}.*(?:여러|많|부자)", line) and not re.search(FOOD, line) for line in lines):          # "둘 다 알레르기예요"
        return False
    if re.search(rf"(?:원래|평생|항상)(?!\s{LIKED})", words) or risky and not once and re.search(r"[저나]랑은?\s(?:\S+\s)?안\s맞", words) or re.search(rf"(?:원래|평생|항상|아직도|여태)(?!\s{LIKED})(?={GAPS})", before):          # "어릴 때 체해서"
        return False
    # 까닭은 재료 바로 앞에 댄 것만 본다. "비가 와서 우울해요. 저는 우유를 못 마셔요"의 비는 까닭이 아니다
    thus = THUS.search(before)
    because = BECAUSE.search(before) or re.match(rf"(?:{FOOD})[을를도이가]\s.*[요다]{SIGH}*$", words) and SO.search(before)
    given = (before[:thus.start()].strip() or last) if thus else before[:because.end()] if because else ""
    why = re.split(rf"{CLAUSE}|(?:{FOOD})\S*\s.*?\S고\s", given)[-1]          # "새우 알레르기가 있고 장염이라 우유도 못 마셔요"의 까닭은 장염이다
    today = re.search(r"오늘|어제|아까|지금|방금|앞두고", why)
    if re.search(rf"{harm}|(?:항상|맨날|매번|자주|하도|(?<!오)늘)\s(?:\S+\s)?{UPSET}", why) or re.search(rf"(?:{AGO}).*(?:(?:먹|마[시셨])(?!던)|{UPSET})", given or close) and not today or not once and re.search(AGO, given) and not today:
        return False
    gap = before[because.end():] if because else ""
    if (risky or not soon) and not re.search(rf"요즘|당분간|며칠|한동안|오늘[은만]|당장|{UNTIL}", gap or close) and re.search(ILLNESS, why or close) and "앞두고" not in before:
        return False
    known = today or re.search(rf"{SICK}|{BUSY}|{FOR_NOW}|{DUTY}", why)
    if not SURE.search(words) and not re.search(r"(?:먹은|마신)\s+$", before) and (re.search(TOLD, words.split()[-1] + after[:3]) or (risky or not given or "오늘도" in close) and re.search(r"(?:서|니까?)\s\S", words[-3:] + after[:3])):          # "회 못 먹는다고 놀림당했다", "회 못 먹는 저는"
        return once or bool(re.search(rf"{SICK}|{BUSY}|중이", why)) or None
    if given and not thus and not known and re.search(MYSELF, gap):          # "친구가 치킨을 사 와서 저는 닭을 못 먹는데"
        given = ""
    this = TODAY.search(before)
    if this and risky and not soon and re.search(MYSELF, before[this.start():]):          # "오늘 그냥... 저는 새우를 못 먹어요"는 오늘만이라는 말이 아니다
        this = None
    verdict = True if this else None if not given else bool(today) or bool(known or not risky) and not LASTS.search(why)
    if SURE.search(words):                                                                                  # "속이 안 좋아서 우유 마시면 토할 것 같아요"는 오늘 이야기다
        unsure = re.search(r"듯|[거것]\s*같|까\s*봐", words + after[:6]) or re.search(SICK, before if re.search(MYSELF, before) else f"{last} {before}")
        return verdict is not False and bool(unsure) and not re.search(rf"{ALLERGY}|{ATE}", words) and not SINCE.search(words) and not (own(re.sub(r"^[못안]\s*\S+\s", "", LINK.sub("", lines[i][start:], count=1))) if sick else BADLY.search(words))
    if once and (soon or verdict is None) or verdict:
        return True
    if verdict is False:
        return False
    # 까닭이라고 하지 않고 앞뒤에 지금 사정을 적기도 한다. "속이 안 좋아요. 우유는 못 마셔요", "생일인데 고기도 못 먹고 야근 중이에요"
    apart = re.search(rf"{MYSELF}|그리고\s", re.split(CLAUSE, before)[-1]) or re.match(rf"(?:{FOOD})도", words) and any(map(refused, past))          # "속이 쓰려요. 그리고 저는 우유를 못 마셔요"는 앞말과 상관없는 이야기다
    if apart and (re.search(UPSET, follow) or not re.search(r"(?:거든|서|라)요?$", follow)):
        return None
    if not risky and re.search(rf"도\s[못안]\s*\S*고{SIGH}*$", words) and not TROUBLE.search(follow) and (re.search(PAST, follow) or not re.search(r"도\s", follow)):
        return True
    if not risky and re.search(rf"(?:{FOR_NOW}|{DUTY}).*(?:거든|서|라|니까)요?$", follow) and not re.search(rf"{LASTS.pattern}|{ILLNESS}", follow):          # "치킨 못 먹어요. 돈이 없어서요"
        return True
    before = "" if apart else f"{last} {before}" if re.fullmatch(GAPS, f" {before}") else before
    after = re.split(STOP, f"{follow} ")[0] if (not risky or re.search(rf"{MOUTH}|(?:{ILL}).*(?:거든|서|라)요?{SIGH}*$", follow)) and re.search(rf"[요다음함임심됨죠네지어아셔중]{SIGH}*$", words) else ""
    body = rf"{UPSET}|{ILL}|{MOUTH}"
    now = re.compile(rf"(?:{body})\S*(?:\s\S+)?(?={GAPS})") if risky else NOW
    far = body if risky else rf"{SICK}|{BUSY}" if re.match(rf"(?:{FOOD})도", words) else SICK                                             # 앞에 적은 말은 조금 떨어져 있어도 듣는다. "시험 기간이라 힘든데 고기도 못 먹어요"
    states = [re.split(CLAUSE, text[:said.end()])[-1] for text in (before, after) if (said := now.search(text) or text is before and not re.search(r"못\s먹는\s[거건]", text) and re.search(far, text))]
    return any(not re.search(rf"{LASTS.pattern}|{HABIT}|{PEOPLE}", state) for state in states) or None


def cannot_eat(text: str) -> tuple[set[str], set[str], set[str]]:
    """손님 말에서 (오늘 뺄 재료, 앞으로도 뺄 재료, 지나갈 까닭이 있어 그날만 못 먹는 재료)를 읽는다. "점심도 못 먹고 우유만 마셨다"를 듣고 우유를 빼면 안 된다."""
    text = re.sub(r"…|\.{2,}|[()~\"']", " ", text)
    head = re.split(FOOD, text, maxsplit=1)[0]
    text = SNEEZE.sub(" ", head) + text[len(head):]          # 재료보다 먼저 나온 것만 지운다. "새우 먹고 알레르기 약 먹었어요"는 새우 이야기다
    text = BOTH.sub(r"\g<food> ", text if "회식" in text else CALL.sub("", text))          # 회식 이야기에 나오는 "사장님"은 직장 사장님이다
    for aside in (CURED, ASIDE, OTHERS):
        text = aside.sub(" ", text)
    lines = [line for line in re.split(r"[.!?\n]+", text) if line.strip()]
    found = [sorted((hit.start(), hit.end(), name) for name, (said, _inside) in ALLERGENS.items() for hit in re.finditer(said, line)) for line in lines]
    alone = [bool(TROUBLE.search(line)) and not hits for line, hits in zip(lines, found)] + [False]                  # "저 알레르기 있어요. 새우요"의 앞 문장
    today, always, passed, told, passes = set(), set(), set(), False, False
    for i, (line, hits) in enumerate(zip(lines, found)):
        first, trouble = line[:hits[0][0]] if hits else "", TROUBLE.search(line)
        opened, bare = re.search(rf"{TROUBLE.pattern}|못\s*대|피하라", first), not LINK.sub("", first, count=1)
        group, past = 0, -1
        for start, end, name in hits:
            after, raw = LINK.sub("", line[end:], count=1), re.split(FOOD, line[end:])[0]
            near = re.split(FOOD, after)[0]
            clear = CLEAR.match(near)
            listed = (told or trouble and trouble.start() < start) and ALSO.match(raw) or (opened or any(alone) and bare) and END.match(after)
            if clear or listed:
                stop = len(line) - len(after) + (clear.end() if clear else 0)
                stop += re.match(r"\S*(?:\s(?:있|중|됐)\S*)?", line[stop:]).end()
                if stop != past:                                                                       # "고기, 계란, 우유를 못 먹어요"는 한데 묶어 읽는다
                    group, past = start, stop
                verdict = passing(lines, i, group, stop, bool(clear))
                if verdict is not None or not raw.startswith("도") or LASTS.search(line) or clear and re.search(RISKY, line[start:end]) and (re.search(rf"{MYSELF}|그리고\s", line[:start]) or not re.search(rf"{UPSET}|{ILL}|{MOUTH}", " ".join(lines[:i + 1]))):          # "우유도요", "우유도 못 마셔요"는 바로 앞 재료를 따른다
                    passes = bool(verdict)
                if passes:
                    passed.add(name)
                elif not (clear and verdict is None and name in passed):          # "시험 기간이라 고기를 못 먹어요. 고기 못 먹는 하루"
                    always.add(name)
            wanted = WANTED.match(raw) and not TROUBLE.search(raw)
            if NOT_NOW.match(near):
                own = [re.split(FOOD, line[:start])[-1], near, *(lines[j] for j in (i - 1, i + 1) if 0 <= j < len(lines) and not found[j])]          # 다른 재료 이야기는 빼고 본다. "체해서 고기는 못 먹겠고 새우는 알레르기라 못 먹어요"
                (always if re.search(rf"{HARM}|{SWELL}|{ILLNESS}", " ".join(own)) else passed).add(name)
            if listed or clear or name in passed or LEAVE_OUT.match(near) or re.search(r"빼\s*[주줘]", first) or alone[i + 1] or trouble and not wanted:
                today.add(name)
        if trouble and re.search(BREADY, line):
            today.add("밀")
        told = told or bool(trouble)
    return today | always, always, passed - always


def never_eats(text: str) -> set[str]:
    return cannot_eat(text)[1]


def allergens_said(text: str) -> set[str]:
    return cannot_eat(text)[0]


ALLERGIC = re.compile(rf"(?:(?!{NOT_EATING}|좋|싫|빼)[^./])*{ALLERGY}(?:(?:\s*:|[가이]?\s*(?:때문에|라서?|있어서?))[^./]*)?")          # AI가 적은 글에서 알레르기라고 한 토막. "우유를 못 마신다, 새우 알레르기"의 뒤쪽


def allergens_noted(note: str, said: str) -> tuple[set[str], set[str]]:
    """AI가 적어 둔 입맛에서 (오늘 뺄 재료, 앞으로도 뺄 재료)를 고른다. "우유"처럼 이름만 적었으면 손님이 한 말을 보고 정한다."""
    named = {name for name, (word, _inside) in ALLERGENS.items() if re.search(word, note)}
    today, always, _passed = cannot_eat(note if "좋아" in note else f"{said}. {note}")
    once, never, _passed = cannot_eat(said)                                # 손님이 오늘만 빼 달라고 한 것을 AI가 "새우를 못 먹는다"로 줄여 적기도 한다. 알레르기라고 적은 것은 지우지 않는다
    allergic = never_eats(". ".join(ALLERGIC.findall(note))) or (named if re.search(ALLERGY, SNEEZE.sub(" ", ASIDE.sub(" ", note))) else set())          # "새우를 못 먹는다(알레르기)"처럼 이름과 떨어뜨려 적기도 한다
    return today & named, (always & named) - (once - never - allergic)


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
