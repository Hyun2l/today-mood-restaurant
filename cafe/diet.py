"""재료 하나가 아니라 먹는 방식으로 하는 말. "비건이에요", "매운 건 못 먹어요", "오이 빼 주세요".

알레르기 표(dishes.ALLERGENS)에 있는 재료는 dishes.py가 읽는다. 여기서는 표에 없는 재료(MORE)와 먹는 방식을 읽고, 손님이 스스로를 두고 분명하게 한 말만 읽는다. "비건 빵 먹었다", "친구가 채식을 한다"는 지나간다.
"""

from __future__ import annotations

import re

MEAT = {"돼지고기", "쇠고기", "닭고기", "육수"}
FISH = {"새우", "게", "조개", "오징어", "생선"}
SPICY = "매운맛"
ALLERGY = r"(?:알(?:[레래러]르|[러레])[기긴깁지쥐]|알르레기|[앨엘]러지|불내증)"

# 알레르기 표에 없는 재료. (이름: 손님이 하는 말, 재료 글자)
MORE = {
    "육수": (r"육수", r"육수|사골|곰국"), "꿀": (r"꿀", r"꿀"), "오이": (r"오이", r"오이"), "당근": (r"당근", r"당근"), "양파": (r"양파", r"양파"), "마늘": (r"마늘", r"마늘"),
    "버섯": (r"(?:표고|양송이|새송이|팽이|느타리|목이)(?:버섯)?|버섯류?", r"버섯|양송이|표고|새송이"),
    "가지": (r"가지", r"(?<![가-힣])가지"), "팥": (r"팥", r"팥"), "깻잎": (r"깻잎", r"깻잎"), "부추": (r"부추", r"부추"), "대파": (r"대파|쪽파|파", r"대파|쪽파|파\(|파 \d"),
    "김치": (r"김치", r"김치|깍두기"), "깨": (r"참깨|들깨|깨|참기름|들기름", r"(?<!으)깨|참기름|들기름"), "감자": (r"감자", r"감자"), "고구마": (r"고구마", r"고구마"),
    "옥수수": (r"옥수수", r"옥수수|콘샐러드"),
    "사과": (r"사과(?!도?\s?없이)", r"사과"),
}
SAID = "|".join(said for said, _inside in MORE.values())
HOT = re.compile(r"얼큰|(?<!생강)맵|매콤")

# 먹는 방식. 앞에 있는 것이 먼저다. "페스코 채식"은 생선을 먹는다
WAYS = (
    (r"락토\s?프리", {"우유"}),
    (r"글루텐\s?프리", {"밀"}),
    (r"페스[코카][가-힣]*(?:\s?(?:채식(?:주의자?)?|베지테리[언안]))?", MEAT),
    (r"비건", MEAT | FISH | {"달걀", "우유", "꿀"}),
    (r"락토\s?오보|오보\s?락토", MEAT | FISH),
    (r"락토(?!\s?프리)(?:\s?베지[가-힣]*)?", MEAT | FISH | {"달걀"}),
    (r"채식(?:주의자?)?|베지테리[언안]", MEAT | FISH),
    (r"할랄|무슬림|이슬람(?:교도|교)?", MEAT),
    (r"스님|비구니", MEAT | FISH),
)
WORD = "|".join(word for word, _names in WAYS)
# 늘 그렇다는 말. "비건이에요", "채식주의자라", "채식해요"
IS = (r"(?:이?에요|이?예요|입니다|임(?![가-힣])|이?거든|이?라서?(?![가-힣])|이?라\s|이?야(?![가-힣])|인데|이고|이다|이?지만|이?니까|"
      r"[을를]?\s?(?:지향|실천)?\s?(?:해요|합니다|한다|해(?![가-힣])|해서|하는데|하거든|하고\s?있|하는\s?(?:사람|중)|하니까|하지만|함(?![가-힣]))|만\s?먹(?:어요|습니다|는다|는데|어(?![가-힣])|거든|고\s?있)|"
      r"이?요(?![가-힣])|\s?(?:음식|요리|식단|메뉴|식)?만\s?(?:먹[어습는]|가능|해요|합니다|한다|돼요|됩니다)|\s?위주로\s?먹[어습는]|\s?(?:지향|식단)(?:이|입|해|하)|\s?\d+\s?(?:년|개월)\s?차)")
# 요즘 그렇다는 말과 오늘만 그렇다는 말
NOW = r"(?:\s?(?:중이|중인|시작)|으?로요|(?:식?으로|로|[을를]|식)?\s?(?:먹고\s?싶|할래|하고\s?싶|주세요|부탁|추천\s?(?:좀\s)?(?:해\s?[주줘]|부탁))|(?:\s?(?:메뉴|요리|음식|식단|걸|것|거))\S{0,2}\s?(?:\S+\s)?(?:주[세실]|줘|부탁|추천|있[나어을]|먹고\s?싶|할래)|(?:이?라서?|인데)?\s?(?:오늘|요즘)만)"
NOT = r"\s?(?:[은는이가]\s)?(?:아니|아닌|아님|아닙|그만|포기|끊|끝|관[두뒀]|실패|못\s?하)"
SOMEONE = (r"(?:친구|동생|엄마|아빠|어머니|아버지|부모님|언니|오빠|누나|남친|여친|애인|남편|아내|와이프|딸|아들|아이|조카|선배|후배|동료|상사|팀장님?|교수님?|룸메\S?|손님|걔|그\s?사람)"
           r"(?:들|네)?(?:[이가은는도]|께서|\s중에|\s?커플이)?\s(?:(?!저[는도]|나[는도]|제가|내가)[^.!?])*$")
