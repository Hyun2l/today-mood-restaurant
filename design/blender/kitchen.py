"""주방 제작 코드. 자리와 색은 처음 화면과 동일, 모양만 둥글게 수정. 요리와 조리 동작은 화면 코드에 위치.

/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python design/blender/kitchen.py -- design/blender/kitchen.blend
그다음 export.py로 .glb 내보내기 필요. 좌표는 화면(three.js)과 동일: x 오른쪽, y 위, z 앞. 움직이는 것이 없어 한 부분(kitchen)으로 구성.
"""
import sys
from math import cos, pi, sin
from pathlib import Path

import bmesh
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from shapes import *  # noqa: E402,F403

OUT = sys.argv[-1]
K = "kitchen"
WALL, TILES = "#d9c9a0", ["#9cbcb4", "#7fa3a0"]
CABINET, DOOR, STEEL, IRON = "#59636b", "#6b757d", "#aab4ba", "#2f363c"
WOOD, COPPER, DUSK, GREEN = "#c99a5e", "#b87a43", "#43261f", "#3f6f68"
FRONT = KZ + .72                      # 조리대 문이 있는 앞면
SINK = (-.30, KZ + .43)               # 홀에서 창 너머로 보이는 왼쪽 끝이 x=-1.15 (그릇이 보이도록 싱크대 간격 확보)
TOP = 1.0175                          # 조리대 윗면


# ---------- 도구 ----------
def loft(color, levels, corner=5, lid=True, hole=None):
    """모서리가 둥근 네모를 층층이 쌓아 이은 모양. levels는 (높이, 가운데 x, 가운데 z, 너비, 깊이, 모서리 반지름).
    lid=False는 위가 열린 모양, hole 지정 시 위를 막고 그 네모만큼 구멍 추가."""
    bm = bmesh.new()

    def around(y, cx, cz, w, d, r):
        return [bm.verts.new((cx + sx * (w / 2 - r) + r * cos(a), y, cz + sz * (d / 2 - r) + r * sin(a)))
                for sx, sz, start in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270))
                for a in ((start + 90 * k / (corner - 1)) * pi / 180 for k in range(corner))]

    rings = [around(*level) for level in levels]
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(rings[0])
    if hole:
        edges = [bm.edges.get((r[i], r[(i + 1) % n])) or bm.edges.new((r[i], r[(i + 1) % n])) for r in (rings[-1], around(*hole)) for i in range(n)]
        bmesh.ops.triangle_fill(bm, use_beauty=True, edges=edges, normal=(0, 1, 0))
    elif lid:
        bm.faces.new(rings[-1])
    put(K, color, bm)


def arc(cx, cy, cz, r, a0, a1, n=10, flat=1.0, plane="xy"):
    """원의 일부를 따라가는 점들. 각도는 도."""
    pts = []
    for i in range(n + 1):
        a = (a0 + (a1 - a0) * i / n) * pi / 180
        u, v = r * cos(a), r * sin(a) * flat
        pts.append((cx + u, cy + v, cz) if plane == "xy" else (cx + u, cy, cz + v) if plane == "xz" else (cx, cy + v, cz + u))
    return pts


# ---------- 벽 ----------
def back_wall():
    box(K, 6.6, 3.6, .12, WALL, 0, 1.8, KZ, soft=.02)
    for i in range(22):
        for j in range(4):                                  # 가운데가 도톰한 타일
            box(K, .279, .279, .05, TILES[(i + j) % 2], -3.1 + i * .295, 1.15 + j * .295, KZ + .059, soft=.020, steps=2)
    box(K, 6.52, .055, .08, TILES[1], 0, 2.205, KZ + .07, soft=.026, steps=3)       # 타일 위를 마무리하는 띠


