"""재료 48가지의 모형. 재료마다 통째(이름_w), 썬 조각 둘(이름_0, 이름_1), 고기는 익히기 전 조각(이름_r)을 만든다.

혼자 돌리지 않고 build.sh가 넷을 한꺼번에 돌린다.
통째 모양은 x -0.46~0.40에 눕히고 도마 바닥을 y=0으로 둔다. 열두 번 썰리는 자리마다 단면을 넣어 두어서, 오른쪽부터 지우면 썬 것처럼 보인다.
조각은 (0,0,0)에 눕혀 둔다. 색은 꼭짓점에 칠해 재료 하나가 덩어리 하나가 되게 한다.
"""
import sys
from math import cos, pi, radians, sin, sqrt
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tools import *  # noqa: E402,F403
from mathutils import Matrix, Vector
from tools import AT, CREAM, CUTS, DARK, GREEN, LEAF, LIME, ROUGH, WHITE, X0, X1, bake, ball, block, box, coin, disc, egg, faces, grain, leaf, loaf, mix, moon, pair, prism, ring, row, shade, sheet, start, tube, turned  # noqa: E402

start()
ROUGH.update(tofu=.0012, tofu_w=.0025, salmon_w=.002, whitefish_w=.002, cheese=.0012, cheese_w=.003, watermelon_w=.002, watermelon=.001, egg=.001, cucumber_w=.002, tomato_w=.002)


