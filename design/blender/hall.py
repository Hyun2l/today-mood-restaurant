"""홀을 만드는 코드. 배치와 색은 처음 화면과 같고, 모양만 둥글게 다듬었다.

/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python design/blender/hall.py -- design/blender/hall.blend
그다음 export.py로 .glb를 내보낸다. 좌표는 화면(three.js)과 같다: x 오른쪽, y 위, z 앞.

따로 떼어 둔 부분(화면이 움직이거나 여러 개 놓는다): noren_0, noren_1, stool, lamp
"""
import sys
from math import cos, pi, radians, sin
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from shapes import *  # noqa: E402,F403

OUT = sys.argv[-1]
WALL = "#52684f"


# ---------- 바닥과 벽 ----------
def floor():
    tones = ["#6b3d27", "#744329", "#613622"]
    box("room", 6.75, .34, 8.65, "#3b2119", 0, -.28, -.78, soft=.07, steps=3)
    for i in range(22):                                     # 널빤지는 줄마다 색이 바뀌는 자리가 어긋난다
        cuts = [-5.0, *sorted((-3.4 + (i * 37 % 23) / 23 * 2.2, .2 + (i * 53 % 19) / 19 * 2.3)), 3.4]
        for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
            box("room", .292, .1, b - a + .02, tones[(i * 5 + k * 7) % 3], -3.15 + i * .3, -.05 - (i % 2) * .001 - k * .0004, (a + b) / 2, soft=.008, steps=1)


def wainscot(x0, x1, z, first=0):
    """벽 아래쪽의 세로 나무판."""
    n = round((x1 - x0) / .42)
    w = (x1 - x0) / n
    for i in range(n):
        box("room", w - .014, 1.0, .07, PANEL[(i + first) % 2], x0 + w * (i + .5), .54, z, soft=.014, steps=1)
    box("room", x1 - x0, .13, .10, DARK, (x0 + x1) / 2, .065, z + .012, soft=.02)


def left_wall():
    for h, d, y, z in ((3.6, 4.1, 1.8, -2.95), (3.6, 2.7, 1.8, 2.05), (1.25, 1.6, .62, -.1), (.75, 1.6, 3.22, -.1)):
        box("room", .12, h, d, WALL, -3.25, y, z, soft=0)
    for a, b, n in ((-2.48, 1.88, 10), (3.12, 3.38, 1)):    # 벽 아래 나무판은 문 자리를 비워 둔다
        w = (b - a) / n
        for i in range(n):
            box("room", .07, 1.0, w - .014, PANEL[i % 2], -3.165, .54, a + w * (i + .5), soft=.014, steps=1)
        box("room", .10, .13, b - a, DARK, -3.15, .065, (a + b) / 2, soft=.02)
        box("room", .17, .085, b - a, TRIM, -3.15, 1.075, (a + b) / 2, soft=.03, steps=3)
    # 눈 오는 창
    box("room", .27, .10, 1.80, TRIM, -3.17, 1.245, -.1, soft=.035, steps=3)
    box("room", .21, .11, 1.74, TRIM, -3.2, 2.87, -.1, soft=.03, steps=3)
    for z in (-.92, .72):
        box("room", .19, 1.62, .11, TRIM, -3.2, 2.05, z, soft=.03, steps=3)
    box("room", .11, 1.55, .055, TRIM, -3.21, 2.05, -.1, soft=.018)
    box("room", .11, .055, 1.58, TRIM, -3.21, 2.06, -.1, soft=.018)
    for z, w, h in ((-.62, .30, .10), (-.18, .26, .07), (.32, .34, .11), (.60, .16, .06)):    # 창밖에 쌓인 눈
        ball("room", "#e6eefa", -3.36, 1.29, z, .08, h, w, seg=14)


