"""접시와 도마의 주인공들. 흔히 아는 모습대로 구운 자국, 단면, 켜를 보여 준다. 이름은 dish_조각_번호이고 접시 바닥이 y=0이다.

혼자 돌리지 않고 build.sh가 넷을 한꺼번에 돌린다.
"""
import sys
from math import atan2, cos, pi, sin, sqrt
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tools import CREAM, DIM, LEAF, ROUGH, TAU, bake, ball, blob, box, cloth, disc, donut, grain, mix, pip, prism, shade, shiny, start, sun, tube  # noqa: E402

start()
ROUGH.update({f"dish_{k}": v for k, v in dict(hamburg=.005, katsu=.006, gamjajeon=.005, gosarijeon=.006, pizzabase=.004, crumble=.007, tteokstick=.001, strawberry=.001, eggroll=.0015, gimbab=.001, club=.0015, tira=.0012, melonball=.001, ganache=.001,
                                              peachwedge=.001, fillet=.004, filletcut=.0015, salmonsteak=.002, mackfillet=.002, yaki=.003, flatcake=.003).items()})
DIM.update({f"dish_{k}": v for k, v in dict(gimbab=.5, club=.6, tira=.5, cabbage=.5, eggroll=.7, yaki=.7, peachwedge=.6, gamjajeon=.7, katsu=.8).items()})


def grill(u, v, n=5, w=.16):
    """비스듬한 석쇠 자국. 0은 없음, 1은 진함."""
    return max(0, 1 - abs((u * n + v * n * .5) % 1 - .5) / w)