# ---------- 뿌리와 열매 ----------
def roots():
    # 당근: 끝이 가늘고 마디 줄이 파였다
    def ridge(u):
        return max(0, sin(u * 74 + 3 * sin(u * 23))) ** 6
    loaf("carrot_w", X0 + .05, X1, lambda u: tuple([.098 * min(1, (u * 14 + .25)) ** .5 * (1 - .42 * u ** 1.4) * (1 if u < .97 else .7)] * 2), lambda u, a: mix("#e88a34", "#b8561c", .3 * ridge(u) + .35 + .7 * grain(u * 9, a * 14, 1)),
         [(1, .94, "#d06f22"), (.94, 0, lambda a, k, x: shade([(0, "#ffd873"), (.34, "#f9bc4c"), (.44, "#e88a34"), (.56, "#f09a48"), (1, "#e07f2c")], k + .05 * cos(a * 6.283 * 9)), 6)],
         y=lambda u: .098 * (1 - .42 * u ** 1.4), wob=lambda u, a: 1 - .05 * ridge(u) * (.6 + .4 * sin(a * 3)), rings=40)
    for i in range(9):
        a = i * .7
        tube("carrot_w", [GREEN, LEAF, LIME][i % 3], [(X0 + .06, .095, 0), (X0 + .0, .1 + .03 * sin(a), .02 * cos(a)), (X0 - .07, .11 + .07 * sin(a), .07 * cos(a))], [.011, .007, .01], 6)
    pair("carrot", lambda p, k: disc(p, .076, .03, lambda q, a: shade([(0, "#ffd873"), (.34, "#f9bc4c"), (.46, "#e07f2c"), (.6, "#f09a48"), (1, "#e88a34")], q + .06 * cos(a * 6.283 * 8)), lambda h, a: "#c9641f", (1, .93 + .07 * k), n=6, seg=24))
    pair("carrot_s", lambda p, k: [box(p, .13, .02, .02, ["#e07f2c", "#ee9544"][(i + k) % 2], .01 * i, .004 * i, -.024 + .024 * i, .005, (0, 9 * i - 9 + 12 * k, 0)) for i in range(3)])
    # 무: 위는 푸르고 아래로 갈수록 희다
    loaf("radish_w", X0 + .04, X1, lambda u: tuple([.135 * min(1, u * 9 + .3) ** .5 * (1 - .1 * u)] * 2), lambda u, a: mix(shade([(0, "#8ab05a"), (.14, LIME), (.3, "#dfe8b0"), (.44, WHITE), (1, WHITE)], u + .05 * grain(a * 9, u * 5, 2)), "#d9cba6", .5 * max(0, sin(u * 90 + 4 * sin(a * 9))) ** 8),
         [(1, .94, "#e6d6b4"), (.94, .87, "#ffffff"), (.87, 0, lambda a, k, x: mix(WHITE, "#efe4c8", .8 * max(0, cos(a * 6.283 * 14)) * k), 4)], y=.125, rings=32)
    for i in range(6):
        a = i * 1.05
        leaf("radish_w", [GREEN, LEAF][i % 2], "#dfe8b0", X0 + .03, .13, .03 * cos(a), .12, .06, pi + .5 * cos(a), .05 + .03 * sin(a))
    pair("radish", lambda p, k: [prism(p, "#e6d6b4", moon(.088, .15, pi / 2 + .25, 6) + [(0, 0)], .024, (-.035, 0, -.035)), prism(p, "#ffffff", moon(.08, .17, pi / 2 + .23, 6) + [(.004, .004)], .028, (-.035, 0, -.035))] if k else [box(p, .105, .026, .09, WHITE, 0, 0, 0, .007), box(p, .08, .029, .066, "#ffffff", 0, 0, 0, .004)])
    # 감자: 눈이 파인 울퉁불퉁한 껍질
    for n, (a, b) in enumerate(row(2, .012)):
        loaf("potato_w", a, b, egg(.135 - .012 * n, .115, 2.4), lambda u, a: mix("#cf9a5a", "#99652f", .42 + .9 * grain(u * 5, a * 8, 3)),
             [(1, .95, "#a56c38"), (.95, .86, "#ecbc6c"), (.86, 0, lambda a, k, x: shade([(0, WHITE), (.6, CREAM), (1, "#f6d98a")], k), 4)], wob=lambda u, a: 1 + .05 * sin(3 * a + 5 * u) + .03 * sin(9 * u))
        for i in range(9):
            u, q = .16 + .7 * ((i * 5) % 9) / 9, .35 + 2.4 * ((i * 4) % 9) / 9
            r = .13 * max(0, 1 - abs(2 * u - 1) ** 2.4) ** .5
            ball("potato_w", "#6b4322", a + (b - a) * u, .103 + r * .86 * sin(q), r * .97 * cos(q), .011, .006, .007, (0, 40 * i, 0), 7)
    pair("potato", lambda p, k: [box(p, .098, .07, .088, "#ffdf94", 0, .018, 0, .02), box(p, .08, .074, .068, CREAM, 0, .018, 0, .02)] + ([box(p, .09, .014, .09, "#b5763f", 0, -.016, 0, .006)] if k else []))
    # 고구마와 자색고구마
    for name, skin, skin2, rim, flesh, core in (("goguma", "#a03a48", "#7c3440", "#e9a94e", "#f6c56a", CREAM), ("purple", "#5a3450", "#43283c", "#9c8fa4", "#7a4a8a", "#6a3a7a")):
        for n, (a, b) in enumerate(((X0, X1 - .02),)):
            loaf(name + "_w", a, b, lambda u: tuple(r * max(0, 1 - abs(2 * u - 1) ** 2.0) ** .62 for r in (.135, .118)), lambda u, a, s=skin, t=skin2: mix(s, t, .35 + 1.1 * grain(u * 5, a * 17, 4)),
                 [(1, .94, skin2), (.94, .84, rim), (.84, 0, lambda a, k, x, f=flesh, c=core: shade([(0, c), (.45, f), (1, f)], k + .08 * cos(a * 6.283 * 7)), 5)], wob=lambda u, a: 1 + .05 * sin(2 * a + 7 * u), z=lambda u: .02 * sin(u * 6))

        def chunk(p, k, s=skin, f=flesh, c=core, r=rim):
            pts = moon(.082, 0, pi, 9, w=.95)
            prism(p, s, pts, .05, (0, .008, -.034), (0, 0, 0))
            prism(p, r, moon(.075, .02, pi - .02, 9, w=.95), .053, (0, .008, -.032))
            prism(p, f, moon(.066, .04, pi - .04, 9, w=.95), .056, (0, .008, -.030))
        pair(name, chunk)
    # 단호박 반 통: 골이 진 초록 껍질, 속은 주황, 가운데는 비었다
    def gourd(u, a):
        g = abs(cos(a * 6.283 * 5.5)) ** 5                    # 골에서 1
        return mix(mix(DARK, "#24482c", .5 + grain(u * 7, a * 20, 5)), "#a9bf74", max(0, min(1, g * .9 + 1.4 * grain(u * 13, a * 40, 6) - .42)))
    loaf("squash_w", X0 + .03, X1 - .01, lambda u: tuple(r * max(0, 1 - abs(2 * u - 1) ** 2.6) ** .5 for r in (.2, .23)), gourd,
         [(1, .955, DARK), (.955, .91, LIME), (.91, .55, lambda a, k, x: shade([(.5, "#d9691c"), (.66, "#ee8a2e"), (.8, "#f6a63a"), (1, "#f9c45a")], k + .03 * grain(a * 30, k * 9, 1)), 5), (.55, .42, "#f6b13a"), (.42, 0, lambda a, k, x: mix("#c9641f", "#8a3f1c", .5 + grain(a * 40, k * 14, x * 9)), 3)],
         y=.0, wob=lambda u, a: 1 - .085 * abs(cos(a * 5.5)) ** 3 if sin(a) > -.01 else 1, flat=.012, seg=52, rings=30,
         spots=[(.34, q, .013, CREAM) for q in (.4, .85, 1.3, 1.75, 2.2, 2.7)] + [(.2, q, .012, WHITE) for q in (.7, 1.5, 2.3)])
    tube("squash_w", "#a98a4a", [(X0 + .05, .08, 0), (X0 + .0, .1, 0), (X0 - .04, .13, .01)], [.03, .022, .028], 8)
    pair("squash", lambda p, k: [box(p, .108, .066, .09, "#ee8a2e", 0, .018, 0, .02), box(p, .111, .02, .093, DARK, 0, -.014, 0, .009), box(p, .109, .007, .0915, LIME, 0, -.0025, 0, .003), box(p, .088, .012, .06, "#f9b84a", 0, .0485, .006 * (1 - 2 * k), .006)])
    # 애호박과 오이, 가지
    loaf("zucchini_w", X0 + .02, X1, lambda u: tuple([(.082 + .014 * u) * max(0, 1 - max(0, 2 * u - 1) ** 9) ** .5 * min(1, u * 12 + .45) ** .5] * 2), lambda u, a: mix("#7fa84c", "#c5d98c", .45 + .45 * sin(a * 6.283 * 8) + 1.0 * grain(u * 7, a * 11, 7)),
         [(1, .92, LEAF), (.92, .84, LIME), (.84, 0, lambda a, k, x: shade([(0, "#e6e6a8"), (.4, "#f3efc4"), (1, "#f8f6d8")], k), 4)], y=.09, spots=[(.42, 2 * pi * i / 6, .0085, "#dfe8b0") for i in range(6)])
    turned("zucchini_w", GREEN, [(0, .03), (.032, .03), (.05, 0), (0, 0)], X0 + .028, .09, 0, (0, 0, 90), 8)
    pair("zucchini", lambda p, k: [coin(p, [(.08, LEAF), (.073, "#dfe8b0"), (.062, "#f3efc4")], .028)] + [ball(p, "#c5d98c", .036 * cos(i * 1.05), .015, .036 * sin(i * 1.05), .009, .004, .006, (0, -60 * i, 0), 6) for i in range(6)] if not k else
         [prism(p, LEAF, moon(.084, 0, pi, 9), .028, (0, 0, -.03)), prism(p, "#dfe8b0", moon(.076, .03, pi - .03, 9), .031, (0, 0, -.029)), prism(p, "#f3efc4", moon(.062, .05, pi - .05, 9), .034, (0, 0, -.027))])
    pair("zucchini_s", lambda p, k: [box(p, .13, .02, .02, ["#dfe8b0", LIME, "#f3efc4"][(i + k) % 3], .008 * i, .004 * i, -.024 + .024 * i, .005, (0, 9 * i - 9 + 12 * k, 0)) for i in range(3)])
    loaf("cucumber_w", X0, X1 - .01, lambda u: tuple([.074 * max(0, 1 - abs(2 * u - 1) ** 8) ** .5] * 2), lambda u, a: mix("#2f5a34", "#6f9a4c", max(0, sin(a * 6.283 * 7)) ** 3 * .8 + .8 * grain(u * 9, a * 20, 8)), [(1, .9, "#2f5a34"), (.9, .8, LIME), (.8, 0, lambda a, k, x: shade([(0, "#f3f2cc"), (.5, "#dfe8b0"), (.62, "#c5d98c"), (1, "#e6edc0")], k), 5)], y=.072,
         z=lambda u: .03 * sin(u * pi), spots=[(.4, 2 * pi * i / 5, .009, WHITE) for i in range(5)])
    for i in range(34):
        u, a = .06 + .88 * ((i * 13) % 34) / 34, .3 + 2.6 * ((i * 7) % 11) / 11
        x = X0 + (X1 - .01 - X0) * u
        ball("cucumber_w", LIME, x, .072 + .075 * sin(a), .03 * sin(u * pi) + .075 * cos(a), .007, seg=6)
    pair("cucumber", lambda p, k: [coin(p, [(.072, "#2f5a34"), (.063, LIME), (.056, "#dfe8b0")], .024)] + [ball(p, WHITE, .03 * cos(i * 1.26 + k), .013, .03 * sin(i * 1.26 + k), .012, .004, .006, (0, -72 * i, 0), 6) for i in range(5)])
    loaf("eggplant_w", X0 + .07, X1, lambda u: tuple([(.06 + .055 * u ** .8) * max(0, 1 - max(0, 2 * u - 1) ** 7) ** .5] * 2), lambda u, a: mix("#38213f", "#8d82a0", max(0, 1 - abs(a - .22) * 14) * min(1, 5 * u * (1 - u)) * .8 + .15 * grain(u * 6, a * 9, 9)), [(1, .93, "#3a2444"), (.93, .84, "#9c8fa4"), (.84, 0, lambda a, k, x: mix(WHITE, "#e6d6a0", .5 + 1.2 * grain(k * 5, a * 9, x * 9)), 4)], y=lambda u: .06 + .05 * u ** .8,
         spots=[(.45, 2 * pi * i / 7, .008, "#dca878") for i in range(7)])
    turned("eggplant_w", GREEN, [(0, .06), (.02, .06), (.03, .035), (.066, -.02), (.05, -.05), (0, -.05)], X0 + .08, .064, 0, (0, 0, 90), 9)
    tube("eggplant_w", "#6f9a4c", [(X0 + .04, .065, 0), (X0 - .02, .085, .01)], [.018, .02], 7)
    pair("eggplant", lambda p, k: [coin(p, [(.08, "#3a2444"), (.072, WHITE), (.05, CREAM)], .028)] + [ball(p, "#c48a4c", .036 * cos(i * .9), .015, .036 * sin(i * .9), .007, .004, .005, seg=6) for i in range(7)])
    # 바나나
    loaf("banana_w", X0 + .03, X1 - .02, lambda u: tuple([.082 * max(0, 1 - abs(2 * u - 1) ** 3.4) ** .5] * 2), lambda u, a: "#7a4c26" if u < .045 or u > .965 else mix(mix("#ffd45e", "#e9a02e", max(0, cos(a * 6.283 * 5)) ** 4 * .7), "#8a5a2c", max(0, 2.6 * grain(u * 24, a * 16, 10) - 1.0)), [(1, .87, "#f6b13a"), (.87, .8, WHITE), (.8, .3, CREAM), (.3, 0, "#ecbc6c")],
         y=.08, z=lambda u: .09 * sin(u * pi) - .06, spots=[(.17, 2 * pi * i / 3, .008, "#8a5a2c") for i in range(3)])
    pair("banana", lambda p, k: [disc(p, .07, .034, lambda q, a: shade([(0, "#d9a250"), (.3 + .1 * cos(a * 18.85), "#f6d98a"), (.55, CREAM), (1, "#fff0c4")], q), lambda h, a: "#ecc87a", n=6, seg=24)] + [ball(p, "#8a5a2c", .013 * cos(i * 2.1), .018, .013 * sin(i * 2.1), .005, .004, .005, seg=6) for i in range(3)])
    # 생강
    loaf("ginger_w", X0 + .06, X1 - .06, egg(.085, .06, 3), lambda u, a: mix("#e2b684", "#a56c38", max(0, sin(u * 46)) ** 10 * .9 + .3 + .8 * grain(u * 9, a * 9, 11)), [(1, .93, "#b5763f"), (.93, 0, lambda a, k, x: shade([(0, CREAM), (.6, "#f9e29a"), (1, "#ecc46c")], k + .1 * grain(a * 30, k * 20, 1)), 4)], wob=lambda u, a: 1 + .13 * sin(u * 17) + .06 * sin(3 * a))
    for x, z, y, r in ((-.24, .09, .05, .055), (.02, -.1, .05, .06), (.2, .08, .05, .045), (-.1, .1, .06, .035)):
        ball("ginger_w", "#dca878", x, y, z, r * 1.1, r * .85, r, seg=12)
        ball("ginger_w", "#c48a4c", x, y, z + (r * .75 if z > 0 else -r * .75), r * .55, r * .5, r * .4, seg=10)
    pair("ginger", lambda p, k: disc(p, .062, .02, lambda q, a: shade([(0, "#fff3c4"), (.62, "#f9e29a"), (.7, "#e9bc5c"), (.8, "#f6d98a"), (1, "#c98f4c")], q), lambda h, a: "#a56c38", (1.15, .82), seg=20, n=6, wob=lambda a: 1 + .07 * sin(3 * a + k) + .04 * sin(5 * a)))
    # 양파: 엎은 반쪽 둘
    for a, b in row(2, .015):
        loaf("onion_w", a, b, lambda u: tuple(r * max(0, 1 - abs(2 * u - 1) ** 2.1) ** .5 for r in (.18, .17)), lambda u, a: mix(mix("#fffaf0", "#d9c08a", .75 * abs(sin(a * 6.283 * 13)) ** 7 + .3 * grain(u * 5, a * 9, 12)), "#b98a4c", max(0, abs(2 * u - 1) * 5 - 4.1)),
             [(1, .95, "#cfc3c8"), (.95, .78, "#ffffff"), (.78, .74, "#c5d98c"), (.74, .54, "#ffffff"), (.54, .5, "#c5d98c"), (.5, .26, "#ffffff"), (.26, 0, "#dfe8b0")], y=0, flat=.012)
        tube("onion_w", "#c48a4c", [(a + .02, .02, 0), (a - .012, .024, 0)], [.02, .012], 7)
    pair("onion", lambda p, k: [prism(p, c, moon(r, .1, pi - .1, 10, r - .017, w=1.1), .026 + .004 * n, (0, .002 * n, -.045)) for n, (r, c) in enumerate(((.1, "#ffffff"), (.076, "#ecdcb4"), (.052, "#ffffff")))])
    # 대파 두 대
    for z in (-.055, .055):
        loaf("scallion_w", X0, X1, lambda u: tuple([.046 - .004 * u] * 2), lambda u, a: mix(shade([(0, "#ffffff"), (.28, "#ffffff"), (.42, "#dfe8b0"), (.56, LIME), (.72, LEAF), (1, GREEN)], u), "#3f6b34", .35 * max(0, cos(a * 6.283 * 9)) * max(0, u * 1.6 - .5)), [(1, .86, LEAF), (.86, .7, "#dfe8b0"), (.7, .56, LIME), (.56, .4, "#dfe8b0"), (.4, 0, GREEN)], y=.044, z=z, seg=16)
        for i in range(6):
            a = i * 1.05
            tube("scallion_w", "#ecdcb4", [(X0 + .005, .044 + .02 * sin(a), z + .02 * cos(a)), (X0 - .05, .035 + .035 * sin(a), z + .04 * cos(a))], [.005, .003], 5)

    def spring(p, k, r=.05, h=.032):
        for n, (q, c) in enumerate(((r, [GREEN, LEAF][k]), (r * .64, [LEAF, LIME][k]))):
            turned(p, c, [(q * .74, h / 2), (q, h / 2 - .002), (q, .002 - h / 2), (q * .74, -h / 2), (q * .74, h / 2)], n * .004, 0, 0, (12 * k, 0, 0), 14)
            turned(p, "#dfe8b0" if n == 0 else WHITE, [(q * .72, h / 2 + .0015), (q * .9, h / 2 + .0015), (q * .9, h / 2 - .002), (q * .72, h / 2 - .002), (q * .72, h / 2 + .0015)], n * .004, 0, 0, (12 * k, 0, 0), 14)
    pair("scallion", spring)
    # 토마토
    for a, b in row(3, .008):
        loaf("tomato_w", a, b, lambda u: tuple(r * max(0, 1 - abs(2 * u - 1) ** 2.2) ** .5 for r in (.142, .122)), lambda u, a: mix(mix("#d8432a", "#a82c20", .35 * abs(cos(a * 6.283 * 2.5)) ** 4 + .5 * grain(u * 3, a * 5, 13)), "#ffb394", max(0, 1 - ((a - .2) / .05) ** 2 - ((u - .4) / .2) ** 2) * .9), [(1, .9, "#a03024"), (.9, .74, "#d2452b"), (.74, .3, lambda a, k, x: "#e8862e" if (a * 6) % 1 < .74 else "#d2452b", 2), (.3, 0, "#ee7a5a")],
             wob=lambda u, a: 1 + .025 * cos(5 * a), spots=[(.54, 2 * pi * (i + .33) / 8, .011, CREAM) for i in range(8)])
        for i in range(5):
            q = i * 1.257
            tube("tomato_w", GREEN, [(a + .012, .115, 0), (a + .014, .115 + .035 * sin(q), .035 * cos(q)), (a + .034, .115 + .065 * sin(q), .065 * cos(q))], [.009, .008, .003], 5)
    pair("tomato", lambda p, k: [prism(p, "#a03024", moon(.088, 0, pi, 10), .032, (0, 0, -.034)), prism(p, "#d2452b", moon(.08, .02, pi - .02, 10), .035, (0, 0, -.033))] + [prism(p, "#e07f2c", moon(.03, 0, 2 * pi, 7), .038, (.042 * cos(t), 0, -.028 + .044 * sin(t))) for t in (.5, 1.57, 2.64)]
         + [ball(p, CREAM, .043 * cos(t) + d, .019, -.026 + .045 * sin(t), .008, .004, .005, seg=6) for t in (.5, 1.57, 2.64) for d in (-.012, .012)])
    # 파프리카: 빨강과 노랑
    for n, (a, b) in enumerate(row(2, .012)):
        c, d, e = (("#d2452b", "#a03024", "#ee7a5a"), ("#f6b13a", "#e07f2c", "#ffd873"))[n]
        loaf("paprika_w", a, b, lambda u: tuple(r * min(1, u * 5 + .45) ** .5 * max(.12, 1 - max(0, 1.7 * u - .72) ** 4) ** .5 for r in (.14, .125)), lambda u, a, c=c, d=d, e=e: mix(mix(c, d, .8 * abs(cos(a * 6.283 * 2)) ** 5), e, max(0, 1 - ((a - .19) / .045) ** 2) * min(1, 4 * u * (1 - u))), [(1, .88, c), (.88, .8, e), (.8, 0, d)],
             wob=lambda u, a: 1 - .15 * abs(cos(a * 2)) ** 5, spots=[(.2, 1.0 * i, .012, CREAM) for i in range(6)])
        tube("paprika_w", GREEN, [(a + .03, .12, 0), (a - .005, .125, 0), (a - .03, .14, .012)], [.04, .017, .02], 8)
    pair("paprika", lambda p, k: [sheet(p, ["#d2452b", "#f6b13a"][k], lambda u, v: ((u - .5) * .15, .03 * sin(u * pi) - .008, (v - .5) * .04 + .03 * sin(u * pi)), 8, 2, .014), sheet(p, ["#ee7a5a", CREAM][k], lambda u, v: ((u - .5) * .14, .03 * sin(u * pi) - .0155, (v - .5) * .03 + .03 * sin(u * pi)), 8, 2, .01)])