def door():
    x = -3.15
    for z in (1.93, 3.07):
        box("room", .17, 2.36, .11, "#4a2a1e", x, 1.18, z, soft=.03, steps=3)
    box("room", .19, .13, 1.32, "#4a2a1e", x, 2.38, 2.5, soft=.04, steps=3)
    for i in range(3):
        box("room", .12, 2.26, .336, "#7d4a2c", x + .01, 1.15, 2.16 + i * .34, soft=.016)
    box("room", .15, .10, .98, "#5f3524", x + .015, .52, 2.5, soft=.025)
    for y, z, h, d in ((2.0, 2.5, .07, .72), (1.2, 2.5, .07, .72), (1.6, 2.17, .85, .07), (1.6, 2.83, .85, .07), (1.6, 2.5, .78, .035), (1.6, 2.5, .035, .6)):
        box("room", .17, h, d, "#4a2a1e", x + .02, y, z, soft=.014)
    ball("room", "#d9a25a", -3.03, 1.0, 2.14, .05, .05, .05)
    turned("room", "#d9a25a", [(.03, .03), (.034, 0), (.034, -.01), (.0, -.012)], -3.08, 1.0, 2.14, (0, 0, -90))
    # 문 위의 종
    tube("room", "#4a2a1e", [(-3.1, 2.36, 2.5), (-3.02, 2.40, 2.5), (-2.96, 2.37, 2.5)], .012, 6)
    turned("room", "#d9a25a", [(0, .06), (.03, .055), (.045, .02), (.055, -.03), (.075, -.055), (.07, -.065), (0, -.05)], -2.96, 2.30, 2.5, seg=16)
    ball("room", "#d9a25a", -2.96, 2.235, 2.5, .018)


def clock():
    t = (0, 0, -90)
    turned("room", TRIM, [(0, .035), (.175, .035), (.18, .06), (.205, .068), (.23, .05), (.235, .01), (.23, -.03), (0, -.03)], -3.17, 2.75, -1.6, t, 28)
    turned("room", CREAM, [(0, .043), (.178, .041), (.178, .0)], -3.17, 2.75, -1.6, t, 28)
    for k in range(4):
        box("room", .01, .032 if k % 2 == 0 else .016, .016 if k % 2 == 0 else .032, "#2b1a1c", -3.122, 2.75 + .135 * cos(k * pi / 2), -1.6 + .135 * sin(k * pi / 2), soft=0)
    box("room", .012, .12, .022, "#2b1a1c", -3.118, 2.80, -1.6, soft=.004)
    box("room", .012, .022, .09, "#2b1a1c", -3.118, 2.75, -1.565, soft=.004)
    ball("room", "#2b1a1c", -3.115, 2.75, -1.6, .012, .018, .018, seg=8)


def partition():
    """주방으로 가는 천막 문과 음식을 내주는 창이 있는 벽."""
    h = 2.82
    for w, d, x, y in ((1.7, h, -2.35, h / 2), (.5, h, .02, h / 2), (.42, h, 3.0, h / 2), (1.3, .55, -.87, h - .27), (2.54, 1.28, 1.52, .64)):
        box("room", w, d, .14, WALL, x, y, WZ, soft=0)
    wainscot(-3.18, -1.54, WZ + .1)
    wainscot(-.19, .24, WZ + .1, 1)
    wainscot(.24, 2.80, WZ + .1)
    wainscot(2.88, 3.20, WZ + .1, 1)
    box("room", 1.66, .085, .17, TRIM, -2.36, 1.075, WZ + .1, soft=.03, steps=3)
    box("room", 6.62, .13, .32, TRIM, 0, h + .05, WZ, soft=.04, steps=3)
    box("room", 2.80, .10, .54, TRIM, 1.52, 1.305, WZ + .05, soft=.04, steps=3)
    for x in (.2, 2.84):
        box("room", .11, 1.5, .25, TRIM, x, 2.07, WZ, soft=.03, steps=3)
    for x in (-1.5, -.24):
        box("room", .11, 2.32, .25, TRIM, x, 1.16, WZ, soft=.03, steps=3)
    box("room", 1.40, .11, .25, TRIM, -.87, 2.33, WZ, soft=.03, steps=3)
    for x in (.62, 1.52, 2.42):                             # 창턱을 받치는 까치발
        tube("room", TRIM, [(x, 1.02, WZ + .15), (x, 1.10, WZ + .17), (x, 1.19, WZ + .23), (x, 1.25, WZ + .30)], .032, 8)
    tube("room", "#d9a25a", [(-1.60, 2.27, WZ + .15), (-.14, 2.27, WZ + .15)], .019, 10)
    for x in (-1.60, -.14):
        ball("room", "#d9a25a", x, 2.27, WZ + .15, .034, seg=12)


