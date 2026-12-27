"""요리마다 레시피의 조리 순서. 움직임은 static/cooking.js에 있고, 여기서는 무엇을 어떤 순서로 하는지만 적는다.

한 줄은 (도마에 올릴 것, 조리 장면들). 조리 장면은 재료 손질과 담기 사이에 많아야 둘이다. 도마에 올릴 것이 없으면 바로 조리부터 한다.
    boil 끓이기   stir 볶기   grill 굽기   fry 튀기기   mix 버무리기·반죽하기   shape 빚기   roll 말기   pin 반죽 밀기   blend 갈기   bake 오븐에 굽기   steam 찌기

자막에 ' / '를 넣으면 장면 중간에 다음 말로 바뀐다. 재료는 이렇게 적는다.
    "beef>stewbeef"          넣을 때 모습 > 익은 모습 (모형 이름은 design/blender/food)
    "onion>"                 익으면서 녹아 없어진다
    "noodle~#ea6236/.6*1.1"  ~빛깔/진하기  *크기
    "#c0301a"                국물이나 양념처럼 붓는 것
    "drum>drum@4"            @몇 개 (안 적으면 크기에 맞춰 정한다)
    "tray"                   앞 장면에서 튀겨 둔 것
STEPS에 없는 요리는 plain()이 그릇과 불을 보고 끓이기·볶기·굽기 가운데 하나로 정한다. 그래서 요리를 더할 때 이 파일을 고치지 않아도 된다.
"""
from __future__ import annotations

RICE = "friedrice~#fffaf0/.9*.42"                            # 밥 한 술
NAMES = {"cut": "재료 손질", "boil": "끓이기", "stir": "볶기", "grill": "굽기", "fry": "튀기기", "mix": "버무리기", "shape": "빚기", "roll": "말기", "pin": "반죽 밀기", "blend": "갈기", "bake": "오븐 굽기", "steam": "찌기", "plate": "담기"}


def act(do, say, name=None, **more):
    return {"do": do, "say": say, "name": name or NAMES[do]} | {k: v for k, v in more.items() if v is not None}


def boil(say, *add, jug=None, soup=None, **more):
    """jug: 볶던 냄비에 부을 국물 빛깔. soup=(처음, 다 끓은 뒤)."""
    return act("boil", say, add=list(add), jug=jug, soup=soup, **more)


def stir(say, *add, pan=False, **more):
    return act("stir", say, add=list(add), **({"in": "pan"} if pan else {}), **more)


def grill(say, on=None, raw=None, batter=None, **more):
    """on: 팬에 놓을 것 [[이름, 번호, x, z, 크기, 입힐 색, 높이], …] (안 적으면 looks.py의 PANS). raw: 익기 전 빛깔. batter: 부어서 부치는 반죽 빛깔."""
    return act("grill", say, on=on, raw=raw, batter=batter, **({"in": "pan"}), **more)


def fry(say, food, n=None, **more):
    return act("fry", say, food=food, n=n, **more)


def mix(say, *add, has=None, tool="spoon", batter=None, **more):
    """tool: spoon 주걱, hand 손, whisk 거품기. batter=(섞기 전, 섞은 뒤) 빛깔이면 묽은 반죽이 된다."""
    return act("mix", say, "반죽하기" if batter and "name" not in more else more.pop("name", None), add=list(add), has=has, tool=tool, batter=batter, **more)


def shape(say, food, dough="#fff6ec", **more):
    return act("shape", say, food=food, dough=dough, **more)


def blend(say, *add, color, **more):
    return act("blend", say, add=list(add), color=color, **more)


def bake(say, on=None, cake=None, **more):
    """on: [[처음>구운 뒤, 번호, x, z, 크기, 높이], …]. cake=(굽기 전, 구운 뒤) 빛깔이면 둥근 틀에 반죽을 담아 굽는다."""
    return act("bake", say, on=on, cake=cake, **more)


def steam(say, **more):
    return act("steam", say, **more)