# ---------- 과일 ----------
def fruit():
    # 수박: 세모꼴로 길게 자른 것
    lev = [(0, .15, "#2f5a34"), (.01, .166, "#2f5a34"), (.024, .172, "#9cbf62"), (.036, .168, WHITE), (.052, .158, "#f49a94"), (.064, .149, "#e8505a"), (.13, .099, "#e23b4a"), (.2, .046, "#d8303f"), (.25, .008, None)]
    for (y0, w0, c), (y1, w1, _) in zip(lev, lev[1:]):
        for s in (1, -1):
            for i in range(CUTS):
                q = [(AT[i], y0, s * w0), (AT[i + 1], y0, s * w0), (AT[i + 1], y1, s * w1), (AT[i], y1, s * w1)]
                faces("watermelon_w", c, [q if s > 0 else q[::-1]])
        for x in AT[1:]:
            faces("watermelon_w", c, [[(x - .0012, y0, w0), (x - .0012, y0, -w0), (x - .0012, y1, -w1), (x - .0012, y1, w1)]])
    faces("watermelon_w", "#e23b4a", [[(AT[i], .25, .008), (AT[i + 1], .25, .008), (AT[i + 1], .25, -.008), (AT[i], .25, -.008)] for i in range(CUTS)])
    for i in range(30):
        x, h = X0 + .03 + .8 * ((i * 11) % 30) / 30, .08 + .11 * ((i * 7) % 10) / 10
        for s in (1, -1):
            ball("watermelon_w", "#2c1c28", x, h, s * (.156 - (h - .055) * .759 + .002), .012, .008, .005, seg=6)
    for x in AT[1:]:
        for z, y in ((-.05, .1), (.05, .09), (0, .15), (.01, .08)):
            ball("watermelon_w", "#2c1c28!", x - .003, y, z, .004, .012, .007, seg=6)
    def melon(p, k):
        prism(p, "#2f5a34", [(-.085, .055), (.085, .055), (.08, .043), (-.08, .043)], .036)
        prism(p, WHITE, [(-.08, .043), (.08, .043), (.074, .03), (-.074, .03)], .036)
        prism(p, "#e23b4a", [(-.074, .03), (.074, .03), (.005, -.085), (-.005, -.085)], .037)
        for x, z in ((-.03, .012), (.03, .008), (0, -.028)):
            ball(p, "#2c1c28", x, .019, z, .006, .004, .01, seg=6)
    pair("watermelon", melon)
    for a, b in row(2, .02):
        loaf("peach_w", a, b, egg(.165, .15, 2.1), lambda u, a: shade([(0, "#fad79a"), (.35, "#f4b06a"), (.7, "#e4703f"), (1, "#cf4630")], 1.25 * max(0, 1 - ((a - .2) / .24) ** 2) * max(0, 1 - ((u - .36) / .42) ** 2) + .35 * grain(u * 9, a * 14, 14)), [(1, .95, "#e07f2c"), (.95, .42, lambda a, k, x: shade([(.4, "#ee8a56"), (.55, "#ffd98a"), (1, "#ffe6a6")], k), 4), (.42, .32, "#c9402c"), (.32, 0, lambda a, k, x: mix("#70423c", "#4c2c28", .5 + 1.5 * grain(a * 30, k * 12, x)), 2)],
             wob=lambda u, a: 1 - .08 * max(0, 1 - abs(a - 1.35) * 5))
        leaf("peach_w", LEAF, LIME, a + .02, .19, 0, .13, .06, 2.4, .02)
    pair("peach", lambda p, k: [prism(p, "#e07f2c", moon(.1, .25, pi - .25, 10, .05), .034, (0, 0, -.07)), prism(p, "#ffdf94", moon(.093, .28, pi - .28, 10, .052), .038, (0, 0, -.07)), prism(p, "#d2452b", moon(.058, .42, pi - .42, 8, .049), .04, (0, 0, -.07))])
    for a, b in row(3, .012):
        loaf("fruit_w", a, b, egg(.118, .105, 2.3), lambda u, a: mix("#a0703c", "#684022", .5 + 1.3 * grain(u * 16, a * 44, 15)), [(1, .95, "#70423c"), (.95, .32, lambda a, k, x: mix(shade([(.3, "#dfe8b0"), (.45, "#a9cc62"), (1, "#7fa84c")], k), "#dfe8b0", .5 * max(0, cos(a * 6.283 * 16))), 5), (.32, 0, WHITE)], spots=[(.48, 2 * pi * i / 10, .008, "#2c1c28") for i in range(10)])

    def kiwi(p, k):
        if k == 0:
            disc(p, .075, .028, lambda q, a: mix(shade([(0, WHITE), (.28, "#f3f2cc"), (.36, "#c5d98c"), (.5, "#9cc25a"), (.93, "#7fa84c"), (1, "#6b7a34")], q), "#dfe8b0", .6 * max(0, cos(a * 6.283 * 14)) * (.3 < q < .8)), lambda h, a: "#8a5a2c", seg=28, n=8)
            for i in range(10):
                ball(p, "#2c1c28", .034 * cos(i * .628), .015, .034 * sin(i * .628), .007, .004, .004, (0, -36 * i, 0), 6)
        else:
            for x, z in ((-.034, .012), (.034, .02), (.0, -.034)):
                ball(p, "#3e4370", x, .016, z, .036, .033, .036, seg=12)
                coin(p, [(.012, "#2b2c50")], .004, at=(x, .05, z), seg=7)
    pair("fruit", kiwi)

    def berries(p, k):
        for i, (x, z) in enumerate(((-.03, .015), (.032, .022), (.002, -.03))):
            ball(p, ["#a03024", "#7c3440", "#b8304a"][(i + k) % 3], x, .008, z, .033, .024, .026, (0, 50 * i, 0), 10)
            tube(p, "#e07f2c", [(x - .015, .031, z), (x + .012, .032, z + .004)], [.003, .003], 4)
    pair("cranberry", berries)

    def beans(p, k):
        for i in range(5):
            a = i * 1.257 + k
            ball(p, ["#7c3440", "#6b2a34", "#8d3a44"][i % 3], .042 * cos(a), .004 + .012 * (i % 2), .038 * sin(a), .03, .02, .021, (0, 70 * i, 0), 10)
            ball(p, WHITE, .042 * cos(a), .023 + .012 * (i % 2), .038 * sin(a), .009, .003, .004, (0, 70 * i, 0), 6)
    pair("redbean", beans)

    # 견과: 호두와 아몬드
    def walnut(p, x, y, z, s=1.0, turn=0):
        for side_ in (-1, 1):
            for i in range(4):
                ball(p, ["#b5763f", "#c48a4c"][i % 2], x + s * (i - 1.5) * .023, y + s * (.012 + .006 * (i % 2)), z + s * side_ * .02, s * .017, s * .018, s * .024, (0, 30 * i, 0), 8)
        tube(p, "#8a5a2c", [(x - s * .045, y + s * .016, z), (x + s * .045, y + s * .016, z)], s * .006, 5)

    def almond(p, x, y, z, turn, s=1.0):
        turned(p, "#a5673a", [(0, .055 * s), (.016 * s, .035 * s), (.026 * s, 0), (.022 * s, -.025 * s), (0, -.04 * s)], x, y, z, (90, turn, 0), 10, (1, .62))
    pair("nuts", lambda p, k: walnut(p, 0, 0, 0, 1.25) if k == 0 else [almond(p, -.026, .002, 0, 20), almond(p, .03, .002, .01, -35), almond(p, .0, .022, -.004, 80)])
    for i in range(26):
        x, z, y = X0 + .05 + .76 * ((i * 11) % 26) / 26, -.13 + .26 * ((i * 7) % 13) / 13, .008 + .034 * (i % 3 == 0)
        walnut("nuts_w", x, y, z, 1.15) if i % 2 else almond("nuts_w", x, y + .014, z, 47 * i, 1.2)