def steaks():
    # 안심: 겉이 진하게 구워진 두툼한 고기와, 잘라서 분홍빛 단면이 보이는 조각
    crust = lambda q, a: mix(mix("#7a4326", "#45241a", .5 + 1.4 * grain(q * 6 * cos(a * TAU), q * 6 * sin(a * TAU), 1)), "#22120f", .85 * grill(q * cos(a * TAU) * .5, q * sin(a * TAU) * .5, 4))  # noqa: E731
    disc("dish_fillet_0", .125, .1, crust, lambda h, a: mix(mix("#7f4a30", "#4a261a", .5 + 1.5 * grain(a * 16, h * 3, 3)), "#a8604a", max(0, 1 - abs(h - .5) * 3) * .5), at=(0, .05, 0), wob=lambda a: 1 + .05 * sin(2 * a) + .03 * sin(5 * a), seg=40, n=10, soft=.35, bulge=.008)
    inside = lambda q, a: shade([(0, "#d8505a"), (.45, "#dc6a62"), (.7, "#c47a5c"), (.86, "#8a5034"), (1, "#4a261a")], q + .07 * grain(q * 5 * cos(a * TAU), q * 9 * sin(a * TAU), 2))  # noqa: E731
    for k in (0, 1):
        disc(f"dish_filletcut_{k}", .108, .034, inside, lambda h, a: mix("#6a3822", "#3a1e16", .5 + grain(a * 14, h, k)), wide=(1, .74), at=(0, .017, 0), wob=lambda a, k=k: 1 + .04 * sin(3 * a + k), seg=36, n=11, soft=.12)
    # 햄버거스테이크: 납작한 고기에 윤기 나는 소스를 끼얹었다
    blob("dish_hamburg_0", .15, .062, .118, lambda t, a: mix("#7f4a2c", "#4a281a", .5 + 1.5 * grain(cos(a * TAU) * 3, t * 5, sin(a * TAU) * 3)), (0, .03, 0), flat=.5, seg=34, n=16)
    blob("dish_hamburg_0", .136, .05, .106, lambda t, a: shiny("#8a3f1c", "#4f1f10", "#ffbe80", 2, (.2, .68))(t, a), (0, .052, 0), flat=.2, wob=lambda t, a: 1 + (.07 * sin(a * TAU * 5 + 1) + .05 * sin(a * TAU * 9)) * min(1, t * 2.2), seg=44, n=16)
    # 연어: 큼직한 한 덩이
    p = "dish_salmonsteak_0"

    def fish(u, v):
        w = .098 * (1 - .32 * u ** 2.2) * (1 if u > .04 else .8)
        return (u - .5) * .42, .074 * (1 - .45 * u) * (1 - (abs(v - .5) * 2) ** 4 * .5) + .006, (v - .5) * 2 * w + .012 * sin(u * 3)

    def flesh(u, v):
        s = max(0, 1 - abs((u * 7 + abs(v - .5) * 3.4) % 1 - .5) * 7)
        return mix(mix(mix("#ff9558", "#f0703a", .5 + grain(u * 5, v * 5, 1)), "#ffe2c4", s * .85), "#8a3f1e", .9 * grill(u, v, 3, .13) + max(0, 1.5 * grain(u * 8, v * 8, 5) - .5))
    cloth(p, fish, flesh, 40, 20, .05)
    # 치즈돈가스: 바삭한 튀김을 자르니 흰 치즈가 흘러나온다
    for k in (0, 1):
        p = f"dish_katsu_{k}"
        crumb = lambda t, a, k=k: mix(mix("#f0b050", "#b8641e", .45 + 1.6 * grain(cos(a * TAU) * 5, t * 9, sin(a * TAU) * 5 + k * 3)), "#ffe0a0", max(0, 2 * grain(a * 20, t * 14, k) - .7))  # noqa: E731
        blob(p, .058, .056, .13, crumb, (0, .052, 0), e=.45, seg=30, n=16)
        for i, (x, z) in enumerate(sun(26, .95)):
            ball(p, ["#ffd890", "#d98a34", "#f6bc60"][i % 3], x * .055, .1 + .004 * sin(i), z * .12, .011, .009, .01, (0, 60 * i, 0), 6)
        box(p, .112, .062, .012, "#fff0dc!", 0, .05, .126, .004), box(p, .098, .036, .02, "#ffffff!", 0, .05, .128, .009)
        blob(p, .046, .02, .05, lambda t, a: mix("#ffffff", "#ffe9b0", t), (.006 - .012 * k, .018, .16), wob=lambda t, a: 1 + .12 * sin(a * TAU * 3), seg=20, n=10)
    # 닭가슴살: 석쇠 자국이 난 반쪽과, 저며서 흰 속살이 위를 보는 조각
    p = "dish_breasthalf_0"
    blob(p, .15, .07, .105, lambda t, a: mix(mix("#f0b464", "#b8702e", .4 + 1.4 * grain(cos(a * TAU) * t * 5, t * 3, sin(a * TAU) * t * 5) + .3 * t), "#5a2c14", .95 * grill(t * cos(a * TAU) * .8, t * sin(a * TAU) * .8, 4, .15) * (t < .5)), (0, .02, 0), flat=.25, wob=lambda t, a: 1 + .12 * cos(a * TAU) * -1, seg=40, n=20)
    for k in (0, 1):
        disc(f"dish_breastcut_{k}", .1, .032, lambda q, a, k=k: "#a85c28" if q > .82 else mix("#fffdf4", "#ffe9cc", max(0, 1.4 * grain(q * 4 * cos(a * TAU), q * 9 * sin(a * TAU), k + 2) + .2)), lambda h, a, k=k: mix("#c07a36", "#7a4018", .5 + grain(a * 14, h, k)), wide=(1.12, .66), at=(0, .016, 0), wob=lambda a, k=k: 1 + .05 * sin(2 * a + k) + .03 * sin(3 * a), seg=36, n=12, soft=.12)
        # 치즈돈가스 단면: 튀김옷, 고기, 가운데 녹은 치즈
        p = f"dish_katsucut_{k}"
        box(p, .2, .046, .118, "#c97a28", 0, .023, 0, .014)
        for i, (x, z) in enumerate([(cos(i * .45) * .097, sin(i * .45) * .055) for i in range(14)]):
            ball(p, ["#ffd890", "#c97a28", "#f6bc60"][i % 3], x, .026, z, .012, .016, .011, (0, 60 * i, 0), 6)
        box(p, .168, .008, .084, "#e2a67c!", 0, .046, 0, .003), box(p, .15, .012, .04, "#fff2a4!", 0, .048, 0, .005)
        blob(p, .055, .014, .034, lambda t, a: mix("#fffbe0", "#ffe08a", t), (.02 - .05 * k, .05, .05), wob=lambda t, a: 1 + .14 * sin(a * TAU * 3), seg=20, n=9), tube(p, "#fff3b8", [(.02 - .05 * k, .054, .02), (.022 - .05 * k, .056, .05), (.024 - .05 * k, .04, .078), (.024 - .05 * k, .012, .086)], [.018, .017, .015, .019], 8)
    for i in range(70):                                      # 채 썬 양배추
        a, r = i * 2.4, .1 * sqrt((i + .5) / 70)
        y = .075 * (1 - (r / .1) ** 1.6)
        b = i * 1.3
        tube("dish_cabbage_0", ["#eef6c8", "#d4eaa0", "#f8fbe4", "#b4d880"][i % 4], [(r * cos(a) + .045 * (u - .5) * 2 * cos(b), y + .012 + .012 * sin(u * 3.1) + .004 * (i % 3), r * sin(a) + .045 * (u - .5) * 2 * sin(b)) for u in (0, .5, 1)], .0048, 4)
    # 계란말이 한 조각: 밝은 노랑이 돌돌 말렸고 초록, 주황이 박혔다
    for k in (0, 1):
        p = f"dish_eggroll_{k}"

        def swirl(q, a, k=k):
            d = (q * 2.1 - a) % 1
            if d < .25 and q > .1:
                return "#b0641a"
            if q > .9:
                return "#d98f24"
            return mix("#fff08c", "#ffe25c", .5 + grain(q * 5 * cos(a * TAU), q * 5 * sin(a * TAU), k))
        disc(p, .083, .044, swirl, lambda h, a: mix("#e8b030", "#a86a1a", max(0, .3 + 1.2 * grain(a * 9, h * 3, k))), wide=(1.18, .9), at=(0, .022, 0), wob=lambda a: 1 + .035 * cos(4 * a), seg=44, n=13, soft=.12)
        for i, (x, z) in enumerate(sun(9, .062)):
            box(p, .0145, .004, .0125, ["#4f9a34!", "#e8602a!"][i % 2], x * 1.15, .045, z * .88, .001, (0, 50 * i, 0), 1)
    # 구운 고등어 반쪽: 껍질 쪽과 살 쪽
    for k in (0, 1):
        p = f"dish_mackfillet_{k}"

        def shape(u, v, k=k):
            w = .092 * min(1, (u * 5 + .25)) ** .6 * (1 - .75 * max(0, u - .35) ** 1.3)
            return (u - .5) * .5, .034 * (1 - (abs(v - .5) * 2) ** 2.5 * .75) * (1 - .4 * u) + .014, (v - .5) * 2 * w + .012 * sin(u * 4)

        def skin(u, v, k=k):
            if k == 0:                                       # 껍질: 노릇하게 타고 등 쪽에 푸른 무늬가 남았다
                base = shade([(0, "#4a5a60"), (.2, "#6f6248"), (.45, "#b8783a"), (.75, "#e0a85c"), (1, "#c98a48")], v + .05 * sin(u * 30))
                cut = min(abs((u - .24) - (v - .5) * .14), abs((u - .44) - (v - .5) * .14), abs((u - .63) - (v - .5) * .12))
                if cut < .016 and .1 < v < .9:
                    return "#fff0d4"
                if cut < .034 and .06 < v < .94:
                    return "#5a2c16"
                return mix(base, "#4a2412", max(0, 1.9 * grain(u * 9, v * 5, 3) - .45))
            line = max(0, 1 - abs(v - .5) * 16)
            return mix(mix(mix("#fff0d2", "#e0a860", .35 + 1.5 * grain(u * 5, v * 6, 4)), "#a8602c", line * .8 + max(0, 1 - abs((u * 9 + abs(v - .5) * 3) % 1 - .5) * 9) * .4), "#8a4a20", max(0, 1.8 * grain(u * 8, v * 5, 8) - .5) + max(0, abs(v - .5) * 7 - 3))
        cloth(p, shape, skin, 46, 20, .02)
        for s in (-1, 1):
            cloth(p, lambda u, v, s=s: (.235 + .075 * u, .018 + .004 * sin(v * 9), .012 * sin(2.0) + s * (.008 + .055 * u * v + .012 * u)), lambda u, v: mix("#8a5a34", "#4a2c1c", v), 6, 4, .007) if s < 0 else cloth(p, lambda u, v: (.235 + .075 * u, .018 + .004 * sin(v * 9), .012 + (.008 + .055 * u * (1 - v) + .012 * u)), lambda u, v: mix("#4a2c1c", "#8a5a34", v), 6, 4, .007)


