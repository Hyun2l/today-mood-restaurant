"""흔히 아는 모습으로 담으려고 새로 만든 조각들: 익힌 고기, 국거리, 면, 소스. 어디에 얼마나 놓는지는 cafe/looks.py가 정한다.

이름은 dish_조각_번호. 한 조각은 (0,0,0)에 눕혀 두고, 상이나 국물 바닥이 y=0이다. 흰색 조각은 화면에서 요리마다 빛깔을 입힌다.
혼자 돌리지 않고 build.sh가 넷을 한꺼번에 돌린다.
"""
import sys
from math import cos, pi, sin, sqrt
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tools import CREAM, DIM, GREEN, LEAF, LIME, ROUGH, TAU, bake, ball, blob, box, cloth, disc, donut, grain, leaf, mix, pip, prism, ring, shade, shiny, spots, start, sun, tube  # noqa: E402

start()
SOFT = dict(dish_saealsim=.001, dish_joraengi=.001, dish_tteokred=.001, dish_ganache=.001, dish_pool=.001, dish_mussel=.001, dish_eggroll=.0015, dish_gimbab=.001, dish_club=.0015, dish_tira=.0015, dish_melonball=.001, dish_sundubu=.006, dish_souffle=.007,
            dish_stewbeef=.007, dish_rib=.006, dish_ribglaze=.006, dish_drum=.004, dish_hamburg=.005, dish_katsu=.006, dish_gamjajeon=.005, dish_gosarijeon=.006, dish_pizzabase=.004, dish_spicychicken=.008, dish_flourchicken=.006, dish_friedchicken=.010, dish_tteokstick=.001, dish_strawberry=.001)
ROUGH.update(SOFT)
DIM.update({f"dish_{n}": .55 for n in ("juk", "saealsim", "joraengi", "sundubu", "sujebi", "souffle", "gimbab", "club", "cabbage", "tira", "friedrice", "friedegg", "kal", "ramen", "eggroll", "shred", "foam", "pool", "breast")})