BROTH, SOY = "#ead9a8", "#5e2c16"
NOODLE_WATER = ("#e6e2cc", "#efe6c4")
noodles = lambda say="면을 삶는다", raw="noodle", **more: boil(say, raw, soup=NOODLE_WATER, **({"in": "pot"}), **more)  # noqa: E731
_sticks = [["tteokstick", 0, 0, -.15, 1.15, None], ["tteokstick", 0, .02, .16, 1.15, None]]

STEPS: dict[str, tuple[list[str], list[dict]]] = {
    # ---------- 죽과 스프 ----------
    "닭죽": (["chicken", "carrot"], [boil("쌀과 닭고기를 넣고 끓인다 / 밥알이 퍼지도록 천천히 젓는다", RICE + ">", "chicken>shred", "carrot>carrot_s")]),
    "호박죽": (["squash", "onion"], [boil("단호박을 무르게 삶는다", "squash", "onion>", soup=("#f3e3b0", "#f0c060")), blend("삶은 단호박을 곱게 간다", "squash", "#f0b850", color="#f0a02c")]),
    "팥죽": ([], [shape("찹쌀 반죽을 동글동글 빚는다", "saealsim"), boil("삶은 팥을 넣고 뭉근히 끓인다 / 새알심이 떠오를 때까지 젓는다", "redbean>", "saealsim")]),
    "전복죽": (["jeonbok", "carrot"], [stir("전복과 쌀을 참기름에 볶는다", "jeonbok", RICE + ">"), boil("물을 붓고 쌀이 퍼지도록 끓인다", "carrot>carrot_s", jug="#f3ecd0")]),
    "고구마 타락죽": (["goguma", "onion"], [stir("고구마와 양파를 볶는다", "goguma", "onion>"), boil("우유를 붓고 뭉근히 끓인다", RICE + ">", jug="#fffaf0")]),
    "단호박스프": (["squash", "onion"], [boil("단호박과 양파를 무르게 끓인다", "squash", "onion>", soup=("#f3e3b0", "#f0c060")), blend("부드러워지도록 곱게 간다", "squash", "#fffaf0", color="#f0a02c")]),
    "감자양파스프": (["potato", "onion"], [blend("감자와 양파, 우유를 함께 간다", "potato", "onion", "#fffaf0", color="#f3e6c4"), boil("약한 불에서 걸쭉하게 끓인다", jug="#f3e6c4", soup=("#f3e6c4", "#efdcaa"))]),
    "대구 크림스튜": (["whitefish", "carrot"], [stir("양파와 당근을 볶는다", "onion", "carrot"), boil("크림을 붓고 생선살을 넣어 끓인다", "whitefish", "broccoli", jug="#fff6e2")]),
    "토마토스튜": (["tomato", "carrot"], [stir("새우와 당근을 버터에 볶는다", "shrimp", "carrot"), boil("토마토를 넣고 육수를 부어 끓인다", "tomato", jug="#d9573a")]),
    "굴라쉬": (["beef", "paprika"], [stir("소고기와 파프리카를 볶는다", "beef>stewbeef", "paprika"), boil("물을 붓고 푹 끓인다", "potato", jug="#c9583a")]),
    # ---------- 맑은 국과 탕 ----------
    "황태미역국": (["miyeok", "hwangtae"], [stir("미역과 황태를 참기름에 볶는다", "miyeok>seaweed", "hwangtae"), boil("육수를 붓고 푹 끓인다", jug="#d8d4a8")]),
    "황태해장국": (["hwangtae", "radish"], [boil("황태와 무를 넣고 끓인다 / 콩나물을 넣고 한소끔 더 끓인다", "hwangtae", "radish", "sprout")]),
    "닭곰탕": (["chicken", "radish"], [stir("닭고기를 마늘과 함께 볶는다", "garlic", "chicken>shred"), boil("육수를 붓고 푹 끓인다", "radish", jug="#f7f0dc")]),
    "소고기무국": (["beef", "radish"], [stir("소고기와 무를 참기름에 볶는다", "beef>beefslice", "radish"), boil("물을 붓고 맑게 끓인다", "scallion", jug="#eadfba")]),
    "갈비탕": (["radish", "scallion"], [boil("갈비를 오래 끓인다 / 국물이 우러날 때까지 기다린다", "rib~#b8505a/.5>rib", "radish", "scallion")]),
    "조랭이떡국": (["beef", "scallion"], [boil("육수에 떡을 넣고 끓인다", "joraengi", "beef>beefslice", "scallion")]),
    # ---------- 찌개 ----------
    "된장찌개": (["pork", "tofu"], [stir("돼지고기와 양파를 볶는다", "pork>porkcook", "onion"), boil("된장을 풀고 두부를 넣어 끓인다", "tofu", "zucchini", jug="#b88a4c")]),
    "순두부찌개": (["zucchini", "onion"], [boil("육수에 조개와 애호박을 넣고 끓인다 / 순두부를 넣고 한소끔 더 끓인다", "clam", "zucchini", "sundubu")]),
    "김치찌개": (["kimchi", "tofu"], [stir("김치를 고기와 함께 볶는다", "kimchi>kimchileaf", "pork>porkcook"), boil("육수를 붓고 두부를 넣어 끓인다", "tofu>tofuslab", jug="#e07a4a")]),
    "부대찌개": (["kimchi", "scallion"], [shape("고기를 치대 동그랗게 빚는다", "hamburg*.42", "#b8685a"), boil("재료를 돌려 담고 육수에 끓인다", "hamburg~#b8685a/.6*.42>hamburg*.42", "sausage", "kimchi>kimchileaf")]),
    "매운탕": (["whitefish", "radish"], [stir("소고기와 무를 참기름에 볶는다", "beef>beefslice", "radish"), boil("양념을 풀고 생선을 넣어 끓인다", "fishbody", "zucchini", jug="#e0784a")]),
    "얼큰수제비": (["zucchini", "onion"], [shape("반죽을 얇게 떼어 놓는다", "sujebi", "#f7ecd0", name="반죽 떼기"), boil("얼큰한 육수에 수제비를 넣고 끓인다", "sprout", "sujebi", "zucchini")]),
    "해물칼국수": (["zucchini", "onion"], [act("pin", "반죽을 얇게 민다 / 가늘게 썬다", food="noodle", dough="#fff3dc"), boil("육수에 조개와 칼국수를 넣고 끓인다", "clam", "noodle", "zucchini_s")]),
    "들깨칼국수": (["zucchini", "radish"], [act("pin", "반죽을 얇게 민다 / 가늘게 썬다", food="noodle", dough="#fff3dc"), boil("들깨 육수에 칼국수를 넣고 끓인다", "#e9dcc0", "noodle", "zucchini", soup=("#efe2c4", "#ecdcb4"))]),
    "숙주라면": (["greens", "scallion"], [boil("육수가 끓으면 라면을 넣는다 / 홍합과 숙주를 넣고 살짝 끓인다", "noodle", "mussel", "sprout")]),
    "토마토떡볶이": (["scallion", "eomuk"], [stir("토마토와 양념을 볶아 소스를 만든다", "tomato>", "#c23a20", toss=False), boil("떡과 어묵을 넣고 육수를 부어 졸인다", "tteok>tteokred@7", "eomuk@5", jug="#d9573a")]),
    "닭볶음탕": (["chicken", "potato"], [stir("양념한 닭과 감자를 볶는다", "drum~#e8b890/.5>drum", "potato"), boil("물을 붓고 칼칼하게 끓인다", "carrot", jug="#c9603a")]),
    "갈비찜": (["carrot", "radish"], [stir("갈비를 겉만 익도록 볶는다", "rib~#b8505a/.6>rib@5"), boil("간장 양념을 붓고 은근히 졸인다", "carrot", "chestnut", jug="#8a5a34")]),
    "계란찜": (["scallion", "carrot"], [steam("달걀물을 찜기에 올린다 / 뚜껑을 덮고 포슬하게 찐다", into="bowl", color=["#ffe27a", "#f7d060"])]),
    # ---------- 국물 있는 면과 카레 ----------
    "곤약냉면": (["cucumber", "radish"], [noodles("면을 끓는 물에 데친다", "noodle~#c9ae86/.5")]),
    "검은콩국수": (["cucumber", "tomato"], [blend("삶은 검은콩을 곱게 간다", "redbean~#2f2a38/.8", "#dcebf5", color="#b4b0c4"), noodles("메밀면을 쫄깃하게 삶는다", "noodle~#c9ae86/.3")]),
    "그린커리": (["chicken", "eggplant"], [stir("닭고기와 가지를 볶는다", "chicken>coated~#f3e2b0/.4", "eggplant"), boil("코코넛밀크를 붓고 끓인다", "broccoli", jug="#d4e0a0")]),
    "버터치킨카레": (["chicken", "tomato"], [stir("닭고기를 버터에 볶는다", "onion>", "chicken>coated"), boil("토마토와 크림을 넣고 끓인다", "tomato>", jug="#f3a860", soup=("#f3a860", "#ee8020"))]),
    # ---------- 밥 ----------
    "불고기덮밥": (["beef", "onion"], [mix("소고기를 간장 양념에 재운다", "#6e3a1c", has=["beef>bulgogi~#a8504a/.45"], tool="hand"), stir("재운 고기를 양파와 볶는다", "bulgogi~#a8504a/.45>bulgogi", "onion", pan=True, top="#fff1c8")]),
    "돼지고기 숙주덮밥": (["pork", "mushroom"], [grill("돼지고기를 노릇하게 굽는다", [["porkcook", i, x, z, 1.5, None] for i, (x, z) in enumerate(((-.22, -.12), (.02, -.2), (.24, -.08), (-.12, .14), (.14, .16)))], "#e8a0a0"),
                                               boil("육수를 붓고 버섯과 숙주를 끓인다", "mushroom", "sprout", jug="#a86a3a", soup=("#a86a3a", "#8a5530"), **{"in": "pan"})]),
    "채소비빔밥": (["zucchini_s", "carrot_s"], [stir("채소를 하나씩 볶는다", "zucchini_s", "carrot_s", "mushshred", pan=True)]),
    "카레볶음밥": (["carrot", "potato"], [stir("채소를 볶다가 밥을 넣는다", "carrot", RICE + ">friedrice~#ffe6a0/.5*.42", pan=True), boil("카레를 붓고 졸인다", jug="#e0a03a", soup=("#e0a03a", "#d98e20"), **{"in": "pan"})]),
    "해물볶음밥": (["nakji", "onion"], [stir("해물을 먼저 볶는다 / 밥을 넣고 센 불에 볶는다", "shrimp>prawn", "nakji>squidring", RICE + ">friedrice~#ffd890/.5*.42", pan=True)]),
    # ---------- 접시 면과 리조또 ----------
    "크림파스타": (["mushroom", "onion"], [stir("버섯과 베이컨을 볶는다", "bacon", "mushroom", pan=True, toss=False), boil("크림을 붓고 면을 넣어 졸인다", "noodle~#fff4dc/.5", jug="#fff4dc", soup=("#fff4dc", "#fbe6bc"), **{"in": "pan"})]),
    "토마토파스타": (["tomato", "onion"], [noodles(), stir("토마토 소스에 면을 넣고 볶는다", "tomato", "noodle>noodle~#f08a50", pan=True, soup=("#d9573a", "#b83a1c"), top="#fff1c8")]),
    "냉파스타": (["tomato", "onion"], [noodles("파스타를 삶는다"), mix("차가운 토마토 소스에 버무린다", "#d9643c", "cherry", has=["noodle>noodle~#ffb87c"])]),
    "로제파스타": (["tomato", "mushroom"], [noodles(), stir("로제 소스에 새우와 면을 볶는다", "shrimp>prawn", "noodle>noodle~#ffbea2", pan=True, soup=("#e39a8a", "#dc987a"))]),
    "낙지볶음면": (["nakji", "onion"], [noodles("면을 데친다"), stir("매운 양념에 낙지를 볶는다 / 면을 넣고 함께 볶는다", "nakji>octoleg*.8@7", "onion", "noodle>noodle~#e8602e/.7", pan=True, soup=("#c0301a", "#9c2612"))]),
    "비빔국수": (["cucumber", "carrot"], [noodles("국수를 쫄깃하게 삶는다"), mix("매콤한 양념에 조물조물 비빈다", "#c9321a", has=["noodle>noodle~#ea6236/.7"], tool="hand", top="#fff1c8")]),
    "잡채": (["beef", "carrot"], [stir("소고기와 채소를 볶는다", "beef>bulgogi", "carrot_s", "greens", pan=True), mix("당면에 간장 양념을 넣고 무친다", "carrot_s", "#6e3a1c", has=["noodle~#e8d8b8/.6>noodle~#a8713c/.7"], tool="hand", top="#fff1c8")]),
    "치즈리조또": (["mushroom", "onion"], [stir("버섯과 쌀을 볶는다", "mushroom", RICE), boil("우유를 붓고 치즈를 녹인다", "cheese>", jug="#fff6e2")]),
    # ---------- 구이와 조림 ----------
    "안심스테이크": (["potato", "carrot"], [grill("안심을 센 불에 올린다 / 뒤집어 겉을 익힌다", raw="#b83a3a", rounds=2)]),
    "햄버거스테이크": (["onion", "paprika"], [shape("고기를 치대 둥글납작하게 빚는다", "hamburg~#b8504a/.6", "#b8504a"), grill("앞뒤로 노릇하게 굽는다", raw="#b8504a")]),
    "연어스테이크": (["salmon", "broccoli"], [grill("연어를 올린다 / 뒤집어 앞뒤로 굽는다", raw="#f07848", rounds=2)]),
    "닭가슴살 스테이크": (["tomato", "eggplant"], [grill("닭가슴살을 올린다 / 뒤집어 노릇하게 굽는다", raw="#f3c8b4", rounds=2)]),
    "치즈돈가스": (["pork", "cheese"], [mix("고기에 빵가루를 골고루 입힌다", has=["katsu~#e8a090/.75*.95>katsu~#f6e6c4/.7*.95"], tool="hand", crumbs="#f0dcae", name="빵가루 입히기"), fry("뜨거운 기름에 바삭하게 튀긴다", "katsu~#f6e6c4/.7*.95>katsu*.95", 3)]),
    "계란말이": (["scallion", "carrot"], [grill("달걀물을 얇게 붓는다 / 돌돌 말아 굽는다", batter="#ffd84a", roll=True, name="말아 굽기")]),
    "고등어구이": (["mackerel", "mackerel"], [grill("고등어를 올린다 / 뒤집어 노릇하게 굽는다", raw="#c4b0b4", rounds=2)]),
    "두부조림": (["tofu", "tofu"], [fry("두부를 바삭하게 튀긴다", "tofu~#fffaf0/.7*1.25>tofu~#d98e30/.55*1.25"), stir("조림장을 끓이다 두부를 넣는다", "paprika", "tray>tofubraise", pan=True, soup=("#a83a1a", "#7c2410"), toss=False, top="#fff1c8", name="조리기")]),
    "LA갈비구이": (["onion", "scallion"], [mix("갈비를 간장 양념에 재운다", "#6e3a1c", has=["lagalbi~#b8404a/.55*.9>lagalbi~#8a3a24/.45*.9"], tool="hand", name="양념에 재우기"), grill("재운 갈비를 앞뒤로 굽는다", raw="#8a3a30")]),
    "수육": (["onion", "scallion"], [mix("고기에 된장을 골고루 바른다", "#8a5c2c", has=["fillet~#f3b4a4/.9>fillet~#a8743c/.6@3"], tool="hand"), boil("양파와 대파를 넣고 푹 삶는다", "onion", "scallion", "fillet~#a8743c/.6*.8>fillet~#d8b89a/.7*.8@3", soup=("#e6dcc0", "#d9c08a"), name="삶기")]),
    # ---------- 볶음과 튀김 ----------
    "제육볶음": (["pork", "onion"], [mix("돼지고기를 고추장 양념에 재운다", "#b8321a", has=["pork>spicypork~#e07a5a/.35"], tool="hand"), stir("센 불에 양파와 함께 볶는다", "spicypork~#e07a5a/.35>spicypork", "onion", pan=True, soup=None, top="#fff1c8")]),
    "닭강정": (["chicken", "chicken"], [fry("뜨거운 기름에 바삭하게 튀긴다", "flourchicken>friedchicken"), stir("튀긴 닭을 양념에 볶아 버무린다", "tray>spicychicken", pan=True, soup=("#a83a1a", "#74200f"), top="#fff1c8", name="양념 볶기")]),
    "떡꼬치": (["onion", "scallion"], [stir("다진 양파를 넣고 양념장을 볶는다", "onion>", "#c0301a", pan=True, toss=False, name="양념 볶기"), grill("꼬치를 뒤집으며 양념을 묻힌다", _sticks, "#fff0d8", name="양념 묻히기")]),
    "황태탕수육": (["hwangtae", "hwangtae"], [fry("반죽 입힌 황태를 바삭하게 튀긴다", "flourchicken>friedchicken"), stir("새콤달콤한 소스를 끓여 버무린다", "carrot", "tray>tangsu", pan=True, soup=("#e0a040", "#d9861e"), toss=False, name="소스 끓이기")]),
    # ---------- 전 ----------
    "감자전": (["potato", "onion"], [blend("감자와 양파를 곱게 간다", "potato", "onion", color="#f3e2b0"), grill("한 국자 부어 노릇하게 부친다", batter="#f3e2b0", raw="#fff0c8", name="부치기")]),
    "고사리파전": (["gosari", "scallion"], [grill("반죽을 넓게 붓는다 / 뒤집어 노릇하게 부친다", batter="#f6e6b8", raw="#fff0c8", rounds=2, name="부치기")]),
    # ---------- 도마와 샐러드 ----------
    "참치김밥": (["paprika", "carrot"], [stir("달걀과 당근을 볶는다", "egg>eggdrop", "carrot_s", pan=True), act("roll", "김에 밥을 펴고 재료를 올린다 / 돌돌 말아 썬다")]),
    "유부초밥": (["greens", "carrot"], [mix("밥에 나물과 촛물을 섞는다", "greens", "#fff3c8", has=[RICE]), shape("유부에 밥을 꼭꼭 채운다", "inari", "#fff6e6", name="유부 채우기")]),
    "구운주먹밥": (["tot", "tot"], [shape("톳을 섞은 밥을 세모나게 뭉친다", "yaki~#fff6e6/.75", "#fff6e6", name="뭉치기"), grill("앞뒤로 노릇하게 굽는다", raw="#fff6e6")]),
    "시저샐러드": (["greens", "cheese"], [fry("빵조각을 바삭하게 튀긴다", "crouton~#fff3dc/.8*1.7>crouton*1.7"), mix("드레싱을 넣고 가볍게 버무린다", "#fff3d0", "tray", has=["romaine*.9"], top="#fff1c8")]),
    "미니버거": (["tomato", "onion"], [shape("다진 고기로 패티를 빚는다", "hamburg~#b8504a/.6*.85", "#b8504a"), grill("패티를 앞뒤로 굽는다", raw="#b8504a")]),
    "샌드위치": (["tomato", "cheese"], [grill("식빵과 베이컨을 올린다 / 뒤집어 바삭하게 굽는다", [["tofuslab~#c97f2a/.9", 0, -.19, -.13, 2.3, None], ["tofuslab~#c97f2a/.9", 0, .19, -.13, 2.3, None], ["bacon", 0, -.15, .23, 1.8, None, 0, "#f0a898"], ["bacon", 1, .16, .23, 1.8, None, 0, "#f0a898"]], "#fff6e2", rounds=2)]),
    # ---------- 디저트와 마실 것 ----------
    "초코케이크": (["banana", "nuts"], [blend("바나나와 코코아를 갈아 반죽한다", "banana", "#8a5a3a", color="#5c3317"), bake("반죽을 틀에 담아 오븐에 넣는다 / 봉긋하게 부풀 때까지 굽는다", cake=["#6e4022", "#4a2614"])]),
    "치즈케이크": (["cheese", "cheese"], [mix("크림치즈에 달걀과 가루를 섞는다", "cheese>", "egg>", tool="whisk", batter=["#fff6dc", "#fbe6a8"]), bake("반죽을 틀에 담아 오븐에 넣는다 / 노릇하게 굽는다", cake=["#fbe6a8", "#e0a040"])]),
    "초코타르트": (["nuts", "nuts"], [mix("코코아와 견과를 섞어 반죽한다", "nuts>", "#5c3317", tool="whisk", batter=["#8a5a3a", "#5c3317"]), bake("틀에 눌러 담아 오븐에 굽는다", [["tart~#f3dcae/.6>tart", 0, 0, 0, .62], ["ganache", 0, 0, 0, .62, .052]])]),
    "과일타르트": (["fruit", "nuts"], [mix("버터와 달걀, 가루를 섞어 반죽한다", "egg>", "#fff0c4", tool="whisk", batter=["#fff0c4", "#f6dca0"]), bake("틀에 펴 담아 오븐에 굽는다", [["tart~#fff0cc/.65>tart", 0, 0, 0, .62]])]),
    "단호박피자": (["squash", "paprika"], [stir("베이컨과 채소를 볶는다", "bacon", "paprika", pan=True), bake("재료를 올려 오븐에 넣는다 / 치즈가 녹을 때까지 굽는다", [["pizzabase~#fff0cc/.55>pizzabase", 0, 0, 0, .62]] + [["squashslice", i, x, z, .62, .035] for i, (x, z) in enumerate(((.10, .0), (.03, .10), (-.08, .06), (-.08, -.06), (.03, -.10)))])]),
    "두부티라미수": (["tofu", "goguma"], [blend("두부와 치즈를 갈아 크림을 만든다", "tofu", "#fff6e2", color="#fff3dc"), bake("소보로를 오븐에 바삭하게 굽는다", [["crumble~#fff0cc/.6>crumble~#d9924a/.5", i, (i % 5 - 2) * .11, (i // 5 - 1) * .12, 1.2] for i in range(14)])]),
    "단호박푸딩": (["squash", "squash"], [mix("단호박에 우유와 달걀을 섞는다", "squash>", "#fffaf0", tool="whisk", batter=["#ffe8b0", "#f7c25a"], name="섞기"), steam("컵에 담아 찜기에 올린다 / 뚜껑을 덮고 찐다", into="cups", color=["#f7c25a", "#f2a436"])]),
    "단호박팬케이크": (["squash", "tofu"], [blend("단호박과 두부를 갈아 반죽한다", "squash", "tofu", color="#f7d080"), grill("반죽을 동그랗게 부어 굽는다", batter="#f7d080", raw="#ffe6a0")]),
    "고구마호떡": (["purple", "nuts"], [shape("소를 넣고 둥글납작하게 빚는다", "flatcake~#e6d0e0/.6", "#e6d0e0"), grill("꾹꾹 눌러 가며 굽는다", [["flatcake", 0, -.20, .06, 1, None], ["flatcake", 0, .20, .06, 1, None], ["flatcake", 0, 0, -.22, 1, None]], "#e6d0e0")]),
    "고구마경단": (["goguma", "goguma"], [steam("고구마를 찜기에 넣는다 / 뚜껑을 덮고 푹 찐다", food="goguma>goguma~#ffc850/.4"), shape("으깨서 동글동글 빚는다", "ball", "#f3c860")]),
    "크랜베리 쿠키": (["nuts", "nuts"], [mix("버터와 가루에 크랜베리를 섞는다", "#f3c8b8", "cranberry", tool="spoon", batter=["#fff0dc", "#f0c0b0"]), bake("동그랗게 놓아 오븐에 넣는다 / 노릇해질 때까지 굽는다", [["cookie~#fbe0d4/.6>cookie", i, x, z, .72] for i, (x, z) in enumerate(((-.2, -.1), (0, -.1), (.2, -.1), (-.2, .1), (0, .1), (.2, .1)))])]),
    "우유 생강차": (["ginger", "ginger"], [boil("우유에 생강을 넣고 데운다", "ginger", soup=("#fffaf0", "#f7ecd0")), blend("꿀을 넣고 거품이 나게 간다", "#fff3dc", "#e9a83a", color="#f0dcae")]),
    "고구마라떼": (["goguma", "nuts"], [blend("익힌 고구마와 우유를 함께 간다", "goguma", "#fffaf0", color="#eecb78")]),
    "팥빙수": ([], [boil("팥을 무르게 삶는다", "redbean", soup=("#8a4a50", "#5e2226")), shape("쫄깃한 떡을 한입 크기로 빚는다", "injeolmi", "#e8cf98")]),
    "수박화채": (["watermelon", "watermelon"], [shape("수박을 동그랗게 떠낸다", "melonball", "#d2452b", name="동그랗게 뜨기"), blend("남은 수박을 곱게 간다", "watermelon", "#f0a898", color="#e07a68")]),
    "복숭아화채": (["peach", "peach"], []),
}
FLOURED = {"닭강정": "가루를 골고루 묻힌다", "두부조림": "녹말가루를 묻힌다", "황태탕수육": "튀김 반죽을 입힌다"}      # 썰고 나서 바로 가루를 묻힌다
POURED = {"곤약냉면", "검은콩국수", "복숭아화채"}                # 차갑게 둔 국물을 부어 낸다
PLATED = {                                                  # 담는 장면의 자막. 없으면 그릇에 맞는 말을 쓴다(dishes.py의 SERVED)
    "곤약냉면": "찬 육수를 붓고 면과 고명을 올린다", "검은콩국수": "콩국물을 붓고 면을 담는다", "복숭아화채": "차가운 국물을 붓고 복숭아를 담는다", "수박화채": "갈아 둔 수박을 붓고 동그란 수박을 올린다",
    "카레볶음밥": "그릇에 담고 달걀을 올린다", "해물볶음밥": "그릇에 소복하게 담는다", "계란찜": "위에 고명을 올린다", "단호박푸딩": "위에 고명을 올린다", "두부티라미수": "크림과 소보로를 담는다", "과일타르트": "과일을 하나씩 올린다", "초코타르트": "견과를 하나씩 올린다",
    "단호박피자": "접시에 옮겨 담는다", "단호박팬케이크": "접시에 층층이 쌓는다", "크랜베리 쿠키": "한 김 식혀 접시에 담는다",
}


def plain(kind: str, vessel: str, look: dict) -> list[dict]:
    """STEPS에 없는 요리. 그릇과 불을 보고 하나를 고른다."""
    add = [f"{raw}>{done}" if done else raw + ">" for raw, done in zip(look["add"], look["pot"])]
    if vessel == "pan" and look["pan"]:
        return [grill("앞뒤로 노릇하게 굽는다")]
    if vessel == "pan":
        return [stir("센 불에 달달 볶는다", *add, pan=True, soup=look["soup"])]
    return [boil("보글보글 끓인다", *add)] if vessel else []


def steps(name: str, kind: str, vessel: str, look: dict) -> tuple[list[str], list[dict]]:
    """(도마에 올릴 것, 화면에 보낼 장면들). 첫 장면은 재료 손질, 끝 장면은 담기다."""
    cut, cook = STEPS.get(name) or (look["cut"], plain(kind, vessel, look))
    acts = [dict(a) for a in cook]
    stove = [a for a in acts if a["do"] in ("boil", "stir")]
    for a in stove:
        a.setdefault("in", look["vessel"])
    for a in acts:
        if a["do"] == "boil" and "soup" not in a and look["soup"]:
            a["soup"] = [a.get("jug") or look["soup"][0], look["soup"][1]]
        if a["do"] == "grill":
            a["on"] = a.get("on") or look["pan"]
        if a["do"] == "boil" and acts.index(a) and acts[acts.index(a) - 1].get("in") != a["in"] and "jug" in a and acts[acts.index(a) - 1]["do"] != "blend":
            raise ValueError(f"{name}: 볶던 그릇과 끓이는 그릇이 다르다")
    for a, b in zip(acts, acts[1:]):
        if a["do"] == "shape" and b["do"] == "grill":        # 빚은 만큼만 굽는다
            a["n"] = len(b["on"])
    out = [act("plate", PLATED.get(name, ""), **{"from": "jar" if name in POURED or (acts and acts[-1]["do"] == "blend") else "set" if acts and acts[-1]["do"] == "steam" else None})]
    if cut:
        acts.insert(0, act("cut", "", flour=FLOURED.get(name)))
    return cut, acts + out