def pans():
    # 감자전: 납작하고 노릇하며 가장자리가 바삭하다
    def potato(k):
        return lambda q, a: mix(mix(mix("#ffe6a0", "#f3c060", .4 + 1.4 * grain(q * 6 * cos(a * TAU), q * 6 * sin(a * TAU), k * 3)), "#c97a26", max(0, 1.7 * grain(q * 10 * cos(a * TAU), q * 10 * sin(a * TAU), k + 6) - .35)), "#a85a1c", max(0, q * 5.2 - 4.2 + .5 * grain(a * 30, 1, k)))
    for k, r in ((0, .25), (1, .2)):
        disc(f"dish_gamjajeon_{k}", r, .026, potato(k), lambda h, a: mix("#c07a2a", "#7a4018", .5 + grain(a * 40, h, 1)), at=(0, .013, 0), wob=lambda a, k=k: 1 + .02 * sin(5 * a + k) + .018 * sin(11 * a) + .012 * sin(23 * a), seg=64, n=15, soft=.4)
    # 고사리파전: 긴 쪽파와 갈색 고사리가 나란히 박혔다
    p = "dish_gosarijeon_0"
    disc(p, .315, .034, lambda q, a: mix(mix(mix("#ffdc84", "#eaa844", .4 + 1.4 * grain(q * 6 * cos(a * TAU), q * 6 * sin(a * TAU), 3)), "#b8661e", max(0, 1.8 * grain(q * 10 * cos(a * TAU), q * 10 * sin(a * TAU), 8) - .4)), "#8a4a1a", max(0, q * 6 - 5.0)), lambda h, a: mix("#c07a2c", "#7a4018", .5 + grain(a * 40, h, 1)), at=(0, .017, 0), wob=lambda a: 1 + .02 * sin(7 * a) + .016 * sin(13 * a + 1) + .014 * sin(23 * a), seg=64, n=15, soft=.4)
    for i in range(25):
        z = -.265 + .53 * ((i * .618) % 1)
        lean, x = .14 * sin(i * 1.7), .05 * sin(i * 2.3)
        w = max(.05, sqrt(max(.001, .285 ** 2 - z * z)) - abs(x) - .015) * (.8 + .2 * sin(i * 3.1))
        fern = i % 5 in (1, 3)
        c = ["#6b4226", "#8a5a34"][i % 2] if fern else ["#4f8f38", "#8ab84e", "#3f7a34", "#dfe8b0"][i % 4]
        tube(p, c, [(x + w * q, .037 + .004 * sin(q * 5 + i), z + lean * w * q + .012 * sin(q * 4 + i)) for q in (-1, -.6, -.2, .2, .6, 1)], [r * (.8 if fern else 1.1) for r in (.007, .01, .011, .011, .01, .007)], 6, flat=.65)
    # 떡꼬치: 긴 떡 다섯 개를 나란히 꿰었다. 양념은 윗면에, 양 끝은 하얗다
    p = "dish_tteokstick_0"
    for z in (-.045, .045):
        tube(p, "#dcb478", [(-.215, .04, z), (.30, .04, z)], .0085, 7)
    for i in range(5):
        x = -.15 + .066 * i
        blob(p, .0325, .034, .128, lambda t, a, i=i: mix(mix(mix("#e04c26", "#a82814", .3 + 1.1 * grain(a * 5, t * 4, i) + .5 * t), "#fff2dc", max(0, abs(sin(a * TAU)) * 9 - 8.35) * (1 if t > .22 else 0)), "#ffc8a4", max(0, 1 - abs(t - .2) * 10) * (.45 + .55 * sin(a * TAU * 2 + i))), (x, .04, .006 * (i % 2)), e=.42, seg=30, n=14)
        for q in range(4):
            pip(p, [CREAM, "#fff6dc", LEAF, CREAM][q], x - .012 + .008 * q, .0745, -.08 + .05 * q + .012 * (i % 2), .0095, .005, (0, 50 * q + 30 * i, 0))
    # 피자: 치즈가 녹아 덮이고 여덟 조각으로 나뉘었다
    p = "dish_pizzabase_0"

    def top(q, a):
        if q > .93:
            return "#d8542c"
        c = mix(mix("#fff0b4", "#ffd668", .45 + 1.3 * grain(q * 6 * cos(a * TAU), q * 6 * sin(a * TAU), 5)), "#c9702a", max(0, 2.2 * grain(q * 11 * cos(a * TAU), q * 11 * sin(a * TAU), 9) - .75))
        return c
    disc(p, .272, .036, top, at=(0, .03, 0), seg=64, n=16)
    donut(p, .3, .036, lambda a: .031 + .004 * sin(5 * a) + .003 * sin(9 * a + 1), lambda q, a: mix(mix("#f6cc80", "#cf8636", .35 + .5 * sin(q * TAU) * .5 + .9 * grain(cos(a * TAU) * 5, q * 3, sin(a * TAU) * 5)), "#6b3a1c", max(0, 2.2 * grain(cos(a * TAU) * 7, q * 2, sin(a * TAU) * 7 + 3) - .45)), seg=96)
    for i in range(4):
        a = pi * i / 4 + .2
        tube(p, "#8a4a1e", [(r * cos(a), .0505 + (.012 if abs(r) > .28 else 0), r * sin(a)) for r in (-.318, -.29, -.27, -.1, .1, .27, .29, .318)], .0048, 4)
    for k in (0, 1):                                         # 얇게 썬 단호박과 다진 고기
        prism(f"dish_squashslice_{k}", "#ffa42a", [(.07 * cos(a), .07 * sin(a)) for a in (pi * i / 12 for i in range(13))] + [(.034 * cos(a), .034 * sin(a)) for a in (pi * (12 - i) / 12 for i in range(13))], .014, (0, .008, -.03)), tube(f"dish_squashslice_{k}", "#2f6a34", [(.071 * cos(a), .008, .071 * sin(a) - .03) for a in (pi * i / 12 for i in range(13))], .0065, 5)
        for i in range(7):
            a = i * 2.4 + k
            blob(f"dish_crumble_{k}", .019, .013, .016, lambda t, w, i=i: mix("#9a5a34", "#5a3020", .5 + grain(w * 5, t * 5, i)), (.036 * sqrt(i / 7) * cos(a), .012, .036 * sqrt(i / 7) * sin(a)), (0, 50 * i, 0), seg=10, n=7)


