"""네 스크립트가 구운 조각을 한 파일로 모으고, 게임에서 도트로 보이는 크기에 맞게 면 수 축소. build.sh에서 실행.

통째 재료(이름_w)는 화면에서 열두 토막으로 썰리는 모형. 토막 사이의 단면이 흐트러지지 않도록 토막마다 따로 축소.
블렌더에서 보기 좋게 이름 순서로 배치 (게임은 모양만 읽으므로 위치는 무관).
"""
import sys
from pathlib import Path

import bmesh
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tools import AT, start  # noqa: E402

OUT, *BAKED = sys.argv[sys.argv.index("--") + 1:]
KEEP = 260                                                   # 이보다 작은 조각은 그대로 유지
RATIO = {"dish": (.45, 3000), "whole": (.4, 3600), "bit": (.6, 900)}        # 줄이는 비율, 그래도 넘으면 안 되는 면 수


def count(mesh):
    return sum(len(p.vertices) - 2 for p in mesh.polygons)


def lighten(o, ratio):
    m = o.modifiers.new("light", "DECIMATE")
    m.ratio = ratio
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
        bpy.ops.object.modifier_apply(modifier=m.name)


def sliced(o, ratio):
    """토막마다 떼어 줄인 다음 다시 붙이기. 블렌더 파일 속 x는 화면과 동일."""
    slabs = []
    for j in range(len(AT)):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        mine = lambda f: sum(max(v.co.x for v in f.verts) - .0006 > a for a in AT[1:-1]) == j  # noqa: E731, B023
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if not mine(f)], context="FACES")
        if bm.faces:
            me = o.data.copy()
            bm.to_mesh(me)
            slab = bpy.data.objects.new("slab", me)
            bpy.context.scene.collection.objects.link(slab)
            lighten(slab, ratio)
            slabs.append(slab)
        bm.free()
    whole = bmesh.new()
    for slab in slabs:
        whole.from_mesh(slab.data)
        bpy.data.meshes.remove(slab.data)
    whole.to_mesh(o.data)
    whole.free()


start()
for path in BAKED:
    with bpy.data.libraries.load(path) as (inside, here):
        here.objects = inside.objects
paint, before, after = None, 0, 0
for i, o in enumerate(sorted(bpy.data.objects, key=lambda o: o.name.removeprefix("dish_"))):
    bpy.context.scene.collection.objects.link(o)
    paint = paint or o.data.materials[0]
    o.data.materials[0] = paint
    n = count(o.data)
    kind = "dish" if o.name.startswith("dish_") else "whole" if o.name.endswith("_w") else "bit"
    if n > KEEP:
        ratio, most = RATIO[kind]
        (sliced if kind == "whole" else lighten)(o, max(min(ratio, most / n), KEEP / n))
    before, after = before + n, after + count(o.data)
    o.name = o.data.name = o.name.removeprefix("dish_")
    o.location = (i % 20 * 1.1, -(i // 20) * .9, 0)
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.context.preferences.filepaths.save_version = 0             # 이전 버전 파일(.blend1) 생성 방지
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print("조각", len(bpy.data.objects), "면", before, "->", after)