def porridge():
    # 죽: 퍼진 밥알이 가득한 윗면. 빛깔은 화면에서 입힌다
    disc("dish_juk_0", .312, .016, spots("#fff4d8", "#f3dfb4", 7, 2), wob=lambda a: 1 + .006 * sin(9 * a), bulge=.006, seg=40, n=9)
    for i, (x, z) in enumerate(sun(230, .3)):
        pip("dish_juk_0", ["#ffffff", "#fff6e0", "#fffaf0", "#f0dcb0"][i % 4], x, .013 + .003 * sin(i * 3), z, .0165, .0085, (0, i * 71, (i * 37) % 26 - 13))
    for i, (x, z) in enumerate(sun(44, .28)):                 # 잘게 썬 당근과 부추
        x, z = x + .02 * sin(i * 5), z + .02 * cos(i * 7)
        box("dish_confetti_0", .021, .012, .019, "#f08a2c", x, .004, z, .003, (0, 50 * i, 12)) if i % 2 else tube("dish_confetti_0", [LEAF, "#3f7a34"][i % 4 // 2], [(x, .006, z), (x + .024 * cos(i), .009, z + .024 * sin(i))], .0065, 5)
    for k in (0, 1):                                         # 결대로 찢은 닭살
        for i in range(9):
            w, y = (i - 4) * .009, .012 + .012 * (1 - abs(i - 4) / 4) + .004 * (i % 2)
            tube(f"dish_shred_{k}", ["#fff2d8", "#f0d2a4", "#ffffff", "#e6bf8c"][(i + k) % 4], [((u - .5) * (.13 + .03 * ((i * 3 + k) % 4) / 4), y + .012 * sin(u * 3.1 + i + k), w + .016 * sin(u * 4 + i * .7 + k * 2)) for u in (0, .25, .5, .75, 1)], [.004, .0085, .0095, .0085, .004], 6)
    blob("dish_saealsim_0", .037, .033, .037, lambda t, a: mix("#ffffff", "#f3e4c8", max(0, t * 1.6 - .5)), (0, .012, 0), seg=20, n=12)
    for i in range(5):
        a = i * TAU / 5
        blob("dish_pinenut_0", .0215, .0095, .011, lambda t, w: mix("#fff0c4", "#e0b468", w % .5 * 1.2), (.022 * cos(a), .008, .022 * sin(a)), (0, -a * 57.3, 0), seg=10, n=7)
    tube("dish_drizzle_0", "#ffffff", [(.2 * (u - .5) * 2 * (1 - .25 * u), .004, .062 * sin(u * 13) * (1 - .3 * u)) for u in (i / 40 for i in range(41))], [.005 + .0075 * abs(sin(i * .5)) for i in range(41)], 7, flat=.4)
    for i in range(6):                                       # 떨어뜨린 생크림
        a = i * 1.05 + .3
        disc("dish_drizzle_1", .011 + .006 * (i % 3), .006, lambda q, w: "#ffffff", at=(.11 * cos(a), .003, .1 * sin(a)), seg=12, n=2)
    tube("dish_drizzle_1", "#ffffff", ring(0, .003, 0, .105, .095, 40), [.003 + .005 * abs(sin(i * .42)) for i in range(40)], 6, True)


def meats():
    for k in (0, 1):
        blob(f"dish_stewbeef_{k}", .062, .042, .05, lambda t, a, k=k: mix(mix("#94532e", "#57301e", .5 + 1.5 * grain(cos(a * TAU) * 2, t * 14, sin(a * TAU) * 2 + k * 3)), "#c98a58", max(0, 1 - abs(t - .2) * 9) * max(0, 1 - abs(a - .7) * 6)), (0, .02, 0), e=.55, wob=lambda t, a, k=k: 1 + .07 * sin(a * TAU * 3 + k * 2 + t * 5), seg=24, n=14)
        # 익은 소고기 한 점: 회갈색이고 가장자리가 말린다
        cloth(f"dish_beefslice_{k}", lambda u, v, k=k: ((u - .5) * .15, .016 + .02 * sin(u * 5 + k * 2) + .01 * sin(v * 6 + u * 3), (v - .5) * (.09 + .02 * sin(u * 7 + k))), lambda u, v, k=k: mix(mix("#a5795a", "#6f4634", .5 + 1.4 * grain(u * 3, v * 14, k * 3)), "#e2c49e", max(0, 1 - abs(v - .82) * 9)), 12, 8, .014)
        # 불고기: 얇고 구불구불하게 볶인 고기
        cloth(f"dish_bulgogi_{k}", lambda u, v, k=k: ((u - .5) * .165, .026 + .024 * sin(u * 9 + k * 2.4) + .013 * sin(v * 7 + u * 5), (v - .5) * (.085 + .025 * sin(u * 9 + k))), lambda u, v, k=k: mix(mix("#8f4f2a", "#4f2817", .5 + 1.5 * grain(u * 5, v * 9, k * 3 + 1)), "#d9a068", max(0, 1.7 * grain(u * 6, v * 8, k + 7) - .35)), 18, 8, .013)
        # 제육: 빨갛게 볶인 얇은 고기
        cloth(f"dish_spicypork_{k}", lambda u, v, k=k: ((u - .5) * .165, .028 + .026 * sin(u * 8 + k * 2.1) + .014 * sin(v * 7 + u * 5), (v - .5) * (.09 + .024 * sin(u * 8 + k * 1.7))), lambda u, v, k=k: mix(mix("#c8472a", "#8a2a18", .45 + 1.4 * grain(u * 5, v * 9, k * 3 + 2)), "#f3b48a", max(0, 1 - abs(v - .86) * 8) + max(0, 1.6 * grain(u * 6, v * 8, k + 4) - .5)), 18, 8, .013)
        # 국에 든 돼지고기: 비계가 붙은 익은 조각
        cloth(f"dish_porkcook_{k}", lambda u, v, k=k: ((u - .5) * .15, .016 + .016 * sin(u * 5 + k * 2) + .006 * sin(v * 6), (v - .5) * .085), lambda u, v, k=k: "#fff0d8" if v > .74 else mix("#e0b08a", "#b9805e", .5 + 1.3 * grain(u * 4, v * 12, k)), 12, 8, .018)
        # 갈비: 고기 덩어리 옆으로 뼈가 나온다
        for name, a, b, hi in (("rib", "#a8744c", "#5c3a28", "#e6c4a0"), ("ribglaze", "#86501f", "#40230f", "#e8aa62")):
            p = f"dish_{name}_{k}"
            blob(p, .098, .056, .064, lambda t, w, a=a, b=b, hi=hi, k=k: mix(mix(a, b, .5 + 1.5 * grain(cos(w * TAU) * 6, t * 3, sin(w * TAU) * 2 + k * 3)), hi, max(0, 1 - abs(t - .2) * 7) * max(0, 1 - abs(w - .7) * 5)), (0, .034, 0), (0, 8 * k, 0), e=.6, wob=lambda t, w, k=k: 1 + .06 * sin(w * TAU * 3 + k * 2 + t * 4), seg=30, n=16)
            for s in (-1, 1):
                tube(p, "#f3e2be", [(s * .05, .03, .0), (s * .12, .029, .002 * s), (s * .148, .029, .004 * s)], [.026, .024, .029], 10, flat=.8)
                disc(p, .017, .004, lambda q, w: mix("#a8562e", "#d99a6a", q), turn=(0, 0, -90 * s), at=(s * .149, .029, .004 * s), seg=12, n=2)
        # 닭볶음탕의 닭다리
        p = f"dish_drum_{k}"
        blob(p, .085, .05, .058, lambda t, w, k=k: shiny("#c8582a", "#84301a", "#f6b070", k)(t, w), (-.025, .038, 0), wob=lambda t, w: 1 + .16 * -cos(w * TAU) - .05 * sin(w * TAU * 4), seg=28, n=15)
        tube(p, "#fff0d4", [(.04, .036, 0), (.075, .036, 0), (.108, .036, 0)], [.024, .0165, .016], 9)
        for s in (-1, 1):
            ball(p, "#fff6e2", .118, .036, .013 * s, .017, .015, .015, seg=10)
        # 소스를 뒤집어쓴 닭 조각 (빛깔은 요리마다)
        blob(f"dish_coated_{k}", .066, .044, .052, lambda t, w, k=k: mix(mix("#ffffff", "#d8c0a0", .1 + .8 * t + .7 * grain(cos(w * TAU) * 2, t * 4, sin(w * TAU) * 2 + k)), "#ffffff", max(0, 1 - abs(t - .2) * 6)), (0, .02, 0), e=.8, wob=lambda t, w, k=k: 1 + .09 * sin(w * TAU * 3 + k * 2 + t * 5), seg=24, n=13)
        # 닭강정: 붉은 양념이 윤나게 묻은 튀김
        p = f"dish_spicychicken_{k}"
        blob(p, .078, .058, .066, lambda t, w, k=k: shiny("#d4431f", "#8a1f12", "#ffb08a", k)(t, w), (0, 0, 0), wob=lambda t, w, k=k: 1 + .09 * sin(w * TAU * 3 + t * 7 + k) + .06 * sin(w * TAU * 5 - t * 11), seg=26, n=15)
        for i in range(12):
            y = .95 - .075 * i
            r = sqrt(1 - y * y)
            c = [CREAM, "#fff6dc", "#e8b878"][i % 3]
            pip(p, c, .08 * r * cos(i * 2.4 + k), .061 * y, .068 * r * sin(i * 2.4 + k), .0115 if i % 3 < 2 else .013, .0055 if i % 3 < 2 else .009, (0, 50 * i, 0))
    # 닭강정이 되기 전: 가루를 묻힌 것과 튀긴 것. 셋이 같은 덩어리라서 조리하는 동안 빛깔만 바뀐다
    for k in (0, 1):
        lump = lambda t, w, k=k: 1 + .09 * sin(w * TAU * 3 + t * 7 + k) + .06 * sin(w * TAU * 5 - t * 11)  # noqa: E731
        bump = lambda t, w, n, k=k: grain(cos(w * TAU) * n, t * n * 1.6, sin(w * TAU) * n + k * 4)  # noqa: E731
        blob(f"dish_flourchicken_{k}", .076, .056, .064, lambda t, w: mix(mix("#fffaf0", "#f2dcc0", .2 + 1.1 * bump(t, w, 3)), "#eeb9a0", max(0, 1.6 * bump(t, w, 2) - .55)), wob=lump, seg=26, n=15)
        p = f"dish_friedchicken_{k}"
        blob(p, .078, .058, .066, lambda t, w: mix(mix("#f6bc58", "#c8782c", .1 + 1.3 * bump(t, w, 3)), "#8f4c1c", max(0, 1.5 * bump(t, w, 5) - .6)), wob=lump, seg=26, n=15)
        for i in range(26):                                  # 튀김옷 부스러기
            y = .95 - .068 * i
            r = sqrt(max(0, 1 - y * y))
            ball(p, ["#ffd98a", "#eba845", "#d08a38"][i % 3], .078 * r * cos(i * 2.4 + k), .058 * y, .066 * r * sin(i * 2.4 + k), .013 + .004 * sin(i * 3), .010, .012, seg=6)
    # 삶은 돼지고기 한 장: 껍질, 비계, 살코기 켜
    for k in (0, 1):
        cloth(f"dish_suyuk_{k}", lambda u, v, k=k: ((u - .5) * (.20 - .02 * v), .016 + .004 * sin(u * 7 + k), (v - .5) * .19), lambda u, v, k=k: shade([(0, "#a8663e"), (.05, "#c98a5a"), (.09, "#fff4e0"), (.27, "#fff0d6"), (.33, "#c48c6c"), (.5, "#b0765a"), (.56, "#fbe4c8"), (.64, "#fbe4c8"), (.7, "#bb8062"), (1, "#9c6248")], v + .025 * sin(u * 9 + k * 2) + .05 * grain(u * 6, v * 6, k)), 14, 26, .026)
    # LA갈비 한 줄: 얇은 고기에 뼈 셋
    p = "dish_lagalbi_0"
    cloth(p, lambda u, v: ((u - .5) * .40, .02 + .008 * sin(u * 9) + .006 * sin(v * 5), (v - .5) * (.125 + .014 * sin(u * 11))), lambda u, v: mix(mix("#8a4a26", "#4a2416", .45 + 1.4 * grain(u * 11, v * 5, 4)), "#2f1610", max(0, 1.8 * grain(u * 9, v * 4, 9) - .55)), 30, 10, .022)
    for i in range(3):
        x = -.125 + .125 * i
        blob(p, .036, .016, .0205, lambda t, w: mix("#fff2d6", "#d9b98c", max(0, t * 1.5 - .4)), (x, .026 + .004 * sin(i), -.04), seg=18, n=9), blob(p, .021, .012, .0095, lambda t, w: mix("#c07a4e", "#e8c49a", w % .3), (x, .034 + .004 * sin(i), -.04), seg=12, n=7)
    for i, (x, z) in enumerate(sun(20, 1)):
        pip(p, [CREAM, "#fff6dc", LEAF][i % 3], x * .18, .031, z * .045 + .012, .0095, .005, (0, 60 * i, 0))
    # 낙지 다리: 빨간 양념이 묻고 빨판이 보인다
    for k in (0, 1):
        pts = [(.13 * (u - .5) * 2 * (1 - .35 * u * k), .022 + .02 * sin(u * 5 + k), (.05 + .02 * k) * sin(u * 5.2 + k * 1.3)) for u in (i / 18 for i in range(19))]
        tube(f"dish_octoleg_{k}", "#9a4a52", pts, [.026 * (1 - .72 * i / 18) + .003 for i in range(19)], 9)
        for i in range(1, 17):
            x, y, z = pts[i]
            r = .026 * (1 - .72 * i / 18) + .003
            ball(f"dish_octoleg_{k}", "#fff2e4", x, y + r * .72, z + r * .62 * (1 if i % 2 else -.2), r * .42, r * .3, r * .42, seg=7)


def soups():
    for k in (0, 1, 2):
        # 미역: 검푸른 잎이 겹겹이 구겨져 있다
        cloth(f"dish_seaweed_{k}", lambda u, v, k=k: ((u - .5) * .30, .022 + .024 * sin(u * 8 + k * 2 + v * 3) + .018 * sin(v * 9 + u * 4 + k), (v - .5) * (.17 + .04 * sin(u * 7 + k * 3)) + .02 * sin(u * 6 + k)), lambda u, v, k=k: mix("#173a30", "#3f7050", .35 + 1.5 * grain(u * 7, v * 5, k * 3) + .5 * sin(u * 8 + k * 2 + v * 3) * .5), 22, 10, .007)
        # 순두부: 몽글몽글한 덩어리
        blob(f"dish_sundubu_{k}", .078 - .012 * k, .046, .06 + .006 * k, lambda t, a: mix("#ffffff", "#f0dcc0", max(0, t * 1.5 - .55)), (0, .014, 0), (0, 40 * k, 0), e=.85, wob=lambda t, a, k=k: 1 + .1 * sin(a * TAU * 3 + k * 2 + t * 6) + .07 * sin(a * TAU * 5 - t * 9 + k), seg=28, n=16)
        # 수제비: 손으로 뜯은 얇은 반죽
        disc(f"dish_sujebi_{k}", .072, .016, lambda q, a, k=k: mix("#fffaf0", "#f0d8ac", .2 + 1.1 * grain(q * 3 * cos(a * TAU), q * 3 * sin(a * TAU), k * 4) + .3 * q), wide=(1.15, .82), wob=lambda a, k=k: 1 + .12 * sin(2 * a + k * 2) + .09 * sin(3 * a + k) + .05 * sin(7 * a), seg=34, n=7, bulge=.012, soft=.45, at=(0, .014, 0), turn=(6 * k - 6, 0, 5))
    for k in (0, 1):
        # 조랭이떡: 가운데가 잘록하다
        blob(f"dish_joraengi_{k}", .058, .042, .044, lambda t, a: mix("#ffffff", "#ecdcc0", max(0, t * 1.5 - .5)), (0, .014, 0), wob=lambda t, a: .46 + .56 * abs(cos(a * TAU)) ** .9, seg=34, n=15)
        # 풀어서 익힌 달걀
        blob(f"dish_eggdrop_{k}", .075, .024, .05, lambda t, a, k=k: mix("#ffe27a", "#fff8dc", .5 + 1.6 * grain(cos(a * TAU) * 3, t * 4, sin(a * TAU) * 3 + k * 5)), (0, .01, 0), wob=lambda t, a, k=k: 1 + .14 * sin(a * TAU * 3 + k * 2) + .1 * sin(a * TAU * 7 + t * 8), seg=30, n=12)
        # 익은 배추김치
        cloth(f"dish_kimchileaf_{k}", lambda u, v, k=k: ((u - .5) * .18, .022 + .018 * sin(u * 7 + k * 2) + .02 * u * sin(v * 11 + k) + .01 * sin(v * 5), (v - .5) * (.08 + .05 * u)), lambda u, v, k=k: mix(mix("#ffe0ac", "#e0562a", max(0, u * 3 - .25) + .5 * grain(u * 5, v * 9, k)), "#b02c18", max(0, u * 1.9 - .75) + .7 * grain(u * 7, v * 8, k + 3)), 16, 10, .011)
        # 소시지: 비스듬히 썬 것
        disc(f"dish_sausage_{k}", .046, .024, lambda q, a: mix("#f0a088", "#d9785e", .4 + grain(q * 4 * cos(a * TAU), q * 4 * sin(a * TAU), 2)) if q < .86 else "#a83a22", lambda h, a: "#b8452a", wide=(1.3, 1), at=(0, .014, 0), seg=24, n=7, bulge=.004)
        # 삶은 달걀 반쪽
        def egg(q, a):
            c, s = q * cos(a * TAU) + .16, q * sin(a * TAU)
            d = sqrt(c * c + s * s * .8)
            return mix("#ffc02a", "#f28f14", max(0, 1 - d * 3)) if d < .52 else "#ffffff"
        disc(f"dish_halfegg_{k}", .046, .034, egg, lambda h, a: "#fff8ec", wide=(1.3, 1), at=(0, .017, 0), wob=lambda a: 1 - .08 * cos(a), seg=30, n=12, soft=.25)
        # 어슷 썬 고추
        p = f"dish_chili_{k}"
        c, d = (("#d8301c", "#ff8a5a"), ("#4d8a34", "#b4d480"))[k]
        tube(p, c, ring(0, .012, 0, .034, .022, 20), .0085, 7, True)
        disc(p, .026, .008, lambda q, a, d=d: d, wide=(1.1, .7), at=(0, .009, 0), seg=14, n=2)
        for i in range(4):
            ball(p, "#fff0b8", .014 * cos(i * 1.6), .015, .008 * sin(i * 1.6), .005, .0025, .004, seg=6)
        # 홍합: 검은 껍데기 속 주황빛 살
        p = f"dish_mussel_{k}"
        for s in (-1, 1):
            blob(p, .088, .03, .042, lambda t, a: mix("#20222e", "#4a5672", .3 + .8 * abs(sin(t * 16))) if t < .5 else "#b9bfd0", (.0, .024 + .012 * s, .03 * s), (32 * s, 6 * s, 0), wob=lambda t, a: 1 - .28 * max(0, cos(a * TAU)) ** 2, seg=24, n=12)
        blob(p, .058, .024, .028, lambda t, a: mix("#ffb04a", "#d9742a", t + .3 * grain(a * 6, t * 4, 1)), (-.006, .042, 0), wob=lambda t, a: 1 + .08 * sin(a * TAU * 3), seg=18, n=10)
        # 통새우
        p = f"dish_prawn_{k}"
        n = 13
        for i in range(n):
            a = .35 + 3.5 * i / (n - 1)
            r, w = .068, .032 * (1 - .52 * i / (n - 1))
            blob(p, w * .9, w, w * 1.05, lambda t, q, i=i: mix("#ff8a62" if i % 3 else "#d9502c", "#fff0e4", max(0, min(1, t * 2.4 - .5))), (r * cos(a), w * .85, r * sin(a)), (0, -a * 57.3, 0), seg=14, n=9)
        a = 3.98
        for s in (-1, 0, 1):
            cloth(p, lambda u, v, s=s: (.066 * cos(a) + .052 * u * cos(a + 1.5 + .45 * s) + .02 * (v - .5) * u * sin(a), .014 + .012 * u, .066 * sin(a) + .052 * u * sin(a + 1.5 + .45 * s) - .02 * (v - .5) * u * cos(a)), lambda u, v: mix("#f0703e", "#c03a1c", u), 3, 2, .005)
        for s in (-1, 1):
            tube(p, "#e0602e", [(.06, .03, .03), (.082 + .01 * s, .042, .0), (.086 + .02 * s, .036, -.025)], [.0035, .0025, .0015], 4)
    # 매운탕 생선: 머리, 몸통, 꼬리. 은회색 껍질에 배가 희고 자른 면에 살과 뼈가 보인다
    def scale_(t, a, x=0.0):
        up = sin(a * TAU)
        return mix(mix("#7f93a4", "#3a4654", max(0, .35 - t * 1.1) * 2 + .5 * grain(a * 12, t * 9, 3)), "#fff4e4", max(0, min(1, up * 1.6 + .1 + t * .5)))

    def flank(p, x0, x1, w0, w1, n=9):
        """x를 따라가는 납작한 생선 몸. 등은 뒤(-z), 배는 앞(+z)이다."""
        def f(u, v):
            a, x = pi * v, x0 + (x1 - x0) * u
            w = w0 + (w1 - w0) * u
            return x, .012 + .06 * sin(a) ** .8, -w * cos(a)
        cloth(p, f, lambda u, v: mix(shade([(0, "#2f3a48"), (.25, "#4f6070"), (.45, "#8ea0ac"), (.62, "#dfe2dc"), (1, "#fff8ec")], v), "#2f3a48", .7 * max(0, 1 - abs((u * n + abs(v - .5) * 2) % 1 - .5) * 5) * (v < .55)), 22, 14, .03)
    p = "dish_fishhead_0"
    blob(p, .125, .066, .094, lambda t, a: mix(mix("#5a6b7a", "#33404e", .5 + grain(a * 8, t * 6, 1) - .5 * sin(a * TAU)), "#f3efe4", max(0, min(1, sin(a * TAU) * 1.5 - .1))), (0, .02, 0), wob=lambda t, a: 1 - .2 * max(0, -cos(a * TAU)) ** 3, seg=30, n=14)
    blob(p, .023, .012, .023, lambda t, a: "#10131c" if t < .3 else "#fff6dc", (-.055, .073, -.012), seg=16, n=9)
    tube(p, "#26303c", [(.04 + .03 * cos(q), .078 - .012 * abs(q), .055 * sin(q)) for q in (-1.1, -.6, 0, .6, 1.1)], .006, 5), tube(p, "#26303c", [(-.122, .03, .012), (-.09, .052, .034), (-.07, .056, .045)], .006, 5)
    p = "dish_fishbody_0"
    flank(p, -.11, .11, .094, .08)
    for s, w in ((-1, .092), (1, .078)):
        disc(p, .9, .008, lambda q, a: "#ffd9c0" if q < .16 else mix("#fffaf0", "#f0d6b8", q), at=(s * .111, .036, 0), turn=(0, 0, -90 * s), wide=(.044, w), seg=24, n=6)
    for i in range(3):
        tube(p, "#fff4e4", [(-.06 + .055 * i, .073, -.05), (-.05 + .055 * i, .081, 0), (-.06 + .055 * i, .072, .05)], .0065, 5)
    p = "dish_fishtail_0"
    flank(p, -.1, .07, .078, .026, 7)
    disc(p, .9, .008, lambda q, a: "#ffd9c0" if q < .16 else mix("#fffaf0", "#f0d6b8", q), at=(-.101, .036, 0), turn=(0, 0, 90), wide=(.044, .076), seg=24, n=6)
    for s in (-1, 1):
        cloth(p, lambda u, v, s=s: (.06 + .11 * u, .03 + .006 * sin(v * 12), s * (.008 + (.02 + .075 * u) * v)), lambda u, v: mix("#4a5866", "#8a98a4", .5 + .5 * sin(v * 30)), 6, 8, .008)
    # 햄, 치즈 한 장, 두부 한 모씩
    box("dish_spam_0", .135, .03, .085, "#f09a86", 0, .014, 0, .009), box("dish_spam_1", .13, .03, .085, "#ea8c78", 0, .014, 0, .009)
    for k in (0, 1):
        for i, (x, z) in enumerate(sun(8, .055)):
            ball(f"dish_spam_{k}", ["#f8bcaa", "#d97462"][i % 2], x, .0295, z * .6, .007, .0025, .005, seg=6)
    cloth("dish_cheeseslice_0", lambda u, v: ((u - .5) * .2, .02 - .03 * (abs(u - .5) ** 2 + abs(v - .5) ** 2) * 3 + .005 * sin(u * 9 + v * 4), (v - .5) * .2), lambda u, v: mix("#ffc83a", "#ffdf7a", .5 + grain(u * 4, v * 4, 1)), 10, 10, .009)
    for k in (0, 1):
        box(f"dish_tofuslab_{k}", .125, .036, .085, "#fff8e8", 0, .016, 0, .007, (0, 3 * k, 0))
        # 부친 두부에 빨간 양념을 얹어 조린 것
        p = f"dish_tofubraise_{k}"
        box(p, .17, .046, .125, "#ffdc92", 0, .023, 0, .01)
        for i in range(9):
            ball(p, ["#e0963c", "#f0b45a"][i % 2], .068 * cos(i * 2.4), .0455, .05 * sin(i * 2.4), .018, .003, .014, (0, 50 * i, 0), 8)
        cloth(p, lambda u, v, k=k: ((u - .5) * .128 * (1 + .09 * sin(v * 9 + k)), .0535 + .003 * sin(u * 9 + v * 7), (v - .5) * (.092 + .02 * sin(u * 13 + k * 2))), lambda u, v, k=k: mix("#e04a22", "#a02a12", .4 + 1.5 * grain(u * 6, v * 5, k * 4)), 16, 10, .008)
        for i, (x, z) in enumerate(sun(15, 1)):
            x, z = x * .07, z * .05
            if i % 3:
                pip(p, [CREAM, "#fff6dc"][i % 2], x, .058, z, .0105, .0055, (0, 60 * i, 0))
            else:
                tube(p, [LEAF, LIME][i % 2], [(x + .008 * cos(q), .06, z + .008 * sin(q)) for q in (0, 1.6, 3.2, 4.8)], .0045, 5, True)
    # 양념이 밴 떡
    for k in (0, 1):
        blob(f"dish_tteokred_{k}", .108, .036, .038, lambda t, a, k=k: mix(mix(mix("#ff8a48", "#c23a1a", .1 + .8 * grain(a * 5, t * 4, k) + .8 * t), "#fff0dc", max(0, abs(cos(a * TAU)) * 8 - 7.1)), "#ffe0c0", max(0, 1 - abs(t - .22) * 9) * (.5 + .5 * sin(a * TAU * 2 + 1))), (0, .024, 0), e=.5, seg=26, n=13)
    # 지단, 김가루, 배, 밤, 대추, 은행
    for i in range(10):
        tube("dish_jidan_0", ["#ffd23e", "#fff8e4"][i % 2], [((u - .5) * .1, .006 + .006 * (i % 3) + .006 * sin(u * 3 + i), (i - 4.5) * .0085 + .008 * sin(u * 3 + i * 2)) for u in (0, .33, .66, 1)], .0062, 4, flat=.6)
    for i in range(18):
        a, r = i * 2.4, .062 * sqrt((i + .5) / 18)
        box("dish_gim_0", .046, .004, .008, ["#16261e", "#2b4636"][i % 2], r * cos(a), .008 + .005 * (i % 4), r * sin(a), 0, (10 * (i % 3) - 10, 47 * i, 12 * (i % 3) - 12))
    for k in (0, 1):
        prism(f"dish_pear_{k}", "#fffbe8", [(.07 * cos(a), .07 * sin(a) - .02) for a in (pi * i / 12 for i in range(13))], .012, (0, .012, 0), (4, 0, 6)), tube(f"dish_pear_{k}", ["#e0c060", "#c4523a"][k], [(.071 * cos(a), .012, .071 * sin(a) - .02) for a in (pi * i / 12 for i in range(13))], .0055, 5)
    blob("dish_chestnut_0", .046, .034, .042, lambda t, a: mix("#ffd878", "#d99a3a", .2 + .7 * t + .5 * grain(a * 5, t * 4, 1)), (0, .026, 0), wob=lambda t, a: 1 + .08 * sin(a * TAU * 3), seg=20, n=11)
    blob("dish_jujube_0", .044, .026, .027, lambda t, a: mix("#8f2418", "#4f1210", .5 + .7 * sin(a * TAU * 7 + t * 6)), (0, .022, 0), wob=lambda t, a: 1 + .05 * sin(a * TAU * 7 + t * 6), seg=30, n=12)
    blob("dish_ginkgo_0", .022, .018, .019, lambda t, a: mix("#c8d860", "#8fa83a", t), (0, .016, 0), seg=14, n=9)
    # 계란찜: 봉긋하게 부풀고 구멍이 송송 난 윗면
    blob("dish_souffle_0", .315, .13, .315, lambda t, a: mix(mix("#fff08c", "#ffde58", .4 + 1.3 * grain(cos(a * TAU) * t * 9, t * 4, sin(a * TAU) * t * 9)), "#f0a01c", max(0, 2.1 * grain(cos(a * TAU) * t * 17, 3, sin(a * TAU) * t * 17) - .75)), (0, -.004, 0), flat=.1, wob=lambda t, a: 1 + (.05 * sin(a * TAU * 3 + 1) + .035 * sin(a * TAU * 7 + t * 9)) * min(1, t * 4), seg=48, n=26)


def noodles():
    # 라면사리: 네모나게 뭉친 꼬불꼬불한 면
    for i in range(24):
        z, y = -.13 + .26 * ((i * 7) % 24) / 23, .012 + .034 * (i // 8) + .006 * (i % 3)
        w = .15 - .03 * (i // 8)
        z *= 1 - .2 * (i // 8)
        tube("dish_ramen_0", ["#ffe08a", "#f6c860", "#fff0b0"][i % 3], [(w * (q / 16 - 1), y + .007 * cos(q * 1.35 + i), z + .0125 * sin(q * 1.35 + i * .8)) for q in range(33)], .0078, 5)
    # 칼국수: 넓적한 면
    for i in range(17):
        r = .07 + .125 * ((i * 5) % 17) / 16
        w, y = i * 1.9, .02 + .05 * (1 - r / .2) + .009 * (i % 4)
        tube("dish_kal_0", ["#fffaf0", "#f6e6c6", "#ffffff"][i % 3], [(r * (1 + .1 * sin(3 * a + w)) * cos(a + w), y + .014 * sin(2 * a + w), r * (1 + .1 * sin(3 * a + w)) * sin(a + w) * .92) for a in (TAU * .86 * q / 34 for q in range(35))], .0165, 6, flat=.42)
    # 비빈 면: 접시에 소복한 타래 (빛깔은 요리마다)
    for k, (r, y, n) in enumerate(((.2, .02, 8), (.155, .06, 7), (.105, .098, 6), (.055, .125, 4))):
        for i in range(n):
            r1, w = r - .04 + .08 * i / max(1, n - 1), i * 1.7 + k
            tube(f"dish_nest_{k}", ["#ffffff", "#f3e6d0", "#fffaf0", "#e2d2b6"][(i + k) % 4], [(r1 * (1 + .07 * sin(3 * a + w)) * cos(a + w), y + .02 * sin(2 * a + w * 1.3) + .012 * sin(5 * a + w), r1 * (1 + .07 * sin(3 * a + w)) * sin(a + w)) for a in (TAU * q / 44 for q in range(44))], .0125, 6, True)


def toppings():
    # 달걀프라이
    disc("dish_friedegg_0", .13, .016, lambda q, a: mix("#ffffff", "#e8b468", max(0, q * 6 - 5.1 + .7 * grain(a * 14, 1, 2))), wob=lambda a: 1 + .07 * sin(3 * a) + .05 * sin(5 * a + 1) + .02 * sin(11 * a), at=(0, .01, 0), bulge=.012, seg=44, n=9, soft=.5)
    blob("dish_friedegg_0", .052, .034, .052, lambda t, a: mix(mix("#ffb81e", "#f08a14", t * 1.4), "#fff0b0", max(0, 1 - abs(t - .22) * 9) * max(0, 1 - abs(a - .7) * 7)), (.008, .026, .004), seg=24, n=13)
    # 고추장 한 숟갈
    blob("dish_gochujang_0", .046, .03, .04, lambda t, a: shiny("#c8260f", "#8a150c", "#ff9a7a", 1)(t, a), (0, .012, 0), wob=lambda t, a: 1 + .1 * sin(a * TAU * 2 + t * 5), seg=22, n=12)
    for i, (x, z) in enumerate(sun(9, .034)):
        pip("dish_gochujang_0", [CREAM, "#fff6dc"][i % 2], x, .04 - 9 * (x * x + z * z), z, .0095, .005, (0, 57 * i, 0))
    # 볶음밥: 재료가 고루 섞인 밥
    blob("dish_friedrice_0", .305, .12, .305, lambda t, a: mix("#fff2d0", "#ecd09a", .4 + grain(cos(a * TAU) * t * 12, 1, sin(a * TAU) * t * 12)), (0, 0, 0), flat=.12, wob=lambda t, a: 1 + .03 * sin(a * TAU * 5 + t * 7), seg=34, n=16)
    for i, (x, z) in enumerate(sun(330, .985)):
        y = .12 * sqrt(max(0, 1 - x * x - z * z))
        if i % 9 == 4:
            box("dish_friedrice_0", .024, .018, .022, ["#ff8a2a", "#6fae3c", "#e0402a", "#ffe06a"][i // 9 % 4], x * .305, y + .005, z * .305, .004, (0, 40 * i, 12))
        else:
            pip("dish_friedrice_0", ["#ffffff", "#ffeec4", "#f6dca4", "#fff8e6"][i % 4], x * .305, y + .003, z * .305, .0185, .0105, (0, i * 71, -x * 40 + (i * 37) % 20 - 10))
    # 오징어 링, 채 썬 버섯, 반 가른 방울토마토, 통방울토마토
    donut("dish_squidring_0", .038, .014, lambda a: .0165 + .002 * sin(3 * a), lambda t, a: mix("#ffffff", "#f3cdb8", .15 + .5 * sin(t * TAU) + .4 * grain(a * 6, t, 1)), seg=26, n=9)
    for i in range(11):
        tube("dish_mushshred_0", ["#6b4630", "#c49a6a", "#8a5e3e"][i % 3], [((u - .5) * .12, .008 + .008 * (i % 3) + .012 * sin(u * 3 + i), (i - 5) * .0085 + .012 * sin(u * 3.4 + i * 2)) for u in (0, .33, .66, 1)], [.005, .0085, .0085, .005], 5)
    disc("dish_cherry_0", .037, .034, lambda q, a: "#c02814" if q > .84 else "#ffb068" if .3 < q < .72 and (a * 3) % 1 < .62 else "#ea4a2c", lambda h, a: "#cf2e18", at=(0, .016, 0), seg=24, n=8)
    blob("dish_cherry_1", .039, .037, .039, lambda t, a: mix("#e23a20", "#ffb09a", max(0, 1 - abs(t - .24) * 9) * max(0, 1 - abs(a - .7) * 7)), (0, .034, 0), seg=18, n=11)
    for i in range(5):
        tube("dish_cherry_1", GREEN, [(0, .071, 0), (.02 * cos(i * 1.257), .07, .02 * sin(i * 1.257))], [.004, .002], 4)
    # 바질, 다진 토마토 소스, 레몬, 아스파라거스
    for i in range(3):
        a = i * TAU / 3 + .3
        leaf("dish_basil_0", ["#4f9a3a", "#3f8a34", "#5aa844"][i], "#a4d07a", .008 * cos(a), .004, .008 * sin(a), .085, .06, a, .02, frill=.0)
    blob("dish_ragu_0", .115, .046, .105, lambda t, a: mix("#d8391c", "#8f2010", .4 + 1.5 * grain(cos(a * TAU) * t * 8, 2, sin(a * TAU) * t * 8)), (0, 0, 0), flat=.2, wob=lambda t, a: 1 + .07 * sin(a * TAU * 5 + t * 5), seg=30, n=14)
    for i, (x, z) in enumerate(sun(24, .92)):
        ball("dish_ragu_0", ["#f0603a", "#a8381e", "#7a3a22"][i % 3], x * .11, .045 * sqrt(1 - x * x - z * z), z * .1, .016, .011, .014, (0, 50 * i, 0), 8)
    disc("dish_lemon_0", .062, .016, lambda q, a: "#ffd52a" if q > .9 else "#fffbe0" if q > .78 or (a * 8) % 1 < .25 else "#ffe24a", lambda h, a: "#ffc81e", at=(0, .008, 0), seg=32, n=9)
    p = "dish_asparagus_0"
    tube(p, "#6fa844", [(-.12, .014, 0), (0, .016, .004), (.1, .015, 0)], [.0125, .0135, .012], 8)
    blob(p, .03, .014, .014, lambda t, a: mix("#4a7a34", "#7a5a8a", .4 + .4 * sin(a * 30)), (.115, .015, 0), seg=12, n=8)
    for i in range(6):
        tube(p, "#3f7030", [(-.1 + .034 * i, .026, -.004), (-.082 + .034 * i, .029, 0), (-.1 + .034 * i, .026, .006)], .0032, 4)
    # 뿌리는 고명: 깨, 송송 썬 쪽파, 파슬리, 날달걀 노른자
    for i, (x, z) in enumerate(sun(26, .11)):
        pip("dish_sesame_0", ["#fff0c8", "#f3d79a", "#fff8e0"][i % 3], x + .012 * sin(i * 5), .004, z + .012 * cos(i * 7), .0125, .0065, (0, 47 * i, 0))
    for i, (x, z) in enumerate(sun(17, .078)):
        tube("dish_chive_0", ["#5a9a3a", "#86bd52", "#3f7f34"][i % 3], [(x + .0125 * cos(q), .007 + .014 * (1 - (x * x + z * z) / .0061), z + .0125 * sin(q)) for q in (0, 1.05, 2.1, 3.15, 4.2, 5.25)], .0062, 5, True)
    for i, (x, z) in enumerate(sun(24, .13)):
        box("dish_parsley_0", .0145, .005, .011, [LEAF, "#3f8a34", LIME][i % 3], x + .02 * sin(i * 5), .004, z + .02 * cos(i * 7), .001, (0, 47 * i, 10))
    disc("dish_yolk_0", .098, .01, lambda q, a: mix("#fff6e0", "#ffd9b0", q), wob=lambda a: 1 + .07 * sin(3 * a) + .05 * sin(5 * a + 1), at=(0, .006, 0), seg=30, n=4, bulge=.006)
    blob("dish_yolk_0", .06, .042, .06, lambda t, a: mix(mix("#ffb41e", "#f58a10", t * 1.4), "#fff4c4", max(0, 1 - abs(t - .22) * 9) * max(0, 1 - abs(a - .7) * 7)), (.004, .022, 0), seg=26, n=14)
    blob("dish_garlic_0", .034, .012, .026, lambda t, a: mix("#fff8dc", "#e8d39c", t), (0, .01, 0), wob=lambda t, a: 1 + .12 * cos(a * TAU), seg=16, n=8), blob("dish_garlic_0", .03, .011, .024, lambda t, a: mix("#5a9a3a", "#3f7a30", t), (.05, .01, .02), seg=14, n=7)
    disc("dish_cream_0", .272, .022, lambda q, a: mix("#fffaf0", "#f7e2b0", .2 + .9 * grain(q * 5 * cos(a * TAU), q * 5 * sin(a * TAU), 2)), at=(0, .011, 0), seg=60, n=10, bulge=.008)
    # 소스 웅덩이 (흰색, 빛깔은 요리마다), 우유 거품, 계핏가루, 아몬드
    disc("dish_pool_0", .24, .014, lambda q, a: mix("#ffffff", "#d9cdb8", max(0, q * 4 - 3)), wob=lambda a: 1 + .05 * sin(3 * a) + .035 * sin(5 * a + 1) + .02 * sin(9 * a), at=(0, .007, 0), seg=52, n=6, soft=.5)
    for i, (x, z) in enumerate([(cos(i * .331) * (.165 + .012 * (i % 3)), sin(i * .331) * (.165 + .012 * (i % 3))) for i in range(19)] + sun(10, .13)):
        disc("dish_foam_0", .013 + .008 * ((i * 5) % 4) / 4, .01, lambda q, a: mix("#ffffff", "#f3e2c0", max(0, q * 3 - 2)), at=(x, .002, z), seg=12, n=3, bulge=.004)
    for i, (x, z) in enumerate(sun(90, .085)):
        ball("dish_cinnamon_0", ["#8a4a20", "#b8702e", "#6b3416"][i % 3], x + .012 * sin(i * 7), .002, z + .012 * cos(i * 5), .0062, .0025, .005, seg=5)
    for i in range(5):
        a = i * 1.3
        prism("dish_almond_0", "#fff0cc", [(.025 * cos(q * .7), .013 * sin(q * .7)) for q in range(9)], .005, (.035 * cos(a), .006 + .003 * i, .035 * sin(a)), (10, 70 * i, 8)), tube("dish_almond_0", "#c08a50", [(.035 * cos(a) + .025 * cos(q * .7) * cos(-70 * i / 57.3), .0065 + .003 * i, .035 * sin(a)) for q in (0, 9)], .002, 4)


for make in (porridge, meats, soups, noodles, toppings):
    make()
bake(sys.argv[-1])