# ---------- 고기와 생선 ----------
def meats():
    raw, raw2, fat = "#a8362c", "#7c2a26", "#f0d0bc"
    # 소고기: 마블링이 실핏줄처럼 퍼진 덩어리
    def marble(x, y, z, k=1.0):
        return max(0, 1 - abs(grain(x * .6, y, z, 13)) * 9) * k + max(0, 1 - abs(grain(z, x * .6, y, 27)) * 7) * .5 * k
    loaf("beef_w", X0, X1, lambda u: tuple(r * max(.55, 1 - abs(2 * u - 1) ** 6) ** .5 for r in (.17, .105)), lambda u, a: mix(mix(raw, raw2, .4 + grain(u * 5, a * 7, 1)), fat, 1.0 if .03 < a < .1 else marble(u, cos(a * 6.283) * .2, sin(a * 6.283) * .2, .7)),
         [(1, .94, fat), (.94, 0, lambda a, k, x: mix(raw, fat, marble(x, k * cos(a * 6.283) * .17, k * sin(a * 6.283) * .11)), 7)], wob=lambda u, a: 1 + .04 * sin(3 * a + 4 * u), seg=36)
    for i in range(9):
        x, z = X0 + .08 + .085 * i, -.07 + .05 * (i * 5 % 4)
        tube("beef_w", fat, [(x - .03, .198, z), (x, .2, z + .014), (x + .035, .198, z + .004)], [.004, .007, .003], 5, flat=.5)

    def slice_(p, k, c, d, f, lines):
        sheet(p, c, lambda u, v: ((u - .5) * .165, .012 * sin(u * 7 + k * 2) + .008 * sin(v * 6), (v - .5) * (.105 + .012 * sin(u * 9 + k))), 10, 5, .016)
        for z in lines:
            tube(p, f, [((u - .5) * .155, .012 * sin(u * 7 + k * 2) + .008 * sin((z / .1 + .5) * 6) + .0045, z + .008 * sin(u * 8 + z * 60)) for u in (0, .2, .4, .6, .8, 1)], [.003, .006, .005, .007, .005, .003], 5, flat=.6)
        for s in (-1, 1):
            tube(p, d, [((u - .5) * .165, .012 * sin(u * 7 + k * 2) + .008 * sin((s * .5 + .5) * 6), s * (.105 + .012 * sin(u * 9 + k)) / 2) for u in (0, .25, .5, .75, 1)], .0085, 6)
    pair("beef", lambda p, k: slice_(p, k, "#8a4b2a", "#5a2f22", "#b5763f", (-.022, .024)))
    pair("beef_r", lambda p, k: slice_(p, k, raw, raw2, fat, (-.03, .0, .03)))
    # 돼지고기: 살과 비계가 겹겹이
    skin_, lard, lean = "#dca878", "#fff0e0", "#d98a7a"

    def bacon(x, t, s):
        t += .022 * sin(s * 5 + x * 7) + .03 * grain(x * 5, s * 2, 3)
        for top_, c in ((.07, skin_), (.27, lard), (.47, lean), (.57, lard), (.77, lean), (.86, lard), (2, lean)):
            if t < top_:
                return mix(c, "#b5564c", .5 + grain(x * 9, s * 3, t * 14)) if c == lean and abs(s) < 2 and grain(x * 9, s * 3, t * 14) > .1 else c
    block("pork_w", .2, .3, bacon, r=.022, ny=15, nz=14)

    def belly(p, k, meat, fat_, rind):
        z = -.055
        for w, c in ((.012, rind), (.022, fat_), (.026, meat), (.014, fat_), (.028, meat), (.012, fat_)):
            sheet(p, c, lambda u, v, z=z, w=w: ((u - .5) * .165, .012 * sin(u * 6 + k * 2), z + w * v), 8, 1, .018)
            z += w
    pair("pork", lambda p, k: belly(p, k, "#c97a52", "#f6dcb4", "#98603f"))
    pair("pork_r", lambda p, k: belly(p, k, "#d98a7a", "#fff0e0", "#dca878"))
    # 닭고기: 가슴살. 익히면 결대로 찢긴다
    loaf("chicken_w", X0 + .01, X1 - .01, lambda u: tuple(r * max(0, 1 - abs(2 * u - 1) ** 3) ** .5 * (1 - .35 * u) for r in (.175, .11)), lambda u, a: mix("#f3c9ae", "#fff3e6", .35 + .5 * sin(a * 6.283 * 6 + u * 5) + .8 * grain(u * 5, a * 12, 2)), [(1, .94, "#fff0e0"), (.94, 0, lambda a, k, x: mix("#f3c9ae", "#e2a48c", .45 + 1.2 * grain(k * 5, a * 16, x * 5)), 4)], wob=lambda u, a: 1 + .04 * sin(2 * a + 3 * u), y=.09)

    def shred(p, k, a="#f3dcc0", b="#dca878", c=WHITE):
        for i in range(4):
            tube(p, [a, c, a, b][(i + k) % 4], [(-.07 + .008 * i, 0, -.03 + .02 * i), (-.02, .012 + .004 * i, -.026 + .018 * i), (.03, .01, -.03 + .021 * i), (.075 - .01 * i, 0, -.024 + .018 * i)], [.007, .014, .013, .006], 7)
    pair("chicken", shred)
    pair("chicken_r", lambda p, k: [box(p, .105, .05, .08, "#f0c4a8", 0, .008, 0, .02), box(p, .08, .053, .02, "#fff0e0", 0, .009, .016 - .03 * k, .008)])
    # 연어, 흰살생선
    def flesh_(c, line, skin, skin2):
        def f(x, t, s):
            if t < .13:
                return skin if t < .07 else skin2
            q = (t * 3.6 + 1.5 * abs(s) ** 1.6 + .1 * grain(x * 8, s * 3, t * 3)) % 1
            return mix(c, line, max(0, 1 - abs(q - .5) * 7))
        return f
    block("salmon_w", .15, .3, lambda x, t, s: mix("#7f8aa0" if t < .1 else "#ee8a56", "#d96a3c", .4 + grain(x * 9, t * 5, s * 4)) if t >= .1 else mix("#9c8fa4", "#5f6a86", .5 + grain(x * 20, t * 9, s * 9)), flesh_("#ee8050", "#ffdcc0", "#8590a8", "#cfc3c8"), r=.028, nz=22, ny=13)
    block("whitefish_w", .15, .28, lambda x, t, s: mix("#fff8ee", "#eadfca", .4 + grain(x * 9, t * 5, s * 4)) if t >= .1 else "#abc4de", flesh_("#fff8ee", "#ddceb0", "#abc4de", "#e6e6ea"), r=.028, nz=22, ny=13)
    for name, line in (("salmon_w", "#ffd8b4"), ("whitefish_w", "#e6d6b4")):
        for i in range(8):
            x = X0 + .06 + .1 * i
            for s in (-1, 1):
                tube(name, line, [(x + .05, .15, s * .008), (x + .02, .1515, s * .06), (x - .022, .1475, s * .116)], [.006, .007, .003], 5, flat=.5)
                for j in range(3):
                    tube(name, line, [(x - .03 + .0 * j, .145, s * .1435), (x - .05, .08, s * .15), (x - .02, .03, s * .148)], .0045, 5) if j == 0 else None

    def fillet(p, k, c, line, skin):
        box(p, .13, .034, .088, c, 0, .002, 0, .012)
        box(p, .126, .008, .084, skin, 0, -.016, 0, .003)
        for i in range(3):
            tube(p, line, [(-.03 + .036 * i, .0195, -.04), (-.045 + .036 * i, .021, 0), (-.03 + .036 * i, .0195, .04)], .0058, 5, flat=.6)
    pair("salmon", lambda p, k: fillet(p, k, "#ee8a56", "#ffd8b4", "#9c8fa4"))
    pair("whitefish", lambda p, k: [ball(p, [WHITE, "#fff6ea"][i % 2], -.036 + .024 * i, .01, 0, .02, .034, .05, (0, 14 * k, 18), 10) for i in range(4)] + [box(p, .1, .008, .08, "#abc4de", 0, -.02, 0, .003)])
    # 고등어: 푸른 등무늬
    def back(u, a):
        if .04 < a < .46:
            q = sin(u * 46 + 4 * sin(a * 25) + 6 * grain(u * 6, a * 12, 1))
            return mix(mix("#6fa3b2", "#35687a", .5 + grain(u * 5, a * 5, 2)), "#0c1a22", max(0, min(1, q * 2.4 + .3)) * (.09 < a < .41))
        return shade([(0, "#a9c4ce"), (.3, "#dfe6ea"), (1, "#eef1f2")], min(abs(a - .5), abs(1 - a)) * 5 if a > .5 else 0)
    loaf("mackerel_w", X0 + .07, X1, lambda u: tuple(r * min(1, u * 3.2 + .12) ** .6 * max(0, 1 - max(0, 2 * u - 1) ** 3.2) ** .5 for r in (.1, .118)), back,
         [(1, .93, "#3f6a7a"), (.93, .3, lambda a, k, x: mix("#dfae9f", "#b8685a", .4 + 1.2 * grain(k * 6, a * 14, x)), 4), (.3, .12, "#a8483c"), (.12, 0, "#ffffff")], y=.108, seg=40, rings=54)
    for s in (-1, 1):
        prism("mackerel_w", "#3f6a7a", [(.0, 0), (-.1, s * .085), (-.075, s * .02)], .014, (X0 + .09, .108, 0), (90, 0, 0), .002)
        ball("mackerel_w", "#ffffff", X1 - .055, .135, s * .062, .018, .018, .008, seg=10)
        ball("mackerel_w", "#1c1c36", X1 - .053, .135, s * .069, .01, .01, .005, seg=8)
        prism("mackerel_w", "#8fb0bd", [(0, 0), (-.09, .02), (-.07, -.025)], .008, (X1 - .15, .09, s * .1), (90, 0, 0), .002)
    prism("mackerel_w", "#233a44", [(0, 0), (-.1, .0), (-.08, .05)], .01, (.02, .212, 0), (-90, 0, 0), .002)
    pair("mackerel", lambda p, k: [box(p, .125, .036, .084, "#eccdb4", 0, -.003, 0, .012), sheet(p, "#3f6a7a", lambda u, v: ((u - .5) * .128, .018 + .01 * sin(v * pi), (v - .5) * .088), 4, 6, .008)] + [tube(p, "#233a44", [(-.04 + .034 * i, .024, -.034), (-.028 + .034 * i, .032, -.005), (-.042 + .034 * i, .025, .03)], [.004, .007, .004], 5, flat=.6) for i in range(3)])
    # 황태: 말린 결이 살아 있는 노란 살
    for s in (-1, 1):
        sheet("hwangtae_w", ["#dca878", "#ecbc6c"][s > 0], lambda u, v, s=s: (X0 + .05 + .8 * u, .03 + .035 * v + .012 * sin(u * 19 + v * 6), s * (.012 + (.15 * sin(pi * min(1, u * .82 + .16)) ** .7) * v)), 26, 6, .022)
        for j in range(3):
            tube("hwangtae_w", ["#c48a4c", "#ffe6a6"][j % 2], [(X0 + .1 + .1 * i, .058 + .011 * j + .008 * sin(i * 1.9), s * (.03 + .036 * j) * (1 - .06 * abs(i - 3))) for i in range(8)], .006, 5, flat=.6)
    tube("hwangtae_w", "#98603f", [(X0 + .04, .05, 0), (-.1, .066, 0), (X1 - .06, .055, 0)], [.012, .014, .01], 6)
    for s in (-1, 1):
        prism("hwangtae_w", "#c48a4c", [(.02, 0), (-.08, s * .08), (-.055, s * .01)], .012, (X0 + .05, .045, 0), (0, 0, 0), .002)
    pair("hwangtae", lambda p, k: [sheet(p, [("#ecbc6c", "#dca878"), ("#ffe6a6", "#ecbc6c"), ("#dca878", "#ecbc6c")][i][k], lambda u, v, i=i: ((u - .5) * (.17 - .02 * i), .006 * i + .014 * sin(u * 8 + i * 2 + k), -.028 + .026 * i + (v - .5) * .026 * (1.15 - u * .6) + .01 * sin(u * 5 + i)), 8, 2, .011) for i in range(3)])
    # 낙지
    ball("nakji_w", "#d98a7a", X0 + .1, .1, 0, .12, .095, .1, (0, 0, 12), 16)
    ball("nakji_w", "#e0a08a", X0 + .22, .065, 0, .06, .055, .06, seg=12)
    for s in (-1, 1):
        ball("nakji_w", "#fff6dc", X0 + .225, .105, s * .04, .018, .018, .016, seg=8)
        ball("nakji_w", "#2c1c28", X0 + .232, .112, s * .046, .01, .01, .01, seg=6)
    for i in range(7):
        z0, w = -.13 + .043 * i, i * 1.3
        pts = [(X0 + .22 + .64 * t, .028 + .012 * sin(t * 9 + w), z0 * min(1, t * 2.4 + .2) + .024 * sin(t * 11 + w)) for t in (k / 13 for k in range(14))]
        tube("nakji_w", ["#d98a7a", "#e0a08a", "#c97a62"][i % 3], pts, [.026 - .018 * k / 13 for k in range(14)], 8)
        for k in range(2, 12, 2):
            ball("nakji_w", "#fff0e0", pts[k][0], pts[k][1] + .02 - .014 * k / 13, pts[k][2], .009, .006, .009, seg=6)

    def arm(p, k):
        pts = [(.058 * cos(t), 0 + .004 * n, .048 * sin(t) - .02) for n, t in enumerate(-.4 + .5 * i * (1 if k else .86) for i in range(9))]
        tube(p, ["#d98a7a", "#e0a08a"][k], pts, [.024 - .0018 * n for n in range(9)], 8)
        for n in range(0, 9, 2):
            ball(p, "#fff0e0", pts[n][0] * .96, pts[n][1] + .02 - .0014 * n, pts[n][2], .01, .007, .01, seg=6)
    pair("nakji", arm)
    # 전복
    for a, b in row(3, .01):
        c = (a + b) / 2
        ball("jeonbok_w", "#38585a", c, .035, 0, .135, .05, .17, seg=18)
        tube("jeonbok_w", "#8fae9a", ring(c, .055, 0, .128, .16, 26), .012, 6, True)
        ball("jeonbok_w", "#4c2c34", c, .062, 0, .116, .03, .148, seg=18)
        ball("jeonbok_w", "#f0d8b0", c, .078, 0, .1, .04, .13, seg=18)
        ball("jeonbok_w", CREAM, c, .1, .01, .066, .03, .088, seg=14)
    pair("jeonbok", lambda p, k: [prism(p, "#70423c", [(x * (1 + .06 * (i % 2)), z * (1 + .06 * (i % 2))) for i, (x, z) in enumerate(moon(.082, 0, 2 * pi, 18, w=1.0))][:-1], .022, (0, 0, 0)), coin(p, [(.074, "#f0d8b0"), (.05, CREAM)], .03)] + [box(p, .1, .005, .006, "#dca878", 0, .017, -.028 + .028 * i, .001, (0, 20, 0)) for i in range(3)])

    # 새우: 꼬부라진 몸에 마디, 빨간 꼬리
    def shrimp(p, k):
        for i in range(8):
            t = -.7 + i * .52
            r = .034 - .0026 * i
            ball(p, ["#f0a07a", "#ffd8b4"][i % 2], .058 * cos(t), .01, .055 * sin(t), r * .8, r, r, (0, -t * 57.3 + 90, 0), 10)
        t = -.7 + 8 * .52
        for s in (-1, 1):
            prism(p, "#d2452b", [(0, 0), (.05, .012), (.045, -.014)], .012, (.056 * cos(t), .01, .055 * sin(t)), (0, -(t * 57.3) - 90 + 24 * s, 0), .002)
    pair("shrimp", shrimp)

    # 조개: 벌어진 두 장 껍데기에 속살
    def clam(p, k):
        def shell(lift, c, d):
            for i in range(9):
                t = -1.15 + 2.3 * i / 8
                tube(p, [c, d][i % 2], [(.0, lift * .1, -.05), (.05 * sin(t), .016 + lift * .45, -.05 + .062 * cos(t)), (.094 * sin(t), .004 + lift, -.05 + .118 * cos(t))], [.008, .02, .017], 6, flat=.6)
        shell(-.014, "#c48a4c", "#ecdcb4")
        ball(p, "#f6b13a" if k else "#ffd8b4", 0, .018, .01, .05, .022, .036, seg=12)
        ball(p, "#ee8a56", .012, .03, .012, .026, .014, .02, seg=8)
        for i in range(9):
            t = -1.15 + 2.3 * i / 8
            tube(p, ["#c48a4c", "#ecdcb4"][i % 2], [(0, .0, -.052), (.05 * sin(t), .05, -.055 + .02 * cos(t)), (.094 * sin(t), .055 + .05 * cos(t), -.062 + .012 * cos(t))], [.008, .018, .015], 6)
    pair("clam", clam)