def noren():
    """천막 두 장. 위쪽 봉을 중심으로 젖혀진다."""
    for i, x in enumerate((-1.2, -.54)):
        name = f"noren_{i}"
        pivots[name] = (x, 2.26, WZ + .1)
        z0 = WZ + .1

        def hang(u, v, lift=0.0):
            s = (u - .5) * .63
            fold = .024 * v ** .7 * sin(u * 2 * pi * 1.5 + i * 1.4) + .010 * v * sin(u * 2 * pi * .7 + 2)
            return Vector((x + s * (1 + .02 * v), 2.27 - .93 * v, z0 + .012 + fold + lift))

        hem = lambda v: .84 < v < .90                       # 아래쪽 흰 줄은 덧대지 않고 천의 색만 바꾼다
        sheet(name, "#2f4a7c", hang, 20, 32, .016, lambda u, v: not hem(v))
        sheet(name, "#dfe6f4", hang, 20, 32, .016, lambda u, v: hem(v))
        for lift in (.011, -.025):                          # 동그란 무늬는 앞뒤에서 다 보인다
            sheet(name, "#dfe6f4", lambda u, v: hang(.5 + .185 * v * cos(u * 2 * pi), .435 + .125 * v * sin(u * 2 * pi), lift), 24, 3, .008)
        for u in (.12, .5, .88):
            q = hang(u, 0)
            tube(name, "#2f4a7c", [(q.x, q.y + .035 * sin(a), WZ + .15 + .035 * cos(a)) for a in (2 * pi * k / 12 for k in range(12))], .010, 6, closed=True, flat=2.6)


def menu_and_shelf():
    for i in range(4):
        x, y, t = -2.95 + i * .24, 2.42 - (i % 2) * .05, (-2, 1.5, 1, -1.5)[i]
        box("room", .17, .56, .028, ["#ecd9ac", "#e2c995"][i % 2], x, y, WZ + .095, soft=.012, turn=(0, 0, t))
        for j in range(3):
            box("room", .075, .05, .012, DARK, x + .13 * (1 - j) * sin(radians(-t)), y + .16 - j * .13, WZ + .115, soft=.004, turn=(0, 0, t))
        ball("room", RED, x, y + .245, WZ + .118, .016, seg=8)
    y, z = 1.55, WZ + .24
    box("room", 1.42, .06, .32, TRIM, -2.375, y, z, soft=.022, steps=3)
    for x in (-2.9, -1.85):
        tube("room", TRIM, [(x, y - .26, WZ + .09), (x, y - .20, WZ + .12), (x, y - .10, WZ + .22), (x, y - .03, WZ + .33)], .026, 8)
    y += .03

    def jar(x, color, h=.24, r=.085):
        turned("room", color, [(r * .72, h), (r * .95, h * .90), (r, h * .72), (r, h * .22), (r * .86, 0), (0, 0)], x, y, z)
        turned("room", DARK, [(0, h + .055), (r * .78, h + .05), (r * .88, h + .03), (r * .88, h), (0, h)], x, y, z)

    def bottle(x, color):
        turned("room", color, [(0, .36), (.026, .358), (.028, .27), (.040, .235), (.072, .19), (.076, .15), (.074, .02), (.064, 0), (0, 0)], x, y, z)

    def bowls(x):
        for j in range(3):
            turned("room", CREAM if j != 1 else "#e2c995", [(.088, .066 + j * .055), (.094, .060 + j * .055), (.080, .026 + j * .055), (.045, .004 + j * .055), (.045, j * .055), (0, j * .055)], x, y, z)

    jar(-2.92, RED)
    bowls(-2.68)
    bottle(-2.47, "#5f7a80")
    bottle(-2.30, "#8fa078")
    jar(-2.09, "#e9d8b0", .19, .092)
    bowls(-1.85)


