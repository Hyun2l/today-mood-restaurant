"""요리마다 흔히 아는 모습으로 담는 법. 조각은 design/blender/food에서 만든 모형이고, 이름은 거기 적힌 이름에서 번호와 dish_를 뺀 것이다.

lay는 담는 순서대로 적은 조각들: [이름, 번호, x, y, z, 앞뒤 기울기, 도는 각도, 옆 기울기, 크기, 입힐 색].
y=0은 국물 윗면, 접시 바닥, 도마 윗면이고, y가 None이면 국물에 잠겨 윗부분만 보인다. 앞(손님 쪽)이 +z이고, 그릇 안쪽 반지름은 .33, 접시는 .36이다.
입힐 색은 셋 가운데 하나다: "#f0a050" 흰 조각을 물들인다, "*1.3" 밝게 한다, "=.8" 조명을 받지 않고 칠한 색 그대로 보인다.

LOOKS에 없는 요리는 template()이 재료를 그릇 모양에 맞게 담는다. 그래서 요리를 더할 때 이 파일을 고치지 않아도 된다.
"""
from math import cos, pi, sin, sqrt

GOLD = 2.39996                                              # 해바라기 씨처럼 고르게 흩는 각도
R3 = lambda *a: [round(x, 3) if isinstance(x, float) else x for x in a]  # noqa: E731


def one(name, x=0.0, z=0.0, y=0.0, s=1.0, turn=0.0, lean=0.0, side=0.0, i=0, tint=None):
    return [R3(name, i, x, y, z, lean, turn, side, s, tint)]