# ---------- 조리대 ----------
def worktop():
    left, right = -2.24, 3.18
    wide, mid = right - left, (left + right) / 2
    box(K, wide - .10, .14, .52, IRON, mid, .08, KZ + .36, soft=.02)                 # 발이 들어가는 자리
    z = KZ + .40
    loft(CABINET, [(.13, mid, z, wide - .04, .56, .03), (.14, mid, z, wide - .01, .59, .035), (.16, mid, z, wide, .60, .035), (.95, mid, z, wide, .60, .035)], lid=False)
    z, w, d = KZ + .42, wide + .06, .71                       # 상판 (개수대 자리는 구멍)
    edge = [(.9425, -.050), (.947, -.022), (.962, -.004), (.980, 0), (.998, -.004), (1.013, -.022), (1.0175, -.050), (1.0175, -.070)]
    loft(STEEL, [(y, mid, z, w + s, d + s, .05) for y, s in edge], hole=(1.0175, SINK[0], SINK[1], .60, .40, .07))
    box(K, .03, .60, .42, DOOR, right + .005, .54, KZ + .40, soft=.014)              # 옆면
    n = 6
    step = (wide - .06) / n
    for i in range(n):
        x = left + .03 + step * (i + .5)
        box(K, step - .05, .15, .04, DOOR, x, .845, FRONT - .015, soft=.018)         # 서랍
        box(K, step - .05, .53, .04, DOOR, x, .465, FRONT - .015, soft=.018)         # 문
        if i == 4:                                          # 가스레인지 밑은 서랍 대신 불 조절 손잡이
            for s in (-1, 0, 1):
                turned(K, DUSK, [(0, .042), (.034, .040), (.042, .030), (.045, 0), (0, 0)], x + s * .21, .845, FRONT, turn=(90, 0, 0), seg=16)
                box(K, .010, .044, .008, CREAM, x + s * .21, .858, FRONT + .042, soft=.003)
        else:
            tube(K, COPPER, [(x - .09, .845, FRONT + .004), (x - .075, .845, FRONT + .034), (x + .075, .845, FRONT + .034), (x + .09, .845, FRONT + .004)], .011, seg=8)
        ball(K, COPPER, x + (step / 2 - .09) * (1 if i % 2 == 0 else -1), .64, FRONT + .022, .022)
    x = left + .03 + step * 5.5                                                       # 맨 오른쪽 서랍 손잡이에 건 행주
    hang = lambda u, v: (x - .10 + .20 * u, .862 - .36 * v, FRONT + .050 + .008 * sin(u * pi * 3) * v)
    sheet(K, CREAM, hang, 12, 14, .012, keep=lambda u, v: not .70 < v < .84)
    sheet(K, RED, hang, 12, 14, .012, keep=lambda u, v: .70 < v < .84)


def sink():
    x, z = SINK
    bowl = [(.800, .50, .30, .06), (.815, .56, .36, .08), (1.010, .59, .39, .07), (1.014, .65, .45, .09), (1.030, .655, .455, .09),
            (1.036, .63, .43, .08), (1.030, .585, .385, .07), (1.010, .57, .37, .07), (.850, .54, .34, .07), (.832, .50, .30, .06), (.828, .44, .24, .05)]
    loft(STEEL, [(y, x, z, w, d, r) for y, w, d, r in bowl])
    turned(K, IRON, [(0, .005), (.026, .004), (.032, 0), (0, 0)], x, .829, z, seg=14)      # 물 빠지는 구멍
    turned(K, STEEL, [(0, .035), (.035, .034), (.045, .02), (.047, 0), (0, 0)], x, 1.015, KZ + .17)
    tube(K, STEEL, [(x, 1.03, KZ + .17), (x, 1.24, KZ + .17), *arc(x, 1.30, KZ + .27, .10, 180, 10, plane="zy"), (x, 1.255, KZ + .372)], .017, seg=10)
    for s in (-1, 1):
        ball(K, STEEL, x + s * .11, 1.045, KZ + .17, .030, .026)
        tube(K, STEEL, [(x + s * .11, 1.05, KZ + .17), (x + s * .11, 1.09, KZ + .17), (x + s * .155, 1.10, KZ + .19)], .010, seg=8)


def dish(color, rim, x, y, z, r, turn=(0, 0, 0)):
    """가장자리에 색 띠가 하나 있는 납작한 접시."""
    turned(K, color, [(0, .004), (r * .62, .004), (r * .74, .010), (r * .97, .028), (r, .027), (r * .98, .019), (r * .74, -.002), (r * .60, -.010), (0, -.010)], x, y, z, turn=turn, seg=28)
    turned(K, rim, [(r * .83, .0195), (r * .84, .0215), (r * .91, .0275), (r * .92, .0255)], x, y, z, turn=turn, seg=28)


def bowl(color, x, y, z, r=.088, h=.072):
    turned(K, color, [(r * .93, h - .004), (r, h), (r * 1.01, h - .008), (r * .90, h * .45), (r * .58, .010), (r * .52, 0), (0, 0)], x, y, z, seg=24)
    turned(K, color, [(r * .93, h - .004), (r * .82, h * .5), (r * .5, .022), (0, .018)], x, y, z, seg=24)