# ---------- 상과 상 위의 물건 ----------
def counter():
    box("counter", 5.24, .12, 1.17, "#a3693c", .35, .94, .12, soft=.04, steps=3)
    box("counter", 5.26, .045, .07, "#c98a4b", .35, .990, .690, soft=.02, steps=3)
    for i in range(13):
        box("counter", .386, .84, .08, ["#6b3d27", "#744329"][(i * 5 // 3) % 2], -2.05 + i * .4, .47, .5, soft=.016)
    for x in (-2.21, 2.91):
        box("counter", .10, .86, .72, "#6b3d27", x, .46, .16, soft=.02)
    box("counter", 5.26, .12, .15, "#4a2a1e", .35, .06, .535, soft=.025)
    tube("counter", "#a3693c", [(-2.15, .27, .66), (2.85, .27, .66)], .028, 10)                 # 발걸이
    for x in (-2.0, -.95, .05, 1.05, 2.05, 2.7):
        tube("counter", "#4a2a1e", [(x, .22, .53), (x, .24, .60), (x, .27, .66)], .017, 8)


def props():
    # 접시에 담긴 빵 세 개
    turned("props", "#e9d8b0", [(.135, .045), (.145, .04), (.12, .014), (.07, 0), (0, 0)], 1.55, 1.0, .25, seg=24)
    turned("props", "#e9d8b0", [(0, .02), (.10, .022), (.135, .045)], 1.55, 1.0, .25, seg=24)
    for a, b, s in ((-.055, .035, 1), (.06, .03, .95), (0, -.05, 1.03)):
        ball("props", "#b87a43", 1.55 + a, 1.065, .25 + b, .062 * s, .048 * s, .058 * s)
        ball("props", "#d9a25a", 1.55 + a, 1.096, .25 + b, .036 * s, .020 * s, .034 * s, seg=12)
    # 젓가락 통
    turned("props", "#8fa078", [(.066, .20), (.078, .235), (.088, .23), (.090, .18), (.086, .03), (.074, 0), (0, 0)], 1.95, 1.0, -.1)
    turned("props", "#5f7a80", [(.091, .135), (.0925, .13), (.0925, .105), (.091, .10)], 1.95, 1.0, -.1)
    for i in range(5):
        dx, dz = (i - 2) * .022, (i % 2) * .04 - .02
        tube("props", "#e9d8b0", [(1.95 + dx * .6, 1.05, -.1 + dz * .6), (1.95 + dx * 2.1, 1.43 - abs(i - 2) * .012, -.1 + dz * 1.6)], [.009, .012], 6)
    # 쟁반과 찻잔
    box("props", .54, .03, .38, DARK, -1.35, 1.02, .2, soft=.014, steps=2)
    for w, d, x, z in ((.54, .025, 0, .18), (.54, .025, 0, -.18), (.025, .36, .26, 0), (.025, .36, -.26, 0)):
        box("props", w, .035, d, "#7a4a30", -1.35 + x, 1.04, .2 + z, soft=.011)
    for i in range(3):
        cup("props", [CREAM, RED, CREAM][i], -1.50 + i * .15, 1.035, .18 + (i % 2) * .08)
    # 라디오
    box("props", .44, .27, .2, "#8c5a34", 2.45, 1.155, .1, soft=.055, steps=4)
    turned("props", "#5f3524", [(0, .012), (.094, .012), (.102, .004), (.102, -.01)], 2.355, 1.155, .20, (90, 0, 0), 20)
    turned("props", "#e2c995", [(0, .022), (.075, .020), (.082, .010), (.082, 0)], 2.355, 1.155, .20, (90, 0, 0), 20)
    box("props", .13, .055, .02, "#ffd98a", 2.555, 1.20, .20, soft=.008)
    for x in (2.52, 2.59):
        turned("props", "#e2c995", [(0, .022), (.020, .020), (.024, 0)], x, 1.115, .20, (90, 0, 0), 12)
    for x in (2.30, 2.60):
        for z in (.04, .16):
            turned("props", "#43261f", [(.022, .03), (.018, 0), (0, 0)], x, 1.0, z, seg=10)
    tube("props", "#c3ccd4", [(2.62, 1.28, .04), (2.74, 1.52, .0)], .007, 6)
    ball("props", "#c3ccd4", 2.74, 1.525, .0, .014, seg=8)


def cup(part, color, x, y, z):
    turned(part, color, [(.082, .098), (.088, .105), (.094, .098), (.090, .055), (.070, .012), (.052, 0), (0, 0)], x, y, z)
    turned(part, color, [(0, .030), (.056, .036), (.076, .070), (.082, .098)], x, y, z)


def hatch_sill():
    for i in range(3):
        cup("room", [CREAM, RED, CREAM][i], .5 + i * .22, 1.355, WZ + .16)
    turned("room", "#a65a3a", [(.075, .13), (.088, .135), (.092, .12), (.086, .10), (.068, .01), (.06, 0), (0, 0)], 2.55, 1.355, WZ + .14)
    turned("room", "#43261f", [(0, .115), (.078, .115)], 2.55, 1.355, WZ + .14)
    for k in range(9):
        a, up_ = k * 2.4, .20 + .024 * k
        leaf("room", ["#6c8561", "#52704d"][k % 2], 2.55, 1.355 + up_, WZ + .14, a, .155 - .008 * k, .075, 12 + 7 * k)


def leaf(part, color, x, y, z, a, length, width, rise, thick=.012):
    """가운데가 살짝 접히고 끝이 아래로 휘는 잎."""
    e = radians(rise)

    def f(u, v):
        t, s = v, (u - .5) * 2
        w = width * (sin(pi * min(1, t * .90 + .10)) ** .55)
        out, h = length * t * cos(e), length * (t * sin(e) - .32 * t * t) - s * s * w * .28
        return Vector((x + sin(a) * out + cos(a) * s * w, y + h, z + cos(a) * out - sin(a) * s * w))

    sheet(part, color, f, 6, 9, thick)


# ---------- 바닥에 놓인 것 ----------
def stool():
    """원점이 의자 가운데 바닥이다."""
    pivots["stool"] = (0, 0, 0)
    turned("stool", "#8c3b2e", [(0, .774), (.15, .771), (.220, .756), (.258, .724), (.264, .692), (.252, .660), (.224, .643), (0, .643)], seg=28)
    tube("stool", "#73302a", ring(0, .676, 0, .259, .259, 28), .011, 6, closed=True)
    turned("stool", DARK, [(0, .648), (.215, .648), (.222, .632), (.212, .612), (.10, .598), (.055, .575), (0, .575)], seg=24)
    turned("stool", "#3b2119", [(.055, .61), (.040, .54), (.034, .40), (.034, .20), (.042, .11), (.075, .065), (.16, .045), (.205, .030), (.215, .012), (.21, 0), (0, 0)], seg=24)
    tube("stool", "#3b2119", ring(0, .30, 0, .15, .15, 24), .014, 7, closed=True)
    for k in range(3):
        a = k * 2 * pi / 3 + .3
        tube("stool", "#3b2119", [(.03 * sin(a), .30, .03 * cos(a)), (.15 * sin(a), .30, .15 * cos(a))], .011, 6)


def lamp():
    """갓만 있다. 원점은 갓의 가운데이고, 줄과 전구와 빛은 화면이 그린다."""
    pivots["lamp"] = (0, 0, 0)
    turned("lamp", "#d08a3c", [(.045, .125), (.075, .118), (.090, .095), (.135, .070), (.205, .025), (.262, -.035), (.298, -.095), (.312, -.118), (.306, -.128),
                               (.292, -.118), (.250, -.042), (.195, .012), (.120, .055), (.045, .080)], seg=28)
    turned("lamp", DARK, [(0, .185), (.022, .18), (.030, .15), (.050, .135), (.055, .115), (0, .11)], seg=14)


def plant():
    x, z = -2.75, 1.75
    turned("plant", "#8c4a30", [(.215, .035), (.225, .03), (.205, 0), (0, 0)], x, 0, z, seg=24)
    turned("plant", "#a65a3a", [(.185, .335), (.205, .345), (.218, .335), (.218, .285), (.198, .272), (.182, .15), (.150, .02), (0, .02)], x, 0, z, seg=24)
    turned("plant", "#43261f", [(0, .315), (.19, .31)], x, 0, z, seg=24)
    tube("plant", "#6b4a30", [(x, .30, z), (x + .02, .55, z - .01), (x - .015, .85, z + .01), (x + .01, 1.14, z)], [.026, .022, .017, .010], 8)
    golden = pi * (3 - 5 ** .5)                             # 도톰한 잎이 둥근 수풀을 이룬다
    for k in range(22):
        h = 1 - (k + .5) / 22 * 1.62
        a, flat = k * golden, (1 - h * h) ** .5
        size = 1 - .12 * h + .06 * sin(k * 2.1)
        tilt = 90 - 58 * h
        ball("plant", ["#6c8561", "#52704d", "#6c8561"][k % 3], x + .20 * flat * sin(a), .89 + .25 * h, z + .20 * flat * cos(a), .105 * size, .165 * size, .062 * size,
             (tilt, a * 180 / pi, 0), seg=12)


def rug():
    x, z = -1.6, 2.35
    turned("rug", "#7a3a36", [(0, .028), (.95, .028), (.95, 0)], x, 0, z, seg=48, wide=(1, .62))
    for r, w, color in ((.885, .062, "#7a3a36"), (.765, .058, "#d9b98a"), (.655, .052, "#d9b98a"), (.545, .060, "#8c4a42"), (.425, .060, "#7a3a36"), (.305, .060, "#8c4a42"), (.185, .062, "#7a3a36")):
        tube("rug", color, ring(x, .026, z, r, r * .62, 48), w, 8, closed=True, flat=.36)
    ball("rug", "#d9b98a", x, .026, z, .12, .024, .08)


def roof_snow():
    box("room", 6.86, .11, .36, TRIM, -.02, 3.64, KZ, soft=.03)
    box("room", .36, .11, 8.66, TRIM, -3.25, 3.64, -.82, soft=.03)

    def bank(length, place, seed):
        """지붕 끝에 쌓인 눈. 높이가 천천히 오르내리고 군데군데 처마 아래로 늘어진다."""
        n, m = int(length / .075), 12
        bm = bmesh.new()
        rows = []
        for i in range(n + 1):
            s = length * i / n
            end = min(1, (s + .02) / .22, (length - s + .02) / .22) ** .5
            high = (.125 + .035 * sin(s * 2.3 + seed) + .030 * sin(s * 5.1 + seed * 2)) * end
            sag = max(0, sin(s * 3.7 + seed * 3) * .5 + sin(s * 6.3 + seed) * .5) ** 1.5 * .13 * end
            row = []
            for j in range(m + 1):
                a = pi * j / m
                side = cos(a) * (.215 + .018 * sin(s * 4.4 + seed)) * (.4 + .6 * end)
                low = -sag * max(0, cos(a)) ** 6 - .045 * abs(cos(a)) ** 8
                row.append(bm.verts.new(place(s, side, 3.69 + high * sin(a) ** .75 + low)))
            rows.append(row)
        for a, b in zip(rows, rows[1:]):
            for j in range(m):
                bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
            bm.faces.new((a[0], b[0], b[m], a[m]))
        bm.faces.new(rows[0])
        bm.faces.new(rows[-1])
        put("room", "#e6eefa", bm)

    bank(6.9, lambda s, side, y: (-3.42 + s, y, KZ + side), .7)
    bank(8.7, lambda s, side, y: (-3.25 + side, y, -5.18 + s), 2.1)


# ---------- 모으기 ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
for make in (floor, left_wall, door, clock, partition, noren, menu_and_shelf, hatch_sill, counter, props, stool, lamp, plant, rug, roof_snow):
    make()
save("hall", OUT)
