"""홀과 주방을 만들 때 함께 쓰는 도구. hall.py와 kitchen.py가 불러 쓴다. 좌표는 화면(three.js)과 같다: x 오른쪽, y 위, z 앞."""
from math import cos, pi, radians, sin

import bmesh
import bpy
from mathutils import Matrix, Vector

WZ, KZ = -2.5, -5                    # 홀과 주방 사이 벽, 주방 뒷벽
TRIM = "#8d5734"
PANEL = ["#70422a", "#7a482d"]
CREAM, RED, DARK = "#f0e2c0", "#b4553b", "#5f3524"
parts, pivots = {}, {}


def material(color):
    if color in bpy.data.materials:
        return bpy.data.materials[color]
    linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))]
    m = bpy.data.materials.new(color)
    m.use_nodes = True
    node = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    node.inputs["Base Color"].default_value = (*linear, 1)
    node.inputs["Roughness"].default_value = 1
    m.diffuse_color = (*linear, 1)
    return m


def put(part, color, bm, at=(0, 0, 0), turn=(0, 0, 0), smooth=True):
    """만든 모양을 제자리에 놓고, 같은 부분의 같은 색끼리 모은다. turn은 x, y, z축으로 도는 각도(도)."""
    x, y, z = map(radians, turn)
    bm.transform(Matrix.Translation(at) @ Matrix.Rotation(y, 4, "Y") @ Matrix.Rotation(z, 4, "Z") @ Matrix.Rotation(x, 4, "X"))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = smooth
    if smooth:
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle() > radians(42):
                e.smooth = False
    me = bpy.data.meshes.new("t")
    bm.to_mesh(me)
    bm.free()
    parts.setdefault((part, color), bmesh.new()).from_mesh(me)
    bpy.data.meshes.remove(me)


def box(part, w, h, d, color, x, y, z, soft=.015, turn=(0, 0, 0), steps=2):
    """모서리를 둥글린 상자."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * w, v.co.y * h, v.co.z * d))
    soft = min(soft, min(w, h, d) * .45)
    if soft > .002:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=soft, segments=steps, profile=.5, affect="EDGES")
    put(part, color, bm, (x, y, z), turn, smooth=False)


def turned(part, color, outline, x=0, y=0, z=0, turn=(0, 0, 0), seg=20, wide=(1, 1)):
    """물레로 돌린 모양. outline은 (반지름, 높이)를 위에서 아래로 적는다."""
    bm = bmesh.new()
    rings = []
    for r, h in outline:
        rings.append([bm.verts.new((0, h, 0))] if r < 1e-4 else
                     [bm.verts.new((r * wide[0] * sin(2 * pi * i / seg), h, r * wide[1] * cos(2 * pi * i / seg))) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            q = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
            q = list(dict.fromkeys(q))
            if len(q) > 2:
                bm.faces.new(q)
    put(part, color, bm, (x, y, z), turn)


def ball(part, color, x, y, z, rx, ry=None, rz=None, turn=(0, 0, 0), seg=16):
    ry, rz = ry or rx, rz or rx
    n = max(6, seg // 2)
    turned(part, color, [(sin(pi * i / n), cos(pi * i / n) * ry) for i in range(n + 1)], x, y, z, turn, seg, (rx, rz))


def tube(part, color, points, r, seg=10, closed=False, flat=1.0):
    """점을 따라가는 둥근 막대. flat으로 위아래를 눌러 납작하게 만든다."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        a, b = (pts[i - 1], pts[(i + 1) % n]) if closed else (pts[max(i - 1, 0)], pts[min(i + 1, n - 1)])
        t = (b - a).normalized()
        ref = Vector((0, 1, 0)) if abs(t.y) < .9 else Vector((1, 0, 0))
        side = ref.cross(t).normalized()
        up = t.cross(side)
        rad = r[i] if isinstance(r, (list, tuple)) else r
        rings.append([bm.verts.new(p + side * rad * cos(2 * pi * k / seg) + up * rad * flat * sin(2 * pi * k / seg)) for k in range(seg)])
    for a, b in zip(rings, rings[1:] + (rings[:1] if closed else [])):
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    if not closed:
        bm.faces.new(rings[0])
        bm.faces.new(rings[-1])
    put(part, color, bm)


def ring(cx, cy, cz, rx, rz, n=40):
    return [(cx + rx * sin(2 * pi * i / n), cy, cz + rz * cos(2 * pi * i / n)) for i in range(n)]


def sheet(part, color, f, nu, nv, thick, keep=lambda u, v: True):
    """천이나 나뭇잎처럼 얇은 면. f(u, v)는 0~1 사이의 두 값을 위치로 바꾼다."""
    bm = bmesh.new()
    front = [[bm.verts.new(f(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            if keep((i + .5) / nu, (j + .5) / nv):
                bm.faces.new((front[i][j], front[i + 1][j], front[i + 1][j + 1], front[i][j + 1]))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=thick)
    put(part, color, bm)


def save(name, out):
    """모은 덩어리를 부분별로 나눠 .blend로 저장한다."""
    swap = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))     # 화면 좌표를 블렌더 좌표로
    scene = bpy.context.scene.collection
    root = bpy.data.objects.new(name, None)
    scene.objects.link(root)
    nodes = {}
    total = 0
    for (part, color), bm in parts.items():
        if part not in nodes:
            nodes[part] = bpy.data.objects.new(part, None)
            scene.objects.link(nodes[part])
            nodes[part].parent = root
            nodes[part].location = swap @ Vector(pivots.get(part, (0, 0, 0)))
        bm.transform(swap @ Matrix.Translation(-Vector(pivots.get(part, (0, 0, 0)))))
        mesh = bpy.data.meshes.new(f"{part}_{color[1:]}")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(material(color))
        piece = bpy.data.objects.new(mesh.name, mesh)
        scene.objects.link(piece)
        piece.parent = nodes[part]
        total += sum(len(p.vertices) - 2 for p in mesh.polygons)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    big = sorted(((len(o.data.polygons), o.name) for o in scene.objects if o.type == "MESH"), reverse=True)[:8]
    print("BUILT 큰 덩어리", big)
    print(f"BUILT {name}: 부분", len(nodes), "덩어리", len(parts), "삼각형", total)
