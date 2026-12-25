"""재료를 얹는 것만으로는 모양이 안 나오는 완성 요리들. 이름은 dish_요리_조각이고, 상 바닥이 y=0이다. 접시와 도마는 게임 것을 그대로 쓴다.

혼자 돌리지 않고 build.sh가 넷을 한꺼번에 돌린다.
"""
import sys
from math import cos, pi, sin, sqrt
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tools import CREAM, DIM, GREEN, LEAF, LIME, ROUGH, TAU, WHITE, bake, ball, blob, box, disc, grain, mix, pip, prism, ring, shade, sheet, start, sun, tube  # noqa: E402

start()
ROUGH.update(dish_ball=.007, dish_tangsu=.008, dish_bingsu=.007, dish_cookie=.005, dish_jeon=.006, dish_choco=.003, dish_cheesecake=.0015,
             dish_pancake=.003, dish_crouton=.004, dish_icecube=.002, dish_coil=.002)
DIM.update(dish_coil=.7, dish_mound=.45, dish_inari=.8, dish_cheesecake=.3, dish_choco=.8, dish_romaine=.8, dish_ball=.7)
RICE = ["#ffffff", "#fffaf0", "#f6ead0"]


def rolls():
    # 유부초밥: 주름진 주머니에 밥이 소복하다
    for k in (0, 1):
        p = f"dish_inari_{k}"
        blob(p, .128, .07, .09, lambda t, a: mix("#e6b05a", "#a8662c", .3 + 1.3 * grain(cos(a * TAU) * 4, t * 9, sin(a * TAU) * 4 + k)), (0, -.005, 0), e=.62, flat=.95, wob=lambda t, a: 1 + .035 * sin(a * TAU * 7 + t * 9), seg=32)
        tube(p, "#c98a3c", [(x, .053 + .006 * sin(i * 1.9), z) for i, (x, _, z) in enumerate(ring(0, 0, 0, .1, .066, 26))], .014, 7, True)
        blob(p, .096, .055, .062, lambda t, a: WHITE, (0, .05, 0), seg=18, n=9)
        for i, (x, z) in enumerate(sun(40, .97)):
            pip(p, RICE[i % 3], x * .094, .052 + .054 * sqrt(max(0, 1 - x * x - z * z)), z * .06, .014, .008, (0, i * 67, x * -40))
        for i, (x, z) in enumerate(sun(13, .8)):
            c = [GREEN, "#e8862e", "#2b1a1c", LEAF, "#2b1a1c"][i % 5]
            pip(p, c, x * .09, .062 + .054 * sqrt(1 - x * x - z * z), z * .056, .013 if c != "#2b1a1c" else .008, .006, (0, i * 50, 0))