def heap(n, names, r=.2, h=.1, y=0.0, s=1.0, x=0.0, z=0.0, tilt=.28, tint=None, spin=1.7, start=0):
    """가운데가 솟게 수북이. 바깥 아래부터 쌓는다."""
    names, out = [names] if isinstance(names, str) else names, []
    for k in range(n):
        i = n - 1 - k
        q, a = sqrt((i + .35) / n), (i + start) * GOLD
        out.append(R3(names[i % len(names)], i // len(names) + i, x + r * q * cos(a), y + h * (1 - q * q), z + r * q * sin(a), tilt * ((i * 7) % 5 - 2) / 2, a * spin, tilt * ((i * 3) % 5 - 2) / 2, s * (1 + .08 * ((i * 5) % 3 - 1)), tint))
    return out


def rim(n, name, r, y=0.0, s=1.0, a0=0.0, lean=0.0, turn=0.0, tint=None, x=0.0, z=0.0, arc=2 * pi):
    """한 바퀴(또는 부채꼴로) 둘러 담기. 조각의 윗변이 바깥을 본다."""
    return [R3(name, i, x + r * cos(a0 + arc * i / n), y, z + r * sin(a0 + arc * i / n), lean, turn - (a0 + arc * i / n), 0.0, s, tint) for i in range(n)]


def row(n, name, x0, x1, z=0.0, y=0.0, s=1.0, turn=0.0, lean=0.0, side=0.0, tint=None, dz=0.0, dy=0.0):
    return [R3(name, i, x0 + (x1 - x0) * i / max(1, n - 1), y + dy * i, z + dz * i, lean, turn, side, s, tint) for i in range(n)]


def nest(tint, s=1.0, y=0.0, n=4):
    return [R3("nest", i, 0.0, y, 0.0, 0.0, i * .7, 0.0, s, tint) for i in range(n)]


# 양념과 고명
sesame = lambda y=.09, s=1.0, x=0, z=0: one("sesame", x, z, y, s)  # noqa: E731
chive = lambda y=.09, s=1.0, x=0, z=0: one("chive", x, z, y, s)  # noqa: E731
parsley = lambda y=.03, s=1.0, x=0, z=0: one("parsley", x, z, y, s)  # noqa: E731
pa = lambda n=7, r=.15, h=.05, y=.05, s=.75: heap(n, "scallion", r, h, y, s, start=3)  # noqa: E731


def bowl(soup, *lay, thick=False, skin=None, pot=None, oil=False):
    """soup=(끓이기 전, 다 끓은 뒤). thick은 걸쭉해서 바닥이 안 비치는 국물, skin은 국물과 함께 차오르는 윗면, pot은 냄비에 떠 있을 익은 재료."""
    return dict(shell="bowl", soup=soup, lay=sum(lay, []), oil=oil, thick=thick, skin=skin, pot=pot)


def plate(*lay, pot=None, soup=None, shell="plate"):
    return dict(shell=shell, lay=sum(lay, []), pot=pot, soup=soup)


def rice(*lay, skin=("rice", "#ffffff"), pot=None):
    return dict(shell="rice", lay=sum(lay, []), pot=pot, skin=skin)


def cup(soup, *lay, pot=None):
    return dict(shell="cup", soup=soup, lay=sum(lay, []), thick=True, pot=pot)


def glass(soup, *lay):
    return dict(shell="glass", soup=soup, lay=sum(lay, []))


pool = lambda tint, s=1.0, x=0.0, z=0.0, turn=0.0, y=-.006: one("pool", x, z, y, s, turn, tint=tint)  # noqa: E731

LOOKS = {
    # ---------- 죽과 스프 ----------
    "닭죽": bowl(("#f7f0dc", "#f0dfb0"), one("confetti", s=1.02, y=.014), heap(5, "shred", .085, .035, .012, .95, tilt=.15), chive(.05, .8), sesame(.04, 1.3), thick=True, skin=("juk", "#ffedc4"), pot=["shred", "carrot_s", None]),
    "호박죽": bowl(("#f0c060", "#f0a02c"), rim(4, "saealsim", .062, .0, 1.0, .5), one("saealsim", y=.022), one("pinenut", .14, .1, .0, .9), one("pinenut", -.15, -.06, .0, .9, 1.0), thick=True, pot=["squash", "saealsim", "squash"]),
    "팥죽": bowl(("#7a3a3a", "#5e2226"), one("saealsim", -.08, -.04, .0, 1.15), one("saealsim", .07, -.07, .0, 1.15), one("saealsim", .0, .07, .0, 1.15), one("saealsim", .17, .05, .0, 1.05), one("redbean", -.17, .1, .0, .7), one("redbean", .16, -.17, .0, .7, 1.0), one("pinenut", -.01, -.005, .02, .8), thick=True, pot=["redbean", "saealsim", "redbean"]),
    "전복죽": bowl(("#f3ecd0", "#e6d79c"), rim(5, "jeonbok", .085, .022, 1.05, .3, lean=.22, turn=-1.2), one("jeonbok", y=.045, s=1.05, turn=.6), sesame(.02, 1.9), chive(.062, .55), thick=True, skin=("juk", "#f3e6b0"), pot=["jeonbok", None, None]),
    "고구마 타락죽": bowl(("#fffaf0", "#fff3dc"), heap(5, "goguma", .055, .015, .006, .55, tilt=.2), one("pinenut", y=.036, s=1.0), one("pinenut", .13, .09, .0, .75, 1.0), thick=True, pot=["goguma", None, None]),
    "단호박스프": cup(("#f0c060", "#f0a02c"), one("drizzle", s=.72, i=0, turn=.4, tint="#fff8e6"), heap(4, "crouton", .055, .02, .012, .8, x=.01, z=-.01), parsley(.01, .85), pot=["squash", "squash", None]),
    "대구 크림스튜": bowl(("#fff6e2", "#f7e8c4"), rim(5, "potato", .235, .0, 1.0, .2), rim(5, "carrot", .2, .008, .95, .75), rim(4, "broccoli", .215, .012, 1.05, .45), heap(6, "whitefish", .11, .05, .018, 1.5, tilt=.2), parsley(.07, 1.0), thick=True, pot=["whitefish", "carrot", "broccoli"]),
    "굴라쉬": bowl(("#c9583a", "#8a3420"), rim(6, "paprika", .265, .01, 1.15, .2, turn=1.57), rim(4, "potato", .235, .006, 1.05, .6), heap(12, "stewbeef", .225, .07, .0, 1.0, tilt=.2), heap(4, "paprika", .1, .02, .085, 1.0), parsley(.085, 1.0), thick=True, pot=["stewbeef", "paprika", "potato"]),
    # ---------- 맑은 국과 탕 ----------
    "황태미역국": bowl(("#d8d4a8", "#a8a878"), heap(15, "seaweed", .2, .055, -.012, .88, tilt=.2), heap(7, "hwangtae", .085, .025, .062, 1.1, tilt=.2, z=.01), sesame(.09, .7), oil=True, pot=["seaweed", "hwangtae", "seaweed"]),
    "황태해장국": bowl(("#f7eed0", "#ecd9a4"), rim(3, "tofu", .235, .0, 1.05, .6), rim(5, "eggdrop", .21, .0, 1.0, .1), heap(8, "sprout", .17, .035, .0, 1.2), heap(8, "hwangtae", .11, .04, .03, 1.25), pa(6, .1, .02, .07), rim(2, "chili", .08, .085, .8, .8), oil=True, pot=["hwangtae", "sprout", "tofu"]),
    "닭곰탕": bowl(("#f7f0dc", "#eedfb4"), one("nest", y=-.05, s=.9, tint="#fff6dc", i=2), heap(8, "shred", .125, .055, .004, 1.1, tilt=.15), pa(9, .13, .05, .055, .85), sesame(.05, 1.3), oil=True, pot=["shred", "onion", "shred"]),
    "소고기무국": bowl(("#eadfba", "#d9bd7a"), heap(9, "radish", .22, .03, .0, 1.45, tilt=.12), heap(7, "beefslice", .13, .05, .022, .78, tilt=.25), pa(8, .15, .045, .055, .85), oil=True, pot=["beefslice", "radish", "radish"]),
    "갈비탕": bowl(("#d4b88e", "#a4865c"), one("nest", -.13, .13, -.06, 1.15, tint="#e6d6b4", i=2), one("rib", -.03, -.13, .012, 1.22, .12, 0, .04), one("rib", .1, .045, .03, 1.22, -.32, .06, -.04, 1), rim(2, "jujube", .25, .0, 1.0, .9, arc=1.2), one("jidan", .03, -.04, .1, .85, .7), pa(8, .2, .05, .04, .75), oil=True, pot=["rib", "radish", None]),
    "조랭이떡국": bowl(("#f4ecd2", "#ead9a8"), heap(16, "joraengi", .26, .045, .0, 1.08, tilt=.15, spin=2.3), heap(5, "beefslice", .06, .02, .062, .6), one("jidan", -.03, .02, .09, .85, .5), one("gim", .04, -.03, .094, .8), pa(4, .13, .02, .065, .65), oil=True, pot=["joraengi", "beefslice", None]),
    # ---------- 찌개 ----------
    "된장찌개": bowl(("#b88a4c", "#8c5c2a"), rim(6, "zucchini", .235, .012, 1.05, .2, lean=.15), heap(7, "tofu", .175, .05, .004, 1.3, tilt=.12), heap(4, "mushroom", .15, .03, .05, .95), rim(3, "chili", .11, .085, .85, .4), one("chili", .0, .02, .1, .85, .8, i=1), pa(6, .16, .04, .06, .75), pot=["tofu", "zucchini", "mushroom"]),
    "순두부찌개": bowl(("#e0784a", "#c4391a"), heap(9, "sundubu", .21, .045, .0, 1.12, tilt=.1), rim(2, "clam", .235, .02, .85, .75, turn=1.57, arc=2.6), one("yolk", .0, .02, .068, 1.05), pa(8, .19, .02, .045, .7), rim(3, "chili", .15, .055, .75, 3.6, arc=2.4), pot=["sundubu", "clam", "sundubu"], oil=True),
    "김치찌개": bowl(("#e07a4a", "#b83c1c"), heap(15, "kimchileaf", .245, .05, .008, 1.0, tilt=.3), heap(5, "porkcook", .19, .03, .045, .85, start=2), rim(3, "tofuslab", .1, .075, .95, .5, lean=.12, turn=1.57), pa(6, .15, .035, .085, .75), one("chili", .02, .0, .12, .8, .5), one("chili", -.09, .09, .09, .75, 1.4, i=1), pot=["kimchileaf", "porkcook", "tofuslab"], oil=True),
    "부대찌개": bowl(("#e08a55", "#cc4a20"), rim(5, "spam", .225, .022, .95, -2.6, lean=-.2, turn=1.57, arc=2.6), rim(6, "sausage", .22, .02, 1.0, .1, arc=2.0), rim(3, "tofuslab", .22, .02, .85, 2.1, turn=1.57, arc=1.6), one("kimchileaf", -.13, .06, .03, .8, .5), one("ramen", .02, -.01, .03, .92, .35), one("cheeseslice", .02, .0, .088, .62, .7), pa(8, .2, .06, .05, .85), pot=["sausage", "spam", "kimchileaf"], oil=True),
    "매운탕": bowl(("#e0784a", "#be3a18"), rim(4, "radish", .25, .0, 1.4, .35), rim(4, "zucchini", .25, .012, .95, 1.1), one("fishhead", -.165, .035, .012, 1.05, .22), one("fishbody", -.015, .0, .016, 1.02, .22), one("fishtail", .14, -.035, .014, 1.0, .22), heap(4, "greens", .05, .02, .07, .9, x=.03, z=-.12), rim(3, "chili", .15, .05, .85, .9, arc=2.4), pa(4, .19, .02, .055, .7), pot=["fishbody", "radish", "zucchini"], oil=True),
    "얼큰수제비": bowl(("#e58f5c", "#cc4c24"), rim(4, "zucchini", .25, .008, .95, .5), heap(14, "sujebi", .235, .05, .0, 1.12, tilt=.22), one("gim", .0, .0, .078, 1.2), pa(6, .16, .03, .06, .7), rim(3, "chili", .13, .07, .75, 2.0, arc=3.6), pot=["sujebi", "zucchini", "sujebi"], oil=True),
    "해물칼국수": bowl(("#f4ecd0", "#e8d6a4"), one("kal", y=-.035, s=1.36, tint="#fffaea"), one("kal", y=.008, s=.95, turn=1.4, tint="#fffaea"), rim(4, "clam", .225, .03, .95, 2.75, turn=1.57, arc=3.0), rim(3, "mussel", .19, .02, 1.05, 5.6, turn=.6, arc=2.2), one("prawn", -.02, .02, .075, 1.05, .6), heap(4, "zucchini_s", .1, .02, .07, 1.0, start=1), rim(2, "carrot_s", .12, .07, .9, 1.4, arc=2.0), pa(6, .15, .04, .06, .7), pot=["clam", "mussel", "zucchini_s"], oil=True),
    "토마토떡볶이": bowl(("#d9573a", "#a32c14"), heap(17, "tteokred", .235, .07, .0, 1.05, tilt=.15, spin=2.9), heap(4, "eomuk", .2, .04, .055, 1.05, start=1), rim(4, "cherry", .15, .075, .9, .6), pa(7, .17, .05, .075, .75), sesame(.105, 1.4), thick=True, pot=["tteokred", "eomuk", "cherry"]),
    "닭볶음탕": bowl(("#c9603a", "#962e16"), rim(4, "potato", .24, .012, 1.4, .75, tint="#ffe0b0"), rim(4, "carrot", .235, .02, 1.05, 0.0, lean=.2), one("drum", -.1, -.09, .02, 1.5, 2.8), one("drum", .11, -.08, .02, 1.5, .5), one("drum", -.03, .1, .03, 1.5, -.25), heap(4, "onion", .12, .02, .08, .9), pa(9, .19, .05, .08, .8), rim(2, "chili", .15, .1, .8, 3.6, arc=2.0), sesame(.12, 1.1), thick=True, pot=["drum", "potato", "carrot"]),
    "갈비찜": bowl(("#8a5a34", "#54301a"), rim(5, "ribglaze", .165, .008, 1.22, .3, turn=.5), one("ribglaze", y=.085, s=1.22, turn=.5), rim(4, "carrot", .235, .04, 1.05, 1.0, lean=.2), rim(3, "chestnut", .19, .07, 1.05, .4), rim(2, "jujube", .2, .08, 1.05, 2.3, arc=2.6), rim(3, "ginkgo", .13, .12, 1.0, 1.5), one("jidan", .0, .0, .155, .75, .5), sesame(.14, 1.1), thick=True, pot=["ribglaze", "carrot", "chestnut"]),
    "계란찜": bowl(("#fff0a8", "#f7d060"), heap(13, "scallion", .19, .035, .098, .5), heap(8, "carrot_s", .19, .03, .1, .36, start=5), sesame(.13, 1.5), thick=True, skin=("souffle", "*1.3"), pot=["eggdrop", "scallion", "eggdrop"]),
    # ---------- 국물 있는 면과 카레 ----------
    "곤약냉면": bowl(("#f0ead2", "#e0cf9c"), nest("#c9ae86", .95, .0), rim(3, "icecube", .265, .012, .9, .5), rim(3, "pear", .12, .1, 1.0, 3.2, lean=.4, turn=1.57, arc=1.8), heap(5, "zucchini_s", .06, .02, .125, 1.15, x=.07, z=.02), one("halfegg", -.03, .05, .135, 1.35, .3, .2), sesame(.14, .9, .05, .0), pot=["noodle", None, None]),
    "검은콩국수": bowl(("#d4d0dc", "#aca8c0"), nest("*1.1#fff2d8", .95, .0), heap(8, "zucchini_s", .055, .025, .135, 1.2, x=.03, z=-.02), one("halfegg", -.09, .07, .115, 1.35, .3, .25), one("cherry", .1, .08, .115, 1.05, 0, .25), sesame(.16, .7), thick=True, pot=["noodle", None, None]),
    "그린커리": bowl(("#c8d890", "#86ab4c"), one("drizzle", s=1.35, i=1, tint="#fbf6dc"), rim(4, "eggplant", .235, .01, 1.05, .2, lean=.15), rim(3, "broccoli", .225, .012, .9, .9), heap(7, "coated", .15, .045, .004, 1.1, tint="#f3e2b0"), rim(4, "chili", .17, .055, .85, .6), one("basil", .0, .0, .085, 1.15, .4), thick=True, pot=["coated", "eggplant", "broccoli"]),
    # ---------- 밥 ----------
    "불고기덮밥": rice(heap(4, "onion", .13, .02, .07, 1.0, x=.07, z=.01), heap(14, "bulgogi", .165, .085, .062, .92, x=.075, z=.01, tilt=.3), heap(3, "carrot_s", .08, .02, .15, .95, x=.07), heap(7, "scallion", .1, .02, .15, .75, x=.075), sesame(.165, 1.0, .075), pot=["bulgogi", "onion", "carrot_s"]),
    "돼지고기 숙주덮밥": rice(heap(9, "sprout", .19, .05, .068, 1.25), heap(11, "bulgogi", .16, .07, .085, .85, tint="#ffd9b0"), heap(5, "sprout", .1, .02, .15, 1.1), heap(9, "scallion", .13, .035, .15, .8), sesame(.175, 1.1), pot=["bulgogi", "sprout", "scallion"]),
    "채소비빔밥": rice(*[heap(5, n, .058, .022, .072, s, x=.185 * cos(a), z=.185 * sin(a), tilt=.15, tint=c) for (n, s, c), a in zip((("carrot_s", 1.05, None), ("greens", 1.0, None), ("sprout", 1.05, None), ("mushshred", .8, None), ("zucchini_s", 1.05, None), ("bulgogi", .55, None)), (.2 + i * pi / 3 for i in range(6)))], one("friedegg", y=.105, s=.98), one("gochujang", .075, .085, .105, .9), sesame(.13, .9), pot=["carrot_s", "greens", "mushshred"]),
    "카레볶음밥": rice(one("confetti", y=.055, s=.85), rim(6, "scallion", .2, .098, .75, .3), one("friedegg", .01, -.01, .112, 1.3), parsley(.13, .8), skin=("friedrice", "#ffc83c"), pot=["friedrice", "carrot", "onion"]),
    "해물볶음밥": rice(rim(5, "squidring", .2, .08, 1.2, .1, lean=.25), rim(3, "prawn", .15, .088, 1.1, .3, lean=.15), one("squidring", .0, -.03, .128, 1.2), one("chive", .02, .03, .122, .8), one("chive", -.12, .1, .098, .6), one("chive", .13, -.1, .098, .6), skin=("friedrice", "#ffe6b0"), pot=["prawn", "squidring", "carrot"]),
    # ---------- 접시 면과 리조또 ----------
    "크림파스타": plate(pool("#fff0cf", 1.28), nest("*1.12#fff4dc", 1.0, .005), pool("#fffaf0", .55, .02, .01, .6, .112), heap(5, "mushroom", .15, .04, .08, 1.15), heap(3, "bacon", .12, .02, .115, 1.05), parsley(.135, 1.1), one("parm", .02, -.01, .14, 1.0), pot=["mushroom", "bacon", None], soup=("#fff8ea", "#fff0cf")),
    "토마토파스타": plate(pool("#c43a1a", 1.2), nest("#f08a50", 1.0, .005), one("ragu", .0, .0, .105, 1.15), one("basil", .02, -.01, .15, 1.1, .4), one("parm", -.05, .05, .145, 1.0), one("parm", .07, .05, .13, .9, 1.0), pot=["ragu", "onion", "mushroom"], soup=("#d9573a", "#c43a1a")),
    "냉파스타": plate(pool("#d9643c", 1.1), nest("#ffb87c", 1.0, .005), heap(4, "tomato", .13, .03, .1, .8), rim(6, "cherry", .15, .1, 1.1, .2, lean=.15), one("cherry", -.02, .02, .145, 1.1), one("basil", .03, -.03, .165, 1.05, 1.0), one("parm", -.04, .04, .165, .9), pot=["tomato", "noodle", None], soup=("#e07a55", "#d9643c")),
    "로제파스타": plate(pool("#dc987a", 1.28), nest("#ffbea2", 1.0, .005), rim(3, "prawn", .12, .1, 1.05, .9, lean=.25), heap(4, "mushroom", .12, .02, .1, 1.05, start=2), one("basil", .0, .0, .15, .95, .2), parsley(.13, 1.0), one("parm", .03, .03, .15, .9), pot=["prawn", "mushroom", None], soup=("#f7c0a4", "#dc987a")),
    "낙지볶음면": plate(pool("#b8321a", 1.15), nest("#f57a42", 1.0, .005), heap(4, "onion", .18, .02, .085, 1.0), heap(4, "carrot_s", .16, .03, .09, 1.05, start=2), rim(5, "octoleg", .1, .105, 1.2, .6, turn=1.2, z=.02), one("octoleg", .0, .02, .15, 1.15, .5, i=1), pa(6, .15, .04, .12, .75), sesame(.18, 1.2), pot=["octoleg", "onion", "carrot_s"], soup=("#d9573a", "#b8321a")),
    "비빔국수": plate(nest("#ea6236", 1.0, .0), heap(6, "zucchini_s", .06, .025, .115, 1.2, x=-.09, z=-.03), heap(4, "carrot_s", .05, .02, .115, 1.1, x=.1, z=-.05), one("cabbage", .1, .07, .075, .6), one("halfegg", .0, .02, .145, 1.45, .3, .2), sesame(.15, 1.3, -.03, .05), pot=["noodle", None, None]),
    "잡채": plate(nest("#a8713c", 1.05, .0), heap(6, "carrot_s", .19, .06, .055, 1.15), heap(5, "greens", .18, .06, .06, 1.0, start=2), heap(4, "mushshred", .15, .05, .075, .8, start=4), heap(4, "bulgogi", .13, .04, .09, .6, start=1), heap(4, "paprika", .16, .05, .08, 1.0, start=6), one("jidan", .0, .0, .155, .8, .6), sesame(.16, 1.4), pot=["greens", "carrot_s", "mushshred"]),
    "치즈리조또": plate(pool("#fff0cc", 1.3), one("friedrice", y=-.012, s=.93, tint="#fff0c4"), heap(5, "mushroom", .17, .04, .068, .85), heap(4, "bacon", .15, .03, .078, .7, start=2), one("parm", .02, .0, .11, 1.1), one("parm", -.09, .05, .1, .9, 1.0), parsley(.108, 1.2), pot=["mushroom", "bacon", "onion"], soup=("#fff8ea", "#fff0cc")),
    "버터치킨카레": plate(one("mound", -.17, -.05, .0, 1.05), pool("#ee8020", 1.0, .08, .04), pool("#f5962e", .82, .09, .04, 1.0, .012), heap(9, "coated", .155, .05, .012, 1.1, x=.09, z=.045, tint="#f28a2a"), one("drizzle", .09, .05, .078, .62, .5, i=0, tint="#fff8e6"), one("basil", .1, .03, .09, .85, .4), parsley(.08, .8, .08, .05), pot=["coated", "coated", "onion"], soup=("#f3b45c", "#ee8020")),
    # ---------- 구이와 조림 ----------
    "안심스테이크": plate(pool("#5e2c16", .85, -.03, .05), one("asparagus", -.02, -.17, .0, 1.3, .32), one("asparagus", .0, -.215, .0, 1.3, .12), one("asparagus", .04, -.25, .0, 1.2, -.06), one("fillet", -.16, -.02, .0, 1.2, .3), one("filletcut", .03, .06, .024, 1.22, .1, .5), one("filletcut", .13, .085, .028, 1.22, -.1, .5, i=1), one("filletcut", .22, .1, .03, 1.18, -.25, .5), one("cherry", .24, -.1, .0, 1.15, i=1), one("cherry", .3, -.04, .0, 1.05, .5, i=1), one("herb", -.16, -.02, .115, 1.0), soup=("#8a5530", "#5e2c16")),
    "햄버거스테이크": plate(pool("#6e3016", 1.12, -.06, .06), one("broccoli", .2, -.16, .0, 1.35), one("broccoli", .1, -.23, .0, 1.3, 1.0), one("carrot", .27, -.06, .0, 1.15, 0, .2), one("carrot", .29, .02, .008, 1.1, .5, .3), one("potato", -.02, -.24, .0, 1.35), one("potato", -.12, -.22, .0, 1.35, .6), one("hamburg", -.06, .05, .0, 1.4, .1), one("friedegg", -.07, .035, .128, 1.0, .5), parsley(.15, .6, -.06, .1), soup=("#8a5530", "#6e3016")),
    "연어스테이크": plate(pool("#fff0cf", .9, -.05, .08), one("asparagus", -.02, -.15, .0, 1.35, .3), one("asparagus", .0, -.2, .0, 1.35, .1), one("asparagus", .04, -.245, .0, 1.2, -.08), one("salmonsteak", -.05, .055, .0, 1.25, .16), one("lemon", .23, -.06, .02, 1.25, .3, .4), one("cherry", .25, .1, .0, 1.15, i=1), one("cherry", .3, .03, .0, 1.05, .5, i=1), one("herb", -.05, .05, .1, 1.1), soup=("#fff8ea", "#fff0cf")),
    "닭가슴살 스테이크": plate(one("greens", -.13, -.19, .0, 1.5), one("greens", .02, -.22, .0, 1.5, .8), one("greens", .16, -.19, .0, 1.5, 1.6), one("broccoli", .27, -.1, .0, 1.2), one("cherry", .05, -.16, .02, 1.1), one("cherry", .16, -.12, .02, 1.1, .5), pool("#b87a2c", .66, .08, .1), one("breasthalf", -.17, .0, .0, 1.15, .25), one("breastcut", -.0, .055, .02, 1.2, .1, .45), one("breastcut", .09, .08, .026, 1.2, .0, .45, i=1), one("breastcut", .18, .1, .028, 1.15, -.12, .45), one("lemon", -.2, .2, .0, 1.0, .3, .2), parsley(.1, .6, -.15, .0)),
    "치즈돈가스": plate(one("cabbage", .19, -.15, .0, 1.35), one("katsu", -.17, -.17, .0, 1.05, 1.5), *[one("katsucut", -.245 + .145 * i, .055 + .006 * i, .03, 1.15, 1.5, .0, -.28, i=i) for i in range(4)], one("cherry", .31, -.04, .0, 1.05, i=1), one("herb", .27, .19, .0, 1.1)),
    "계란말이": plate(row(4, "eggroll", -.25, .23, -.105, .012, .93, .0, .3, tint="*1.45"), row(3, "eggroll", -.17, .15, .075, .016, .98, .0, .3, tint="*1.45"), one("herb", .29, .1, .0, 1.2), one("cherry", -.29, .1, .0, 1.0, i=1)),
    "고등어구이": plate(one("mackfillet", -.02, -.1, .0, 1.2, .1, i=1), one("mackfillet", -.03, .09, .006, 1.2, .04), one("lemon", .21, .2, .02, 1.05, .3, .45), one("herb", -.2, .21, .0, 1.3), one("herb", -.13, .24, .0, 1.2, 1.0)),
    "두부조림": plate(pool("#8c2c14", 1.12, y=-.004, z=-.02), row(3, "tofubraise", -.205, .185, -.105, .004, 1.1, .05), row(3, "tofubraise", -.185, .205, .065, .008, 1.1, -.04), pa(8, .22, .02, .066, .75), rim(2, "chili", .1, .07, .75, 1.0), sesame(.07, 1.5), soup=("#c4552e", "#8c2c14")),
    "LA갈비구이": plate(one("lagalbi", -.02, -.17, .0, 1.35, .06), one("lagalbi", .02, -.07, .02, 1.35, -.04), one("lagalbi", -.02, .04, .04, 1.35, .05), one("lagalbi", .02, .15, .05, 1.35, -.05, .1), pa(7, .16, .02, .09, .85), sesame(.1, 1.6)),
    "수육": plate(one("greens", -.2, -.17, .0, 1.6), one("greens", -.03, -.22, .0, 1.6, 1.0), one("greens", .13, -.2, .0, 1.6, 2.0), row(5, "suyuk", -.21, .07, -.02, .012, 1.25, .1, .0, .3, dz=.014, dy=.003), heap(6, "kimchileaf", .07, .04, .0, .8, x=.25, z=.05), sesame(.055, .6, .25, .05), one("garlic", .1, .25, .0, 1.0), one("garlic", .0, .28, .0, 1.0, 1.0), pot=["porkcook", None, None]),
    # ---------- 볶음과 튀김 ----------
    "제육볶음": plate(pool("#9c2a14", 1.2), heap(5, "onion", .24, .04, .012, 1.15), heap(22, "spicypork", .235, .15, .008, 1.0, tilt=.32), heap(4, "carrot_s", .16, .03, .115, 1.1), heap(9, "scallion", .17, .07, .1, .9), sesame(.175, 1.5), pot=["spicypork", "onion", "carrot_s"]),
    "닭강정": plate(pool("#8a2412", 1.0), heap(17, "spicychicken", .235, .16, .048, 1.0, tilt=.4), heap(4, "nuts", .15, .05, .16, .7), sesame(.225, 1.2), pot=["spicychicken", "spicychicken", "nuts"]),
    "떡꼬치": plate(one("tteokstick", -.02, -.17, .0, 1.05, .05), one("tteokstick", -.03, .13, .0, 1.05, -.05), one("tteokstick", -.02, -.015, .07, 1.05, .02), sesame(.15, 1.5, -.05), pot=["tteokred", "tteokred", None]),
    "황태탕수육": plate(pool("#d9861e", 1.3), heap(12, "tangsu", .225, .11, .045, 1.05, tilt=.35), rim(4, "carrot", .2, .1, .95, .3, lean=.3), rim(4, "cucumber", .19, .11, .95, 1.1, lean=.3), rim(4, "paprika", .13, .16, 1.15, .7, lean=.2), heap(3, "mushshred", .1, .03, .15, .6), pool("#f0a030", .36, .02, .02, .5, .195), pot=["hwangtae", "carrot", "cucumber"], soup=("#f0c070", "#d9861e")),
    # ---------- 전 ----------
    "감자전": plate(one("gamjajeon", s=1.28, y=.0), one("chili", .04, -.02, .032, .8, .5), one("chili", -.05, .03, .032, .8, 1.4, i=1), one("chive", .0, .0, .03, .55), pot=["potato", "potato", None], shell="jeon"),
    "고사리파전": plate(one("gosarijeon", s=1.06, y=.0), one("chili", .1, .06, .045, .75, .5), one("chili", -.12, -.05, .045, .75, 1.4), pot=["gosari", "scallion", None], shell="jeon"),
    # ---------- 도마와 샐러드 ----------
    "참치김밥": plate(row(4, "gimbab", -.32, .3, -.085, .045, 1.0, .0, .55), row(4, "gimbab", -.26, .36, .11, .045, 1.0, .0, .55), shell="board"),
    "구운주먹밥": plate(one("yaki", -.27, .03, .012, 1.12, .12, .3), one("yaki", .0, -.02, .012, 1.12, -.06, .3, i=1), one("yaki", .27, .04, .012, 1.12, -.18, .3), shell="board"),
    "시저샐러드": plate(heap(22, "romaine", .27, .1, .005, .95, tilt=.4), rim(4, "halfegg", .165, .105, 1.35, .3, lean=.3), heap(8, "crouton", .18, .045, .1, 1.25, start=1), heap(3, "bacon", .13, .03, .12, .9, start=2), rim(5, "parm", .12, .135, 1.1, .75), one("parm", .0, .0, .15, 1.1), shell="leaf"),
    "미니버거": plate(*[one("burger", s=1.12, y=-.034, i=i) for i in range(6)]),
    "샌드위치": plate(one("club", -.13, -.07, .0, .82, .22, tint="*1.35"), one("club", .13, .1, .0, .82, -.18, tint="*1.35"), one("cherry", -.24, .17, .0, 1.05, i=1), one("cherry", .28, -.12, .0, 1.05, i=1), one("herb", -.3, .1, .0, 1.2)),
    # ---------- 디저트와 마실 것 ----------
    "치즈케이크": plate(*[one("cheesecake", y=-.03, i=i, tint="=.78") for i in range(3)], one("herb", .24, .16, .0, 1.2), one("strawberry", .22, .22, .0, .95, .5)),
    "초코타르트": plate(one("tart", y=-.032), one("ganache", y=.052, s=1.0), heap(4, "nuts", .05, .01, .08, .75, x=.08, z=-.05), one("almond", -.06, .05, .078, .9)),
    "과일타르트": plate(one("tart", y=-.032), one("cream", y=.05, s=1.0), rim(6, "strawberry", .195, .07, 1.0, .2, lean=.2, turn=1.57), rim(5, "fruit", .1, .085, 1.0, .5, lean=.1), one("strawberry", .0, .0, .1, 1.0, .5, i=1), rim(3, "herb", .06, .12, .6, .4)),
    "단호박피자": plate(one("pizzabase", s=1.03), rim(6, "squashslice", .165, .055, .92, .35, lean=.06, turn=1.4), rim(5, "crumble", .085, .055, .75, .8), rim(5, "crumble", .215, .055, .65, .9), parsley(.06, 1.5)),
    "고구마호떡": plate(one("flatcake", -.17, -.1, .0, 1.25, .3), one("flatcake", .15, -.13, .0, 1.25, 1.0, i=1), one("flatcake", -.0, .15, .02, 1.3, .06, .1, i=2)),
    "두부티라미수": dict(shell="tira", lay=sum((one("tira", i=i, tint=["*1.3", "*2.4", "*1.3", "*2.4", None][i]) for i in range(5)), []) + one("herb", .0, .0, .292, 1.1)),
    "단호박푸딩": cup(("#f7c25a", "#f2a436"), one("pool", .0, .0, .012, .52, tint="#4c2812"), one("herb", .0, .0, .02, .9), one("herb", .02, .02, .022, .8, 2.0)),
    "고구마라떼": cup(("#f7e6b0", "#eecb78"), one("pool", .0, .0, .01, .58, tint="#fff4d4"), one("foam", s=.95, y=.01), one("cinnamon", s=1.0, y=.026), one("almond", .02, .0, .026, 1.0)),
    "우유 생강차": cup(("#fffaf0", "#f0d7a8"), one("pool", .0, .0, .01, .66, tint="#fffaf0"), one("foam", s=.95, y=.01), one("cinnamon", s=1.15, y=.026)),
    "수박화채": glass(("#f0c0a8", "#d99e86"), rim(4, "melonball", .115, -.012, 1.1, .55), rim(3, "icecube", .08, .035, 1.0, .2), heap(2, "melonball", .05, .01, .05, 1.1), one("watermelon", .07, -.1, .055, 1.35, -.12, 1.2, tint="=.8"), one("herb", -.06, -.04, .1, 1.2)),
    "복숭아화채": glass(("#f08a8a", "#d63a3c"), rim(3, "icecube", .14, -.005, .85, .1), one("peachwedge", -.045, -.035, .012, 1.25, .55, .25), one("peachwedge", .005, .02, .02, 1.25, .25, .25), one("peachwedge", .045, .08, .026, 1.25, -.05, .25), one("pinenut", -.11, .08, .0, .8), one("herb", -.02, -.1, .05, 1.2)),
}

# 팬 안에서도 요리 그대로 보이게: (소스 없이 굽거나 볶나, [[이름, 번호, x, z, 크기, 입힐 색, 높이], …])
_two = lambda n, s, r=.2, c=None, j=1: [[n, 0, -r, -.03, s, c], [n, j, r, .03, s, c]]  # noqa: E731
_three = lambda n, s, r=.24, c=None: [[n, i, round(r * cos(.5 + i * 2.094), 3), round(r * sin(.5 + i * 2.094), 3), s, c] for i in range(3)]  # noqa: E731
_fried = lambda c, *a: [["friedrice", 0, 0, 0, 1.42, c, -.01], *a]  # noqa: E731
PANS = {
    "감자전": (True, [["gamjajeon", 0, 0, 0, 1.6, None]]), "고사리파전": (True, [["gosarijeon", 0, 0, 0, 1.36, None]]),
    "안심스테이크": (True, _two("fillet", 1.35, .19, None, 0)), "햄버거스테이크": (False, _two("hamburg", 1.25, .2, None, 0)),
    "연어스테이크": (True, [["salmonsteak", 0, 0, -.14, 1.2, None], ["salmonsteak", 0, .02, .15, 1.2, None]]), "닭가슴살 스테이크": (True, _three("breasthalf", 1.1)),
    "치즈돈가스": (True, _three("katsu", 1.25, .2)), "고등어구이": (True, [["mackfillet", 0, 0, -.13, 1.25, None], ["mackfillet", 1, 0, .13, 1.25, None]]),
    "LA갈비구이": (True, [["lagalbi", 0, 0, -.2, 1.25, None], ["lagalbi", 0, 0, 0, 1.5, None], ["lagalbi", 0, 0, .2, 1.25, None]]),
    "두부조림": (False, [["tofubraise", i, round(.25 * cos(i * 1.257), 3), round(.25 * sin(i * 1.257), 3), 1.25, None] for i in range(5)]),
    "계란말이": (True, [["pool", 0, 0, 0, 1.75, "#ffd84a"], ["confetti", 0, 0, 0, 1.2, None, .02]]),
    "떡꼬치": (False, [["tteokstick", 0, 0, -.15, 1.15, None], ["tteokstick", 0, .02, .16, 1.15, None]]),
    "미니버거": (True, _three("hamburg", .95, .22)), "고구마호떡": (True, _three("flatcake", 1.25, .21)), "구운주먹밥": (True, _three("yaki", 1.2, .23)),
    "단호박팬케이크": (True, _two("pancake", .9, .215)),
    "카레볶음밥": (True, _fried("#ffc83c")),
    "해물볶음밥": (True, _fried("#ffe6b0", *[["prawn", 0, round(.24 * cos(i * 2.094), 3), round(.24 * sin(i * 2.094), 3), 1.1, None, .12] for i in range(3)], *[["squidring", 0, round(.2 * cos(1 + i * 1.571), 3), round(.2 * sin(1 + i * 1.571), 3), 1.2, None, .135] for i in range(4)])),
}


def template(kind, fire, tint, add, noodle):
    """LOOKS에 없는 요리. 재료 셋을 그릇 모양에 맞게 담는다."""
    a, b, c = add
    thick = tint in ("크림", "카레", "토마토", "로제", "초코", "콩", "호박", "팥")
    green = tint in ("맑은", "된장", "빨강")                    # 송송 썬 파를 올리는 국물
    sauce = pool({"크림": "#fff0cf", "카레": "#e0a03a", "토마토": "#c43a1a", "로제": "#dc987a", "빨강": "#b8321a", "간장": "#5e2c16", "초코": "#3a2012"}.get(tint, "#c98a3a"), 1.1)
    if kind == "bowl":
        seen = add if green else add[:2]
        lay = [R3(seen[i % len(seen)], i // len(seen), r * cos(q), None, r * sin(q), 0.0, q, 0.0, 1.08, None) for i, q, r in ((i, i * 2.4 + .6, .16 + .013 * (i * 4 % 9)) for i in range(9))]
        coils = [R3("coil", i, 0.0, -.085 - .004 * i, 0.0, 0.0, 0.0, 0.0, .92, "#f8ecd0" if thick else "#f0c8a0") for i in (1, 2, 3)] if noodle else []
        return bowl(None, coils, lay, one("fleck", y=.068 if noodle else .012, i=2 if thick else 1), pa(9, .24, .015, .01, .8) if green else [], thick=thick, oil=not thick)
    if kind == "rice":
        return rice(*[heap(5, n, .07, .022, .072, 1.0, x=.17 * cos(q), z=.17 * sin(q), tilt=.15) for n, q in zip((a, b, c, a, b), (.3 + i * 2 * pi / 5 for i in range(5)))], heap(4, c, .05, .03, .1, .9), sesame(.13))
    if kind == "plate":
        base = nest("#f3dcae") if noodle else one("friedrice", y=-.012, s=.93, tint="#fff0c4")
        return plate(sauce, base, heap(9, add, .17, .05, .08, .85), parsley(.135))
    if kind == "steak":
        return plate(sauce, heap(8, a, .15, .06, .01, 1.5, x=-.07, z=.03), heap(3, b, .06, .02, .0, 1.1, x=.24, z=-.09), heap(3, c, .06, .02, .0, 1.1, x=.25, z=.08), one("herb", -.07, .03, .1))
    if kind == "fry":
        return plate(sauce, heap(20, [a, a, b, a, c], .225, .15, .02, 1.05, tilt=.35), pa(8, .17, .07, .1, .85), sesame(.19, 1.4))
    if kind == "jeon":
        return plate(one("jeon", s=.98, y=-.032), heap(12, [a, b, "scallion"], .23, .005, .04, .85, tilt=.05), shell="jeon")
    if kind == "cup":
        return cup(None, rim(4, a, .09, .004, .85, .4), one(b, .01, .01, .006, .8, .8), parsley(.004, .8))
    if kind == "glass":
        return glass(None, rim(3, a, .115, .02, 1.15, .7), rim(3, "icecube", .115, .02, 1.0, .2 + pi / 3), rim(3, b, .05, .065, 1.05, .9), one("herb", .03, .02, .1, 1.1))
    if kind == "roll":
        if tint != "유부":
            return LOOKS["참치김밥"]
        return plate(*[one("inari", x, z, .064, turn=.25 * (i % 2 * 2 - 1), i=i) for i, (x, z) in enumerate(((-.27, -.1), (0, -.1), (.27, -.1), (-.2, .12), (.07, .12)))], shell="board")
    if kind == "onigiri":
        return LOOKS["구운주먹밥"]
    if kind == "bread":
        return LOOKS["미니버거" if fire else "샌드위치"]
    if kind == "cookie":
        return plate(*[one("cookie", x, z, y, turn=i * 1.7, i=i) for i, (x, y, z) in enumerate(((-.15, .018, -.1), (.14, .018, -.12), (-.02, .018, .15), (.02, .056, -.01)))])
    if kind == "ball":
        return plate(rim(6, "ball", .15, .068, 1.0, .3), one("ball", y=.068), rim(3, "ball", .07, .173, 1.0, .8))
    if kind == "cake" and fire:
        return plate(*[one("pancake", (i % 2 - .5) * .02, 0, .026 + i * .051, turn=i * 1.9, i=i) for i in range(4)], one("syrup", y=.207), rim(5, a, .27, .018, 1.0, .3))
    if kind == "cake":
        dark = tint == "초코"
        cream = [(.43 * cos(q + .62) - .252, -.43 * sin(q + .62) + .18) for q in ((-.3, 0, .3) if dark else (0,))]
        return plate(*[one("choco" if dark else "cheesecake", y=-.032, i=i) for i in range(3)], *[one("swirl", x, z, .226 if dark else .212) for x, z in cream])
    if kind == "tart":
        top = one("ganache", y=.052) if tint == "초코" else one("cream", y=.05)
        return plate(one("tart", y=-.032), top, rim(8, a, .195, .07, .9, .2), rim(4, b, .09, .075, .9, .6), one("herb", y=.09, s=.8))
    if kind == "ice":
        return plate(*[one("bingsu", i=i) for i in range(3)], rim(3, "injeolmi", .195, .375, 1.0, .7), [[*p[:1], 1, *p[2:]] for p in rim(3, "injeolmi", .17, .372, 1.0, 1.75)], shell="ice")
    return plate(heap(22, "romaine", .27, .1, .005, .95, tilt=.4), heap(9, add, .18, .05, .1, 1.1), heap(5, "crouton", .17, .03, .12, 1.1, start=1), shell="leaf")


def lay_out(name, kind, fire, tint, soup, add, noodle):
    """화면에 보낼 담는 법. soup은 빛깔에서 온 국물 색이고, LOOKS에 적은 색이 먼저다."""
    look = dict(shell="plate", soup=None, oil=False, thick=False, skin=None, pot=None) | (LOOKS.get(name) or template(kind, fire, tint, add, noodle))
    dry, pan = PANS.get(name, (False, None))
    dry = dry or (look["shell"] == "rice" and fire == "pan")
    return look | {"soup": None if dry else list(look["soup"] or soup), "pot": look["pot"] or add, "pan": pan}