def dishes():
    """싱크대 왼쪽에 씻어서 정리한 그릇. 접시는 나무 꽂이에 세워서, 대접과 큰 접시는 포개서 배치."""
    left, right, z, gap = -1.155, -.835, KZ + .37, .098
    box(K, right - left, .026, .27, TRIM, (left + right) / 2, TOP + .016, z, soft=.011)
    for s in (-1, 1):
        for x in (left + .02, right - .02):
            tube(K, WOOD, [(x, TOP + .02, z + s * .105), (x, TOP + .128, z + s * .105)], .012, seg=8)
            ball(K, WOOD, x, TOP + .130, z + s * .105, .017)
        tube(K, WOOD, [(left + .02, TOP + .100, z + s * .105), (right - .02, TOP + .100, z + s * .105)], .010, seg=8)
    for i, (color, rim, r) in enumerate(((CREAM, RED, .145), (CREAM, RED, .145), (CREAM, GREEN, .125))):
        dish(color, rim, left + .052 + gap * i, TOP + .030 + r, z, r, turn=(0, -14, -83))
    for i, color in enumerate((CREAM, RED, CREAM, GREEN)):
        bowl(color, -.735, TOP + .034 * i, KZ + .36)
    for i in range(5):
        dish(CREAM, [RED, GREEN][i % 2], -1.36, TOP + .010 + .021 * i, KZ + .38, .150)
    for i, color in enumerate((GREEN, CREAM)):               # 엎어 둔 컵
        turned(K, color, [(0, .098), (.034, .098), (.040, .090), (.049, .008), (.047, 0), (0, 0)], -1.60 - .115 * i, TOP, KZ + .33 + .07 * i, seg=18)


def knives():
    """싱크대와 도마 사이의 칼꽂이. 손잡이는 앞쪽 위로 기울어진 방향."""
    x, y, z, lean = .140, TOP + .108, KZ + .29, 17
    s, c = sin(lean * pi / 180), cos(lean * pi / 180)
    at = lambda up_, out: (y + up_ * c - out * s, z + up_ * s + out * c)       # 기울어진 나무 토막을 기준으로 한 위치
    box(K, .200, .180, .125, TRIM, x, y, z, soft=.014, turn=(lean, 0, 0), steps=3)
    box(K, .200, .034, .155, DARK, x, TOP + .016, z - .012, soft=.012)
    for dx, out, blade, grip in ((-.066, 0, .058, .100), (0, 0, .078, .115), (.066, 0, .098, .130)):
        by, bz = at(.090 + blade / 2 - .004, out)
        box(K, .012, blade + .012, .058, STEEL, x + dx, by, bz, soft=.002, turn=(lean, 0, 0))
        hy, hz = at(.090 + blade + grip / 2, out)
        box(K, .028, grip, .044, DUSK, x + dx, hy, hz, soft=.010, turn=(lean, 0, 0), steps=3)
        for k in (-.24, .24):
            ry, rz = at(.090 + blade + grip * (.5 + k), out)
            ball(K, COPPER, x + dx + .013, ry, rz, .0055, seg=8)


def stove():
    box(K, 1.26, .035, .56, IRON, 1.57, 1.030, KZ + .43, soft=.016)
    for x, r in ((1.25, .235), (1.90, .19)):
        tube(K, CABINET, ring(x, 1.050, KZ + .42, r, r, 28), .012, seg=6, closed=True)


def pot(color, x, z, r, h, y=1.056):
    """뚜껑 덮은 냄비."""
    turned(K, color, [(r * .97, h), (r * 1.035, h - .004), (r * 1.04, h - .02), (r, h - .034), (r * .985, h * .35), (r * .93, .035), (r * .80, 0), (0, 0)], x, y, z, seg=28)
    turned(K, color, [(0, .072), (r * .30, .066), (r * .70, .042), (r * .97, .010), (r * .99, -.006), (r * .90, -.012), (0, -.012)], x, y + h, z, seg=28)
    turned(K, WOOD, [(0, .040), (.022, .036), (.031, .022), (.024, .006), (.016, 0), (0, 0)], x, y + h + .068, z, seg=14)