def breads():
    # 미니버거: 아래부터 빵, 상추, 고기, 치즈, 토마토, 뚜껑
    crust = lambda t: shade([(0, "#c9782c"), (.35, "#dc9440"), (.72, "#eebb6c"), (1, "#f6dca4")], t)  # noqa: E731
    disc("dish_burger_0", .19, .05, lambda q, a: mix("#fbe6bc", "#d9a050", max(0, q * 3 - 2.1)), lambda h, a: crust(.95 - h * .5), at=(0, .062, 0), seg=32)

    def ruffle(u, v, r0, r1, y, amp, n):
        a, r = u * TAU, r0 + (r1 - r0) * v
        return r * cos(a), y + amp * v * v * sin(a * n) + .4 * amp * v * sin(a * (n * 2 + 1)) - .012 * v, r * sin(a)
    sheet("dish_burger_1", LEAF, lambda u, v: ruffle(u, v, .05, .248, .105, .022, 9), 80, 5, .008), sheet("dish_burger_1", "#a9cc62", lambda u, v: ruffle(u + .02, v, .15, .24, .1, .018, 8), 70, 3, .007)
    disc("dish_burger_2", .226, .07, lambda q, a: mix("#7a4428", "#4a281a", .5 + 1.4 * grain(q * 7 * cos(a * TAU), q * 7 * sin(a * TAU), 1)), lambda h, a: mix("#7a4428", "#3a1f16", .5 + 1.5 * grain(a * 30, h * 5, 2)), at=(0, .142, 0), seg=36, wob=lambda a: 1 + .02 * sin(5 * a) + .015 * sin(11 * a), soft=.4)

    def melt(u, v):
        x, z = (u - .5) * .43, (v - .5) * .43
        c, s = cos(.6), sin(.6)
        x, z = x * c - z * s, x * s + z * c
        d = sqrt(x * x + z * z)
        return x * (1 - max(0, d - .2) * .8), .182 - max(0, d - .205) * 1.0, z * (1 - max(0, d - .2) * .8)
    sheet("dish_burger_3", "#ffc02e", melt, 14, 14, .011)
    for i, (x, z) in enumerate(((-.1, .06), (.105, .055), (.0, -.1))):
        slice_red(f"dish_burger_4", .108, .022, (x, .193 + .003 * i, z), (4 * i - 4, 0, 5 - 5 * i))
    for i, (x, z) in enumerate(((-.06, .1), (.1, .09))):
        tube("dish_burger_4", "#e6cfe0" if i else "#fff6f6", ring(x, .212, z, .075, .07, 22), .008, 6, True)
    blob("dish_burger_5", .202, .118, .202, lambda t, a: shade([(0, "#c06a22"), (.2, "#cf7f2e"), (.42, "#e5a24c"), (.56, "#f6d9a0"), (1, "#fbe6bc")], t + .05 * grain(a * 9, t * 6, 3)), (0, .222, 0), flat=.12, seg=36, n=20)
    for i, (x, z) in enumerate(sun(34, .8)):
        y = .222 + .119 * sqrt(1 - x * x - z * z)
        pip("dish_burger_5", ["#fff6dc", "#ffe9b4"][i % 2], x * .202, y, z * .202, .0125, .007, (0, i * 63, -x * 45))
    # 단호박 팬케이크와 시럽, 버터
    for k in (0, 1):
        disc(f"dish_pancake_{k}", .232, .05, lambda q, a, k=k: mix("#c9742a", "#e9a850", .3 + .9 * grain(q * 5 * cos(a * TAU), q * 5 * sin(a * TAU), k * 5) + max(0, q * 5 - 4.2)), lambda h, a: mix("#ffe0a0", "#d98f40", abs(h - .5) * 2 - .3), seg=36, soft=.45, wob=lambda a, k=k: 1 + .014 * sin(3 * a + k * 2), bulge=.004)

    def pool(a):
        return .175 + .02 * sin(3 * a + .6) + .016 * sin(5 * a + 1)
    disc("dish_syrup_0", 1, .012, lambda q, a: mix("#a8501a", "#e08a34", max(0, q * 1.5 - .7) + .2 * sin(a * TAU * 2)), wob=pool, seg=44, soft=.4)
    for a, long, w in ((.75, .1, .8), (1.25, .165, 1.1), (1.95, .07, .7), (2.35, .13, 1), (4.4, .09, .9), (5.6, .12, .8)):
        c, s = cos(a), sin(a)
        tube("dish_syrup_0", "#b8601e", [(q * c, y, q * s) for q, y in ((.165, .001), (.2, .002), (.224, -.002), (.238, -.014), (.243, -.036), (.245, -long * .7), (.244, -long))], [q * w for q in (.02, .018, .016, .014, .011, .012, .016)], 9)
    box("dish_syrup_0", .085, .036, .085, "#ffe89a", 0, .024, 0, .012, (0, 28, 0)), disc("dish_syrup_0", .066, .008, lambda q, a: "#ffeeb0", at=(.01, .009, .01), wob=lambda a: 1 + .1 * sin(3 * a), seg=20, n=2)


def slice_red(p, r, h, at, turn=(0, 0, 0)):
    """토마토 한 장."""
    def top(q, a):
        if q > .86:
            return "#c23520"
        if .3 < q < .74 and (a * 6) % 1 < .7:
            return "#f0904a"
        return "#e0553a"
    disc(p, r, h, top, lambda t, a: "#b83020", turn=turn, at=at, seg=30, n=7)