def boards():
    # 김밥: 눕혀서 단면이 위를 본다. 흰밥에 속이 큼직하다
    for k in (0, 1):
        p, s = f"dish_gimbab_{k}", 1 - 2 * k
        disc(p, .122, .062, lambda q, a: "#1d3a2a" if q > .9 else "#fffdf6", lambda h, a: mix("#1d3a2a", "#3f6b4c", .3 + 1.2 * grain(a * 20, h * 3, k)), at=(0, .031, 0), soft=.05, seg=36, n=8)
        for i, (x, z) in enumerate(sun(40, .108, .078)):
            pip(p, "#ffffff!" if i % 4 else "#f6ead0!", x, .063, z, .0145, .0075, (0, i * 71, (i * 37) % 30 - 15))
        box(p, .056, .066, .05, "#ffd21e!", .04 * s, .033, .034, .006), box(p, .062, .066, .034, "#ffee8a!", -.034 * s, .033, .046, .006)
        box(p, .05, .066, .04, "#ff8a7a!", .042 * s, .033, -.03, .006), box(p, .04, .067, .012, "#fff0e8!", .042 * s, .033, -.03, .002)
        for i in range(4):
            box(p, .021, .067, .021, ["#ff8420!", "#ffa440!"][i % 2], -.002 * s - .021 * (i % 2), .033, -.034 - .021 * (i // 2), .003)
        for i in range(7):
            a = i * 2.4
            tube(p, ["#3f9a34!", "#2f7a2c!", "#7fc04c!"][i % 3], [(-.056 * s + .017 * sqrt(i / 7) * cos(a), .03, -.002 + .02 * sqrt(i / 7) * sin(a)), (-.056 * s + .019 * sqrt(i / 7) * cos(a), .068, -.002 + .022 * sqrt(i / 7) * sin(a))], .0095, 6)
        for i in range(8):
            a = i * 2.4
            ball(p, ["#d8a878!", "#f0cca0!"][i % 2], .02 * sqrt(i / 8) * cos(a) + .006 * s, .064, .02 * sqrt(i / 8) * sin(a) + .008, .011, .007, .009, (0, 40 * i, 0), 7)
    # 구운 주먹밥: 모서리가 둥근 납작한 세모, 겉이 노릇하다
    for k in (0, 1):
        p = f"dish_yaki_{k}"

        def tri(a):
            return sum(max(0, cos(a - pi / 2 - i * TAU / 3)) ** 1.7 for i in range(3)) ** (-1 / 1.7) * 1.08
        disc(p, .105, .088, lambda q, a, k=k: mix(mix("#ffe2a4", "#e2a452", .3 + 1.2 * grain(q * 5 * cos(a * TAU), q * 5 * sin(a * TAU), k * 4)), "#8a4a1c", max(0, q * 3.4 - 2.75) + .75 * max(0, 1 - abs(q * cos(a * TAU) * 2.2 % 1 - .5) * 6) * (q < .85)), lambda h, a, k=k: mix("#e0a04c", "#8a5226", .3 + 1.2 * grain(a * 13, h * 3, k)), at=(0, .044, 0), wob=tri, soft=.4, bulge=.01, seg=48, n=9)
        for i, (x, z) in enumerate(sun(52, .8)):
            r = tri(atan2(z, x))
            u, v = x * .105 * r, z * .105 * r
            pip(p, mix("#ffeec4", "#8a4a1c", max(0, (x * x + z * z) * .9 - .28) + .7 * max(0, 1 - abs(x * 2.2 % 1 - .5) * 6)), u, .089 + .01 * (1 - x * x - z * z), v, .0155, .009, (0, i * 53, 0))
        for i, (x, z) in enumerate(sun(8, .5)):
            pip(p, ["#2b1a1c", CREAM][i % 2], x * .11, .102, z * .11, .009, .005, (0, 40 * i, 0))
    # 클럽샌드위치 반쪽: 빵을 눕혀 쌓고 세모로 잘랐다. 켜가 앞(z)을 본다
    p, y = "dish_club_0", 0
    base = [(-.21, .1), (.21, .1), (0, -.11)]
    for what, h in (("빵", .036), ("상추", .02), ("토마토", .024), ("치즈", .012), ("빵", .03), ("달걀", .03), ("햄", .024), ("상추", .02), ("빵", .036)):
        c, g = {"빵": ("#ffd68a", 0), "상추": ("#7fbe48", .05), "토마토": ("#e8412a", .02), "치즈": ("#ffc42e", .05), "달걀": ("#ffe46a", .01), "햄": ("#ff9a90", .03)}[what]
        prism(p, c, [(x * (1 + g), z * (1 + g)) for x, z in base], h, (0, y + h / 2, 0), soft=.004)
        if what == "빵":
            for a, b in ((0, 2), (2, 1)):
                (x0, z0), (x1, z1) = base[a], base[b]
                tube(p, "#b8702c", [(x0 * 1.01, y + h / 2, z0), (x1 * 1.01, y + h / 2, z1)], h * .5, 6)
            for i in range(9):
                ball(p, "#e8cc94", -.17 + .34 * ((i * 4) % 9) / 9, y + h * (.3 + .4 * (i % 2)), .1005, .006, .004, .002, seg=6)
        elif what == "상추":
            cloth(p, lambda u, v, y=y, h=h: (-.215 + .43 * u, y + h / 2 + .012 * sin(u * 40) * v, .095 + .032 * v), lambda u, v: mix("#6fae3c", "#b4e07a", v), 40, 3, .007)
        elif what == "달걀":
            for i in range(9):
                blob(p, .024, .013, .008, lambda t, a, i=i: ["#ffffff", "#ffc832"][i % 2], (-.17 + .042 * i, y + h / 2, .101), seg=10, n=7)
        elif what == "토마토":
            for i in range(5):
                box(p, .05, h * .5, .004, "#ff9a70!", -.14 + .07 * i, y + h / 2, .1025, .001)
        y += h
    prism(p, "#e8b060", [(x * .97, z * .95) for x, z in base], .004, (0, y + .001, 0), soft=.001)
    tube(p, "#dcb478", [(0, y - .03, .01), (0, y + .12, .01)], .0055, 6), blob(p, .026, .026, .026, lambda t, a: mix("#8fae3c", "#c8dc7a", max(0, 1 - abs(t - .25) * 6)), (0, y + .06, .01), seg=14, n=9), blob(p, .024, .024, .024, lambda t, a: mix("#e23a20", "#ffa08a", max(0, 1 - abs(t - .25) * 6)), (0, y + .105, .01), seg=14, n=9)


def sweets():
    # 티라미수: 유리컵 옆면에 시트와 크림 켜가 보이고 위에 코코아 가루
    y = .03
    R = lambda q: .17 + .03 * (q - .03) / .26  # noqa: E731
    for k, (h, a, b) in enumerate(((.052, "#a8683a", "#6b3c22"), (.066, "#ffe6a8", "#ffd98c"), (.052, "#a8683a", "#6b3c22"), (.07, "#ffe6a8", "#ffd98c"), (.016, "#6b3a20", "#4a2413"))):
        p, r = f"dish_tira_{k}", R(y + h / 2)
        disc(p, r, h, lambda q, w, a=a, b=b, k=k: mix(a, b, .5 + 1.3 * grain(q * 14 * cos(w * TAU), q * 14 * sin(w * TAU), k)), lambda t, w, a=a, b=b, k=k: mix(a, b, .4 + 1.3 * grain(w * 26, t * 3, k)), at=(0, y + h / 2, 0), wob=lambda w, k=k: 1 + .006 * sin(9 * w + k), seg=48, n=8, soft=.12, bulge=.012 if k == 4 else 0)
        if k == 4:
            for i, (x, z) in enumerate(sun(90, .18)):
                ball(p, ["#8a5230", "#3a1c10", "#5a2e1a"][i % 3], x, y + h + .009 * (1 - (x * x + z * z) / .035), z, .0075, .0035, .006, seg=5)
        y += h
    donut("dish_tiraglass_0", .207, .3, lambda a: .0085, lambda q, a: "#e8f2f8", seg=48, n=8), disc("dish_tiraglass_0", .178, .028, lambda q, a: "#c4d8e4", lambda h, a: "#e8f2f8", at=(0, .014, 0), seg=36, n=3)
    for a, w in ((1.05, .014), (1.25, .006), (2.3, .008)):
        tube("dish_tiraglass_0", "#ffffff", [(R(q) * 1.02 * cos(a), q, R(q) * 1.02 * sin(a)) for q in (.05, .15, .28)], w * .6, 6)
    # 초코타르트의 매끈한 초콜릿
    disc("dish_ganache_0", .272, .024, lambda q, a: mix(mix("#5a2c1a", "#3a1a10", .4 + q * .5), "#c98a64", max(0, 1 - abs(q - .62) * 9) * max(0, 1 - abs((a - .7) * 7)) * .9 + max(0, 1 - abs(q - .3) * 12) * max(0, 1 - abs((a - .2) * 9)) * .5), at=(0, .012, 0), seg=72, n=18, bulge=.004)
    # 반 자른 딸기
    for k in (0, 1):
        p = f"dish_strawberry_{k}"

        def berry(a):
            return .72 + .5 * max(0, cos(a)) ** 1.4 - .06 * max(0, -cos(a)) ** 6
        if k == 0:
            disc(p, .062, .034, lambda q, a: "#d8201e" if q > .82 else mix("#fff0e4", "#ff7a68", min(1, q * 1.35)), lambda h, a: "#d8201e", wide=(1, .92), at=(0, .02, 0), wob=berry, seg=32, n=9, soft=.35)
        else:
            blob(p, .062, .04, .05, lambda t, a: mix("#e02420", "#ff9a84", max(0, 1 - abs(t - .22) * 8) * max(0, 1 - abs(a - .7) * 6)), (0, .034, 0), wob=lambda t, a: berry(a * TAU), seg=26, n=13)
            for i in range(16):
                y = .85 - .09 * i
                r = sqrt(max(0, 1 - y * y))
                b = i * 2.4
                w = berry(b)
                ball(p, "#ffe08a", .063 * w * r * cos(b), .034 + .041 * y, .051 * w * r * sin(b), .0045, .003, .0035, seg=5)
        for i in range(4):
            tube(p, "#5a9a3a", [(-.042, .034, 0), (-.066, .044, .026 * (i - 1.5))], [.007, .002], 5)
    # 동그랗게 뜬 수박, 살구빛 복숭아 조각
    blob("dish_melonball_0", .052, .05, .052, lambda t, a: mix(mix("#ff6a5c", "#e8404a", .3 + grain(a * 5, t * 5, 1)), "#ffd0c4", max(0, 1 - abs(t - .22) * 6) * max(0, 1 - abs(a - .7) * 5)), (0, .03, 0), seg=22, n=13)
    for i in range(7):
        y = .7 - .17 * i
        r = sqrt(1 - y * y)
        ball("dish_melonball_0", "#3a1a1c", .053 * r * cos(i * 2.4), .03 + .051 * y, .053 * r * sin(i * 2.4), .0055, .005, .0045, seg=6)
    for k in (0, 1):
        def wedge(u, v, k=k):
            a = -.95 + 1.9 * u
            r = .036 + .066 * v
            return r * sin(a) * 1.2, .012 + .042 * sin(pi * v) * (1 - (2 * u - 1) ** 2 * .7) + .004, r * cos(a) - .075
        cloth(f"dish_peachwedge_{k}", wedge, lambda u, v: shade([(0, "#f58a6a"), (.12, "#ffd08c"), (.55, "#ffe6b4"), (.84, "#ffd494"), (.93, "#ff9a70"), (1, "#e8563c")], v), 18, 14, .016)
    # 호떡: 납작하고 노릇한 것 둘, 갈라서 속이 보이는 반쪽 하나
    for k in (0, 1):
        disc(f"dish_flatcake_{k}", .135, .036, lambda q, a, k=k: mix(mix("#ffdf9a", "#f0b456", .4 + grain(q * 4 * cos(a * TAU), q * 4 * sin(a * TAU), k)), "#a8561c", min(1, max(0, 1.25 - abs(q - .52) * 3.4 + 1.3 * grain(q * 3.4 * cos(a * TAU), q * 3.4 * sin(a * TAU), k * 9 + 4)) * .8)), lambda h, a: mix("#fff0c4", "#e0a850", abs(h - .5) * 2.4 - .5), at=(0, .018, 0), wob=lambda a, k=k: 1 + .022 * sin(3 * a + k), seg=40, n=12, soft=.5)
    p = "dish_flatcake_2"
    half = [(.135 * cos(pi * i / 16), -.135 * sin(pi * i / 16)) for i in range(17)]
    prism(p, "#ffe6a8", half, .02, (0, .01, 0), soft=.006), prism(p, "#e8a448", [(x * .99, z * .99) for x, z in half], .012, (0, .046, 0), (-7, 0, 0), .005)
    prism(p, "#7a3614", [(x * .86, z * .8 + .006) for x, z in half], .018, (0, .029, 0), soft=.004)
    for i in range(12):
        pip(p, ["#f6d9a0", "#a8602c", "#fff0d0"][i % 3], -.1 + .2 * ((i * 5) % 12) / 12, .03 + .006 * (i % 2), .006, .013, .008, (0, 50 * i, 0))
    disc(p, .05, .012, lambda q, a: mix("#a8561f", "#6b2c10", q), wide=(1.5, .7), at=(.01, .006, .03), wob=lambda a: 1 + .16 * sin(3 * a) + .08 * sin(5 * a), seg=28, n=5, soft=.5)
    tube(p, "#8a4018", [(.02, .03, .002), (.024, .016, .014), (.02, .006, .026)], [.012, .012, .016], 7)
    # 바삭한 베이컨 조각
    for i in range(6):
        a = i * 2.4
        box("dish_bacon_0", .034, .009, .02, ["#b8432a", "#e8a07a", "#8a2c1c"][i % 3], .04 * sqrt(i / 6) * cos(a), .01 + .004 * (i % 2), .04 * sqrt(i / 6) * sin(a), .002, (0, 60 * i, 10))


for make in (steaks, pans, boards, sweets):
    make()
bake(sys.argv[-1])