ANIMAL = re.compile(r"동물성\s?(?:\S{1,3}\s)?(?:안|못)\s?먹(?!었)")
MEATLESS = re.compile(r"육식[은을]?\s?(?:안\s?(?:해|하|합)|하지\s?않|못\s?(?:해|하|합)|끊)")

LEAD = r"(?<![가-힣])(?<!여러\s)(?<!몇\s)(?<!한\s)(?<!두\s)(?<!세\s)(?<!네\s)(?<!가지\s)"
FOODS = rf"(?P<foods>(?:{SAID})(?:(?:이?랑|하고|[와과]|,)\s?(?:{SAID})){{0,6}})"
NEVER = r"(?:(?:잘|아예|절대|원래|진짜|너무|정말|좀|전혀)\s?)*(?:(?:못|안)\s?먹(?:어(?!\s?[봤보])|습|거든|는(?!\s?날)|음)|먹지\s?(?:못|않)(?!았)|싫어(?![졌지]|하[시셔신세])|싫습|싫다|극혐|혐오|약해|약합|약한\s?편|(?:못|안)\s?맞|(?:먹으면\s?)?안\s?[돼되됩])"
LEAVE = r"(?:(?:오늘[은만]?|좀|꼭|다)\s?)*(?:빼\s?[주줘]|빼고(?!는)|말고(?!는)|없는\s?[걸거것]|없이|안\s?들어간|넣지\s?[마말]|못\s?먹겠)"
SICKENS = (rf"{ALLERGY}(?!인?\s?줄\s?알|\S{{0,2}}\s?(?:(?:전혀|이제|지금은|다)\s)?(?:없|아니|나[았아]|사라))|(?:만\s?)?먹(?:으면|고|었더니|었다가)\s(?:\S+\s){{0,3}}?"
           r"(?:두드[러레]기|발진|아나필락|가려[워운움웠]|가렵|간지[러럽]|(?:입술|혀|목|얼굴|몸)\S*\s(?:\S+\s)?(?:부[어었]|붓)|숨[이을]?\s?(?:막|못|안))")          # 탈이 난다는 말은 오늘 이야기와 섞여 있어도 앞으로 늘 뺀다
SOUR = re.compile(rf"{LEAD}{FOODS}[은는을를도이가에]?\s?(?:(?P<sickens>{SICKENS})|(?P<never>{NEVER})|{LEAVE})")
MILD = re.compile(rf"(?<![가-힣])매(?:운|콤한)\s?(?:거|것|건|걸|게|음식|요리|메뉴|맛|국물)?(?:[은는을를도이]|에)?\s?(?:(?P<never>{NEVER})|{LEAVE})|(?<!안\s)안\s?매운\s?(?:거|걸|것|음식|요리|메뉴|맛)|맵지\s?않(?:은|게)|덜\s?매운|(?P<born>맵찔이|맵린이)")
TODAY = re.compile(r"오늘|지금|요즘|당분간|며칠|이번")
SICK = re.compile(r"속[이도]?\s?(?:안|쓰|아|뒤|별)|배[가도]?\s?(?:너무\s)?아[파프픈]|배탈|장염|위염|체[했해]|설사|토[했해할]|감기|입병|혓바늘|입안|목[이도]?\s?(?:아|부)")


def labels(taste: str, ingredients: str) -> set[str]:
    """요리에 더 붙일 이름. 알레르기 표에 없는 재료와 매운맛이다."""
    return {name for name, (_said, inside) in MORE.items() if re.search(inside, ingredients)} | ({SPICY} if HOT.search(taste) else set())


def diet(text: str) -> tuple[set[str], set[str]]:
    """(오늘 뺄 것, 앞으로도 뺄 것)"""
    today, always = set(), set()
    for line in re.split(r"[.!?\n…]+", text):
        for hit in re.finditer(WORD, line):
            before, after = line[:hit.start()], line[hit.end():]
            if hit.start() and re.match(r"[가-힣]", line[hit.start() - 1]) or re.search(SOMEONE, before) or re.match(NOT, after) or re.match(rf"{IS}?[가-힣]*\s?(?:아니|아닌)", after):
                continue
            names = next(names for word, names in WAYS if re.fullmatch(word, hit[0]))
            if re.match("할랄|무슬림|이슬람", hit[0]) and "돼지" in text:          # 돼지고기만 안 먹는다고 스스로 말했다. 그 말은 dishes.py가 읽는다
                continue
            if re.match(NOW, after):
                today |= names
            elif re.match(IS, after) or re.fullmatch(r"\s*", after) and re.fullmatch(r"\s*(?:저는?|나는?|난|전)?\s*", before):
                (today if re.search(r"오늘[은만]", before) else always).update(names)
        if (hit := MEATLESS.search(line)) and not re.search(SOMEONE, line[:hit.start()]):
            always |= MEAT
        if (hit := ANIMAL.search(line)) and not re.search(SOMEONE, line[:hit.start()]):
            always |= MEAT | FISH | {"달걀", "우유", "꿀"}
        for rule in (SOUR, MILD):
            for hit in rule.finditer(line):
                if re.search(SOMEONE, line[:hit.start()]):
                    continue
                found = {name for name, (word, _inside) in MORE.items() if re.search(rf"(?<![가-힣])(?:{word})", hit["foods"])} if rule is SOUR else {SPICY}
                lasting = hit["never"] or rule is MILD and hit["born"]
                (always if rule is SOUR and hit["sickens"] or lasting and not TODAY.search(line) and not SICK.search(text) else today).update(found)
    return today | always, always