def sweets():
    # 케이크 한 조각: 뾰족한 끝부터 세 입. 자른 옆면에 켜가 보인다
    T, R = .98, .52

    def wedge(p, r0, r1, y, h, color, out=0.0):
        arc = [-T / 2 + T * i / 9 for i in range(10)]
        pts = [(r1 + out) * 1.0 * v for v in ()] or [(cos(t) * (r1 + out), -sin(t) * (r1 + out)) for t in arc] + ([(cos(t) * r0, -sin(t) * r0) for t in arc[::-1]] if r0 else [(0, 0)])
        c, s = cos(.62), sin(.62)
        prism(p, color, [((x - .31) * c + z * s, -(x - .31) * s + z * c) for x, z in pts], h, (0, y + h / 2, 0), soft=.0015)

    def spot(r, t):
        c, s = cos(.62), sin(.62)
        x, z = cos(t) * r - .31, -sin(t) * r
        return x * c + z * s, -x * s + z * c
    bites = ((0, .2), (.201, .37), (.371, R))
    for k, (a, b) in enumerate(bites):
        p, y = f"dish_choco_{k}", .032
        for h, c in ((.062, "#5c3322"), (.016, "#ecd2ae"), (.058, "#6b3c28"), (.016, "#ecd2ae"), (.05, "#5c3322"), (.026, "#341a14")):
            wedge(p, a, b, y, h, c, .006 if c == "#341a14" else 0)
            if h > .04:
                for i in range(16):                          # 빵 속의 숨구멍
                    r = a + (b - a) * (.06 + .9 * ((i * .618 + h * 9) % 1))
                    x, z = spot(r, -T / 2 - .004 / max(r, .05))
                    ball(p, ["#43241a", "#7d4a34"][i % 2], x, y + h * (.12 + .76 * ((i * .3247 + h * 5) % 1)), z, .004 + .003 * (i % 3) / 2, .004, .004, seg=6)
            y += h
        if k == 2:
            for i in range(9):                               # 바깥으로 흘러내린 초코
                t, long = -T / 2 + T * (i + .5) / 9, .05 + .05 * ((i * 4) % 9) / 9
                x, z = spot(R + .008, t)
                tube(p, "#341a14", [(x, y - .008, z), (x, y - .03, z), (x, y - long - .02, z)], [.02, .015, .018], 7)
        for i in range(7):
            r, t = a + (b - a) * (.2 + .7 * ((i * 3) % 7) / 7), (-.4 + .8 * ((i * 5) % 7) / 7) * T * .9
            x, z = spot(r, t)
            pip(p, ["#8a5236", "#c98f5c"][i % 2], x, y + .002, z, .011, .004, (0, 50 * i, 0))
        p, y = f"dish_cheesecake_{k}", .032
        for h, c in ((.026, "#a8662c"), (.164, "#ffe9b8"), (.012, "#f0c070"), (.014, "#dc9440")):
            wedge(p, a, b, y, h, c)
            if h == .026:
                for i in range(16):
                    r = a + (b - a) * (.08 + .88 * i / 16)
                    x, z = spot(r, -T / 2 - .003 / max(r, .05))
                    ball(p, ["#8a5220", "#d9a050", "#98602a"][i % 3], x, y + h * (.25 + .5 * (i % 2)), z, .009, .008, .006, seg=6)
            y += h
        if k == 1:
            x, z = spot(.3, 0)
            disc(p, 1, .012, lambda q, a: mix("#a82c44", "#d8506a", max(0, q * 1.6 - .8)), at=(x, y + .003, z), wob=lambda a: .085 + .022 * sin(3 * a) + .012 * sin(5 * a), seg=30)
            for i, (u, w) in enumerate(((-.03, .02), (.035, .012), (.0, -.035))):
                ball(p, ["#3e4370", "#c9304a", "#3e4370"][i], x + u, y + .026, z + w, .026, seg=12)
    # 짜 올린 크림과 체리
    p = "dish_swirl_0"
    for i, (r, y) in enumerate(((.05, .012), (.04, .03), (.028, .046), (.014, .06))):
        tube(p, ["#ffffff", "#fff6e6"][i % 2], [(x, y + .006 * q / 16, z) for q, (x, _, z) in enumerate(ring(0, 0, 0, r * .62, r * .62, 16))], [r * .42 * (1 + .16 * (q % 2)) for q in range(16)], 7, True)
    blob(p, .024, .023, .024, lambda t, a: mix("#c02840", "#ff9aa4", max(0, 1 - abs(t - .25) * 8) * max(0, 1 - abs(a - .3) * 8)), (0, .082, 0), seg=14, n=9), tube(p, "#6b7a34", [(0, .1, 0), (.012, .125, .004), (.03, .138, .006)], [.003, .0025, .003], 5)
    # 경단: 카스텔라 가루를 묻힌 것, 고구마, 흑임자
    for k, (c, d, e) in enumerate((("#f6c050", "#ffe08a", "#d9962e"), ("#fff3d4", "#ffffff", "#ecd2a0"), ("#e8a44a", "#ffd078", "#b8702a"))):
        p = f"dish_ball_{k}"
        blob(p, .072, .068, .072, lambda t, a, c=c, e=e: mix(c, e, max(0, t * 1.3 - .5)), seg=18, n=12)
        for i in range(84):
            y = 1 - 1.75 * (i + .5) / 84
            r = sqrt(1 - y * y)
            ball(p, [d, c, e][i % 3] if k != 1 or i % 6 else "#5a3a2a", .069 * r * cos(i * 2.4), .065 * y, .069 * r * sin(i * 2.4), .0105, .0065, .009, (0, 40 * i, 0), 6)
    # 팥빙수
    snow = lambda t, a: mix("#ffffff", "#cfe2f0", .25 + .8 * grain(cos(a * TAU) * 4, t * 9, sin(a * TAU) * 4) + .3 * t)  # noqa: E731
    blob("dish_bingsu_0", .262, .19, .262, snow, (0, .19, 0), flat=.4, wob=lambda t, a: 1 + .03 * sin(a * TAU * 6 + t * 12), seg=36, n=20)
    blob("dish_bingsu_1", .185, .15, .185, snow, (0, .275, 0), flat=.3, wob=lambda t, a: 1 + .035 * sin(a * TAU * 5 + t * 14), seg=30, n=16)
    for i, (x, z) in enumerate(sun(70, .98)):
        y = sqrt(1 - x * x - z * z)
        ball("dish_bingsu_0", ["#ffffff", "#e6f0f8", "#f6fafc"][i % 3], x * .257, .19 + .185 * y, z * .257, .03, .008, .021, (0, 40 * i, 20 * sin(i)), 6)
        if i % 2:
            ball("dish_bingsu_1", ["#ffffff", "#e6f0f8"][i % 4 // 2], x * .181, .275 + .146 * y, z * .181, .026, .008, .018, (0, 40 * i, 20 * sin(i)), 6)
    blob("dish_bingsu_2", .125, .06, .125, lambda t, a: mix("#6b2430", "#4a1822", .5 + grain(a * 9, t * 9, 1)), (0, .4, 0), flat=.4, seg=22, n=12)
    for i, (x, z) in enumerate(sun(44, 1.04)):
        y = .4 + .062 * sqrt(max(0, 1.1 - x * x - z * z))
        ball("dish_bingsu_2", ["#8d3a44", "#6b2a34", "#a34a50"][i % 3], x * .125, y, z * .125, .026, .018, .019, (0, 70 * i, 0), 9), ball("dish_bingsu_2", "#f0c4c0", x * .125 - .004, y + .0165, z * .125 - .004, .006, .003, .004, seg=6)
    for i in range(7):
        a = i * .9
        prism("dish_bingsu_2", "#fbe9c8", [(.026 * cos(q * .7), .013 * sin(q * .7)) for q in range(9)], .005, (.06 * cos(a), .465 - .01 * (i % 2), .06 * sin(a)), (18, 60 * i, 14))
    for k, (c, d) in enumerate((("#f6d9a0", "#d9a860"), ("#7f9f58", "#56753a"))):
        p = f"dish_injeolmi_{k}"
        box(p, .066, .05, .06, c, 0, 0, 0, .016)
        for i in range(26):
            a, q = i * 2.4, sqrt((i + .5) / 26)
            ball(p, [d, c, CREAM][i % 3], .031 * q * cos(a) * 1.05, .025, .028 * q * sin(a) * 1.05, .005, .003, .004, seg=6)
    # 쿠키
    for k in (0, 1):
        def bake_(q, a, k=k):
            crack = max(0, 1 - abs(grain(q * 2.4 * cos(a * TAU), q * 2.4 * sin(a * TAU), k * 7 + 2)) * 11)
            return mix(mix("#f0c078", "#c9843c", max(0, q * 2.4 - 1.3) + .3 * grain(q * 9 * cos(a * TAU), q * 9 * sin(a * TAU), k)), "#a8662c", crack * .7)
        disc(f"dish_cookie_{k}", .125, .034, bake_, lambda h, a: mix("#d99a50", "#a8662c", .8 - h), bulge=.012, wob=lambda a, k=k: 1 + .03 * sin(4 * a + k) + .025 * sin(7 * a), seg=34, n=8, soft=.45)
        for i, (x, z) in enumerate(sun(7, .105)):
            ball(f"dish_cookie_{k}", ["#a02438", "#c43a4c", "#7c1c30"][(i + k) % 3], x, .024, z, .019, .012, .015, (0, 60 * i, 0), 9)
        for i, (x, z) in enumerate(sun(6, .1, .03)):
            pip(f"dish_cookie_{k}", "#fff0d0", z, .029, x, .016, .005, (0, 80 * i, 12))
    # 화채의 얼음
    box("dish_icecube_0", .072, .068, .072, "#e2f0fa", 0, 0, 0, .014), box("dish_icecube_0", .046, .07, .046, "#ffffff", 0, .001, 0, .012)


def rounds():
    # 전: 가장자리가 바삭하게 탄 둥근 부침
    disc("dish_jeon_0", .31, .036, lambda q, a: mix(mix("#ffd070", "#e0963a", .35 + 1.3 * grain(q * 5 * cos(a * TAU), q * 5 * sin(a * TAU), 3)), "#8a4a1c", max(0, q * 7 - 6.0) + max(0, 1.7 * grain(q * 9 * cos(a * TAU), q * 9 * sin(a * TAU), 8) - .55)), lambda h, a: mix("#c07a2c", "#7a4018", .5 + grain(a * 40, h, 1)),
             at=(0, .052, 0), wob=lambda a: 1 + .018 * sin(7 * a) + .014 * sin(13 * a + 1) + .012 * sin(23 * a), seg=64, n=14, soft=.4)
    # 타르트 틀: 물결 진 테두리
    disc("dish_tart_0", .285, .07, lambda q, a: "#d9a050", lambda h, a: mix("#e0a656", "#a8662c", .5 + .5 * cos(a * TAU * 32) + (.4 - h) * .8), at=(0, .068, 0), wob=lambda a: 1 + .016 * cos(a * 32), seg=128, n=3, soft=.1)
    tube("dish_tart_0", "#e7ae5c", ring(0, .108, 0, .298, .298, 128), [.022 + .006 * cos(i * pi / 2) for i in range(128)], 7, True)


def fried():
    for k in (0, 1):
        # 탕수육: 길쭉한 찹쌀 튀김
        p = f"dish_tangsu_{k}"
        blob(p, .098, .045, .05, lambda t, a, k=k: mix("#ffe0a0", "#d98f3a", .3 + 1.5 * grain(cos(a * TAU) * 4, t * 6, sin(a * TAU) * 4 + k * 5) + .35 * t), e=.86, wob=lambda t, a, k=k: 1 + .08 * sin(a * TAU * 4 + t * 9 + k * 2) + .05 * sin(a * TAU * 7 - t * 13), seg=26, n=14)
        for i in range(12):
            y = .92 - .1 * i
            r = sqrt(max(0, 1 - y * y))
            ball(p, ["#fff0c8", "#f0b860"][i % 2], .097 * r * cos(i * 2.4), .045 * y, .05 * r * sin(i * 2.4), .012, .01, .011, seg=7)


def bowls():
    # 밥 한 덩이
    blob("dish_mound_0", .168, .11, .15, lambda t, a: WHITE, (0, 0, 0), flat=.25, seg=22, n=12)
    for i, (x, z) in enumerate(sun(190, .985)):
        y = sqrt(max(0, 1 - x * x - z * z))
        pip("dish_mound_0", RICE[i % 3], x * .168, .11 * y, z * .15, .017, .0092, (0, i * 71, -x * 50))
    # 면 타래: 바깥에서 안으로 네 겹. 물드는 색은 cafe/looks.py에 있다
    for k, (r, y, n) in enumerate(((.205, .066, 7), (.16, .098, 6), (.112, .13, 5), (.064, .152, 4))):
        for i in range(n):
            r1, w = r - .035 + .07 * i / max(1, n - 1), i * 1.7 + k
            pts = []
            for q in range(44):
                a = TAU * q / 44
                pts.append((r1 * (1 + .05 * sin(3 * a + w)) * cos(a + w), y + .017 * sin(2 * a + w * 1.3) + .011 * sin(5 * a + w) - .5 * abs(r1 - r) * .5, r1 * (1 + .05 * sin(3 * a + w)) * sin(a + w)))
            tube(f"dish_coil_{k}", ["#ffffff", "#f3e8d0", "#fffaf0"][(i + k) % 3], pts, .0112, 6, True)
    # 국물에 뿌리는 고명: 깨, 송송 썬 파와 고추, 후추와 파슬리
    for k, kinds in enumerate(((("#fff0c8", .011, .006), ("#3a2a2c", .009, .005), ("#fff0c8", .011, .006)), ((LEAF, .013, .006), ("#d2452b", .013, .005), (LIME, .012, .006), ("#3f6b34", .011, .005)), ((LEAF, .01, .004), ("#5a3f34", .006, .0045), (GREEN, .009, .004)))):
        for i, (x, z) in enumerate(sun((24, 26, 30)[k], .15)):
            c, long, wide = kinds[i % len(kinds)]
            pip(f"dish_fleck_{k}", c, x + .012 * sin(i * 5), .004, z + .012 * cos(i * 7), long, wide, (0, i * 71, 0))
    # 샐러드: 로메인, 크루통, 얇게 깎은 치즈
    for k in (0, 1):
        p = f"dish_romaine_{k}"
        sheet(p, ["#93c25a", "#76ab4c"][k], lambda u, v, k=k: (-.1 + .21 * u, .03 * sin(u * pi) + abs(v - .5) * .06 + .009 * abs(v - .5) * 2 * sin(u * 24 + v * 7 + k), (v - .5) * .15 * sin(pi * min(1, u * .8 + .16)) ** .6 * (1 + .045 * sin(u * 22 + k))), 22, 8, .006)
        tube(p, "#e9f0c0", [(-.11, .0, 0), (-.03, .024, 0), (.04, .034, 0), (.1, .012, 0)], [.014, .011, .007, .002], 7, flat=.6)
        for u in (.25, .42, .58, .74):
            for s in (-1, 1):
                x = -.1 + .21 * u
                tube(p, "#c5dc90", [(x, .032 * sin(u * pi) + .005, 0), (x + .025, .032 * sin(u * pi) + .022, s * .045)], [.004, .0015], 4)
        box(f"dish_crouton_{k}", .056, .05, .054, "#e0a850", 0, 0, 0, .008), box(f"dish_crouton_{k}", .04, .052, .04, "#f6d08a", 0, .001, 0, .006)
        for i in range(6):
            ball(f"dish_crouton_{k}", "#b8702c", .02 * cos(i * 2.4), .0265, .02 * sin(i * 2.4), .006, .003, .005, seg=6)
        sheet(f"dish_parm_{k}", "#fff0c0", lambda u, v, k=k: ((u - .5) * .09, .014 * sin(u * 4 + k), (v - .5) * .045 * (1 - .4 * u)), 6, 2, .005)


for make in (rolls, breads, sweets, rounds, fried, bowls):
    make()
bake(sys.argv[-1])