# ---------- 콩, 떡, 어묵, 치즈, 달걀, 면 ----------
def blocks():
    block("tofu_w", .19, .3, lambda x, t, s: mix("#fffdf6", "#f3e8d0", .3 + 1.0 * grain(x * 14, t * 9, s * 9)), lambda x, t, s: mix("#fffdf6", "#eee3cc", .25 + 1.3 * grain(x * 14, t * 11, s * 11)), r=.014)
    for i in range(1, 4):
        for a, b in zip(AT, AT[1:]):
            box("tofu_w", b - a, .003, .005, "#e6d6b4", (a + b) / 2, .19, -.15 + .075 * i, 0)
    for i in range(1, 6):
        box("tofu_w", .005, .003, .276, "#e6d6b4", X0 + .143 * i, .19, 0, 0)
    pair("tofu", lambda p, k: [box(p, .098, .07, .09, WHITE, 0, .018, 0, .008), box(p, .086, .073, .078, "#ffffff", 0, .018, 0, .004), ball(p, "#e6d6b4", .02 - .04 * k, .0545, .012, .008, .003, .008, seg=6), ball(p, "#e6d6b4", -.026, .0545, -.018, .006, .003, .006, seg=6)])
    for z in (-.085, .075):
        loaf("chapssal_w", X0, X1 - .01, lambda u: tuple([.066 * max(0, 1 - abs(2 * u - 1) ** 14) ** .5] * 2), lambda u, a: "#ffffff" if .16 < a < .3 else WHITE, [(1, .86, "#e6d6b4"), (.86, 0, WHITE)], y=.063, z=z, seg=18)
    pair("chapssal", lambda p, k: coin(p, [(.064, "#ecdcb4"), (.06, WHITE), (.04, "#ffffff")], .03, (1.3, .86)))
    pair("tteok", lambda p, k: [turned(p, WHITE, [(0, .078), (.02, .078), (.03, .07), (.031, 0), (.03, -.07), (.02, -.078), (0, -.078)], .0, .012, -.0, (0, 20 * k, 90), 12), turned(p, "#e6d6b4", [(0, .0795), (.016, .0795), (.016, .076), (0, .076)], 0, .012, 0, (0, 20 * k, 90), 10), turned(p, "#e6d6b4", [(0, -.076), (.016, -.076), (.016, -.0795), (0, -.0795)], 0, .012, 0, (0, 20 * k, 90), 10)])
    # 어묵: 노릇한 껍질의 네모 판을 포갰다
    for n in range(4):
        block("eomuk_w", .031, .3, lambda x, t, s, n=n: mix("#f3dcb0" if .22 < t < .78 else "#c98f4c", "#93602c", 0 if .22 < t < .78 else .45 + 1.6 * grain(x * 6, s * 3, n * 3 + t)), lambda x, t, s: "#b5763f" if t < .14 or t > .86 or abs(s) > .97 else mix("#f6e3bc", "#e2c48c", .4 + grain(x * 20, t * 9, s * 20)), r=.011, y0=.002 + .034 * n, z0=.012 * (n % 2), nz=10, ny=3)
    pair("eomuk", lambda p, k: [sheet(p, "#c98f4c", lambda u, v: ((u - .5) * .15, .016 * sin(u * 7 + k * 2), (v - .5) * .095 * (1 if k else 1.1 - .55 * u)), 9, 3, .024), sheet(p, "#f3dcb0", lambda u, v: ((u - .5) * .154, .016 * sin(u * 7 + k * 2), (v - .5) * .1 * (1 if k else 1.1 - .55 * u)), 9, 3, .013)] + [ball(p, "#8a5a2c", -.03 + .04 * i, .013 + .016 * sin((.3 + .27 * i) * 7 + k * 2), .012 * (i % 2) - .005, .013, .004, .01, seg=8) for i in range(3)])
    # 유부
    pair("yubu", lambda p, k: [box(p, .125, .034, .078, "#d9a250", 0, .002, 0, .016), box(p, .1, .038, .054, "#ecbc6c", 0, .002, 0, .014)] + [ball(p, "#b5763f", -.035 + .035 * i, .0215, .014 * (1 - 2 * ((i + k) % 2)), .012, .003, .009, seg=8) for i in range(3)])
    # 치즈: 구멍 난 덩어리
    block("cheese_w", .19, .28, lambda x, t, s: mix("#ffd45e", "#f0a63a", .3 + .6 * grain(x * 5, t * 4, s * 4) + max(0, abs(t - .5) * 5 - 2.1)), lambda x, t, s: mix("#ffdf82", "#f6b13a", .25 + .5 * grain(x * 5, t * 5, s * 5) + max(0, max(abs(t - .5) * 2, abs(s)) * 9 - 8.3)), r=.016, nz=10)
    for i in range(14):
        x, y = X0 + .05 + .058 * i, .05 + .1 * ((i * 5) % 7) / 7
        ball("cheese_w", "#e0963a", x, y, .139, .02 + .008 * (i % 3), .02 + .006 * (i % 3), .006, seg=10)
        coin("cheese_w", [(.018 + .006 * (i % 3), "#e0963a")], .004, at=(x, .191, -.1 + .2 * ((i * 3) % 8) / 8), seg=10)
    for x in AT[1:]:
        for z, y, r in ((-.07, .1, .026), (.05, .06, .02), (.07, .13, .016)):
            ball("cheese_w", "#e0963a!", x - .0035, y, z, .003, r, r, seg=10)
    pair("cheese", lambda p, k: [box(p, .088, .062, .076, "#ffd873", 0, .014, 0, .006), ball(p, "#e0963a", .018, .0455, -.01, .014, .003, .014, seg=8), ball(p, "#e0963a", -.02, .012, .0385, .013, .012, .003, seg=8), ball(p, "#e0963a", -.022, .0455, .018, .009, .003, .009, seg=8)])
    # 달걀: 노른자가 보이게 자른 반숙
    pair("egg", lambda p, k: [turned(p, WHITE, [(0, .03), (.078, .03), (.088, .022), (.084, .0), (.05, -.022), (0, -.026)], 0, 0, 0, (0, 0, 0), 20, (1, .77)), turned(p, "#f6b13a", [(0, .046), (.024, .043), (.043, .034), (.046, .028), (0, .028)], .01, 0, 0, (0, 0, 0), 16), ball(p, "#e07f2c", .014, .042, .004, .024, .008, .022, seg=10), ball(p, CREAM, -.004, .046, -.012, .009, .004, .006, seg=6)])

    # 면: 돌돌 말린 타래
    def nest(p, k):
        for n in range(4):
            pts = [((.022 + .017 * n) * 1.25 * cos(t + n + k), .004 + .011 * (3 - n) + .008 * sin(3 * t + n), (.022 + .017 * n) * sin(t + n + k)) for t in (i * .42 for i in range(14))]
            tube(p, ["#f6e3b0", "#ecbc6c", "#ffe6a6", "#f6e3b0"][n], pts, .0085, 6)
    pair("noodle", nest)


