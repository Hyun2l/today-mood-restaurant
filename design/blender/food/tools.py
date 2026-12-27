"""음식을 만들 때 함께 쓰는 도구. ingredients.py(재료), dishes.py와 plated.py(완성 요리), cooked.py(익힌 조각)가 불러 쓴다.

색 뒤에 표시를 붙이면 칠하는 법이 달라진다: ~ 옆 색과 번지게, ^ 모서리를 밝게, ! 그늘을 넣지 않게(썰어야 드러나는 단면).
"""
import os
import random
import sys
from math import cos, pi, radians, sin, sqrt
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shapes import ball, material, parts, put, ring, sheet, tube, turned  # noqa: E402,F401

X0, X1, CUTS = -.46, .40, 12
AT = [X0 + (X1 - X0) * j / CUTS for j in range(CUTS + 1)]
TAU = 2 * pi
GREEN, LEAF, LIME, DARK, CREAM, WHITE = "#56813a", "#6f9a4c", "#9cbf62", "#2f5a34", "#ffe6a6", "#fff6dc"
DIM = {}                                                     # 부분 이름 → 틈새 그늘의 세기 (보통 1.15)
ROUGH = {}                                                   # 부분 이름 → 표면을 울퉁불퉁하게 하는 정도


def grain(x, y, z, k=1.0):
    """-1~1 사이의 잔잔한 무늬 값."""
    return noise.noise(Vector((x * k, y * k, z * k)))


def mix(a, b, t):
    """두 색을 t만큼 섞는다."""
    t = max(0, min(1, t))
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (1, 3, 5))


def shade(stops, t):
    """(위치, 색) 목록에서 t 자리의 색. 색 수를 줄이려고 24단계로 끊는다."""
    t = round(max(0, min(1, t)) * 24) / 24
    for (a, c), (b, d) in zip(stops, stops[1:]):
        if t <= b:
            return mix(c, d, (t - a) / max(1e-6, b - a))
    return stops[-1][1]


def faces(part, color, polys):
    """앞뒤를 정해서 그리는 면. polys는 (점 목록)의 목록이고 바깥에서 볼 때 반시계로 적는다."""
    bm = bmesh.new()
    seen = {}
    for poly in polys:
        vs = []
        for p in poly:
            key = tuple(round(c, 5) for c in p)
            if key not in seen:
                seen[key] = bm.verts.new(p)
            if seen[key] not in vs:
                vs.append(seen[key])
        if len(vs) > 2:
            try:
                bm.faces.new(vs).smooth = True
            except ValueError:
                pass
    me = bpy.data.meshes.new("t")
    bm.to_mesh(me)
    bm.free()
    parts.setdefault((part, color), bmesh.new()).from_mesh(me)
    bpy.data.meshes.remove(me)


def paint_faces(part, by):
    for color, polys in by.items():
        faces(part, color, polys)


