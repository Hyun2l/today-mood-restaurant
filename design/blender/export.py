"""블렌더 파일을 화면에서 쓰는 .glb로 내보낸다. 모델을 고친 다음 한 번씩 돌린다.

/Applications/Blender.app/Contents/MacOS/Blender -b design/blender/kettle.blend --python design/blender/export.py
"""
from pathlib import Path

import bpy

source = Path(bpy.data.filepath)
target = source.parents[2] / "cafe/static/models" / f"{source.stem}.glb"
bpy.ops.export_scene.gltf(filepath=str(target), export_format="GLB", export_yup=True, export_apply=True,
                          export_animations=False, export_texcoords=False)
print("내보냄:", target, target.stat().st_size, "바이트")