def pots():
    x, z = 1.25, KZ + .42
    pot(RED, x, z, .270, .27)
    for s in (-1, 1):                                       # 큰 냄비의 양쪽 귀
        tube(K, RED, [(x + s * (.245 + .075 * sin(a)), 1.262, z + .078 * cos(a)) for a in (pi * i / 8 for i in range(9))], .019, seg=8)
    x, z = 1.90, KZ + .42
    pot(GREEN, x, z, .205, .19)
    tube(K, GREEN, [(x + .16, 1.205, z + .10), (x + .235, 1.215, z + .145)], .021, seg=10)
    tube(K, WOOD, [(x + .225, 1.214, z + .139), (x + .30, 1.226, z + .185), (x + .40, 1.240, z + .247)], [.018, .024, .021], seg=10)


def on_the_top():
    for x, w, h, color, lean in ((.38, .30, .44, WOOD, -11), (.53, .24, .32, TRIM, -15)):     # 벽에 기대 둔 도마
        box(K, w, h, .028, color, x, 1.018 + h / 2, KZ + .165 + (.055 if color == TRIM else 0), soft=.013, turn=(lean, 0, 0))
    x, z = .78, KZ + .27
    turned(K, CREAM, [(.066, .150), (.078, .156), (.084, .146), (.080, .10), (.076, .03), (.066, 0), (0, 0)], x, 1.018, z, seg=20)      # 조리 도구 통
    turned(K, RED, [(.0835, .098), (.0845, .092), (.0825, .072), (.081, .068)], x, 1.018, z, seg=20)
    for dx, dz, top, head in ((-.055, .0, .40, .034), (.012, -.03, .45, .030), (.060, .012, .38, .036)):
        tube(K, WOOD, [(x + dx * .3, 1.05, z + dz * .3), (x + dx * 1.15, 1.018 + top, z + dz * 1.15)], .010, seg=8)
        ball(K, WOOD, x + dx * 1.22, 1.018 + top + .028, z + dz * 1.2, head, .046, .013)
    for i, (color, lid, h) in enumerate(((CREAM, RED, .17), (GREEN, WOOD, .22), (CREAM, WOOD, .15))):      # 양념 단지
        x = 2.52 + i * .20
        turned(K, color, [(.055, h), (.074, h - .012), (.080, h - .04), (.080, .03), (.070, 0), (0, 0)], x, 1.018, KZ + .24, seg=18)
        turned(K, lid, [(0, .040), (.050, .038), (.062, .028), (.062, .004), (.056, 0), (0, 0)], x, 1.018 + h, KZ + .24, seg=18)


# ---------- 벽에 달린 것 ----------
def hood():
    x, back = 1.55, KZ + .06
    at = lambda y, w, d, r: (y, x, back + d / 2, w, d, r)
    loft(DOOR, [at(2.800, 1.50, .80, .05), at(2.825, 1.485, .79, .05), at(2.93, 1.24, .70, .06), at(3.08, .98, .61, .07), at(3.22, .76, .54, .07), at(3.32, .68, .52, .07)])
    loft(STEEL, [at(2.728, 1.46, .78, .05), at(2.720, 1.50, .80, .06), at(2.728, 1.535, .82, .07), at(2.788, 1.535, .82, .07), at(2.804, 1.51, .81, .06)])       # 아래쪽 테두리
    loft(IRON, [at(2.7165, 1.36, .70, .05), at(2.722, 1.36, .70, .05)])                # 밑에서 보이는 안쪽
    loft(CABINET, [at(3.28, .60, .50, .07), at(3.90, .60, .50, .07)])                  # 굴뚝
    for y in (3.345, 3.60):
        loft(DOOR, [at(y - .026, .60, .50, .07), at(y - .020, .645, .525, .08), at(y + .020, .645, .525, .08), at(y + .026, .60, .50, .07)])
    loft(CABINET, [at(3.885, .60, .50, .07), at(3.900, .73, .565, .09), at(3.945, .74, .57, .09), at(3.965, .69, .55, .09)])
    turned(K, "#e6eefa", [(0, .105), (.12, .098), (.23, .070), (.31, .028), (.335, .0), (.30, -.012), (0, -.012)], x, 3.962, back + .275, seg=24, wide=(1, .78))