# ---------- 잎과 바다풀, 버섯 ----------
def leaves():
    # 푸른 채소 한 다발
    for i in range(15):
        z, h = -.12 + .24 * ((i * 4) % 15) / 15, .02 + .025 * (i % 3)
        tube("greens_w", ["#dfe8b0", LIME][i % 2], [(X0 + .0 + .01 * (i % 3), h, z * .55), (X0 + .2, h + .008, z * .8), (X0 + .42, h + .014, z)], [.012, .012, .009], 6)
        for j in range(3):
            leaf("greens_w", [GREEN, LEAF, "#3f6b34"][(i + j) % 3], LIME, X0 + .3 + .14 * j + .02 * (i % 3), h + .02 + .012 * j, z, .2, .1, .5 * (1 - 2 * ((i + j) % 2)) * (.4 + .3 * j / 2), .04)
    for i in range(6):
        ball("greens_w", "#d98a7a", X0 + .0, .02 + .02 * (i % 2), -.06 + .024 * i, .02, .014, .012, seg=8)

    def green(p, k):
        leaf(p, [GREEN, LEAF][k], LIME, -.045, 0, 0, .13, .085, .1, .02, .004, .035)
        leaf(p, [LEAF, GREEN][k], LIME, -.04, .01, .02, .09, .06, .75, .02, .003)
    pair("greens", green)
    leaf("herb_0", LEAF, LIME, -.05, 0, 0, .1, .06, 0, .02), leaf("herb_1", GREEN, LEAF, -.05, 0, 0, .1, .06, 0, .02)
    # 미역
    for j in range(5):
        sheet("miyeok_w", ["#233a2c", "#2f4a35", "#3f6b4c"][j % 3], lambda u, v, j=j: (X0 + .02 + .82 * u, .022 + .02 * j + .02 * sin(u * 17 + j * 2 + v * 5), -.15 + .055 * j + .11 * (v - .5) * (1 + .35 * sin(u * 23 + j)) + .02 * sin(u * 7 + j)), 40, 4, .012)
        tube("miyeok_w", "#5a8078", [(X0 + .03 + .1 * i, .036 + .02 * j + .02 * sin((.01 + .122 * i) * 17 + j * 2 + 2.5), -.15 + .055 * j + .02 * sin((.01 + .122 * i) * 7 + j)) for i in range(9)], .008, 6, flat=.6)
    pair("miyeok", lambda p, k: [sheet(p, ["#2f4a35", "#3f6b4c"][k], lambda u, v: ((u - .5) * .16, .016 * sin(u * 12 + v * 4 + k * 2), (v - .5) * .095 * (1 + .3 * sin(u * 14 + k))), 14, 4, .009), tube(p, "#5a8078", [((u - .5) * .15, .008 + .016 * sin(u * 12 + 2 + k * 2), 0) for u in (0, .2, .4, .6, .8, 1)], .007, 6, flat=.6)])

    # 톳: 마디마디 알이 달린 줄기
    def sprig(p, pts, c, n):
        tube(p, c, pts, .009, 6)
        for i in range(n):
            t = (i + .5) / n * (len(pts) - 1)
            a, b = pts[int(t)], pts[min(int(t) + 1, len(pts) - 1)]
            f = t - int(t)
            s = 1 - 2 * (i % 2)
            x, y, z = (a[q] + (b[q] - a[q]) * f for q in range(3))
            ball(p, ["#38585a", "#233a2c", "#3a5240"][i % 3], x + .008, y + .01 * (i % 3), z + s * .022, .02, .01, .011, (0, -35 * s, 0), 7)
    for i in range(12):
        z = -.15 + .3 * ((i * 5) % 12) / 12
        sprig("tot_w", [(X0 + .02 + .16 * k, .018 + .022 * (i % 3) + .008 * sin(k + i), z + .02 * sin(k * 1.7 + i)) for k in range(6)], ["#22382a", "#3a5240"][i % 2], 18)
    pair("tot", lambda p, k: sprig(p, [(-.075, 0, -.01), (-.025, .008, .012), (.03, .006, -.008), (.078, 0, .012)], ["#22382a", "#3a5240"][k], 9))
    # 고사리
    for i in range(20):
        z, y, c = -.13 + .26 * ((i * 7) % 20) / 20, .016 + .026 * (i % 3), ["#7a5a3a", "#98603f", "#70423c"][i % 3]
        tube("gosari_w", c, [(X0 + .01 * (i % 4) + .13 * k, y + .006 * sin(k * 2 + i), z + .014 * sin(k * 1.4 + i)) for k in range(7)], .011, 6)
        e = X0 + .01 * (i % 4) + .78
        tube("gosari_w", c, [(e, y, z + .014 * sin(8.4 + i)), (e + .03, y + .012, z + .02), (e + .02, y + .03, z + .012), (e, y + .02, z + .008)], [.011, .013, .013, .009], 6)

    def fern(p, k):
        for i in range(2):
            z = -.02 + .036 * i
            tube(p, ["#7a5a3a", "#98603f"][(i + k) % 2], [(-.08, 0, z), (-.02, .008, z + .012), (.04, .002, z), (.07, .006, z + .006), (.078, .026, z + .008), (.056, .03, z + .006)], [.01, .011, .011, .013, .013, .009], 6)
    pair("gosari", fern)

    # 숙주
    def sprout(p, k):
        for i in range(3):
            z = -.03 + .028 * i
            tube(p, WHITE, [(-.07, 0, z), (-.03, .012, z + .014), (.02, .01, z - .004), (.06, .002, z + .008)], [.005, .011, .012, .008], 7)
            ball(p, ["#f6b13a", "#ecbc6c"][i % 2], .068, .008, z + .012, .016, .011, .012, (0, 30, 0), 8)
    pair("sprout", sprout)

    # 버섯: 뒷줄은 서 있고 앞줄은 누워서 주름과 기둥이 보인다
    for i, (a, b) in enumerate(row(4, .004)):
        c = (a + b) / 2
        for z in (-.09, .095):
            lie = z > 0
            tilt, y = (-64 + 9 * (i % 3), .088) if lie else (0, .085)
            spin = (18 - 12 * i) if lie else 0
            turned("mushroom_w", ["#ecdcb4", "#dcc090"][(i + lie) % 2], [(0, .085), (.03, .083), (.056, .074), (.085, .052), (.1, .018), (.097, .004), (.09, -.002)], c, y, z, (tilt, spin, 0), 22)
            m = Matrix.Translation((c, y, z)) @ Matrix.Rotation(radians(spin), 4, "Y") @ Matrix.Rotation(radians(tilt), 4, "X")
            disc("mushroom_w", .092, .008, lambda q, a: WHITE, turn=(tilt, spin, 0), at=m @ Vector((0, .003, 0)), seg=44, n=2, under=lambda q, a: "#a5764a" if int(a * 44) % 2 and q > .3 else "#e2c08e")
            turned("mushroom_w", "#fff0d4", [(.03, .0), (.027, -.045), (.034, -.078), (.022, -.084), (0, -.085)], c, y, z, (tilt, spin, 0), 14)
            for k in range(5):
                t, q = k * 1.257 + i, .052 if k % 2 else .028
                ball("mushroom_w", "#b98a54", *(m @ Vector((q * cos(t), .08 - q * .22, q * sin(t)))), .013, .005, .009, (tilt, 40 * k, 0), 7)

    def shroom(p, k):
        cap = [(.098 * cos(t), -.052 * sin(t) - .004) for t in (pi * i / 12 for i in range(13))]
        stem = [(.026, 0), (.024, .05), (.032, .084), (-.032, .084), (-.024, .05), (-.026, 0)]
        prism(p, ["#98603f", "#b5763f"][k], cap + [(-.082, .014), (.082, .014)], .026, (0, 0, -.012), soft=.003)
        prism(p, WHITE, [(x * .84, z * .74 + .001) for x, z in cap] + stem[::-1], .03, (0, 0, -.012), soft=.002)
        prism(p, "#c48a4c", [(-.062, .003), (.062, .003), (.056, -.008), (-.056, -.008)], .032, (0, 0, -.012), soft=0)
    pair("mushroom", shroom)

    # 브로콜리
    def tree(p, x, y, z, s, lay=0):
        tube(p, LIME, [(x - s * (.09 if lay else 0), y - (0 if lay else s * .06), z), (x, y + s * .0, z)], [s * .03, s * .042], 9)
        for i in range(17):
            a, h = i * 2.4, sqrt((i + .5) / 17)
            q = (.018 + .066 * h) * s
            ball(p, [GREEN, LEAF, "#3f6b34"][i % 3], x + (s * (.075 - .045 * h * h) if lay else q * cos(a)), y + (q * cos(a) if lay else s * (.08 - .055 * h * h)), z + q * sin(a), .029 * s, seg=8)
    for a, b in row(2):
        c = (a + b) / 2
        for dx, dz in ((-.09, -.06), (.09, -.055), (0, .07), (-.12, .06), (.12, .07), (0, -.1)):
            tree("broccoli_w", c + dx, .08, dz, 1.05)
        tube("broccoli_w", LIME, [(c, .0, 0), (c, .06, 0)], [.05, .07], 10)
    pair("broccoli", lambda p, k: tree(p, 0, .022, 0, .92, k))
    # 김치: 양념이 밴 배추 포기
    for j in range(5):
        y, w = .022 + .032 * j, .3 - .03 * j
        sheet("kimchi_w", ["#e07f2c", "#ecbc6c", "#d2452b"][j % 3], lambda u, v, j=j, y=y, w=w: (X0 + .02 + .5 * u, y + .024 * sin(v * pi) + .004 * sin(u * 20), (v - .5) * w * (.72 + .28 * u)), 10, 6, .02)
        sheet("kimchi_w", ["#b04a38", "#d2452b", "#a03024"][j % 3], lambda u, v, j=j, y=y, w=w: (X0 + .46 + .4 * u, y + .022 * sin(v * pi) + .018 * sin(u * 12 + v * 9 + j), (v - .5) * w * (1.05 - .3 * u * u)), 14, 8, .016)
    for i in range(22):
        ball("kimchi_w", ["#a03024", LEAF, "#d2452b"][i % 3], X0 + .06 + .74 * ((i * 9) % 22) / 22, .186 + .006 * (i % 2), -.07 + .14 * ((i * 5) % 9) / 9, .012, .005, .008, (0, 40 * i, 0), 6)
    pair("kimchi", lambda p, k: [sheet(p, ["#ecbc6c", "#ffd8b4"][k], lambda u, v: (-.08 + .085 * u, .01 + .014 * sin(v * pi), (v - .5) * .095), 4, 4, .02), sheet(p, ["#d2452b", "#b04a38"][k], lambda u, v: (-.004 + .09 * u, .01 + .014 * sin(v * pi) + .014 * sin(u * 9 + v * 7 + k), (v - .5) * (.115 - .03 * u)), 7, 6, .016)] + [ball(p, ["#a03024", LEAF][i % 2], -.05 + .035 * i, .036, .02 * (1 - 2 * (i % 2)), .01, .005, .007, seg=6) for i in range(4)])


def rice():
    """밥알이 보이는 밥. 반지름 0.3, 높이 0.09."""
    ball("rice_0", WHITE, 0, 0, 0, .29, .084, .29, seg=26)
    for i in range(46):
        a, q = i * 2.39996, sqrt((i + .5) / 46)
        x, z = .285 * q * cos(a), .285 * q * sin(a)
        ball("rice_0", "#ffffff" if i % 3 else "#f3e2b8", x, .084 * sqrt(max(0, 1 - q * q * .97)) - .002, z, .03, .011, .015, (0, (i * 73) % 180, (i * 37) % 24 - 12), 8)


for make in (roots, fruit, meats, blocks, leaves, rice):
    make()
bake(sys.argv[-1])