def box(part, w, h, d, color, x, y, z, soft=.015, turn=(0, 0, 0), steps=3):
    """모서리를 둥글린 상자. 모서리는 조금 밝게 칠한다."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * w, v.co.y * h, v.co.z * d))
    soft = min(soft, min(w, h, d) * .45)
    if soft > .002:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=soft, segments=steps if soft > .005 else 1, profile=.5, affect="EDGES")
    put(part, color if color[-1] in "~^!" else color + "^", bm, (x, y, z), turn)


def loaf(part, x0, x1, size, skin, inside, y=None, z=0, wob=None, spots=None, seg=28, flat=.9, rings=26):
    """x를 따라 눕힌 재료. size(u)는 (앞뒤 반지름, 위아래 반지름), skin(u, a)는 겉색이고 서로 번진다.
    inside는 단면의 (바깥, 안쪽, 색). 색이 함수면 (a, k, x)를 받고, 넷째 값만큼 잘게 나눠 번지게 칠한다."""
    round_ = [x0 + (x1 - x0) * (1 - cos(pi * i / rings)) / 2 for i in range(rings + 1)]
    xs = []
    for x in sorted(round_ + [c for c in AT if x0 < c < x1]):
        if not xs or x - xs[-1] > .004:
            xs.append(x)
        elif x in AT:
            xs[-1] = x
    top = max(size(i / 20)[1] for i in range(21))

    def at(x, k, i):
        u = (x - x0) / (x1 - x0)
        a = 2 * pi * i / seg
        rz, ry = size(u)
        w = wob(u, a) if wob else 1
        cy = y(u) if callable(y) else top * flat if y is None else y
        cz = z(u) if callable(z) else z
        return x, cy + max(-ry * flat, ry * w * sin(a)) * k, cz + rz * w * cos(a) * k

    by = {}
    for xa, xb in zip(xs, xs[1:]):
        u = ((xa + xb) / 2 - x0) / (x1 - x0)
        for i in range(seg):
            by.setdefault(skin(u, (i + .5) / seg) + "~", []).append((at(xa, 1, i), at(xb, 1, i), at(xb, 1, i + 1), at(xa, 1, i + 1)))
    ends = [c for c in AT if x0 + .004 < c < x1 - .004] + ([x1] if min(size(1)) > .01 else [])
    for x in ends:
        s = x - .0012
        for hi, lo, color, *n in inside:
            n = n[0] if n else 1
            for j in range(n):
                k1, k0 = hi + (lo - hi) * j / n, hi + (lo - hi) * (j + 1) / n
                for i in range(seg):
                    c = color((i + .5) / seg, (k0 + k1) / 2, x) if callable(color) else color
                    q = [at(x, k1, i), at(x, k1, i + 1), at(x, k0, i + 1), at(x, k0, i)] if k0 > 1e-6 else [at(x, k1, i), at(x, k1, i + 1), at(x, 0, 0)]
                    by.setdefault(c + ("~!" if n > 1 else "!"), []).append([(s, py, pz) for _, py, pz in q[::-1]])
        for k, a, r, c in (spots or ()):
            _, cy, cz = at(x, 0, 0)
            rz, ry = size((x - x0) / (x1 - x0))
            if min(rz, ry) < .03:
                continue
            by.setdefault(c + "!", []).append([(s + .0008, cy + ry * k * sin(a) + r * sin(t), cz + rz * k * cos(a) + r * cos(t)) for t in (-pi * i / 4 for i in range(8))])
    if min(size(0)) > .01:
        for i in range(seg):
            by.setdefault(skin(0, (i + .5) / seg) + "~", []).append((at(x0, 1, i), at(x0, 1, i + 1), at(x0, 0, 0)))
    paint_faces(part, by)


def block(part, h, d, color, cap=None, r=.03, y0=0, z0=0, nz=12, ny=7, wave=lambda x, z: 0):
    """모서리가 둥근 덩어리. color(x, t, s)와 cap(x, t, s)는 겉과 단면의 색이다: t는 아래 0~위 1, s는 뒤 -1~앞 1."""
    cap = cap or color
    r = min(r, h * .48, d * .48)
    ys = [r - r * cos(pi / 2 * i / 4) for i in range(5)] + [r + (h - 2 * r) * i / ny for i in range(1, ny)] + [h - r + r * sin(pi / 2 * i / 4) for i in range(5)]
    half = lambda y: d / 2 - r + sqrt(max(0, r * r - max(0, r - y, y - h + r) ** 2))  # noqa: E731
    ring_ = [(y, half(y)) for y in ys] + [(h, half(h) * (1 - 2 * i / nz)) for i in range(1, nz)] + [(y, -half(y)) for y in ys[::-1]] + [(0, -half(0) * (1 - 2 * i / nz)) for i in range(1, nz)]
    xs = [(X0, r * .8), (X0 + r * .25, r * .3), (X0 + r * .8, 0)]
    for a, b in zip(AT, AT[1:]):
        xs += [(q, 0) for q in ((a + b) / 2, b) if q > X0 + r]

    def at(x, inset, y, z):
        m = 1 - 2 * inset / d
        n = 1 - 2 * inset / h
        y = h / 2 + (y - h / 2) * n
        return x, y0 + y + wave(x, z) * y / h, z0 + z * m
    by = {}
    for (xa, ia), (xb, ib) in zip(xs, xs[1:]):
        for (ya, za), (yb, zb) in zip(ring_, ring_[1:] + ring_[:1]):
            c = color((xa + xb) / 2, (ya + yb) / 2 / h, (za + zb) / d)
            by.setdefault(c + "~", []).append((at(xa, ia, ya, za), at(xb, ib, ya, za), at(xb, ib, yb, zb), at(xa, ia, yb, zb)))
    for x, inset, out in [(X0, r * .8, -1)] + [(b, 0, 1) for b in AT[1:]]:
        for ya, yb in zip(ys, ys[1:]):
            for j in range(nz):
                sa, sb = -1 + 2 * j / nz, -1 + 2 * (j + 1) / nz
                q = [at(x, inset, ya, sb * half(ya)), at(x, inset, ya, sa * half(ya)), at(x, inset, yb, sa * half(yb)), at(x, inset, yb, sb * half(yb))]
                q = [(px - .0012 * (out > 0), py, pz) for px, py, pz in q]
                by.setdefault(cap(x, (ya + yb) / 2 / h, (sa + sb) / 2) + "~!", []).append(q if out > 0 else q[::-1])
    paint_faces(part, by)


def disc(part, r, h, top, side=None, wide=(1, 1), turn=(0, 0, 0), at=(0, 0, 0), seg=26, n=7, bulge=.0, soft=.25, wob=None, under=None):
    """색이 번지는 둥근 판. top(k, a)는 윗면 색(k는 가운데 0~가장자리 1, a는 한 바퀴 0~1), side는 옆면 색."""
    x, y, z = map(radians, turn)
    m = Matrix.Translation(at) @ Matrix.Rotation(y, 4, "Y") @ Matrix.Rotation(z, 4, "Z") @ Matrix.Rotation(x, 4, "X")
    side = side or (lambda t, a: top(1, a))
    e = h * soft

    def p(k, y_, i):
        a = 2 * pi * i / seg
        w = wob(a) if wob else 1
        return tuple(m @ Vector((r * k * w * wide[0] * cos(a), y_, r * k * w * wide[1] * sin(a))))
    prof = [(j / n * (1 - e / r * .8), h / 2 + bulge * (1 - (j / n) ** 2)) for j in range(n + 1)]
    edge = [(1 - e / r * .8 * (1 - sin(pi / 2 * j / 3)), h / 2 - e + e * cos(pi / 2 * j / 3)) for j in range(1, 4)]
    low = [(k, -y_) for k, y_ in edge[::-1]] + [(prof[-1][0], -h / 2), (0, -h / 2)]
    rows = prof + edge + low
    by = {}
    for (ka, ya), (kb, yb) in zip(rows, rows[1:]):
        for i in range(seg):
            a, k = (i + .5) / seg, (ka + kb) / 2
            c = top(k, a) if ya > h / 2 - 1e-6 and yb > h / 2 - 1e-6 else side((ya + yb) / 2 / h + .5, a) if k > .8 else (under or top)(k, a)
            q = [p(ka, ya, i), p(ka, ya, i + 1), p(kb, yb, i + 1), p(kb, yb, i)]
            by.setdefault(c + "~", []).append(q)
    paint_faces(part, by)


def egg(rz, ry=None, p=2.2, tip=0, thin=0):
    """양 끝이 둥근 굵기. p가 클수록 끝이 뭉툭하고, thin만큼 오른쪽이 가늘다."""
    ry = ry or rz
    return lambda u: tuple(r * max(tip, max(0, 1 - abs(2 * u - 1) ** p)) ** .5 * (1 - thin * u) for r in (rz, ry))


def coin(part, layers, h=.026, wide=(1, 1), turn=(0, 0, 0), at=(0, 0, 0), seg=22):
    """동글게 썬 조각. layers는 바깥부터 (반지름, 색)."""
    for n, (r, color) in enumerate(layers):
        t = h / 2 + .0016 * n
        turned(part, color, [(0, t), (r * .8, t), (r * .93, t - .0008), (r, t - .005), (r, .005 - t), (r * .93, -t), (0, -t)] if n == 0 else [(0, t), (r, t), (r, -t), (0, -t)], *at, turn, seg, wide)


def prism(part, color, pts, h, at=(0, 0, 0), turn=(0, 0, 0), soft=.005):
    """위에서 본 모양 (x, z)에 두께를 준다."""
    bm = bmesh.new()
    a, b = ([bm.verts.new((x, y, z)) for x, z in pts] for y in (-h / 2, h / 2))
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(a), bm.faces.new(b)
    if soft:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-6], offset=min(soft, h * .3), segments=2, affect="EDGES")
    put(part, color, bm, at, turn)


def moon(r, a0=0, a1=pi, n=14, r2=0, cx=0, cz=0, w=1):
    out = [(cx + r * w * cos(a0 + (a1 - a0) * i / n), cz + r * sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    return out + ([(cx + r2 * w * cos(a1 + (a0 - a1) * i / n), cz + r2 * sin(a1 + (a0 - a1) * i / n)) for i in range(n + 1)] if r2 else [])


def leaf(part, color, vein, x, y, z, long, wide, turn=0, curl=.02, wave=0, stem=None, frill=.06):
    """잎 한 장. x 쪽으로 뻗고, 가운데 잎맥과 곁가지가 있다."""
    c, s = cos(turn), sin(turn)

    def f(u, v, up=0):
        w = wide * sin(pi * min(1, u * .92 + .08)) ** .75 * (v - .5)
        px, pz = long * u, w * (1 + frill * sin(u * 22))
        return x + px * c - pz * s, y + up + curl * sin(u * pi) + abs(v - .5) * wide * .35 + wave * sin(u * 13 + v * 5) + abs(v - .5) * frill * .16 * sin(u * 25 + v * 7), z + px * s + pz * c
    sheet(part, color, f, 9, 4, .006)
    tube(part, vein, [(x + long * u * c, y + curl * sin(u * pi) + .006 + wave * sin(u * 13 + 2.5), z + long * u * s) for u in (0, .25, .5, .75, .95)], [.007, .006, .005, .004, .002], 5)
    for u in (.25, .45, .65):
        for v in (.12, .88):
            tube(part, vein, [f(u, .5, .005), f(u + .13, v, .005)], [.0032, .0012], 4)
    if stem:
        tube(part, vein, [(x - stem * c, y, z - stem * s), (x, y + .002, z)], [.009, .008], 6)


def seeds(part, spots, color=CREAM, r=.0085, n=6):
    """참깨. spots는 놓일 자리 (x, y, z)."""
    for i, (x, y, z) in enumerate(spots):
        ball(part, color if isinstance(color, str) else color[i % len(color)], x, y, z, r, r * .5, r * .6, (0, 57 * i, 0), n)


def pip(part, color, x, y, z, long, wide, turn=(0, 0, 0)):
    """밥알처럼 작고 갸름한 알갱이."""
    turned(part, color, [(0, wide), (wide * .8, wide * .5), (wide * .8, -wide * .5), (0, -wide)], x, y, z, turn, 6, (long / wide, 1))


def blob(part, rx, ry, rz, color, at=(0, 0, 0), turn=(0, 0, 0), e=1.0, wob=None, flat=1.0, seg=26, n=15):
    """색이 번지는 둥근 덩어리. color(t, a)의 t는 꼭대기 0~바닥 1, a는 한 바퀴 0~1. e가 작을수록 네모지고, flat 아래는 평평하게 깎는다."""
    x, y, z = map(radians, turn)
    m = Matrix.Translation(at) @ Matrix.Rotation(y, 4, "Y") @ Matrix.Rotation(z, 4, "Z") @ Matrix.Rotation(x, 4, "X")
    sp = lambda q: (1 if q >= 0 else -1) * abs(q) ** e  # noqa: E731

    W = [[wob(j / n, i / seg) if wob else 1 for i in range(seg)] for j in range(n + 1)]

    def near(j, i):                                          # 꼭대기와 바닥에서는 한 바퀴의 평균으로 모아야 주름이 안 잡힌다
        mid = sum(W[j]) / seg
        return mid + (W[j][i] - mid) * min(1, 1.5 * sin(pi * j / n) ** 2)

    def p(j, i):
        t, a = pi * j / n, 2 * pi * i / seg
        w = near(j, i % seg)
        s = 0 if j in (0, n) else sin(t) ** e
        return tuple(m @ Vector((rx * w * s * sp(cos(a)), max(-ry * flat, ry * w * sp(cos(t))), rz * w * s * sp(sin(a)))))
    by = {}
    for j in range(n):
        for i in range(seg):
            by.setdefault(color((j + .5) / n, (i + .5) / seg) + "~", []).append([p(j, i), p(j, i + 1), p(j + 1, i + 1), p(j + 1, i)])
    paint_faces(part, by)


def donut(part, r, y, thick, color, seg=72, n=12, high=.85):
    """색이 번지는 둥근 테. thick(a)는 굵기, color(t, a)의 t는 바깥 0에서 위로 한 바퀴 돌아 1이다."""
    def p(i, j):
        a, b = 2 * pi * i / seg, 2 * pi * j / n
        q = thick(a)
        w = r + q * cos(b)
        return w * cos(a), y + q * high * sin(b), w * sin(a)
    by = {}
    for i in range(seg):
        for j in range(n):
            by.setdefault(color((j + .5) / n, (i + .5) / seg) + "~", []).append([p(i, j), p(i, j + 1), p(i + 1, j + 1), p(i + 1, j)])
    paint_faces(part, by)


def pair(name, make):
    for k in (0, 1):
        make(f"{name}_{k}", k)


def row(n, pad=.0):
    """한 줄로 놓을 때 하나하나의 왼쪽과 오른쪽 끝."""
    w = (X1 - X0) / n
    return [(X0 + w * i + pad, X0 + w * (i + 1) - pad) for i in range(n)]


def sun(n, r, r0=0.0):
    """해바라기 씨처럼 고르게 흩은 자리."""
    return [((r0 + (r - r0) * sqrt((i + .5) / n)) * cos(i * 2.39996), (r0 + (r - r0) * sqrt((i + .5) / n)) * sin(i * 2.39996)) for i in range(n)]


def spots(a, b, k=5, s=0):
    """둥근 면에 얼룩지게 번지는 두 색."""
    return lambda q, w: mix(a, b, .5 + 1.2 * grain(q * k * cos(w * TAU), q * k * sin(w * TAU), s))


def shiny(a, b, hi, k=0, at=(.22, .7)):
    """양념이 발려 한쪽이 반짝이는 덩어리의 색."""
    return lambda t, w: mix(mix(a, b, .3 + 1.2 * grain(cos(w * TAU) * 3, t * 5, sin(w * TAU) * 3 + k * 4) + .3 * t), hi, max(0, 1 - abs(t - at[0]) * 8) * max(0, 1 - abs(w - at[1]) * 6))


def cloth(part, f, color, nu, nv, thick=.008):
    """색이 번지는 얇은 조각. f(u, v)는 자리, color(u, v)는 색이다."""
    by = {}
    P = [[f(i / nu, j / nv) for j in range(nv + 1)] for i in range(nu + 1)]
    low = [[(x, y - thick, z) for x, y, z in row] for row in P]
    for i in range(nu):
        for j in range(nv):
            c = color((i + .5) / nu, (j + .5) / nv) + "~"
            by.setdefault(c, []).extend([(P[i][j], P[i][j + 1], P[i + 1][j + 1], P[i + 1][j]), (low[i][j], low[i + 1][j], low[i + 1][j + 1], low[i][j + 1])])
    for i in range(nu):
        by.setdefault(color((i + .5) / nu, 0) + "~", []).append((P[i][0], P[i + 1][0], low[i + 1][0], low[i][0]))
        by.setdefault(color((i + .5) / nu, 1) + "~", []).append((P[i + 1][nv], P[i][nv], low[i][nv], low[i + 1][nv]))
    for j in range(nv):
        by.setdefault(color(0, (j + .5) / nv) + "~", []).append((P[0][j + 1], P[0][j], low[0][j], low[0][j + 1]))
        by.setdefault(color(1, (j + .5) / nv) + "~", []).append((P[nu][j], P[nu][j + 1], low[nu][j + 1], low[nu][j]))
    paint_faces(part, by)


# ---------- 굽기 ----------
RAYS = [Vector((sqrt(1 - q * q) * cos(i * 2.39996), q, sqrt(1 - q * q) * sin(i * 2.39996))) for i, q in ((i, 1 - (2 * i + 1) / 26) for i in range(26))]
GLOOM = (.40, .25, .21)                                      # 그늘은 회색이 아니라 따뜻한 갈색으로 진다


def dark(tree, p, n, reach, floor):
    """이 자리가 얼마나 가려졌는지. 0은 훤한 곳, 1은 틈새."""
    start, hit, all_ = p + n * .003, 0, 0
    for d in RAYS:
        w = d.dot(n)
        if w <= .12:
            continue
        all_ += w
        dist = tree.ray_cast(start, d, reach)[3]
        if dist is not None:
            hit += w * (1 - dist / reach) ** .6
        elif d.y < -.15 and (start.y - floor) / -d.y < reach:
            hit += w * .45 * (1 - (start.y - floor) / -d.y / reach)
    return hit / all_ if all_ else 0


def bake(blend):
    """부분마다 색을 꼭짓점에 칠한 덩어리 하나로 합친다. 색을 번지게 하고, 틈새는 어둡게, 모서리는 밝게 칠한다."""
    swap = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    scene = bpy.context.scene.collection
    paint = bpy.data.materials.new("paint")
    paint.use_nodes = True
    tree_ = paint.node_tree
    node = next(n for n in tree_.nodes if n.type == "BSDF_PRINCIPLED")
    node.inputs["Roughness"].default_value = .62
    look = tree_.nodes.new("ShaderNodeVertexColor")
    look.layer_name = "Color"
    tree_.links.new(look.outputs["Color"], node.inputs["Base Color"])
    whole = {}
    only = tuple(q for q in os.environ.get("ONLY", "").split(",") if q)     # 고쳐 볼 때 일부만 굽는다
    for (part, color), bm in parts.items():
        if not only or part.startswith(only):
            whole.setdefault(part, []).append((color, bm))
    report = []
    n, of = map(int, os.environ.get("SHARE", "0/1").split("/"))              # 여럿이 나눠 구울 때 맡은 몫
    for part, pieces in sorted(whole.items())[n::of]:
        out = bmesh.new()
        for color, bm in pieces:
            layer = bm.loops.layers.float_color.new("Color")
            flags = color[7:]
            c = (*material(color[:7]).diffuse_color[:3], 1 - .5 * ("~" in flags) - .25 * ("!" in flags) - .125 * ("^" in flags))
            for f in bm.faces:
                for loop in f.loops:
                    loop[layer] = c
            me = bpy.data.meshes.new("t")
            bm.to_mesh(me)
            bm.free()
            out.from_mesh(me)
            bpy.data.meshes.remove(me)
        layer = out.loops.layers.float_color["Color"]
        is_w = part.endswith("_w")
        long_ = .085 if is_w else .05
        for _ in range(2):
            far = [e for e in out.edges if e.calc_length() > long_ and any(loop[layer][3] % .5 < .4 and loop[layer][3] % .25 for loop in e.link_loops)]     # 모서리를 밝히는 상자만
            if not far:
                break
            bmesh.ops.subdivide_edges(out, edges=far, cuts=1, use_grid_fill=True)
        # 번지는 면끼리는 점을 붙여야 각지지 않고 매끈해 보인다. 단면과 겉은 붙이지 않는다
        for hidden in (False, True):
            weld = [v for v in out.verts if v.link_loops and all(loop[layer][3] <= .5 and (loop[layer][3] < .4) == hidden for loop in v.link_loops)]
            bmesh.ops.remove_doubles(out, verts=weld, dist=.00002)
        bmesh.ops.triangulate(out, faces=out.faces[:])
        # 살짝 울퉁불퉁하게. 자리로만 정해지는 값이라 색이 다른 면끼리도 틈이 벌어지지 않는다
        amount = ROUGH.get(part, ROUGH.get(part.rsplit("_", 1)[0], .005 if is_w else .0025))
        if amount:
            for v in out.verts:
                w = noise.noise_vector(v.co * 11) * amount + noise.noise_vector(v.co * 37) * amount * .4
                v.co += Vector((0, w.y, w.z)) if is_w else w
        out.normal_update()
        # 번지는 색: 같은 자리에 모인 면들의 색을 고르게 섞는다
        pool = {}
        for f in out.faces:
            for loop in f.loops:
                c = loop[layer]
                if c[3] <= .5:
                    q = loop.vert.co
                    s = pool.setdefault((round(q.x, 4), round(q.y, 4), round(q.z, 4), c[3] < .4), [0, 0, 0, 0])
                    for i in range(3):
                        s[i] += c[i]
                    s[3] += 1
        tree = BVHTree.FromBMesh(out)
        floor = min(v.co.y for v in out.verts)
        reach = .16 if is_w or part.startswith("dish_") else .075
        depth, bend = {}, {}
        dim = DIM.get(part.rsplit("_", 1)[0], 1.15)
        for f in out.faces:
            for loop in f.loops:
                v, c = loop.vert, loop[layer]
                flag = 1 - c[3]
                soft, hide, lit = flag >= .5, flag % .5 >= .25, flag % .25 > .1
                r, g, b = c[:3]
                if soft:
                    q = v.co
                    s = pool[(round(q.x, 4), round(q.y, 4), round(q.z, 4), c[3] < .4)]
                    r, g, b = s[0] / s[3], s[1] / s[3], s[2] / s[3]
                k = 1 + (.10 * noise.noise(v.co * 21) + .07 * noise.noise(v.co * 63)) * (1.15 - min(r, g, b))        # 흰 재료는 때 탄 것처럼 보이지 않게 덜 얼룩지게
                if not hide:
                    if v.index not in depth:
                        depth[v.index] = dark(tree, v.co, v.normal, reach, floor)
                    d = min(1, depth[v.index] * dim)
                    r, g, b = (q * k * (1 - d + d * m) for q, m in zip((r, g, b), GLOOM))
                    if lit:
                        if v.index not in bend:
                            bend[v.index] = max(0, sum((v.co - e.other_vert(v).co).normalized().dot(v.normal) for e in v.link_edges) / len(v.link_edges) - .06)
                        t = min(.38, bend[v.index] * 1.3)
                        r, g, b = (q + (min(1, q * 1.5 + .12) - q) * t for q in (r, g, b))
                else:
                    r, g, b = r * k, g * k, b * k
                loop[layer] = (min(1, max(0, r)), min(1, max(0, g)), min(1, max(0, b)), 1)
        out.transform(swap)
        mesh = bpy.data.meshes.new(part)
        out.to_mesh(mesh)
        out.free()
        mesh.color_attributes.active_color = mesh.color_attributes["Color"]
        mesh.materials.append(paint)
        o = bpy.data.objects.new(part, mesh)
        scene.objects.link(o)
        report.append((len(mesh.polygons), part))
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
    print("BUILT", len(report), "삼각형", sum(n for n, _ in report), sorted(report, reverse=True)[:8])


def start():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    random.seed(7)