def pans():
    y, z = 2.95, KZ + .25
    tube(K, DUSK, [(-2.12, y, z), (.20, y, z)], .017, seg=10)
    for x in (-2.12, .20):
        ball(K, DUSK, x, y, z, .030)
    for x in (-2.04, -.93, .12):                            # 벽에 단 받침
        tube(K, DUSK, [(x, y, z), (x, y + .012, z - .10), (x, y + .02, KZ + .07)], .013, seg=8)
        turned(K, DUSK, [(0, .018), (.030, .016), (.038, 0), (0, 0)], x, y + .02, KZ + .062, turn=(90, 0, 0), seg=14)
    for i, (color, r) in enumerate(((IRON, .20), (COPPER, .16), (IRON, .14), (STEEL, .17), (COPPER, .13))):
        x, cy = -1.85 + i * .44, 2.45 - r
        turned(K, color, [(0, .004), (r * .72, .004), (r * .84, .014), (r * .95, .046), (r * .985, .052), (r * 1.01, .044), (r * .90, -.008), (r * .78, -.026), (0, -.028)], x, cy, z, turn=(90, 0, 0), seg=28)
        tube(K, color, [(x, 2.435, z + .038), (x, 2.50, z + .046), (x, 2.60, z + .030), (x, 2.74, z + .020), (x, 2.825, z + .018)], [.020, .017, .016, .020, .017], seg=10)
        tube(K, color, [(x + .026 * cos(a), 2.848 + .026 * sin(a), z + .018) for a in (2 * pi * k / 14 for k in range(14))], .008, seg=6, closed=True)
        tube(K, DUSK, [(x, 2.872, z + .036), (x, 2.862, z + .020), (x, 2.880, z + .004), *[(x, y + .026 * sin(a), z - .026 * cos(a)) for a in (pi * k / 6 for k in range(-1, 7))]], .007, seg=6)


# ---------- 냉장고, 홀 쪽 조리대 ----------
def fridge():
    x, body, edge = -2.70, "#c9b594", KZ + .80
    levels = [(.085, -.03), (.092, -.008), (.105, 0), (1.810, 0), (1.838, -.008), (1.863, -.030), (1.882, -.064), (1.892, -.106), (1.894, -.150)]
    loft(body, [(y, x, KZ + .48, .86 + s, .62 + s, .085 + s * .3) for y, s in levels])
    box(K, .80, .10, .56, DUSK, x, .055, KZ + .48, soft=.015)                        # 바닥에 닿는 받침
    box(K, .82, 1.14, .075, body, x, .690, edge, soft=.036, steps=3)                 # 아래 문
    box(K, .82, .52, .075, body, x, 1.560, edge, soft=.036, steps=3)                 # 위 문
    for y0, y1 in ((.92, 1.20), (1.38, 1.60)):
        tube(K, CABINET, [(x + .33, y0, edge + .030), (x + .33, y0 + .025, edge + .072), (x + .33, y1 - .025, edge + .072), (x + .33, y1, edge + .030)], .017, seg=10)
    box(K, .15, .19, .008, CREAM, x - .14, 1.565, edge + .042, soft=.003, turn=(0, 0, -5))      # 자석으로 붙인 쪽지
    ball(K, RED, x - .135, 1.640, edge + .048, .020, .020, .012)
    y, z = 1.893, KZ + .46                                  # 냉장고 위 바구니
    turned(K, WOOD, [(.205, .17), (.228, .176), (.232, .160), (.218, .10), (.196, .03), (.180, 0), (0, 0)], x, y, z, seg=28, wide=(1.25, .92))
    for h, r in ((.055, .208), (.105, .222)):
        tube(K, TRIM, ring(x, y + h, z, r * 1.25, r * .92, 32), .010, seg=6, closed=True)
    turned(K, CREAM, [(0, .235), (.08, .228), (.15, .205), (.198, .165), (.20, .14), (0, .14)], x, y, z, seg=24, wide=(1.25, .92))


def prep_table():
    x, z = 1.45, WZ - .42
    box(K, 2.80, .12, .50, DARK, x, .065, z, soft=.02)
    box(K, 2.90, .86, .60, PANEL[1], x, .53, z, soft=.035, steps=3)
    box(K, 2.97, .075, .69, WOOD, x, .9675, z, soft=.034, steps=3)                   # 윗면 높이 1.005 (도마를 놓는 자리)
    box(K, .03, .60, .40, PANEL[0], x + 1.452, .52, z, soft=.014)
    for i in range(4):
        cx = x - 1.45 + .03 + .71 * (i + .5)
        box(K, .67, .70, .035, PANEL[0], cx, .55, z - .30, soft=.015)
        ball(K, COPPER, cx + (.26 if i % 2 == 0 else -.26), .72, z - .325, .022)


# ---------- 모으기 ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
for make in (back_wall, worktop, sink, dishes, knives, stove, pots, on_the_top, hood, pans, fridge, prep_table):
    make()
save(K, OUT)
